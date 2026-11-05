"""Prymitywy rysowania (Pillow) zalezne od motywu: ksztalty, gradienty, zel, szklo, kulki okna."""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFont

from .fonts import font_files
from .style import Pal, hexrgb, mix
from .themes import get_theme


def iv(b):
    return tuple(int(round(v)) for v in b)


WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)


class Painter:
    """Baza Renderera: wspolny stan (obraz, motyw, skala) i funkcje rysujace bez wiedzy o storyboardzie."""

    def init_paint(self, zoom, dark, theme, accent, ss):
        self.th = get_theme(theme)
        self.accent_name = accent
        self.pal = Pal(dark, self.th, accent)
        self.zoom = zoom
        self.ss = ss or (3 if zoom <= 1.0 else 2 if zoom <= 2.0 else 1)
        self.k = zoom * self.ss
        self._fonts = {}
        self.im = self.d = None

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

    def text_at(self, xy, s, pt, color, bold=False, anchor="lm"):
        self.d.text(xy, s, font=self.font(pt, bold), fill=color, anchor=anchor)

    def shadow_rr(self, b, r, a=34, dy=0.7):
        k = self.k
        self.rr((b[0], b[1] + dy * k, b[2], b[3] + dy * k), r, fill=(0, 0, 0, a))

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

    # ---- motyw: promienie i kolory pomocnicze
    def brad(self, vh):
        """Promien przycisku o wysokosci vh (px): kapsula albo staly promien motywu."""
        r = self.th.btn_radius
        return vh / 2 if r is None else r * self.k

    @staticmethod
    def darker(c, t=0.25):
        return mix(c, BLACK, t)

    @staticmethod
    def lighter(c, t=0.3):
        return mix(c, WHITE, t)

    def gloss(self, b, r, a0=150, a1=30, frac=0.5):
        """Biale 'szklane' odbicie w gornej czesci ksztaltu (przezroczystosc a0 -> a1)."""
        x0, y0, x1, y1 = iv(b)
        w, h = x1 - x0, y1 - y0
        if w <= 2 or h <= 2:
            return
        hh = max(1, int(h * frac))
        m = Image.new("L", (w, hh))
        md = ImageDraw.Draw(m)
        for y in range(hh):
            md.line([(0, y), (w, y)], fill=int(a0 + (a1 - a0) * y / max(1, hh - 1)))
        rm = Image.new("L", (w, h), 0)
        ImageDraw.Draw(rm).rounded_rectangle((0, 0, w - 1, h - 1), max(0, min(int(r), w // 2, h // 2)), fill=255)
        m = ImageChops.multiply(m, rm.crop((0, 0, w, hh)))
        self.im.paste((255, 255, 255), (x0, y0), m)

    def barber(self, b, rad, alpha=60):
        """Ukosne prazki paska postepu Aqua (barber pole)."""
        x0, y0, x1, y1 = iv(b)
        w, h = x1 - x0, y1 - y0
        if w <= 2 or h <= 2:
            return
        m = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(m)
        step = max(4, int(h * 0.8))
        for x in range(-h, w + h, step * 2):
            md.polygon([(x, h), (x + step, h), (x + step + h, 0), (x + h, 0)], fill=alpha)
        rm = Image.new("L", (w, h), 0)
        ImageDraw.Draw(rm).rounded_rectangle((0, 0, w - 1, h - 1), max(0, min(int(rad), w // 2, h // 2)), fill=255)
        self.im.paste((255, 255, 255), (x0, y0), ImageChops.multiply(m, rm))

    def pinstripe(self, y0, Wl, Hl):
        """Prazkowane tlo okien Aqua (Tiger)."""
        col = self.pal.pin
        if col[3] == 0:
            return
        step = max(2, int(round(4 * self.k)))
        w = max(1, int(round(self.k * 1.5)))
        for y in range(int(y0), Hl, step):
            self.d.line([(0, y), (Wl, y)], fill=col, width=w)

    def face(self, b, rad, accent=False, shadow=True):
        """Tlo przycisku/pop-upa/segmentu wedlug stylu motywu (zel, gradient, plaski, nowoczesny, szklo)."""
        th, pal, k = self.th, self.pal, self.k
        d = pal.dark
        st = th.btn_style
        acc, acc_top = pal.accent, pal.accent_top
        if st == "modern":
            if shadow:
                self.shadow_rr(b, rad, a=26 if d else 34)
            if accent:
                self.grad(b, rad, acc_top, acc)
            else:
                self.rr(b, rad, fill=pal.ctrl, outline=pal.ctrl_border)
        elif st == "flat":
            if accent:
                self.rr(b, rad, fill=acc, outline=self.darker(acc, 0.18))
            else:
                self.rr(b, rad, fill=pal.ctrl, outline=pal.ctrl_border)
        elif st == "grad":
            if shadow:
                self.rr((b[0], b[1] + 0.8 * k, b[2], b[3] + 0.8 * k), rad, fill=(0, 0, 0, 38))
            if accent:
                self.grad(b, rad, self.lighter(acc_top, 0.2), self.darker(acc, 0.05))
                edge = self.darker(acc, 0.4)
            else:
                top, bot = ((130, 130, 132), (98, 98, 100)) if d else ((254, 254, 254), (226, 226, 226))
                self.grad(b, rad, top, bot)
                edge = pal.ctrl_border
            self.rr(b, rad, outline=edge)
            self.d.line([(b[0] + rad * 0.7, b[1] + 1.6 * self.hair), (b[2] - rad * 0.7, b[1] + 1.6 * self.hair)],
                        fill=(255, 255, 255, 40 if d else 150), width=self.hair)
        elif st == "gel":
            if shadow:
                self.rr((b[0], b[1] + 0.9 * k, b[2], b[3] + 0.9 * k), rad, fill=(0, 0, 0, 50))
            if accent:
                top, bot, edge = self.lighter(acc, 0.5), self.darker(acc, 0.1), self.darker(acc, 0.45)
            else:
                top, bot = ((140, 140, 142), (88, 88, 90)) if d else ((250, 250, 250), (200, 200, 202))
                edge = pal.ctrl_border
            self.grad(b, rad, top, bot)
            self.gloss((b[0] + k, b[1] + 0.8 * k, b[2] - k, b[3]), rad, 60 if d else 190, 12 if d else 55, 0.52)
            self.rr(b, rad, outline=edge)
        else:  # glass
            if shadow:
                for off, a in ((2.4, 12), (1.2, 22)):
                    self.rr((b[0], b[1] + off * k, b[2], b[3] + off * k), rad, fill=(0, 0, 0, a))
            edge = None
            if accent:
                self.grad(b, rad, self.lighter(acc, 0.22), acc)
                self.gloss(b, rad, 90, 8, 0.5)
                edge = self.darker(acc, 0.25)
            else:
                self.rr(b, rad, fill=pal.ctrl, outline=pal.ctrl_border)
            rim = (255, 255, 255, 40) if d else (255, 255, 255, 235)
            self.rr((b[0] + k, b[1] + k, b[2] - k, b[3] - k), max(0, rad - k), outline=rim)
            if edge:
                self.rr(b, rad, outline=edge)

    def check_box(self, b, on, mixed=False, radio=False):
        """Checkbox / radio: klasyczny (zel, czarny znacznik) albo w kolorze akcentu."""
        th, pal, k = self.th, self.pal, self.k
        d = pal.dark
        x0, y0, x1, y1 = b
        s = x1 - x0
        cy = (y0 + y1) / 2
        if th.check == "classic":
            top, bot = ((126, 126, 128), (94, 94, 96)) if d else ((255, 255, 255), (212, 212, 212))
            rad = s / 2 if radio else 2.5 * k
            self.grad(b, rad, top, bot)
            edge = (0, 0, 0, 200 if d else 140)
            if radio:
                self.d.ellipse(iv(b), outline=edge, width=self.hair)
            else:
                self.rr(b, rad, outline=edge)
            ink = WHITE if d else (20, 20, 20, 255)
            if radio and on:
                r = s * 0.2
                self.d.ellipse(((x0 + x1) / 2 - r, cy - r, (x0 + x1) / 2 + r, cy + r), fill=ink)
            elif on:
                self.line([(x0 + .24 * s, cy + .05 * s), (x0 + .42 * s, cy + .30 * s), (x0 + .80 * s, cy - .32 * s)], ink, 2.0)
            elif mixed:
                self.line([(x0 + .25 * s, cy), (x0 + .75 * s, cy)], ink, 2.0)
            return
        filled = on or mixed
        edge = pal.accent if filled else pal.field_border
        if radio:
            self.d.ellipse(iv(b), fill=pal.accent if filled else pal.field, outline=edge, width=self.hair)
            if on:
                r = s * 0.2
                self.d.ellipse(((x0 + x1) / 2 - r, cy - r, (x0 + x1) / 2 + r, cy + r), fill=WHITE)
            return
        rad = (5 if th.family == "glass" else 3.5) * k
        if filled and th.btn_style in ("modern", "glass"):
            self.grad(b, rad, pal.accent_top, pal.accent)
        else:
            self.rr(b, rad, fill=pal.accent if filled else pal.field, outline=edge)
        if on:
            self.line([(x0 + .26 * s, cy + .02 * s), (x0 + .43 * s, cy + .22 * s), (x0 + .76 * s, cy - .22 * s)], WHITE, 1.9)
        elif mixed:
            self.line([(x0 + .25 * s, cy), (x0 + .75 * s, cy)], WHITE, 1.9)

    def _gel_ball(self, cx, cy, r, c, glassy=False):
        d = self.d
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=self.darker(c, 0.32))
        i = r * 0.9
        d.ellipse((cx - i, cy - i, cx + i, cy + i), fill=c)
        d.ellipse((cx - r * .62, cy + r * .05, cx + r * .62, cy + r * .85), fill=self.lighter(c, 0.55)[:3] + (170,))
        d.ellipse((cx - r * .64, cy - r * .9, cx + r * .64, cy - r * .06), fill=(255, 255, 255, 235 if glassy else 200))
        if glassy:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 150), width=max(1, int(self.k * 0.7)))

    def traffic_lights(self, thp):
        """Trzy przyciski okna: zelowe (Aqua), plaskie (Yosemite+), nowoczesne albo szklane 3D (Golden Gate)."""
        th, k = self.th, self.k
        mode = th.traffic
        if mode in ("gel", "glass3d"):
            cols = ["#ec5b4f", "#f2c14b", "#5cc04c"]
        elif mode == "flat":
            cols = ["#fc605c", "#fdbc40", "#34c84a"]
        else:
            cols = ["#ff5f57", "#febc2e", "#28c840"]
        rims = {"#ff5f57": "#e0443e", "#febc2e": "#dea123", "#28c840": "#1aab29",
                "#fc605c": "#e14943", "#fdbc40": "#e0a02a", "#34c84a": "#27a93a"}
        cy = thp / 2
        r = th.traffic_r * k
        for i, c in enumerate(cols):
            cx = (th.traffic_x + i * th.traffic_step) * k
            col = hexrgb(c)
            if mode in ("gel", "glass3d"):
                self._gel_ball(cx, cy, r, col, glassy=(mode == "glass3d"))
            else:
                self.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col, outline=hexrgb(rims[c]),
                               width=max(1, int(k * 0.6)))
