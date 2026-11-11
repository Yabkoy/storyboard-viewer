"""Drawing of the macOS menu bar and of drop-down menus (a mixin of the Renderer)."""
from PIL import Image, ImageDraw, ImageFilter

from .menus import is_main_menu, is_separator, menu_items, shortcut_tokens, submenu
from .painter import WHITE, iv
from .themes import menu_metrics

APPLE_X = 14          # left edge of the Apple logo (pt)
APPLE_W = 16
TITLE_PAD = 10        # horizontal padding of a menu bar title (pt)
FONT_PT = 13
MIN_WIDTH = 640       # the drawn "screen" is at least this wide (pt)


class MenuMixin:
    """Needs the Painter API (``self.k``, ``self.pal``, ``self.th``, ``self.d``, ``self.im`` ...)."""

    # ---- measuring
    def measure(self, text, pt=FONT_PT, bold=False):
        """Width of ``text`` in points."""
        if not text:
            return 0.0
        return self._scratch.textlength(text, font=self.font(pt, bold)) / self.k

    def has_glyph(self, ch, pt=FONT_PT):
        """True when the current font can draw ``ch`` (otherwise it would show a 'missing glyph' box)."""
        font = self.font(pt)
        key = (id(font), ch)
        if key not in self._glyphs:
            def pixels(c):
                im = Image.new("L", (48, 48))
                ImageDraw.Draw(im).text((4, 4), c, font=font, fill=255)
                return im.tobytes()
            self._glyphs[key] = pixels(ch) != pixels("\uffff")
        return self._glyphs[key]

    def shortcut_label(self, item):
        """``⇧⌘Z`` when the font has the symbols, otherwise ``Shift+Cmd+Z``."""
        tokens = shortcut_tokens(item)
        if not tokens:
            return ""
        if all(self.has_glyph(g) for g, _ in tokens):
            return "".join(g for g, _ in tokens)
        return "+".join(name for _, name in tokens)

    # ---- layout (all values in points)
    @staticmethod
    def _menu_path(menu, focus):
        """Menu items from the top-level one down to ``focus`` (empty when focus is not an item of ``menu``)."""
        chain, n = [], focus
        while n is not None and n is not menu:
            if n.tag == "menuItem":
                chain.append(n)
            n = n.parent
        return chain[::-1] if n is menu else []

    def _layout_panel(self, menu_node, x, y, mm):
        inset, item_h = mm["inset"], mm["item_h"]
        vpad = 4 + inset * 0.6
        items = menu_items(menu_node)
        text_w = key_w = 0.0
        for it in items:
            if is_separator(it):
                continue
            text_w = max(text_w, self.measure(it.text()))
            key_w = max(key_w, self.measure(self.shortcut_label(it)))
        left, right = 22, 22
        width = max(150, 2 * inset + left + text_w + (26 + key_w if key_w else 0) + right)
        rows, yy = [], y + vpad
        for it in items:
            h = 9 if is_separator(it) else item_h
            rows.append(("sep" if is_separator(it) else "item", it, yy, yy + h))
            yy += h
        return dict(node=menu_node, x0=x, y0=y, x1=x + width, y1=yy + vpad, rows=rows, vpad=vpad,
                    inset=inset, left=left, right=right)

    def menu_layout(self, menu, focus=None):
        """Geometry of a main menu bar (with its open drop-downs) or of a stand-alone menu."""
        mm = menu_metrics(self.th)
        bar = is_main_menu(menu)
        lay = dict(menu=menu, bar=bar, mm=mm, bar_h=mm["bar_h"] if bar else 0, titles=[], panels=[],
                   hot=set(), open_top=None)
        path = self._menu_path(menu, focus)
        if bar:
            x = APPLE_X + APPLE_W + 6
            for i, it in enumerate(menu_items(menu)):
                if is_separator(it):
                    continue
                w = self.measure(it.text(), FONT_PT, bold=(i == 0)) + 2 * TITLE_PAD
                lay["titles"].append((it, x, x + w))
                x += w
            bar_w = x + 16
            open_top = path[0] if path else (lay["titles"][0][0] if lay["titles"] else None)
            lay["open_top"] = open_top
            if open_top is not None:
                x0 = next(t[1] for t in lay["titles"] if t[0] is open_top)
                sub = submenu(open_top)
                if sub is not None:
                    lay["panels"].append(self._layout_panel(sub, x0, lay["bar_h"], mm))
                lay["hot"].add(id(open_top))
            chain = path[1:]
        else:
            bar_w = 0
            lay["panels"].append(self._layout_panel(menu, 20, 16, mm))
            chain = path
        lay["hot"].update(id(n) for n in path)
        for it in chain:                                    # cascading sub-menus along the path to the focus
            if not lay["panels"]:
                break
            panel = lay["panels"][-1]
            row = next((r for r in panel["rows"] if r[1] is it), None)
            sub = submenu(it)
            if row is None or sub is None:
                break
            lay["panels"].append(self._layout_panel(sub, panel["x1"] - 4, row[2] - panel["vpad"], mm))
        lay["w"] = max([bar_w, MIN_WIDTH] + [p["x1"] + 24 for p in lay["panels"]])
        lay["h"] = max([lay["bar_h"] + 80] + [p["y1"] + 24 for p in lay["panels"]])
        return lay

    # ---- drawing
    def draw_menu_root(self, base, lay, X, Y):
        pal, k, ss = self.pal, self.k, self.ss
        Wl, Hl = max(2, int(lay["w"] * k)), max(2, int(lay["h"] * k))
        layer = Image.new("RGB", (Wl, Hl))
        self.im, self.d = layer, ImageDraw.Draw(layer, "RGBA")
        top, bot = ((28, 38, 68), (58, 70, 108)) if pal.dark else ((136, 178, 236), (206, 222, 246))
        self.grad((0, 0, Wl, Hl), 0, top, bot)                  # a little "desktop"
        local = []
        if lay["bar"]:
            self._draw_bar(lay, Wl)
            bar_h = lay["bar_h"] * k
            local.append((lay["menu"], (0, 0, Wl, bar_h)))
            for it, x0, x1 in lay["titles"]:
                local.append((it, (x0 * k, 0, x1 * k, bar_h)))
        for panel in lay["panels"]:
            self._draw_panel(panel, lay)
            for kind, it, y0, y1 in panel["rows"]:
                if kind == "item":
                    local.append((it, ((panel["x0"] + panel["inset"]) * k, y0 * k, (panel["x1"] - panel["inset"]) * k, y1 * k)))
        px, py = int(X * k), int(Y * k)
        self._composite(base, layer, px, py, int(6 * k), off=4 * k, blur=8 * k, alpha=70)
        for n, b in local:
            self.boxes.append((n, ((px + b[0]) / ss, (py + b[1]) / ss, (px + b[2]) / ss, (py + b[3]) / ss)))

    def _apple(self, x, cy, size, color):
        """A small Apple logo (approximation drawn from simple shapes)."""
        s = max(8, int(size * 3))
        m = Image.new("L", (s, s), 0)
        md = ImageDraw.Draw(m)
        md.ellipse((s * .06, s * .30, s * .56, s * .96), fill=255)
        md.ellipse((s * .44, s * .30, s * .94, s * .96), fill=255)
        md.rectangle((s * .30, s * .36, s * .70, s * .70), fill=255)
        md.ellipse((s * .76, s * .46, s * 1.12, s * .82), fill=0)                         # the bite
        md.polygon([(s * .50, s * .30), (s * .62, s * .03), (s * .78, s * .06), (s * .66, s * .34)], fill=255)  # leaf
        m = m.resize((int(size), int(size)), Image.LANCZOS)
        self.im.paste(color[:3], (int(x), int(cy - size / 2)), m)

    def _draw_bar(self, lay, Wl):
        pal, k, mm, d = self.pal, self.k, lay["mm"], self.d
        h = lay["bar_h"] * k
        style, dark = mm["bar_style"], pal.dark
        if style == "aqua":
            self.grad((0, 0, Wl, h), 0, (96, 96, 98) if dark else (252, 252, 252), (58, 58, 60) if dark else (214, 214, 214))
            d.line([(0, h - 1), (Wl, h - 1)], fill=(0, 0, 0, 120), width=max(1, int(k * 0.7)))
        elif style == "lion":
            self.grad((0, 0, Wl, h), 0, (110, 110, 112) if dark else (241, 241, 241), (56, 56, 58) if dark else (203, 203, 203))
            d.line([(0, h - 1), (Wl, h - 1)], fill=(0, 0, 0, 130), width=max(1, int(k * 0.7)))
        elif style == "flat":
            d.rectangle((0, 0, Wl, h), fill=(40, 40, 42, 225) if dark else (236, 235, 236, 232))
            d.line([(0, h - 1), (Wl, h - 1)], fill=(0, 0, 0, 45), width=max(1, int(k * 0.6)))
        elif style == "modern":
            d.rectangle((0, 0, Wl, h), fill=(36, 36, 40, 190) if dark else (238, 238, 240, 205))
        else:  # glass
            d.rectangle((0, 0, Wl, h), fill=(20, 20, 24, 110) if dark else (255, 255, 255, 92))
            d.line([(0, h - 1), (Wl, h - 1)], fill=(255, 255, 255, 60 if dark else 130), width=max(1, int(k * 0.7)))
        fg = WHITE if dark else (24, 24, 26, 255)
        self._apple(APPLE_X * k, h / 2, 13 * k, fg)
        for i, (it, x0, x1) in enumerate(lay["titles"]):
            hot = it is lay["open_top"]
            color = fg
            box = (x0 * k, 0, x1 * k, h)
            if hot:
                if style in ("aqua", "lion"):
                    self.grad(box, 0, self.lighter(pal.accent, 0.35), self.darker(pal.accent, 0.08))
                    color = WHITE
                elif style == "flat":
                    d.rectangle(iv(box), fill=(255, 255, 255, 70) if dark else (0, 0, 0, 80))
                    color = WHITE
                elif style == "modern":
                    self.rr((box[0], box[1] + 2 * k, box[2], box[3] - 2 * k), 4 * k, fill=(255, 255, 255, 50) if dark else (0, 0, 0, 30))
                else:
                    self.rr((box[0], box[1] + 2 * k, box[2], box[3] - 2 * k), (h - 4 * k) / 2,
                            fill=(255, 255, 255, 60) if dark else (0, 0, 0, 28))
            self.text_at(((x0 + x1) / 2 * k, h / 2), it.text(), FONT_PT, color, bold=(i == 0), anchor="mm")

    def _panel_shadow(self, box, r):
        k = self.k
        m = int(16 * k)
        x0, y0, x1, y1 = iv(box)
        w, h = x1 - x0, y1 - y0
        sh = Image.new("L", (w + 2 * m, h + 2 * m), 0)
        off = int(5 * k)
        ImageDraw.Draw(sh).rounded_rectangle((m, m + off, m + w, m + off + h), int(r), fill=130 if self.pal.dark else 90)
        sh = sh.filter(ImageFilter.GaussianBlur(7 * k))
        self.im.paste((0, 0, 0), (x0 - m, y0 - m), sh)

    def _draw_panel(self, p, lay):
        pal, k, mm, d = self.pal, self.k, lay["mm"], self.d
        x0, y0, x1, y1 = p["x0"] * k, p["y0"] * k, p["x1"] * k, p["y1"] * k
        style, dark, r = mm["panel"], pal.dark, mm["radius"] * k
        self._panel_shadow((x0, y0, x1, y1), r)
        if style == "aqua":
            fill, line = ((46, 46, 48, 248), (255, 255, 255, 40)) if dark else ((255, 255, 255, 248), (0, 0, 0, 120))
        elif style == "flat":
            fill, line = ((44, 44, 46, 245), (255, 255, 255, 40)) if dark else ((246, 246, 246, 245), (0, 0, 0, 70))
        elif style == "modern":
            fill, line = ((40, 40, 44, 238), (255, 255, 255, 45)) if dark else ((240, 240, 242, 238), (0, 0, 0, 45))
        else:
            fill, line = ((36, 36, 40, 215), (255, 255, 255, 50)) if dark else ((250, 250, 252, 226), (0, 0, 0, 30))
        self.rr((x0, y0, x1, y1), r, fill=fill, outline=line)
        if style in ("modern", "glass"):
            rim = (255, 255, 255, 36 if dark else 150)
            self.rr((x0 + k, y0 + k, x1 - k, y1 - k), max(0, r - k), outline=rim)
        inset = p["inset"] * k
        for kind, it, ry0, ry1 in p["rows"]:
            rx0, rx1 = x0 + inset, x1 - inset
            top, bot = ry0 * k, ry1 * k
            mid = (top + bot) / 2
            if kind == "sep":
                d.line([(rx0 + 8 * k, mid), (rx1 - 8 * k, mid)], fill=(255, 255, 255, 40) if dark else (0, 0, 0, 55), width=self.hair)
                continue
            hot = id(it) in lay["hot"]
            enabled = it.el.get("enabled") != "NO"
            if hot:
                sel = (rx0, top, rx1, bot)
                if style == "aqua":
                    self.grad(sel, 0, self.lighter(pal.accent, 0.35), self.darker(pal.accent, 0.08))
                elif style == "flat":
                    d.rectangle(iv(sel), fill=pal.accent)
                else:
                    self.rr(sel, mm["sel_radius"] * k, fill=pal.accent)
            color = WHITE if hot else (pal.text if enabled else pal.text2)
            state = it.el.get("state")
            cx = rx0 + 11 * k
            if state == "on":
                self.line([(cx - 3.5 * k, mid), (cx - 1 * k, mid + 3 * k), (cx + 4 * k, mid - 4 * k)], color, 1.6)
            elif state == "mixed":
                self.line([(cx - 3 * k, mid), (cx + 3 * k, mid)], color, 1.6)
            self.text_at((rx0 + p["left"] * k, mid), it.text(), FONT_PT, color)
            if submenu(it) is not None:
                ax = rx1 - 11 * k
                self.line([(ax - 2 * k, mid - 4 * k), (ax + 2 * k, mid), (ax - 2 * k, mid + 4 * k)], color, 1.5)
            else:
                label = self.shortcut_label(it)
                if label:
                    self.text_at((rx1 - 12 * k, mid), label, FONT_PT, color[:3] + (190,), anchor="rm")
