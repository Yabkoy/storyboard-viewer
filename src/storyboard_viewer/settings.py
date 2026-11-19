"""Appearance and language settings, stored in the per-user configuration folder (see ``default_path``)."""
import json
import os
from dataclasses import asdict, dataclass

from . import osutil
from .i18n import LANGUAGES
from .themes import ACCENTS, DEFAULT_THEME, theme_ids

APPEARANCES = ("light", "dark")
CHROME_VALUES = (None, True, False)      # None = automatic (window frame for macOS storyboards)


@dataclass
class Settings:
    theme: str = DEFAULT_THEME
    appearance: str = "light"
    accent: str = "blue"
    chrome: object = None
    zoom: float = 1.0
    show_connections: bool = True
    language: str = "auto"          # "auto" = detect from the environment

    @property
    def dark(self):
        return self.appearance == "dark"

    def resolved_chrome(self, is_mac):
        return is_mac if self.chrome is None else bool(self.chrome)

    def validated(self):
        """A copy with corrected values (unknown or invalid ones fall back to the defaults)."""
        d = Settings()
        out = Settings(
            theme=self.theme if self.theme in theme_ids() else d.theme,
            appearance=self.appearance if self.appearance in APPEARANCES else d.appearance,
            accent=self.accent if self.accent in ACCENTS else d.accent,
            chrome=self.chrome if self.chrome in CHROME_VALUES else d.chrome,
            zoom=d.zoom,
            show_connections=bool(self.show_connections),
            language=self.language if self.language in LANGUAGES or self.language == "auto" else d.language,
        )
        try:
            out.zoom = min(4.0, max(0.25, float(self.zoom)))
        except (TypeError, ValueError):
            pass
        return out


def default_path():
    """``~/.config/...`` on Linux, ``~/Library/Application Support/...`` on macOS, ``%APPDATA%\\...`` on Windows."""
    return os.path.join(osutil.config_dir(), "storyboard-viewer", "settings.json")


def load(path=None):
    """Load the settings; a missing file, broken JSON or unknown keys never raise."""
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
    """Save atomically (temporary file + rename). Returns the path."""
    path = path or default_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(asdict(settings.validated()), f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)
    return path
