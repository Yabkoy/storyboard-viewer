"""Wybor najblizszego dostepnego fontu systemowego (SF Pro nie istnieje na Linuxie)."""
import os
import subprocess

_FONTS = {}


def _fc_file(fam, style):
    try:
        out = subprocess.run(["fc-match", "-f", "%{family}|%{file}", "%s:style=%s" % (fam, style)],
                             capture_output=True, text=True, timeout=3).stdout
        fams, path = out.split("|", 1)
        if fam.lower() in [x.strip().lower() for x in fams.split(",")] and os.path.exists(path):
            return path
    except Exception:
        pass
    return None


def font_files():
    if _FONTS:
        return _FONTS
    for fam in ["SF Pro Text", "SF Pro Display", "Inter", "Helvetica Neue", "Cantarell", "Noto Sans",
                "Open Sans", "Roboto", "Ubuntu", "Liberation Sans", "DejaVu Sans"]:
        reg = _fc_file(fam, "Regular")
        if reg:
            _FONTS["r"], _FONTS["b"] = reg, _fc_file(fam, "Bold") or reg
            return _FONTS
    for reg, bold in [("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                       "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
                      ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf")]:
        if os.path.exists(reg):
            _FONTS["r"], _FONTS["b"] = reg, bold if os.path.exists(bold) else reg
            return _FONTS
    _FONTS["r"] = _FONTS["b"] = None
    return _FONTS
