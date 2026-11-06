"""Internationalisation: English is the reference language, other catalogs fall back to it.

Usage::

    from .i18n import t, set_language
    set_language("auto")            # or "pl", "de", ... ("auto" = detect from the environment)
    label = t("toolbar.open")
    text = t("src.header", path="a.swift", line=3)
"""
import importlib
import os

DEFAULT_LANGUAGE = "en"
# code -> name shown in the settings dialog (each language written in itself)
LANGUAGES = {"en": "English", "pl": "Polski", "de": "Deutsch", "es": "Español", "fr": "Français"}

_catalogs = {}
_current = DEFAULT_LANGUAGE


def catalog(code):
    """Return the string catalog for ``code`` (loaded lazily)."""
    if code not in LANGUAGES:
        raise ValueError("Unsupported language %r" % (code,))
    if code not in _catalogs:
        _catalogs[code] = importlib.import_module("%s.locales.%s" % (__package__, code)).STRINGS
    return _catalogs[code]


def detect_language(env=None):
    """Pick a supported language from LC_ALL / LC_MESSAGES / LANGUAGE / LANG (e.g. ``pl_PL.UTF-8`` -> ``pl``)."""
    env = os.environ if env is None else env
    for var in ("LC_ALL", "LC_MESSAGES", "LANGUAGE", "LANG"):
        value = env.get(var) or ""
        for part in value.split(":"):
            code = part.split(".")[0].split("@")[0].split("_")[0].lower()
            if code in LANGUAGES:
                return code
    return DEFAULT_LANGUAGE


def resolve(code):
    """``"auto"``/None/unknown -> detected language, otherwise the code itself."""
    if code in (None, "", "auto"):
        return detect_language()
    return code if code in LANGUAGES else DEFAULT_LANGUAGE


def set_language(code="auto"):
    """Select the active language (returns the resolved code)."""
    global _current
    _current = resolve(code)
    return _current


def current_language():
    return _current


def t(key, **kwargs):
    """Translate ``key`` in the active language (falls back to English, then to the key itself)."""
    text = catalog(_current).get(key)
    if text is None:
        text = catalog(DEFAULT_LANGUAGE).get(key, key)
    return text.format(**kwargs) if kwargs else text


def language_choices():
    """[(code, label)] for the settings dialog; the first entry is the automatic choice."""
    return [("auto", t("lang.auto"))] + list(LANGUAGES.items())
