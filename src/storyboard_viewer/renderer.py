"""Scene renderer in a macOS look (Pillow; supersampling gives smooth edges)."""
import base64
import math

try:
    from PIL import Image, ImageDraw, ImageFilter
    HAVE_PIL = True
except ImportError:  # pragma: no cover
    Image = ImageDraw = ImageFilter = None
    HAVE_PIL = False

from .constants import CONTAINERS, NOOP, SKIP_SUBTREE, VIEWISH
from .menus import main_menus, standalone_menus
from .style import font_of, rgba_of
if HAVE_PIL:
    from .menubar import MenuMixin
    from .painter import BLACK, WHITE, Painter, iv
else:  # pragma: no cover
    Painter = MenuMixin = object


class Renderer(MenuMixin, Painter):
    TITLE = 28
    GAP = 44
    PAD = 30

    def __init__(self, sb, images, zoom=1.0, dark=False, chrome=None, ss=None, theme=None, accent="blue"):
        self.sb, self.images = sb, images
        self.init_paint(zoom, dark, theme, accent, ss)
        self.chrome = sb.is_mac if chrome is None else chrome
        self.TITLE = self.th.title_h
        self.boxes = []

    # ---- helpers

    def col(self, n, key, default=None):
        for src in (n.el, n.cell()):
            if src is not None:
                c = rgba_of(src, key, self.pal)
                if c:
                    return c
        return default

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

    # ---- images / glyphs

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
        # clip to the frame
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

    # ---- main procedure
    def render(self, scene, focus=None):
        """Draw a scene. ``focus`` (a menu / menu item node) decides which menu is shown open."""
        k, pal = self.k, self.pal
        roots = []

        def collect(n):
            for ch in n.children:
                if ch.frame:
                    roots.append(ch)
                else:
                    collect(ch)

        collect(scene)
        menus = main_menus(scene) + standalone_menus(scene)
        self.boxes = []
        if not roots and not menus:
            return None
        plan, cy, maxw = [], self.PAD, 0.0
        for m in menus:
            lay = self.menu_layout(m, focus)
            plan.append(("menu", lay, None, self.PAD, cy, lay["w"], lay["h"]))
            cy += lay["h"] + self.GAP
            maxw = max(maxw, lay["w"])
        for r in roots:
            w, h = r.frame[2], r.frame[3]
            ch = r.tag == "window" or (self.chrome and r.tag in VIEWISH)
            hh = h + (self.TITLE if ch else 0)
            plan.append(("view", r, ch, self.PAD, cy, w, hh))
            cy += hh + self.GAP
            maxw = max(maxw, w)
        Wp, Hp = maxw + 2 * self.PAD, cy - self.GAP + self.PAD
        while self.ss > 1 and (Wp * self.k) * (Hp * self.k) > 36e6:
            self.ss -= 1
            self.k = self.zoom * self.ss
        k = self.k
        base = Image.new("RGB", (int(Wp * k), int(Hp * k)), pal.canvas[:3])
        for kind, obj, ch, X, Y, w, hh in plan:
            if kind == "menu":
                self.draw_menu_root(base, obj, X, Y)
            else:
                self.draw_root(base, obj, ch, X, Y, w, hh)
        ss = self.ss
        if ss > 1:
            base = base.resize((max(1, int(Wp * self.zoom)), max(1, int(Hp * self.zoom))), Image.LANCZOS)
        return base

    def _composite(self, base, layer, px, py, radius, off, blur, alpha):
        """Paste a drawn layer onto the canvas with rounded corners, a soft shadow and a hairline border."""
        pal, k = self.pal, self.k
        Wl, Hl = layer.size
        m = int(34 * k)
        sh = Image.new("L", (Wl + 2 * m, Hl + 2 * m), 0)
        ImageDraw.Draw(sh).rounded_rectangle((m, m + int(off), m + Wl, m + int(off) + Hl), radius, fill=alpha)
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        base.paste((0, 0, 0), (px - m, py - m), sh)
        mask = Image.new("L", (Wl, Hl), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, Wl - 1, Hl - 1), radius, fill=255)
        base.paste(layer, (px, py), mask)
        ImageDraw.Draw(base, "RGBA").rounded_rectangle(
            (px, py, px + Wl - 1, py + Hl - 1), radius,
            outline=(255, 255, 255, 45) if pal.dark else (0, 0, 0, 70), width=max(1, int(k * 0.5)))

    def draw_root(self, base, r, chrome, X, Y, w, H):
        pal, k, ss, th = self.pal, self.k, self.ss, self.th
        Wl, Hl = max(2, int(w * k)), max(2, int(H * k))
        bg = pal.win if (self.sb.is_mac or chrome) else pal.field
        layer = Image.new("RGB", (Wl, Hl), bg[:3])
        self.im, self.d = layer, ImageDraw.Draw(layer, "RGBA")
        tp = th.title_h if chrome else 0
        if th.pinstripe and (self.sb.is_mac or chrome):
            self.pinstripe(tp * k, Wl, Hl)
        if chrome:
            self.titlebar(r, Wl, tp * k)
        ox, oy = r.abs
        local = []

        def rec(n):
            if n.tag in SKIP_SUBTREE:
                return
            if n.frame and n.tag != "window":
                x0 = (n.abs[0] - ox) * k
                y0 = (n.abs[1] - oy + tp) * k
                b = (x0, y0, x0 + n.frame[2] * k, y0 + n.frame[3] * k)
                self.draw_node(n, b)
                local.append((n, b))
            elif n.frame:
                local.append((n, (0, 0, Wl, Hl)))
            for c in n.children:
                rec(c)

        rec(r)
        px, py = int(X * k), int(Y * k)
        glass = th.family == "glass"
        radius = int(th.win_radius * k) if chrome else int(2 * k)
        self._composite(base, layer, px, py, radius,
                        off=(14 if glass else 10 if chrome else 2) * k,
                        blur=(16 if glass else 13 if chrome else 4) * k,
                        alpha=(150 if pal.dark else 95) if chrome else 55)
        for n, b in local:
            self.boxes.append((n, ((px + b[0]) / ss, (py + b[1]) / ss, (px + b[2]) / ss, (py + b[3]) / ss)))

    def titlebar(self, r, Wl, thp):
        pal, k, th = self.pal, self.k, self.th
        self.grad((0, 0, Wl, thp), 0, pal.title_top, pal.title_bot)
        if th.family in ("aqua", "lion") and not pal.dark:
            self.d.line([(0, k), (Wl, k)], fill=(255, 255, 255, 170), width=max(1, int(k * 0.8)))
        self.d.line([(0, thp - 1), (Wl, thp - 1)], fill=pal.line, width=max(1, int(k * 0.6)))
        self.traffic_lights(thp)
        title = r.el.get("title") if r.tag == "window" else (r.parent.el.get("title") if r.parent is not None else None)
        self.text_at((Wl / 2, thp / 2), title or "Window", 13, pal.text, bold=th.title_bold, anchor="mm")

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

    # ---- elements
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
        pal, k, th = self.pal, self.k, self.th
        bs = n.attr("borderStyle")
        s = n.text()
        if bs in ("bezel", "roundedRect", "line"):
            rad = (max(6, th.field_radius) if bs == "roundedRect" else th.field_radius) * k
            self.rr(b, rad, fill=pal.field, outline=pal.field_border)
            if th.family in ("aqua", "lion"):
                self.d.line([(b[0] + k, b[1] + 1.5 * k), (b[2] - k, b[1] + 1.5 * k)],
                            fill=(0, 0, 0, 120 if pal.dark else 60), width=max(1, int(1.6 * k)))
            else:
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
        pal, k, th = self.pal, self.k, self.th
        cell = n.cell()
        typ = cell.get("type") if cell is not None else None
        bez = cell.get("bezelStyle") if cell is not None else None
        title = n.text()
        w, h = b[2] - b[0], b[3] - b[1]
        cy = (b[1] + b[3]) / 2
        imgname = n.image_name()
        if typ in ("check", "radio"):
            s = th.check_size * k
            x = b[0] + 1 * k
            state = cell.get("state")
            self.check_box((x, cy - s / 2, x + s, cy + s / 2), state == "on", state == "mixed", typ == "radio")
            self.text_in(n, (x + s + 5 * k, b[1], b[2], b[3]), title, single=True)
            return
        if bez in ("disclosure", "roundedDisclosure"):
            cx = b[0] + min(w, 24 * k) / 2
            if cell.get("state") == "on":
                self.chev(cx, cy, 3.5 * k, up=False, color=pal.text2, w=1.6)
            else:
                self.line([(cx - 1.5 * k, cy - 3.5 * k), (cx + 2 * k, cy), (cx - 1.5 * k, cy + 3.5 * k)], pal.text2, 1.6)
            return
        if bez == "helpButton":
            r = min(w, h, 21 * k) / 2
            cx = b[0] + w / 2
            self.face((cx - r, cy - r, cx + r, cy + r), r)
            self.text_at((cx, cy), "?", 12, pal.text, anchor="mm")
            return
        if cell is None:  # iOS: plain system text button
            col = self.col(n, "titleColor") or pal.accent
            st = n.el.find("state[@key='normal']")
            if st is not None:
                col = rgba_of(st, "titleColor", pal) or col
            if imgname and not title:
                if not self.paste_image(imgname, (b[0] + 2 * k, b[1] + 2 * k, b[2] - 2 * k, b[3] - 2 * k), "fit"):
                    self.glyph(imgname, b[0] + w / 2, cy, min(w, h) * .5, col)
            self.text_in(n, b, title, color=col, align="center", single=True)
            return
        bordered = cell.get("borderStyle") != "none" and cell.get("isBordered") != "NO" and bez is not None
        if cell.get("borderStyle") == "border" or cell.get("isBordered") == "YES":
            bordered = True
        ke = cell.find("string[@key='keyEquivalent']")
        default = False
        if ke is not None and ke.text:
            try:
                default = base64.b64decode(ke.text.strip() + "==") == b"\r"
            except Exception:
                default = False
        if not bordered:
            vb = b
        else:
            if bez in ("rounded", "roundRect", "texturedRounded", None):
                vh = min(h, th.ctrl_h * k) if h >= (th.ctrl_h + 2) * k else max(14 * k, h - 1 * k)
                hi = 6 * k if (h >= 26 * k and w > 36 * k) else 0
                vb = (b[0] + hi, cy - vh / 2, b[2] - hi, cy + vh / 2)
                rad = vh / 2 if bez == "roundRect" else self.brad(vh)
            elif bez == "circular":
                dd = min(w, h)
                vb = (b[0] + (w - dd) / 2, cy - dd / 2, b[0] + (w + dd) / 2, cy + dd / 2)
                rad = dd / 2
            elif bez in ("inline", "recessed"):
                vh = min(h, 16 * k)
                vb = (b[0], cy - vh / 2, b[2], cy + vh / 2)
                rad = vh / 2
            else:  # square styles
                vb = b
                rad = 3.5 * k
            self.face(vb, rad, accent=default)
        if default and th.default_text_white:
            tcol = WHITE
        else:
            tcol = self.col(n, "textColor") or pal.text
        icon = None
        ih = 0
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
        pal, k, th = self.pal, self.k, self.th
        cell = n.cell()
        w, h = b[2] - b[0], b[3] - b[1]
        cy = (b[1] + b[3]) / 2
        vh = min(h, th.ctrl_h * k) if h >= (th.ctrl_h + 2) * k else max(14 * k, h - 1 * k)
        hi = 3 * k if w > 40 * k else 0
        vb = (b[0] + hi, cy - vh / 2, b[2] - hi, cy + vh / 2)
        title = cell.get("title") if cell is not None else None
        if not title:
            items = list(n.el.iter("menuItem"))
            sel = next((i for i in items if i.get("state") == "on"), items[0] if items else None)
            title = sel.get("title") if sel is not None else ""
        pulls = cell is not None and cell.get("pullsDown") == "YES"
        rad = self.brad(vh)
        self.face(vb, rad)
        if pulls:
            self.chev(vb[2] - 11 * k, cy, 3 * k, False, pal.text, 1.5)
        else:
            bw = (21 if th.family == "glass" else 17) * k
            blk = (vb[2] - bw - 1.5 * k, vb[1] + 1.5 * k, vb[2] - 1.5 * k, vb[3] - 1.5 * k)
            self.face(blk, max(0, min(rad - 1.5 * k, (blk[3] - blk[1]) / 2)), accent=True, shadow=False)
            cx = (blk[0] + blk[2]) / 2
            self.chev(cx, cy - 3 * k, 2.6 * k, True, WHITE, 1.4)
            self.chev(cx, cy + 3 * k, 2.6 * k, False, WHITE, 1.4)
        self.text_in(n, (vb[0], vb[1], vb[2] - (14 if pulls else 24) * k, vb[3]), title, pad=8, single=True)

    d_comboBox = d_popUpButton

    def d_segmentedControl(self, n, b):
        pal, k, th = self.pal, self.k, self.th
        segs = list(n.el.iter("segment"))
        if not segs:
            return
        h = b[3] - b[1]
        cy = (b[1] + b[3]) / 2
        vh = min(h, (th.ctrl_h + 2) * k)
        vb = (b[0], cy - vh / 2, b[2], cy + vh / 2)
        rad = self.brad(vh)
        self.face(vb, rad)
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
                self.face((sx0 + 1.5 * k, vb[1] + 1.5 * k, sx1 - 1.5 * k, vb[3] - 1.5 * k),
                          max(0, rad - 1.5 * k), accent=True, shadow=False)
            elif i > 0 and not (segs[i - 1].get("selected") == "YES"):
                self.d.line([(sx0, vb[1] + 4 * k), (sx0, vb[3] - 4 * k)], fill=pal.sep, width=self.hair)
            lab = s.get("label") or s.get("title") or ""
            self.text_in(n, (sx0, vb[1], sx1, vb[3]), lab, color=WHITE if on else pal.text,
                         align="center", single=True, pad=3)
            x = sx1

    def d_tabView(self, n, b):
        pal, k, th = self.pal, self.k, self.th
        items = [i.get("label") or "" for i in n.el.iter("tabViewItem")]
        top = b[1] + 14 * k
        self.rr((b[0], top, b[2], b[3]), th.box_radius * k, fill=pal.box_fill, outline=pal.box_line)
        if items:
            tw = 74 * k
            total = tw * len(items)
            x0 = (b[0] + b[2]) / 2 - total / 2
            vb = (x0, b[1], x0 + total, b[1] + (th.ctrl_h) * k)
            rad = self.brad(vb[3] - vb[1])
            self.face(vb, rad)
            for i, lab in enumerate(items):
                on = i == 0
                if on:
                    self.face((vb[0] + 1.5 * k + i * tw, vb[1] + 1.5 * k, vb[0] + (i + 1) * tw - 1.5 * k, vb[3] - 1.5 * k),
                              max(0, rad - 1.5 * k), accent=True, shadow=False)
                self.text_at((vb[0] + (i + .5) * tw, (vb[1] + vb[3]) / 2), lab, 12,
                             WHITE if on else pal.text, anchor="mm")

    def d_slider(self, n, b):
        pal, k, th = self.pal, self.k, self.th
        try:
            mn = float(n.attr("minValue") or 0)
            mx = float(n.attr("maxValue") or 100)
            v = float(n.attr("doubleValue") or n.attr("value") or mn)
        except ValueError:
            mn, mx, v = 0, 100, 0
        fr = 0 if mx == mn else max(0, min(1, (v - mn) / (mx - mn)))
        w, h = b[2] - b[0], b[3] - b[1]
        vertical = h > w * 1.5
        kind = "fill" if vertical and th.slider == "glass" else th.slider
        kr = 8 * k
        th_ = {"groove": 5, "fill": 4, "glass": 6}[kind] * k
        if vertical:
            cx = (b[0] + b[2]) / 2
            y0, y1 = b[1] + kr, b[3] - kr
            ky = y1 - (y1 - y0) * fr
            self.rr((cx - th_ / 2, y0, cx + th_ / 2, y1), th_ / 2, fill=pal.track)
            self.rr((cx - th_ / 2, ky, cx + th_ / 2, y1), th_ / 2, fill=pal.accent)
            kx, kyy = cx, ky
        else:
            cy = (b[1] + b[3]) / 2
            pad = 12 * k if kind == "glass" else kr
            x0, x1 = b[0] + pad, b[2] - pad
            kx = x0 + (x1 - x0) * fr
            kyy = cy
            tb = (x0, cy - th_ / 2, x1, cy + th_ / 2)
            if kind == "groove":
                dk = pal.dark
                self.grad(tb, th_ / 2, (50, 50, 52) if dk else (168, 168, 170), (92, 92, 94) if dk else (236, 236, 237))
                self.rr(tb, th_ / 2, outline=(0, 0, 0, 120))
            else:
                self.rr(tb, th_ / 2, fill=pal.track)
                if kind == "glass":
                    self.grad((x0, tb[1], kx, tb[3]), th_ / 2, pal.accent_top, pal.accent)
                else:
                    self.rr((x0, tb[1], kx, tb[3]), th_ / 2, fill=pal.accent)
        if kind == "glass" and not vertical:
            kw, kh = 24 * k, 15 * k
            kb = (kx - kw / 2, kyy - kh / 2, kx + kw / 2, kyy + kh / 2)
            self.face(kb, kh / 2)
        elif kind == "groove":
            kb = (kx - kr, kyy - kr, kx + kr, kyy + kr)
            self.d.ellipse((kb[0], kb[1] + k, kb[2], kb[3] + k), fill=(0, 0, 0, 55))
            top, bot = ((150, 150, 152), (96, 96, 98)) if pal.dark else ((252, 252, 252), (196, 196, 198))
            self.grad(kb, kr, top, bot)
            self.gloss((kb[0] + k, kb[1] + k, kb[2] - k, kb[3]), kr, 130 if not pal.dark else 40, 20, 0.5)
            self.d.ellipse(kb, outline=(0, 0, 0, 130), width=self.hair)
        else:
            self.d.ellipse((kx - kr + 0.5 * k, kyy - kr + 1.2 * k, kx + kr + 0.5 * k, kyy + kr + 1.2 * k), fill=(0, 0, 0, 38))
            self.d.ellipse((kx - kr, kyy - kr, kx + kr, kyy + kr),
                           fill=(255, 255, 255, 255) if not pal.dark else (200, 200, 202, 255),
                           outline=(0, 0, 0, 55), width=self.hair)

    def d_progressIndicator(self, n, b):
        pal, k, th = self.pal, self.k, self.th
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
        frac = min(1, v / mx) if mx > 0 and v > 0 else 0
        kind = th.progress
        bh = {"aqua": 10, "thin": 6, "glass": 8}[kind] * k
        bb = (b[0], cy - bh / 2, b[2], cy + bh / 2)
        fb = (bb[0], bb[1], bb[0] + (bb[2] - bb[0]) * frac, bb[3])
        if kind == "aqua":
            dk = pal.dark
            self.grad(bb, bh / 2, (58, 58, 60) if dk else (186, 186, 188), (96, 96, 98) if dk else (238, 238, 240))
            self.rr(bb, bh / 2, outline=(0, 0, 0, 110))
            if frac > 0:
                acc = pal.accent
                self.grad(fb, bh / 2, self.lighter(acc, 0.5), self.darker(acc, 0.1))
                self.gloss(fb, bh / 2, 150, 30, 0.55)
                self.barber(fb, bh / 2, 55)
                self.rr(fb, bh / 2, outline=self.darker(acc, 0.4))
        elif kind == "glass":
            self.rr(bb, bh / 2, fill=pal.track)
            if frac > 0:
                self.grad(fb, bh / 2, self.lighter(pal.accent, 0.22), pal.accent)
                self.gloss(fb, bh / 2, 80, 5, 0.5)
        else:
            self.rr(bb, bh / 2, fill=pal.track)
            if frac > 0:
                self.grad(fb, bh / 2, pal.accent_top, pal.accent)

    def d_switch(self, n, b):
        pal, k, th = self.pal, self.k, self.th
        w, h = (44 * k, 26 * k) if th.family == "glass" else (38 * k, 22 * k)
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        on = n.el.get("on") == "YES"
        bb = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        self.rr(bb, h / 2, fill=pal.accent if on else pal.track)
        r = h / 2 - 1.5 * k
        kx = bb[2] - h / 2 if on else bb[0] + h / 2
        self.d.ellipse((kx - r, cy - r + k, kx + r, cy + r + k), fill=(0, 0, 0, 35))
        self.d.ellipse((kx - r, cy - r, kx + r, cy + r), fill=WHITE)

    def d_stepper(self, n, b):
        pal, k = self.pal, self.k
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        vb = (cx - 7 * k, cy - 11 * k, cx + 7 * k, cy + 11 * k)
        self.face(vb, min(self.brad(22 * k), 5 * k) if self.th.btn_radius is not None else 7 * k)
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
        self.rr((b[0], top, b[2], b[3]), self.th.box_radius * k, fill=fill or pal.box_fill, outline=line or pal.box_line)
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
        if self.th.family in ("aqua", "lion"):
            top, bot = ((92, 92, 94), (68, 68, 70)) if pal.dark else ((246, 246, 246), (212, 212, 212))
            self.grad(b, 0, top, bot)
        else:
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
        # no file / no image -> a placeholder like in Interface Builder
        self.rr(b, 4 * k, fill=pal.text2[:3] + (28,), outline=pal.text2[:3] + (90,))
        self.picture_glyph(b, pal.text2[:3] + (170,))
        if name and w > 60 * k and h > 30 * k:
            self.text_at(((b[0] + b[2]) / 2, b[3] - 8 * k), name, 9, pal.text2, anchor="mm")
