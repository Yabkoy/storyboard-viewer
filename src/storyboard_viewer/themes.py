"""Motywy wygladu: od Aqua z Mac OS X Tiger po Liquid Glass z macOS 27 Golden Gate.

Motyw opisuje *metryki i styl* kontrolek (wysokosc przyciskow, zaokraglenia, zel/gradient/plaski/szklo,
swiatla okna, pinstripe...) oraz *palete* dla trybu jasnego i ciemnego. To przyblizenia wygladu systemow,
a nie ich pikselowe kopie.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Theme:
    id: str
    name: str                 # nazwa wyswietlana w ustawieniach
    os: str                   # wersje systemu
    family: str               # aqua | lion | flat | modern | glass
    desc: str
    title_h: int              # wysokosc paska tytulu (pt)
    win_radius: float         # promien rogow okna
    ctrl_h: float             # widoczna wysokosc standardowego przycisku
    btn_style: str            # gel | grad | flat | modern | glass
    btn_radius: object        # None = kapsula, liczba = promien w pt
    traffic: str              # gel | flat | modern | glass3d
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
    blue: tuple               # (jasny, ciemny) odcien akcentu "blue"
    light: dict = field(default_factory=dict)   # nadpisania palety (nazwa -> "#hex" lub (r,g,b,a))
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
ACCENT_NAMES = {"blue": "Niebieski", "purple": "Fioletowy", "pink": "Różowy", "red": "Czerwony",
                "orange": "Pomarańczowy", "yellow": "Żółty", "green": "Zielony", "graphite": "Grafitowy"}

THEMES = [
    Theme("tiger", "Aqua – Mac OS X Tiger", "10.4", "aqua",
          "Żelowe, kapsułowe przyciski, prążkowane tło okien (pinstripe), błyszczące kulki okna.",
          22, 5, 20, "gel", None, "gel", 6.5, 14, 20, 1.5, 4, "classic", 13, "groove", "aqua",
          False, False, True, ("#2f6fd8", "#3b82f0"),
          light=dict(win="#e9e9e9", title_top="#e9e9e9", title_bot="#c6c6c6", line="#7f7f7f", text="#000000",
                     text2="#6e6e6e", ctrl="#f6f6f6", ctrl_border="#7d7d7d", field_border="#7a7a7a",
                     alt="#edf3fe", header="#e5e5e5", sep="#b9b9b9", track="#c8c8c8", box_line="#b4b4b4",
                     canvas="#d4d6da", pin=(255, 255, 255, 120)),
          dark=dict(win="#3a3b3d", title_top="#4a4a4c", title_bot="#323234", line="#101010",
                    alt="#2a3140", canvas="#1b1b1d", pin=(255, 255, 255, 12))),
    Theme("leopard", "Leopard / Snow Leopard", "10.5–10.6", "aqua",
          "Ujednolicony szary pasek tytułu, żelowe przyciski, gładkie tło okien.",
          22, 5, 21, "gel", None, "gel", 6.5, 14, 20, 2, 4, "classic", 13, "groove", "aqua",
          False, False, False, ("#3374e0", "#3f86f2"),
          light=dict(win="#ececec", title_top="#e8e8e8", title_bot="#aeaeae", line="#606060", text="#000000",
                     ctrl="#f4f4f4", ctrl_border="#757575", field_border="#767676", alt="#f0f4fb",
                     header="#dedede", sep="#b2b2b2", track="#c2c2c2", box_line="#aaaaaa", canvas="#d2d4d8"),
          dark=dict(win="#3b3b3d", title_top="#4d4d4f", title_bot="#2e2e30", line="#0e0e0e",
                    alt="#2b303a", canvas="#1b1b1d")),
    Theme("lion", "Lion – Mavericks", "10.7–10.9", "lion",
          "Spłaszczone gradienty, prostokątne przyciski z małym promieniem, połyskujące kulki okna.",
          22, 5, 21, "grad", 4, "gel", 6, 14, 20, 2, 4, "classic", 13, "groove", "aqua",
          False, True, False, ("#2f7cf0", "#3d8cf6"),
          light=dict(win="#e8e8e8", title_top="#e7e7e7", title_bot="#bcbcbc", line="#7c7c7c", text="#1a1a1a",
                     ctrl="#fafafa", ctrl_border="#9c9c9c", field_border="#a0a0a0", alt="#f1f5fb",
                     header="#e9e9e9", sep="#c4c4c4", track="#cdcdcd", box_line="#bcbcbc", canvas="#d6d8dc"),
          dark=dict(win="#3c3c3e", title_top="#4b4b4d", title_bot="#353537", line="#101010", canvas="#1c1c1e")),
    Theme("yosemite", "Yosemite – Catalina", "10.10–10.15", "flat",
          "Płaski design: białe przyciski z cienką ramką, płaskie kulki okna, niebieskie akcenty.",
          22, 6, 22, "flat", 4.5, "flat", 6, 20, 20, 3, 5, "accent", 14, "fill", "thin",
          True, True, False, ("#1d6ff5", "#2d7ff6"),
          light=dict(win="#ececec", title_top="#ebe9eb", title_bot="#d5d3d5", line="#b3b1b3", text="#222222",
                     ctrl="#ffffff", ctrl_border="#bfbfbf", field_border="#c4c4c4", alt="#f4f5f5",
                     header="#f2f2f2", sep="#dadada", track="#d0d0d0", box_line="#d0d0d0", canvas="#e2e3e7"),
          dark=dict(win="#323232", title_top="#3d3d3f", title_bot="#323234", line="#1a1a1a")),
    Theme("bigsur", "Big Sur – Sequoia", "11–15", "modern",
          "Zaokrąglone kontrolki z delikatnym cieniem, akcent w gradiencie.",
          28, 10, 22, "modern", 5.5, "modern", 6, 20, 20, 4, 6, "accent", 14, "fill", "thin",
          True, True, False, ("#0a7aff", "#0a84ff")),
    Theme("tahoe", "Tahoe – Liquid Glass", "26", "glass",
          "Liquid Glass: wysokie kapsułowe kontrolki, bardzo zaokrąglone okna, jasny, miękki pasek tytułu.",
          34, 24, 28, "glass", None, "modern", 7, 22, 22, 9, 12, "accent", 16, "glass", "glass",
          True, True, False, ("#0a7aff", "#0a84ff"),
          light=dict(win="#f3f3f5", title_top="#f8f8fa", title_bot="#f1f1f4", line="#e0e0e4", text="#1d1d1f",
                     ctrl="#ffffff", ctrl_border="#dcdce0", field_border="#d6d6da", alt="#f6f6f8",
                     header="#f4f4f6", sep="#e2e2e6", track="#d9d9de", box_line="#dedee2", side="#f0f0f3",
                     canvas="#e4e5ea"),
          dark=dict(win="#2a2a2d", title_top="#333336", title_bot="#2a2a2d", line="#1d1d1f", ctrl="#5a5a5e",
                    ctrl_border="#48484c", field="#1c1c1e", alt="#262628", canvas="#1a1a1c")),
    Theme("goldengate", "Golden Gate – macOS 27", "27", "glass",
          "Dopracowany Liquid Glass: mniej zaokrąglone okna, lepszy kontrast, błyszczące „aquowe” kulki okna.",
          32, 16, 26, "glass", None, "glass3d", 7, 21, 21, 8, 10, "accent", 15, "glass", "glass",
          True, True, False, ("#0071f0", "#1a8cff"),
          light=dict(win="#f1f1f3", title_top="#f6f6f8", title_bot="#eeeef1", line="#cfcfd4", text="#1d1d1f",
                     ctrl="#ffffff", ctrl_border="#cdcdd2", field_border="#c9c9ce", alt="#f5f5f7",
                     header="#f2f2f4", sep="#dcdce0", track="#d3d3d8", box_line="#d3d3d8", canvas="#e1e2e7"),
          dark=dict(win="#2b2b2e", title_top="#35353a", title_bot="#2b2b2e", line="#161618", ctrl="#606065",
                    ctrl_border="#4a4a4f", field="#1c1c1f", alt="#262629", canvas="#19191b")),
]

DEFAULT_THEME = "bigsur"
_BY_ID = {t.id: t for t in THEMES}


def theme_ids():
    return [t.id for t in THEMES]


def get_theme(theme_id=None):
    """Zwraca motyw po id (None = domyslny). Rzuca ValueError dla nieznanego id."""
    if theme_id is None:
        theme_id = DEFAULT_THEME
    if isinstance(theme_id, Theme):
        return theme_id
    try:
        return _BY_ID[theme_id]
    except KeyError:
        raise ValueError("Nieznany motyw %r. Dostepne: %s" % (theme_id, ", ".join(theme_ids()))) from None
