"""Colors, the macOS palette (light / dark) and font lookup from the XML."""
from .constants import META
from .themes import ACCENTS, get_theme


def hexrgb(h, a=255):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a


def mix(c1, c2, t):
    """Blend two RGBA colors: t=0 -> c1, t=1 -> c2 (alpha taken from c1)."""
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)) + ((c1[3] if len(c1) > 3 else 255),)


class Pal:
    """Color palette for a theme, appearance (light / dark) and accent. Defaults to Big Sur."""

    def __init__(self, dark=False, theme=None, accent="blue"):
        th = get_theme(theme)
        self.theme = th
        d = self.dark = bool(dark)
        pick = lambda dk, lt: hexrgb(dk if d else lt)
        self.canvas = pick("#1d1d1f", "#e6e6ea")
        self.win = pick("#323232", "#ececec")
        self.title_top = pick("#454547", "#f4f4f4")
        self.title_bot = pick("#39393b", "#e3e3e3")
        self.line = pick("#151515", "#c4c4c4")
        self.text = pick("#e8e8e8", "#262626")
        self.text2 = pick("#9a9a9c", "#8a8a8a")
        self.ctrl = pick("#686868", "#ffffff")
        self.ctrl_border = pick("#3d3d3f", "#cfcfcf")
        self.field = pick("#1e1e1e", "#ffffff")
        self.field_border = pick("#4f4f51", "#c2c2c2")
        self.alt = pick("#2a2a2c", "#f4f5f5")
        self.header = pick("#3b3b3d", "#f3f3f3")
        self.sep = pick("#484849", "#d9d9d9")
        self.track = pick("#58585a", "#d2d2d2")
        self.box_fill = (255, 255, 255, 14) if d else (0, 0, 0, 9)
        self.box_line = pick("#4c4c4e", "#d2d2d2")
        self.side = pick("#2b2b2d", "#f1f1f1")
        self.pin = (255, 255, 255, 0)
        for key, val in (th.dark if d else th.light).items():
            setattr(self, key, val if isinstance(val, tuple) else hexrgb(val))
        idx = 1 if d else 0
        base = th.blue[idx] if accent == "blue" or accent not in ACCENTS else ACCENTS[accent][idx]
        self.accent_name = accent if accent in ACCENTS else "blue"
        self.accent = hexrgb(base)
        self.accent_top = mix(self.accent, (255, 255, 255, 255), 0.30)

    def hex(self, c):
        return "#%02x%02x%02x" % c[:3]


def named_color(name, p):
    m = {
        "labelColor": p.text, "controlTextColor": p.text, "textColor": p.text,
        "windowFrameTextColor": p.text, "headerTextColor": p.text, "selectedTextColor": p.text,
        "secondaryLabelColor": p.text2, "tertiaryLabelColor": p.text2, "quaternaryLabelColor": p.text2,
        "disabledControlTextColor": p.text2, "placeholderTextColor": p.text2,
        "windowBackgroundColor": p.win, "underPageBackgroundColor": p.win,
        "controlBackgroundColor": p.field, "textBackgroundColor": p.field,
        "systemBackgroundColor": p.field, "controlColor": p.ctrl,
        "controlAccentColor": p.accent, "systemBlueColor": p.accent, "linkColor": p.accent,
        "selectedContentBackgroundColor": p.accent, "keyboardFocusIndicatorColor": p.accent,
        "separatorColor": p.sep, "gridColor": p.sep,
        "systemRedColor": hexrgb("#ff453a" if p.dark else "#ff3b30"),
        "systemGreenColor": hexrgb("#32d74b" if p.dark else "#28cd41"),
        "systemOrangeColor": hexrgb("#ff9f0a" if p.dark else "#ff9500"),
        "systemYellowColor": hexrgb("#ffd60a" if p.dark else "#ffcc00"),
        "systemPinkColor": hexrgb("#ff375f" if p.dark else "#ff2d55"),
        "systemPurpleColor": hexrgb("#bf5af2" if p.dark else "#af52de"),
        "systemGrayColor": hexrgb("#98989d" if p.dark else "#8e8e93"),
        "whiteColor": (255, 255, 255, 255), "blackColor": (0, 0, 0, 255), "clearColor": (0, 0, 0, 0),
    }
    return m.get(name)


def rgba_of(el, key, pal):
    c = el.find("color[@key='%s']" % key)
    if c is None:
        return None
    try:
        a = float(c.get("alpha", 1))
        if c.get("red") is not None:
            r, g, b = (float(c.get(k, 0)) for k in ("red", "green", "blue"))
        elif c.get("white") is not None:
            r = g = b = float(c.get("white"))
        else:
            nm = c.get("name") or c.get("systemColor")
            col = named_color(nm, pal) if nm else None
            if col is None:
                return None
            return col[:3] + (int(col[3] * a),)
        return int(r * 255), int(g * 255), int(b * 255), int(a * 255)
    except ValueError:
        return None


def font_of(n, default=13.0):
    """(size_pt, bold) from <font> (macOS) or <fontDescription> (iOS)."""
    for el in (n.el, n.cell()):
        if el is None:
            continue
        f = el.find("font[@key='font']")
        if f is not None:
            meta = f.get("metaFont") or ""
            try:
                size = float(f.get("size")) if f.get("size") else META.get(meta, default)
            except ValueError:
                size = default
            return size, ("Bold" in meta) or ("bold" in (f.get("name") or "").lower())
        fd = el.find("fontDescription[@key='fontDescription']")
        if fd is not None:
            t = (fd.get("type") or "").lower()
            try:
                size = float(fd.get("pointSize", default))
            except ValueError:
                size = default
            return size, ("bold" in t or "heavy" in t or "semibold" in t)
    return default, False
