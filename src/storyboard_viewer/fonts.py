"""Pick the closest available system font (SF Pro does not exist on Linux)."""
import ntpath
import os
import posixpath
import subprocess

from .osutil import platform_name

_FONTS = {}
CUSTOM_FONT_ENV = "STORYBOARD_VIEWER_FONT"            # path to any TTF/OTF file (regular)
CUSTOM_BOLD_ENV = "STORYBOARD_VIEWER_FONT_BOLD"       # optional bold file
PREFERRED_FAMILIES = ["SF Pro Text", "SF Pro Display", "Inter", "Helvetica Neue", "Cantarell", "Noto Sans",
                      "Open Sans", "Roboto", "Ubuntu", "Liberation Sans", "DejaVu Sans"]


def _fc_file(fam, style):
    try:
        out = subprocess.run(["fc-match", "-f", "%{family}|%{file}", "%s:style=%s" % (fam, style)],
                             capture_output=True, text=True, timeout=3).stdout
        fams, path = out.split("|", 1)
        if fam.lower() in [x.strip().lower() for x in fams.split(",")] and os.path.exists(path):
            return path
    except Exception:  # fontconfig is not installed (Windows, most Macs) or failed
        pass
    return None


def font_candidates(platform=None, env=None, home=None):
    """[(regular, bold)] font files worth trying on a platform, best first."""
    env = os.environ if env is None else env
    home = home or os.path.expanduser("~")
    name = platform_name(platform)
    join = ntpath.join if name == "windows" else posixpath.join       # paths of the *target* platform
    out = []
    if name == "windows":
        fonts = join(env.get("WINDIR") or env.get("SystemRoot") or "C:\\Windows", "Fonts")
        dirs = [join(env["LOCALAPPDATA"], "Microsoft", "Windows", "Fonts")] if env.get("LOCALAPPDATA") else []
        for d in dirs + [fonts]:
            out.append((join(d, "Inter-Regular.ttf"), join(d, "Inter-Bold.ttf")))
        for reg, bold in (("segoeui.ttf", "segoeuib.ttf"), ("arial.ttf", "arialbd.ttf"), ("tahoma.ttf", "tahomabd.ttf")):
            out.append((join(fonts, reg), join(fonts, bold)))
    elif name == "macos":
        for d in (join(home, "Library", "Fonts"), "/Library/Fonts"):
            out.append((join(d, "Inter-Regular.ttf"), join(d, "Inter-Bold.ttf")))
        sup = "/System/Library/Fonts/Supplemental"
        out += [(join(sup, "Arial.ttf"), join(sup, "Arial Bold.ttf")),
                ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
                ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Helvetica.ttc")]
    else:
        for d in ("/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/TTF", "/usr/share/fonts/dejavu",
                  "/usr/share/fonts/dejavu-sans-fonts"):
            out.append((join(d, "DejaVuSans.ttf"), join(d, "DejaVuSans-Bold.ttf")))
        for d in ("/usr/share/fonts/truetype/liberation", "/usr/share/fonts/liberation"):
            out.append((join(d, "LiberationSans-Regular.ttf"), join(d, "LiberationSans-Bold.ttf")))
    return out


def font_files():
    """{"r": regular file, "b": bold file} of the typeface used for drawing (None = Pillow's built-in font)."""
    if _FONTS:
        return _FONTS
    custom = os.environ.get(CUSTOM_FONT_ENV)
    if custom and os.path.exists(custom):
        bold = os.environ.get(CUSTOM_BOLD_ENV)
        _FONTS["r"] = custom
        _FONTS["b"] = bold if bold and os.path.exists(bold) else custom
        return _FONTS
    if platform_name() != "windows":                      # fontconfig knows the families by name
        for fam in PREFERRED_FAMILIES:
            reg = _fc_file(fam, "Regular")
            if reg:
                _FONTS["r"], _FONTS["b"] = reg, _fc_file(fam, "Bold") or reg
                return _FONTS
    for reg, bold in font_candidates():
        if os.path.exists(reg):
            _FONTS["r"], _FONTS["b"] = reg, bold if os.path.exists(bold) else reg
            return _FONTS
    _FONTS["r"] = _FONTS["b"] = None
    return _FONTS


def reset_font_cache():
    """Forget the chosen font (used by tests and after changing the environment variables)."""
    _FONTS.clear()
