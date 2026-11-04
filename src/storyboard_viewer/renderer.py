"""Renderer scen w stylu macOS (Pillow, supersampling dla anty-aliasingu)."""
import base64
import math

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    HAVE_PIL = True
except ImportError:  # pragma: no cover
    Image = ImageDraw = ImageFilter = ImageFont = None
    HAVE_PIL = False

from .constants import CONTAINERS, NOOP, SKIP_SUBTREE, VIEWISH
from .fonts import font_files
from .style import Pal, font_of, hexrgb, rgba_of


def iv(b):
    return tuple(int(round(v)) for v in b)


class Renderer:
    TITLE = 28
    GAP = 44
    PAD = 30

    def __init__(self, sb, images, zoom=1.0, dark=False, chrome=None, ss=None):
        self.sb, self.images, self.zoom = sb, images, zoom
        self.pal = Pal(dark)
        self.chrome = sb.is_mac if chrome is None else chrome
        self.ss = ss or (3 if zoom <= 1.0 else 2 if zoom <= 2.0 else 1)
        self.k = zoom * self.ss
        self._fonts = {}
        self.boxes = []
        self.im = self.d = None

    # ---- narzedzia
    @property
    def hair(self):
        return max(1, int(round(self.k * 0.8)))

    def font(self, pt, bold=False):
        px = max(5, int(round(pt * self.k)))
        key = (px, bold)
        if key not in self._fonts:
            path = font_files()["b" if bold else "r"]
            try:
                self._fonts[key] = ImageFont.truetype(path, px) if path else ImageFont.load_default(px)
            except Exception:
                self._fonts[key] = ImageFont.load_default()
        return self._fonts[key]

    def rr(self, b, r, fill=None, outline=None, width=None):
        x0, y0, x1, y1 = iv(b)
        if x1 <= x0 or y1 <= y0:
            return
        r = max(0, min(int(r), (x1 - x0) // 2, (y1 - y0) // 2))
        self.d.rounded_rectangle((x0, y0, x1, y1), r, fill=fill, outline=outline,
                                 width=width or self.hair)

    def grad(self, b, r, top, bot):
        x0, y0, x1, y1 = iv(b)
        w, h = x1 - x0, y1 - y0
        if w <= 1 or h <= 1:
            return
        g = Image.new("RGB", (w, h))
        gd = ImageDraw.Draw(g)
        for y in range(h):
            t = y / max(1, h - 1)
            gd.line([(0, y), (w, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), max(0, min(int(r), w // 2, h // 2)), fill=255)
        self.im.paste(g, (x0, y0), m)

    def line(self, pts, fill, w=1.0):
        self.d.line(pts, fill=fill, width=max(1, int(round(w * self.k))), joint="curve")

    def chev(self, cx, cy, s, up, color, w=1.5):
        h = s / 2
        pts = [(cx - s, cy + h), (cx, cy - h), (cx + s, cy + h)] if up else \
              [(cx - s, cy - h), (cx, cy + h), (cx + s, cy - h)]
        self.line(pts, color, w)

    def col(self, n, key, default=None):
        for src in (n.el, n.cell()):
            if src is not None:
                c = rgba_of(src, key, self.pal)
                if c:
                    return c
        return default

    def wrap(self, s, f, wmax):
        out = []
        for para in s.split("\n"):
            line = ""
            for w in para.split(" "):
                t = (line + " " + w) if line else w
                if self.d.textlength(t, font=f) <= wmax or not line:
                    line = t
                else:
                    out.append(line)
                    line = w
            out.append(line)
        return out

    def ellipsize(self, s, f, wmax):
        if self.d.textlength(s, font=f) <= wmax:
            return s
        while len(s) > 1 and self.d.textlength(s + "\u2026", font=f) > wmax:
            s = s[:-1]
        return s.rstrip() + "\u2026"

    def text_in(self, n, b, s, pad=0.0, color=None, align=None, bold=None, pt=None, single=False):
        if not s:
            return
        k = self.k
        size, isb = font_of(n)
        size = pt or size
        f = self.font(size, isb if bold is None else bold)
        color = color or self.col(n, "textColor", self.pal.text)
        align = align or n.attr("alignment") or n.attr("textAlignment") or "left"
        x0, y0, x1, y1 = b
        x0 += pad * k
        x1 -= pad * k
        lh = size * k * 1.22
        multi = (not single) and ((y1 - y0) > lh * 1.8 or "\n" in s)
        lines = self.wrap(s, f, x1 - x0) if multi else [self.ellipsize(s, f, x1 - x0)]
        ytop = y0 + lh * 0.5 if multi else (y0 + y1) / 2 - lh * (len(lines) - 1) / 2
        for i, ln in enumerate(lines):
            y = ytop + i * lh
            if align == "center":
                self.d.text(((x0 + x1) / 2, y), ln, font=f, fill=color, anchor="mm")
            elif align == "right":
                self.d.text((x1, y), ln, font=f, fill=color, anchor="rm")
            else:
                self.d.text((x0, y), ln, font=f, fill=color, anchor="lm")

    def text_at(self, xy, s, pt, color, bold=False, anchor="lm"):
        self.d.text(xy, s, font=self.font(pt, bold), fill=color, anchor=anchor)

    def shadow_rr(self, b, r, a=34, dy=0.7):
        k = self.k
        self.rr((b[0], b[1] + dy * k, b[2], b[3] + dy * k), r, fill=(0, 0, 0, a))

    # ---- obrazki / glify
    def picture_glyph(self, b, color):
        x0, y0, x1, y1 = b
        s = min(x1 - x0, y1 - y0) * 0.30
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.rr((cx - s, cy - s * 0.8, cx + s, cy + s * 0.8), s * 0.2, outline=color,
                width=max(1, int(self.k * 1.2)))
        self.d.ellipse((cx + s * 0.25 - s * 0.17, cy - s * 0.4 - s * 0.17,
                        cx + s * 0.25 + s * 0.17, cy - s * 0.4 + s * 0.17), fill=color)
        self.d.polygon([(cx - s * 0.8, cy + s * 0.6), (cx - s * 0.25, cy - s * 0.05), (cx + s * 0.1, cy + s * 0.35),
                        (cx + s * 0.4, cy + s * 0.05), (cx + s * 0.8, cy + s * 0.6)], fill=color)

    def glyph(self, name, cx, cy, size, color):
        nm = (name or "").lower()
        s, w = size / 2, 1.5
        k = self.k
        if "add" in nm or "plus" in nm:
            self.line([(cx - s * .7, cy), (cx + s * .7, cy)], color, w)
            self.line([(cx, cy - s * .7), (cx, cy + s * .7)], color, w)
        elif "remove" in nm or "minus" in nm:
            self.line([(cx - s * .7, cy), (cx + s * .7, cy)], color, w)
        elif "left" in nm or "back" in nm:
            self.line([(cx + s * .35, cy - s * .7), (cx - s * .35, cy), (cx + s * .35, cy + s * .7)], color, w)
        elif "right" in nm or "forward" in nm:
            self.line([(cx - s * .35, cy - s * .7), (cx + s * .35, cy), (cx - s * .35, cy + s * .7)], color, w)
        elif "refresh" in nm or "reload" in nm:
            self.d.arc((cx - s * .7, cy - s * .7, cx + s * .7, cy + s * .7), 40, 320, fill=color,
                       width=max(1, int(1.5 * k)))
        elif "action" in nm or "gear" in nm or "setting" in nm:
            self.d.ellipse((cx - s * .6, cy - s * .6, cx + s * .6, cy + s * .6), outline=color,
                           width=max(1, int(2.2 * k)))
            self.d.ellipse((cx - s * .2, cy - s * .2, cx + s * .2, cy + s * .2), fill=color)
        elif "stop" in nm or "cancel" in nm or "close" in nm:
            self.line([(cx - s * .5, cy - s * .5), (cx + s * .5, cy + s * .5)], color, w)
            self.line([(cx - s * .5, cy + s * .5), (cx + s * .5, cy - s * .5)], color, w)
        else:
            self.picture_glyph((cx - size, cy - size, cx + size, cy + size), color)

    def paste_image(self, name, b, mode):
        res = self.images.load(name)
        if not res:
            return False
        im, scale = res
        x0, y0, x1, y1 = iv(b)
        w, h = x1 - x0, y1 - y0
        if w < 2 or h < 2:
            return True
        iw, ih = im.size
        nat = self.sb.image_pts(name) or (iw / scale, ih / scale)
        nw, nh = nat[0] * self.k, nat[1] * self.k
        if mode == "fill":
            tw, th = w, h
        elif mode == "none":
            tw, th = nw, nh
        elif mode == "cover":
            s = max(w / iw, h / ih)
            tw, th = iw * s, ih * s
        elif mode == "down":
            s = min(w / nw, h / nh, 1.0)
            tw, th = nw * s, nh * s
        else:
            s = min(w / iw, h / ih)
            tw, th = iw * s, ih * s
        tw, th = max(1, int(tw)), max(1, int(th))
        rs = im.resize((tw, th), Image.LANCZOS)
        px, py = x0 + (w - tw) // 2, y0 + (h - th) // 2
        # przytnij do ramki
        cx0, cy0 = max(0, x0 - px), max(0, y0 - py)
        cx1, cy1 = min(tw, x1 - px), min(th, y1 - py)
        if cx1 <= cx0 or cy1 <= cy0:
            return True
        rs = rs.crop((cx0, cy0, cx1, cy1))
        self.im.paste(rs.convert("RGB"), (px + cx0, py + cy0), rs.split()[3])
        return True

    @staticmethod
    def img_mode(n, mac):
        m = n.attr("imageScaling")
        if m:
            return {"proportionallyDown": "down", "proportionallyUpOrDown": "fit",
                    "axesIndependently": "fill", "none": "none"}.get(m, "down")
        cm = n.el.get("contentMode")
        if cm:
            return {"scaleToFill": "fill", "scaleAspectFit": "fit", "scaleAspectFill": "cover"}.get(cm, "none")
        return "down" if mac else "fill"

    # ---- glowna procedura
    def render(self, scene):
        k, pal = self.k, self.pal
        roots = []

        def collect(n):
            for ch in n.children:
                if ch.frame:
                    roots.append(ch)
                else:
                    collect(ch)

        collect(scene)
        self.boxes = []
        if not roots:
            return None
        plan, cy, maxw = [], self.PAD, 0.0
        for r in roots:
            w, h = r.frame[2], r.frame[3]
            ch = r.tag == "window" or (self.chrome and r.tag in VIEWISH)
            hh = h + (self.TITLE if ch else 0)
            plan.append((r, ch, self.PAD, cy, w, hh))
            cy += hh + self.GAP
            maxw = max(maxw, w)
        Wp, Hp = maxw + 2 * self.PAD, cy - self.GAP + self.PAD
        while self.ss > 1 and (Wp * self.k) * (Hp * self.k) > 36e6:
            self.ss -= 1
            self.k = self.zoom * self.ss
        k = self.k
        base = Image.new("RGB", (int(Wp * k), int(Hp * k)), pal.canvas[:3])
        for r, ch, X, Y, w, hh in plan:
            self.draw_root(base, r, ch, X, Y, w, hh)
        ss = self.ss
        if ss > 1:
            base = base.resize((max(1, int(Wp * self.zoom)), max(1, int(Hp * self.zoom))), Image.LANCZOS)
        return base

    def draw_root(self, base, r, chrome, X, Y, w, H):
        pal, k, ss = self.pal, self.k, self.ss
        Wl, Hl = max(2, int(w * k)), max(2, int(H * k))
        bg = pal.win if (self.sb.is_mac or chrome) else pal.field
        layer = Image.new("RGB", (Wl, Hl), bg[:3])
        self.im, self.d = layer, ImageDraw.Draw(layer, "RGBA")
        th = self.TITLE if chrome else 0
        if chrome:
            self.titlebar(r, Wl, th * k)
        ox, oy = r.abs
        local = []

        def rec(n):
            if n.tag in SKIP_SUBTREE:
                return
            if n.frame and n.tag != "window":
                x0 = (n.abs[0] - ox) * k
                y0 = (n.abs[1] - oy + th) * k
                b = (x0, y0, x0 + n.frame[2] * k, y0 + n.frame[3] * k)
                self.draw_node(n, b)
                local.append((n, b))
            elif n.frame:
                local.append((n, (0, 0, Wl, Hl)))
            for c in n.children:
                rec(c)

        rec(r)
        px, py = int(X * k), int(Y * k)
        radius = int(10 * k) if chrome else int(2 * k)
        # cien
        m = int(26 * k)
        sh = Image.new("L", (Wl + 2 * m, Hl + 2 * m), 0)
        off = int((10 if chrome else 2) * k)
        ImageDraw.Draw(sh).rounded_rectangle((m, m + off, m + Wl, m + off + Hl), radius,
                                             fill=(150 if pal.dark else 95) if chrome else 55)
        sh = sh.filter(ImageFilter.GaussianBlur((13 if chrome else 4) * k))
        base.paste((0, 0, 0), (px - m, py - m), sh)
        mask = Image.new("L", (Wl, Hl), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, Wl - 1, Hl - 1), radius, fill=255)
        base.paste(layer, (px, py), mask)
        bd = ImageDraw.Draw(base, "RGBA")
        bd.rounded_rectangle((px, py, px + Wl - 1, py + Hl - 1), radius,
                             outline=(255, 255, 255, 45) if pal.dark else (0, 0, 0, 70), width=max(1, int(k * 0.5)))
        for n, b in local:
            self.boxes.append((n, ((px + b[0]) / ss, (py + b[1]) / ss, (px + b[2]) / ss, (py + b[3]) / ss)))

    def titlebar(self, r, Wl, thp):
        pal, k = self.pal, self.k
        self.grad((0, 0, Wl, thp), 0, pal.title_top, pal.title_bot)
        self.d.line([(0, thp - 1), (Wl, thp - 1)], fill=pal.line, width=max(1, int(k * 0.6)))
        cy = thp / 2
        for i, (c, o) in enumerate([("#ff5f57", "#e0443e"), ("#febc2e", "#dea123"), ("#28c840", "#1aab29")]):
            cx = (20 + i * 20) * k
            rad = 6 * k
            self.d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=hexrgb(c), outline=hexrgb(o),
                           width=max(1, int(k * 0.6)))
        title = r.el.get("title") if r.tag == "window" else (r.parent.el.get("title") if r.parent is not None else None)
        self.text_at((Wl / 2, cy), title or "Window", 13, pal.text, bold=True, anchor="mm")

    def draw_node(self, n, b):
        if n.tag in NOOP:
            return
        fn = getattr(self, "d_" + n.tag, None)
        if fn:
            fn(n, b)
        elif n.tag in CONTAINERS:
            self.d_view(n, b)
        else:
            self.d_generic(n, b)

    # ---- elementy
    def d_view(self, n, b):
        c = self.col(n, "backgroundColor") or self.col(n, "fillColor")
        if c and c[3] > 0:
            self.d.rectangle(iv(b), fill=c)

    def d_generic(self, n, b):
        pal, k = self.pal, self.k
        self.rr(b, 4 * k, outline=pal.text2[:3] + (120,), width=self.hair)
        if (b[2] - b[0]) > 46 * k and (b[3] - b[1]) > 14 * k:
            self.text_at(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2), n.tag, 9, pal.text2, anchor="mm")

    def d_textField(self, n, b):
        pal, k = self.pal, self.k
        bs = n.attr("borderStyle")
        s = n.text()
        if bs in ("bezel", "roundedRect", "line"):
            self.rr(b, (6 if bs == "roundedRect" else 4) * k, fill=pal.field, outline=pal.field_border)
            self.d.line([(b[0] + 4 * k, b[1] + self.hair), (b[2] - 4 * k, b[1] + self.hair)],
                        fill=(0, 0, 0, 40 if pal.dark else 16), width=self.hair)
            if s:
                self.text_in(n, b, s, pad=5, single=True)
            elif n.placeholder():
                self.text_in(n, b, n.placeholder(), pad=5, color=pal.text2, single=True)
        else:
            if n.attr("drawsBackground") == "YES":
                c = self.col(n, "backgroundColor")
                if c and c[3] > 0:
                    self.d.rectangle(iv(b), fill=c)
            self.text_in(n, b, s)

    d_label = d_textField

    def d_searchField(self, n, b):
        pal, k = self.pal, self.k
        self.rr(b, (b[3] - b[1]) / 2, fill=pal.field, outline=pal.field_border)
        cx, cy = b[0] + 11 * k, (b[1] + b[3]) / 2
        self.d.ellipse((cx - 4 * k, cy - 4.5 * k, cx + 3 * k, cy + 2.5 * k), outline=pal.text2, width=max(1, int(1.3 * k)))
        self.line([(cx + 2 * k, cy + 1.8 * k), (cx + 5 * k, cy + 5 * k)], pal.text2, 1.3)
        s = n.text() or n.placeholder() or "Search"
        self.text_in(n, (b[0] + 12 * k, b[1], b[2], b[3]), s, pad=6, color=pal.text2, single=True)

    def d_button(self, n, b):
        pal, k = self.pal, self.k
        cell = n.cell()
        typ = cell.get("type") if cell is not None else None
        bez = cell.get("bezelStyle") if cell is not None else None
        title = n.text()
        w, h = b[2] - b[0], b[3] - b[1]
        cy = (b[1] + b[3]) / 2
        imgname = n.image_name()
        size, isb = font_of(n)
        if typ in ("check", "radio"):
            s = 14 * k
            x = b[0] + 1 * k
            cb = (x, cy - s / 2, x + s, cy + s / 2)
            on = cell.get("state") == "on"
            mixed = cell.get("state") == "mixed"
            if typ == "radio":
                self.d.ellipse(iv(cb), fill=pal.accent if on else pal.field,
                               outline=pal.accent if on else pal.field_border, width=self.hair)
                if on:
                    r = s * 0.2
                    self.d.ellipse((x + s / 2 - r, cy - r, x + s / 2 + r, cy + r), fill=(255, 255, 255, 255))
            else:
                self.rr(cb, 3.5 * k, fill=pal.accent if (on or mixed) else pal.field,
                        outline=pal.accent if (on or mixed) else pal.field_border)
                if on:
                    self.line([(x + .26 * s, cy + .02 * s), (x + .43 * s, cy + .22 * s), (x + .76 * s, cy - .22 * s)],
                              (255, 255, 255, 255), 1.9)
                elif mixed:
                    self.line([(x + .25 * s, cy), (x + .75 * s, cy)], (255, 255, 255, 255), 1.9)
            self.text_in(n, (x + s + 5 * k, b[1], b[2], b[3]), title, single=True)
            return
        if bez in ("disclosure", "roundedDisclosure"):
            cx = b[0] + min(w, 24 * k) / 2
            on = cell.get("state") == "on"
            self.chev(cx, cy, 3.5 * k, up=False, color=pal.text2, w=1.6) if on else \
                self.line([(cx - 1.5 * k, cy - 3.5 * k), (cx + 2 * k, cy), (cx - 1.5 * k, cy + 3.5 * k)], pal.text2, 1.6)
            return
        if bez == "helpButton":
            r = min(w, h, 21 * k) / 2
            cx = b[0] + w / 2
            self.shadow_rr((cx - r, cy - r, cx + r, cy + r), r)
            self.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=pal.ctrl, outline=pal.ctrl_border, width=self.hair)
            self.text_at((cx, cy), "?", 12, pal.text, anchor="mm")
            return
        if cell is None:  # iOS: tekstowy przycisk systemowy
            col = self.col(n, "titleColor") or pal.accent
            st = n.el.find("state[@key='normal']")
            if st is not None:
                col = rgba_of(st, "titleColor", pal) or col
            if imgname and not title:
                if not self.paste_image(imgname, (b[0] + 2 * k, b[1] + 2 * k, b[2] - 2 * k, b[3] - 2 * k), "fit"):
                    self.glyph(imgname, b[0] + w / 2, cy, min(w, h) * .5, col)
            self.text_in(n, b, title, color=col, align="center", single=True)
            return
        bordered = cell.get("borderStyle") not in ("none",) and cell.get("isBordered") != "NO" and bez is not None
        if cell.get("borderStyle") == "border" or cell.get("isBordered") == "YES":
            bordered = True
        ke = cell.find("string[@key='keyEquivalent']")
        default = False
        if ke is not None and ke.text:
            try:
                default = base64.b64decode(ke.text.strip() + "==") == b"\r"
            except Exception:
                default = False
        if not bordered or bez in ("inline",) and False:
            vb = b
        else:
            if bez in ("rounded", "roundRect", "texturedRounded", None):
                vh = min(h, 22 * k) if h >= 24 * k else max(14 * k, h - 1 * k)
                hi = 6 * k if (h >= 26 * k and w > 36 * k) else 0
                vb = (b[0] + hi, cy - vh / 2, b[2] - hi, cy + vh / 2)
                rad = 5.5 * k if bez != "roundRect" else vh / 2
            elif bez in ("circular",):
                d = min(w, h)
                vb = (b[0] + (w - d) / 2, cy - d / 2, b[0] + (w + d) / 2, cy + d / 2)
                rad = d / 2
            elif bez in ("inline", "recessed"):
                vh = min(h, 16 * k)
                vb = (b[0], cy - vh / 2, b[2], cy + vh / 2)
                rad = vh / 2
            else:  # kwadratowe
                vb = b
                rad = 3.5 * k
            self.shadow_rr(vb, rad, a=26 if pal.dark else 34)
            if default:
                self.grad(vb, rad, pal.accent_top, pal.accent)
            else:
                self.rr(vb, rad, fill=pal.ctrl, outline=pal.ctrl_border)
        tcol = (255, 255, 255, 255) if default else (self.col(n, "textColor") or pal.text)
        if not bordered and not default:
            tcol = self.col(n, "textColor") or pal.text
        icon = None
        if imgname:
            ih = (vb[3] - vb[1]) * 0.62
            if title:
                ib = (vb[0] + 8 * k, (vb[1] + vb[3]) / 2 - ih / 2, vb[0] + 8 * k + ih, (vb[1] + vb[3]) / 2 + ih / 2)
                icon = True
            else:
                ib = ((vb[0] + vb[2]) / 2 - ih / 2, (vb[1] + vb[3]) / 2 - ih / 2,
                      (vb[0] + vb[2]) / 2 + ih / 2, (vb[1] + vb[3]) / 2 + ih / 2)
            if not self.paste_image(imgname, ib, "fit"):
                self.glyph(imgname, (ib[0] + ib[2]) / 2, (ib[1] + ib[3]) / 2, ih * 0.7, tcol)
        if title:
            tb = (vb[0] + (ih + 12 * k if icon else 0), vb[1], vb[2], vb[3])
            self.text_in(n, tb, title, color=tcol, align="center", single=True, pad=4)

    def d_popUpButton(self, n, b):
        pal, k = self.pal, self.k
        cell = n.cell()
        w, h = b[2] - b[0], b[3] - b[1]
        cy = (b[1] + b[3]) / 2
        vh = min(h, 22 * k) if h >= 24 * k else max(14 * k, h - 1 * k)
        hi = 3 * k if w > 40 * k else 0
        vb = (b[0] + hi, cy - vh / 2, b[2] - hi, cy + vh / 2)
        title = cell.get("title") if cell is not None else None
        if not title:
            items = list(n.el.iter("menuItem"))
            sel = next((i for i in items if i.get("state") == "on"), items[0] if items else None)
            title = sel.get("title") if sel is not None else ""
        pulls = cell is not None and cell.get("pullsDown") == "YES"
        self.shadow_rr(vb, 5.5 * k)
        self.rr(vb, 5.5 * k, fill=pal.ctrl, outline=pal.ctrl_border)
        if pulls:
            self.chev(vb[2] - 11 * k, cy, 3 * k, False, pal.text, 1.5)
        else:
            blk = (vb[2] - 17 * k, vb[1] + 1.5 * k, vb[2] - 1.5 * k, vb[3] - 1.5 * k)
            self.grad(blk, 4 * k, pal.accent_top, pal.accent)
            cx = (blk[0] + blk[2]) / 2
            self.chev(cx, cy - 3 * k, 2.6 * k, True, (255, 255, 255, 255), 1.4)
            self.chev(cx, cy + 3 * k, 2.6 * k, False, (255, 255, 255, 255), 1.4)
        self.text_in(n, (vb[0], vb[1], vb[2] - (14 if pulls else 20) * k, vb[3]), title, pad=8, single=True)

    d_comboBox = d_popUpButton

    def d_segmentedControl(self, n, b):
        pal, k = self.pal, self.k
        segs = list(n.el.iter("segment"))
        if not segs:
            return
        h = b[3] - b[1]
        cy = (b[1] + b[3]) / 2
        vh = min(h, 24 * k)
        vb = (b[0], cy - vh / 2, b[2], cy + vh / 2)
        self.shadow_rr(vb, 6 * k)
        self.rr(vb, 6 * k, fill=pal.ctrl, outline=pal.ctrl_border)
        total = vb[2] - vb[0]
        ws = []
        for s in segs:
            try:
                ws.append(float(s.get("width")) * k if s.get("width") and float(s.get("width")) > 0 else None)
            except ValueError:
                ws.append(None)
        known = sum(x for x in ws if x)
        unk = [i for i, x in enumerate(ws) if not x]
        if unk:
            share = max(8 * k, (total - known) / len(unk))
            ws = [x or share for x in ws]
        scale = total / sum(ws)
        ws = [x * scale for x in ws]
        sel_idx = n.attr("selectedSegment") or n.el.get("selectedSegmentIndex")
        x = vb[0]
        for i, s in enumerate(segs):
            sx0, sx1 = x, x + ws[i]
            on = s.get("selected") == "YES" or (sel_idx is not None and str(i) == str(sel_idx))
            if on:
                self.grad((sx0 + 1.5 * k, vb[1] + 1.5 * k, sx1 - 1.5 * k, vb[3] - 1.5 * k), 4.5 * k,
                          pal.accent_top, pal.accent)
            elif i > 0 and not (segs[i - 1].get("selected") == "YES"):
                self.d.line([(sx0, vb[1] + 4 * k), (sx0, vb[3] - 4 * k)], fill=pal.sep, width=self.hair)
            lab = s.get("label") or s.get("title") or ""
            self.text_in(n, (sx0, vb[1], sx1, vb[3]), lab, color=(255, 255, 255, 255) if on else pal.text,
                         align="center", single=True, pad=3)
            x = sx1

    def d_tabView(self, n, b):
        pal, k = self.pal, self.k
        items = [i.get("label") or "" for i in n.el.iter("tabViewItem")]
        top = b[1] + 14 * k
        self.rr((b[0], top, b[2], b[3]), 6 * k, fill=pal.box_fill, outline=pal.box_line)
        if items:
            tw = 74 * k
            total = tw * len(items)
            x0 = (b[0] + b[2]) / 2 - total / 2
            vb = (x0, b[1], x0 + total, b[1] + 22 * k)
            self.shadow_rr(vb, 6 * k)
            self.rr(vb, 6 * k, fill=pal.ctrl, outline=pal.ctrl_border)
            for i, lab in enumerate(items):
                on = i == 0
                if on:
                    self.grad((vb[0] + 1.5 * k + i * tw, vb[1] + 1.5 * k, vb[0] + (i + 1) * tw - 1.5 * k, vb[3] - 1.5 * k),
                              4.5 * k, pal.accent_top, pal.accent)
                self.text_at((vb[0] + (i + .5) * tw, (vb[1] + vb[3]) / 2), lab, 12,
                             (255, 255, 255, 255) if on else pal.text, anchor="mm")

    def d_slider(self, n, b):
        pal, k = self.pal, self.k
        try:
            mn = float(n.attr("minValue") or 0)
            mx = float(n.attr("maxValue") or 100)
            v = float(n.attr("doubleValue") or n.attr("value") or mn)
        except ValueError:
            mn, mx, v = 0, 100, 0
        fr = 0 if mx == mn else max(0, min(1, (v - mn) / (mx - mn)))
        w, h = b[2] - b[0], b[3] - b[1]
        vertical = h > w * 1.5
        kr = 8 * k
        th = 4 * k
        if vertical:
            cx = (b[0] + b[2]) / 2
            y0, y1 = b[1] + kr, b[3] - kr
            ky = y1 - (y1 - y0) * fr
            self.rr((cx - th / 2, y0, cx + th / 2, y1), th / 2, fill=pal.track)
            self.rr((cx - th / 2, ky, cx + th / 2, y1), th / 2, fill=pal.accent)
            kx, kyy = cx, ky
        else:
            cy = (b[1] + b[3]) / 2
            x0, x1 = b[0] + kr, b[2] - kr
            kx = x0 + (x1 - x0) * fr
            self.rr((x0, cy - th / 2, x1, cy + th / 2), th / 2, fill=pal.track)
            self.rr((x0, cy - th / 2, kx, cy + th / 2), th / 2, fill=pal.accent)
            kyy = cy
        self.d.ellipse((kx - kr + 0.5 * k, kyy - kr + 1.2 * k, kx + kr + 0.5 * k, kyy + kr + 1.2 * k), fill=(0, 0, 0, 38))
        self.d.ellipse((kx - kr, kyy - kr, kx + kr, kyy + kr),
                       fill=(255, 255, 255, 255) if not pal.dark else (200, 200, 202, 255),
                       outline=(0, 0, 0, 55), width=self.hair)

    def d_progressIndicator(self, n, b):
        pal, k = self.pal, self.k
        w, h = b[2] - b[0], b[3] - b[1]
        cy = (b[1] + b[3]) / 2
        if n.el.get("style") == "spinning" or (w < 40 * k and abs(w - h) < 6 * k):
            cx, r = (b[0] + b[2]) / 2, min(w, h) / 2
            for i in range(12):
                a = math.radians(i * 30)
                v = 40 + int(215 * (i / 11))
                self.d.line([(cx + math.sin(a) * r * .5, cy - math.cos(a) * r * .5),
                             (cx + math.sin(a) * r * .95, cy - math.cos(a) * r * .95)],
                            fill=(pal.text[0], pal.text[1], pal.text[2], v), width=max(1, int(r * .16)))
            return
        try:
            mx = float(n.el.get("maxValue") or 100)
            v = float(n.el.get("doubleValue") or 0)
        except ValueError:
            mx, v = 100, 0
        bh = 6 * k
        bb = (b[0], cy - bh / 2, b[2], cy + bh / 2)
        self.rr(bb, bh / 2, fill=pal.track)
        if mx > 0 and v > 0:
            self.grad((bb[0], bb[1], bb[0] + (bb[2] - bb[0]) * min(1, v / mx), bb[3]), bh / 2, pal.accent_top, pal.accent)

    def d_switch(self, n, b):
        pal, k = self.pal, self.k
        w, h = 38 * k, 22 * k
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        on = n.el.get("on") == "YES"
        bb = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        self.rr(bb, h / 2, fill=pal.accent if on else pal.track)
        r = h / 2 - 1.5 * k
        kx = bb[2] - h / 2 if on else bb[0] + h / 2
        self.d.ellipse((kx - r, cy - r + k, kx + r, cy + r + k), fill=(0, 0, 0, 35))
        self.d.ellipse((kx - r, cy - r, kx + r, cy + r), fill=(255, 255, 255, 255))

    def d_stepper(self, n, b):
        pal, k = self.pal, self.k
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        vb = (cx - 7 * k, cy - 11 * k, cx + 7 * k, cy + 11 * k)
        self.shadow_rr(vb, 5 * k)
        self.rr(vb, 5 * k, fill=pal.ctrl, outline=pal.ctrl_border)
        self.d.line([(vb[0] + 2 * k, cy), (vb[2] - 2 * k, cy)], fill=pal.sep, width=self.hair)
        self.chev(cx, cy - 5.5 * k, 2.4 * k, True, pal.text, 1.4)
        self.chev(cx, cy + 5.5 * k, 2.4 * k, False, pal.text, 1.4)

    def d_box(self, n, b):
        pal, k = self.pal, self.k
        bt = n.el.get("boxType")
        if bt == "separator":
            w, h = b[2] - b[0], b[3] - b[1]
            if w >= h:
                y = (b[1] + b[3]) / 2
                self.d.line([(b[0], y), (b[2], y)], fill=pal.sep, width=self.hair)
            else:
                x = (b[0] + b[2]) / 2
                self.d.line([(x, b[1]), (x, b[3])], fill=pal.sep, width=self.hair)
            return
        title = n.el.get("title") or ""
        has_title = bool(title) and n.el.get("titlePosition") != "noTitle"
        top = b[1] + (16 * k if has_title else 0)
        fill = self.col(n, "fillColor") if bt == "custom" else None
        line = self.col(n, "borderColor") if bt == "custom" else None
        self.rr((b[0], top, b[2], b[3]), 6 * k, fill=fill or pal.box_fill, outline=line or pal.box_line)
        if has_title:
            self.text_at((b[0] + 3 * k, b[1] + 7 * k), title, 13, pal.text, anchor="lm")

    def d_scrollView(self, n, b):
        pal, k = self.pal, self.k
        if not self.sb.is_mac:
            return self.d_view(n, b)
        bt = n.el.get("borderType")
        self.d.rectangle(iv(b), fill=pal.field)
        if bt in ("line", "bezel", None) and bt != "none":
            self.d.rectangle(iv(b), outline=pal.field_border, width=self.hair)

    def d_tableView(self, n, b):
        pal, k = self.pal, self.k
        bg = self.col(n, "backgroundColor") or pal.field
        self.d.rectangle(iv(b), fill=bg)
        try:
            rh = float(n.el.get("rowHeight") or (17 if self.sb.is_mac else 44))
        except ValueError:
            rh = 17
        spacing = 2
        alt = n.el.get("alternatingRowBackgroundColors") == "YES" or n.el.get("usesAlternatingRowBackgroundColors") == "YES"
        step = (rh + (spacing if self.sb.is_mac else 0)) * k
        y, i = b[1], 0
        while y < b[3]:
            if alt and i % 2 == 1:
                self.d.rectangle(iv((b[0], y, b[2], min(b[3], y + step))), fill=pal.alt)
            elif not self.sb.is_mac:
                self.d.line([(b[0] + 16 * k, y + step), (b[2], y + step)], fill=pal.sep, width=self.hair)
            y += step
            i += 1
        cols = list(n.el.iter("tableColumn"))
        x = b[0]
        grid = n.el.find("tableViewGridLines")
        for tc in cols:
            try:
                cw = float(tc.get("width") or 100) * k
            except ValueError:
                cw = 100 * k
            sample = None
            for tf in tc.iter("textFieldCell"):
                sample = tf.get("title")
                break
            if sample:
                f = self.font(13, False)
                self.text_at((x + 6 * k, b[1] + step / 2), self.ellipsize(sample, f, cw - 10 * k), 13, pal.text)
            x += cw + 3 * k
            if grid is not None and grid.get("vertical") == "YES":
                self.d.line([(x - 1.5 * k, b[1]), (x - 1.5 * k, b[3])], fill=pal.sep, width=self.hair)

    d_outlineView = d_tableView

    def d_tableHeaderView(self, n, b):
        pal, k = self.pal, self.k
        self.d.rectangle(iv(b), fill=pal.header)
        self.d.line([(b[0], b[3] - 1), (b[2], b[3] - 1)], fill=pal.sep, width=self.hair)
        p = n.parent
        while p is not None and p.el.find(".//tableColumn") is None:
            p = p.parent
        x = b[0]
        for tc in (p.el.iter("tableColumn") if p is not None else []):
            try:
                cw = float(tc.get("width") or 100) * k
            except ValueError:
                cw = 100 * k
            hc = tc.find("tableHeaderCell")
            title = tc.get("title") or (hc.get("title") if hc is not None else "") or ""
            f = self.font(11, True)
            self.text_at((x + 8 * k, (b[1] + b[3]) / 2), self.ellipsize(title, f, cw - 14 * k), 11, pal.text, True)
            x += cw + 3 * k
            self.d.line([(x - 1.5 * k, b[1] + 5 * k), (x - 1.5 * k, b[3] - 5 * k)], fill=pal.sep, width=self.hair)

    def d_visualEffectView(self, n, b):
        self.d.rectangle(iv(b), fill=self.pal.side)

    def d_colorWell(self, n, b):
        pal, k = self.pal, self.k
        self.shadow_rr(b, 5 * k)
        self.rr(b, 5 * k, fill=pal.ctrl, outline=pal.ctrl_border)
        c = self.col(n, "color", (0, 0, 0, 255))
        self.rr((b[0] + 4 * k, b[1] + 3 * k, b[2] - 4 * k, b[3] - 3 * k), 2 * k, fill=c, outline=(0, 0, 0, 80))

    def d_datePicker(self, n, b):
        pal, k = self.pal, self.k
        self.rr(b, 4 * k, fill=pal.field, outline=pal.field_border)
        self.text_in(n, b, "11/2/2026", pad=5, single=True)

    def d_imageView(self, n, b):
        pal, k = self.pal, self.k
        name = n.image_name()
        w, h = b[2] - b[0], b[3] - b[1]
        if name and self.paste_image(name, b, self.img_mode(n, self.sb.is_mac)):
            return
        # brak pliku / brak obrazka -> placeholder jak w Interface Builderze
        self.rr(b, 4 * k, fill=pal.text2[:3] + (28,), outline=pal.text2[:3] + (90,))
        self.picture_glyph(b, pal.text2[:3] + (170,))
        if name and w > 60 * k and h > 30 * k:
            self.text_at(((b[0] + b[2]) / 2, b[3] - 8 * k), name, 9, pal.text2, anchor="mm")
