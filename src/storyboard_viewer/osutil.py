"""Small platform helpers: where settings live, which modifier key to use, DPI awareness, install hints."""
import ntpath
import os
import posixpath
import sys


def platform_name(platform=None):
    """``"windows"``, ``"macos"`` or ``"linux"`` (everything else is treated like Linux)."""
    p = platform or sys.platform
    if p.startswith(("win", "cygwin", "msys")):
        return "windows"
    if p == "darwin":
        return "macos"
    return "linux"


def config_dir(platform=None, env=None, home=None):
    """Base folder for per-user configuration.

    ``$XDG_CONFIG_HOME`` always wins; otherwise ``%APPDATA%`` on Windows, ``~/Library/Application Support`` on macOS
    and ``~/.config`` on Linux.
    """
    env = os.environ if env is None else env
    if env.get("XDG_CONFIG_HOME"):
        return env["XDG_CONFIG_HOME"]
    home = home or os.path.expanduser("~")
    name = platform_name(platform)
    if name == "windows":
        return env.get("APPDATA") or ntpath.join(home, "AppData", "Roaming")
    if name == "macos":
        return posixpath.join(home, "Library", "Application Support")
    return posixpath.join(home, ".config")


def modifier_key(platform=None):
    """The key used for shortcuts: ``Command`` on macOS, ``Control`` elsewhere (Tk event names)."""
    return "Command" if platform_name(platform) == "macos" else "Control"


def enable_hidpi(platform=None):
    """Make the process DPI aware on Windows (otherwise Tk is blurry on scaled displays). Returns True when applied."""
    if platform_name(platform) != "windows":
        return False
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
        return True
    except (AttributeError, OSError, ImportError):
        return False


def tk_hint_key(platform=None):
    """Translation key of the 'tkinter is missing' message that fits the platform."""
    return {"windows": "cli.err.no_tk_windows", "macos": "cli.err.no_tk_macos"}.get(platform_name(platform), "cli.err.no_tk")
