"""Ustawienia wygladu renderu zapisywane w ~/.config/storyboard-viewer/settings.json."""
import json
import os
from dataclasses import asdict, dataclass

from .themes import ACCENTS, DEFAULT_THEME, theme_ids

APPEARANCES = ("light", "dark")
CHROME_VALUES = (None, True, False)      # None = automatycznie (okno dla storyboardow macOS)


@dataclass
class Settings:
    theme: str = DEFAULT_THEME
    appearance: str = "light"
    accent: str = "blue"
    chrome: object = None
    zoom: float = 1.0
    show_connections: bool = True

    @property
    def dark(self):
        return self.appearance == "dark"

    def resolved_chrome(self, is_mac):
        return is_mac if self.chrome is None else bool(self.chrome)

    def validated(self):
        """Kopia z poprawionymi wartosciami (nieznane/niepoprawne wracaja do domyslnych)."""
        d = Settings()
        out = Settings(
            theme=self.theme if self.theme in theme_ids() else d.theme,
            appearance=self.appearance if self.appearance in APPEARANCES else d.appearance,
            accent=self.accent if self.accent in ACCENTS else d.accent,
            chrome=self.chrome if self.chrome in CHROME_VALUES else d.chrome,
            zoom=d.zoom,
            show_connections=bool(self.show_connections),
        )
        try:
            out.zoom = min(4.0, max(0.25, float(self.zoom)))
        except (TypeError, ValueError):
            pass
        return out


def default_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "storyboard-viewer", "settings.json")


def load(path=None):
    """Wczytuje ustawienia; brak pliku, uszkodzony JSON lub nieznane klucze nie powoduja bledu."""
    path = path or default_path()
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError):
        return Settings()
    if not isinstance(raw, dict):
        return Settings()
    known = {k: v for k, v in raw.items() if k in Settings.__dataclass_fields__}
    return Settings(**known).validated()


def save(settings, path=None):
    """Zapisuje atomowo (plik tymczasowy + rename). Zwraca sciezke."""
    path = path or default_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(asdict(settings.validated()), f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
    return path
