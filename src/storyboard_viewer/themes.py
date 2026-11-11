"""Looks (themes): from Aqua in Mac OS X Tiger up to Liquid Glass in macOS Tahoe.

A theme describes the *metrics and style* of the controls (button height, corner radii, gel / gradient /
flat / glass, window lights, pinstripes ...) and a *palette* for light and dark mode. They are approximations
of the real systems, not pixel-exact copies.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Theme:
    id: str
    name: str                 # display name (proper name, not translated)
    os: str                   # macOS version(s)
    family: str               # aqua | lion | flat | modern | glass
    desc: str                 # English description (the GUI shows the translated one)
    title_h: int              # title bar height (pt)
    win_radius: float         # window corner radius
    ctrl_h: float             # visible height of a regular push button
    btn_style: str            # gel | grad | flat | modern | glass
    btn_radius: object        # None = capsule, number = radius in pt
    traffic: str              # gel | flat | modern
    traffic_r: float
    traffic_x: float
    traffic_step: float
    field_radius: float
    box_radius: float
    check: str                # classic | accent
    check_size: float
    slider: str               # groove | fill | glass
    progress: str             # aqua | thin | glass
    title_bold: bool
    default_text_white: bool
    pinstripe: bool
    blue: tuple               # (light, dark) shade of the "blue" accent
    light: dict = field(default_factory=dict)   # palette overrides (name -> "#hex" or (r, g, b, a))
    dark: dict = field(default_factory=dict)


ACCENTS = {
    "blue": ("#0a7aff", "#0a84ff"),
    "purple": ("#a550a7", "#bf5af2"),
    "pink": ("#f74f9e", "#ff5aa8"),
    "red": ("#ff5257", "#ff6561"),
    "orange": ("#f7821b", "#ff9f0a"),
    "yellow": ("#ffc600", "#ffd60a"),
    "green": ("#62ba46", "#67ce50"),
    "graphite": ("#8c8c8c", "#98989d"),
}

THEMES = [
    Theme("tiger", "Aqua – Mac OS X Tiger", "10.4", "aqua",
          "Gel capsule buttons, pinstriped window background, glossy window lights, blue-striped tables.",
          22, 5, 20, "gel", None, "gel", 6.5, 14, 20, 1.5, 4, "classic", 13, "groove", "aqua",
          False, False, True, ("#2f6fd8", "#3b82f0"),
          light=dict(win="#e9e9e9", title_top="#e9e9e9", title_bot="#c6c6c6", line="#7f7f7f", text="#000000",
                     text2="#6e6e6e", ctrl="#f6f6f6", ctrl_border="#7d7d7d", field_border="#7a7a7a",
                     alt="#edf3fe", header="#e5e5e5", sep="#b9b9b9", track="#c8c8c8", box_line="#b4b4b4",
                     canvas="#d4d6da", pin=(255, 255, 255, 120)),
          dark=dict(win="#3a3b3d", title_top="#4a4a4c", title_bot="#323234", line="#101010",
                    alt="#2a3140", canvas="#1b1b1d", pin=(255, 255, 255, 12))),
    Theme("leopard", "Leopard / Snow Leopard", "10.5–10.6", "aqua",
          "Unified gray title bar, gel buttons, smooth window background.",
          22, 5, 21, "gel", None, "gel", 6.5, 14, 20, 2, 4, "classic", 13, "groove", "aqua",
          False, False, False, ("#3374e0", "#3f86f2"),
          light=dict(win="#ececec", title_top="#e8e8e8", title_bot="#aeaeae", line="#606060", text="#000000",
                     ctrl="#f4f4f4", ctrl_border="#757575", field_border="#767676", alt="#f0f4fb",
                     header="#dedede", sep="#b2b2b2", track="#c2c2c2", box_line="#aaaaaa", canvas="#d2d4d8"),
          dark=dict(win="#3b3b3d", title_top="#4d4d4f", title_bot="#2e2e30", line="#0e0e0e",
                    alt="#2b303a", canvas="#1b1b1d")),
    Theme("lion", "Lion – Mavericks", "10.7–10.9", "lion",
          "Flattened gradients instead of gel, small-radius buttons, glossy window lights.",
          22, 5, 21, "grad", 4, "gel", 6, 14, 20, 2, 4, "classic", 13, "groove", "aqua",
          False, True, False, ("#2f7cf0", "#3d8cf6"),
          light=dict(win="#e8e8e8", title_top="#e7e7e7", title_bot="#bcbcbc", line="#7c7c7c", text="#1a1a1a",
                     ctrl="#fafafa", ctrl_border="#9c9c9c", field_border="#a0a0a0", alt="#f1f5fb",
                     header="#e9e9e9", sep="#c4c4c4", track="#cdcdcd", box_line="#bcbcbc", canvas="#d6d8dc"),
          dark=dict(win="#3c3c3e", title_top="#4b4b4d", title_bot="#353537", line="#101010", canvas="#1c1c1e")),
    Theme("yosemite", "Yosemite – Catalina", "10.10–10.15", "flat",
          "Flat design: white buttons with a thin border, flat window lights, blue accents.",
          22, 6, 22, "flat", 4.5, "flat", 6, 20, 20, 3, 5, "accent", 14, "fill", "thin",
          True, True, False, ("#1d6ff5", "#2d7ff6"),
          light=dict(win="#ececec", title_top="#ebe9eb", title_bot="#d5d3d5", line="#b3b1b3", text="#222222",
                     ctrl="#ffffff", ctrl_border="#bfbfbf", field_border="#c4c4c4", alt="#f4f5f5",
                     header="#f2f2f2", sep="#dadada", track="#d0d0d0", box_line="#d0d0d0", canvas="#e2e3e7"),
          dark=dict(win="#323232", title_top="#3d3d3f", title_bot="#323234", line="#1a1a1a")),
    Theme("bigsur", "Big Sur – Sequoia", "11–15", "modern",
          "Rounded controls with a soft shadow and a gradient accent.",
          28, 10, 22, "modern", 5.5, "modern", 6, 20, 20, 4, 6, "accent", 14, "fill", "thin",
          True, True, False, ("#0a7aff", "#0a84ff")),
    Theme("tahoe", "Tahoe – Liquid Glass", "26", "glass",
          "Liquid Glass: tall capsule-shaped “glass” controls, strongly rounded windows, a light and soft title bar.",
          34, 24, 28, "glass", None, "modern", 7, 22, 22, 9, 12, "accent", 16, "glass", "glass",
          True, True, False, ("#0a7aff", "#0a84ff"),
          light=dict(win="#f3f3f5", title_top="#f8f8fa", title_bot="#f1f1f4", line="#e0e0e4", text="#1d1d1f",
                     ctrl="#ffffff", ctrl_border="#dcdce0", field_border="#d6d6da", alt="#f6f6f8",
                     header="#f4f4f6", sep="#e2e2e6", track="#d9d9de", box_line="#dedee2", side="#f0f0f3",
                     canvas="#e4e5ea"),
          dark=dict(win="#2a2a2d", title_top="#333336", title_bot="#2a2a2d", line="#1d1d1f", ctrl="#5a5a5e",
                    ctrl_border="#48484c", field="#1c1c1e", alt="#262628", canvas="#1a1a1c")),
]

# Menu bar and drop-down metrics per look (points). ``bar_style``/``panel`` pick the way they are painted.
MENU_METRICS = {
    "tiger":    dict(bar_h=22, bar_style="aqua",   radius=0,  inset=0, item_h=19, sel_radius=0,  panel="aqua"),
    "leopard":  dict(bar_h=22, bar_style="aqua",   radius=0,  inset=0, item_h=19, sel_radius=0,  panel="aqua"),
    "lion":     dict(bar_h=22, bar_style="lion",   radius=4,  inset=0, item_h=19, sel_radius=0,  panel="aqua"),
    "yosemite": dict(bar_h=22, bar_style="flat",   radius=5,  inset=0, item_h=20, sel_radius=0,  panel="flat"),
    "bigsur":   dict(bar_h=24, bar_style="modern", radius=10, inset=5, item_h=22, sel_radius=4,  panel="modern"),
    "tahoe":    dict(bar_h=26, bar_style="glass",  radius=18, inset=8, item_h=26, sel_radius=13, panel="glass"),
}


def menu_metrics(theme):
    """Menu bar / drop-down metrics of a theme (id or Theme)."""
    return dict(MENU_METRICS[get_theme(theme).id])


DEFAULT_THEME = "bigsur"
_BY_ID = {t.id: t for t in THEMES}


def theme_ids():
    return [t.id for t in THEMES]


def get_theme(theme_id=None):
    """Return a theme by id (None = default). Raises ValueError for an unknown id."""
    if theme_id is None:
        theme_id = DEFAULT_THEME
    if isinstance(theme_id, Theme):
        return theme_id
    try:
        return _BY_ID[theme_id]
    except KeyError:
        raise ValueError("Unknown theme %r. Available: %s" % (theme_id, ", ".join(theme_ids()))) from None
