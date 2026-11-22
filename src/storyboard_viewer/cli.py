"""Command line interface."""
import argparse
import os
import sys

from . import __version__, osutil
from .i18n import LANGUAGES, set_language, t
from .images import ImageIndex
from .menus import find_item
from .model import Storyboard
from .project import project_folder
from .renderer import HAVE_PIL, Renderer
from .sources import SourceIndex
from .themes import ACCENTS, THEMES, get_theme, theme_ids


def dump(sb, out=None):
    """Print the view tree with every connection; ``[File:line]`` marks the matching source line."""
    out = out or sys.stdout

    def rec(n, d):
        fr = "  frame=(%g, %g, %g, %g)" % n.frame if n.frame else ""
        print("  " * (d + 1) + n.title() + fr, file=out)
        for c in n.out:
            where = "  [%s:%d]" % (c.src.name, c.src.line) if c.src else ""
            print("  " * (d + 2) + "-> %s %s -> %s%s" % (c.type_name(), c.detail(), c.target(), where), file=out)
        for ch in n.children:
            rec(ch, d + 1)

    for sn in sb.scenes:
        print(sn.title(), file=out)
        for ch in sn.children:
            rec(ch, 0)


def list_themes(out=None):
    out = out or sys.stdout
    for th in THEMES:
        print("%-10s %-24s macOS %-12s %s" % (th.id, th.name, th.os, t("theme.%s.desc" % th.id)), file=out)


def _early_language(argv):
    """``--lang`` has to be known before argparse builds its (translated) help."""
    argv = list(argv if argv is not None else sys.argv[1:])
    for i, a in enumerate(argv):
        if a == "--lang" and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith("--lang="):
            return a.split("=", 1)[1]
    return "auto"


def build_parser():
    p = argparse.ArgumentParser(prog="storyboard-viewer", description=t("cli.description"))
    p.add_argument("storyboard", nargs="?", help=t("cli.arg.storyboard"))
    p.add_argument("--project", "--assets", dest="project", metavar="DIR", help=t("cli.arg.project"))
    p.add_argument("--dump", action="store_true", help=t("cli.arg.dump"))
    p.add_argument("--png", metavar="FILE", help=t("cli.arg.png"))
    p.add_argument("--scene", type=int, default=0, metavar="N", help=t("cli.arg.scene"))
    p.add_argument("--zoom", type=float, default=1.0, help=t("cli.arg.zoom"))
    p.add_argument("--theme", default="bigsur", metavar="ID", help=t("cli.arg.theme", themes=", ".join(theme_ids())))
    p.add_argument("--appearance", choices=("light", "dark"), default="light", help=t("cli.arg.appearance"))
    p.add_argument("--dark", action="store_true", help=t("cli.arg.dark"))
    p.add_argument("--accent", default="blue", choices=sorted(ACCENTS), help=t("cli.arg.accent"))
    p.add_argument("--no-chrome", action="store_true", help=t("cli.arg.no_chrome"))
    p.add_argument("--open-menu", metavar="NAME", help=t("cli.arg.open_menu"))
    p.add_argument("--list-themes", action="store_true", help=t("cli.arg.list_themes"))
    p.add_argument("--lang", default="auto", choices=["auto"] + list(LANGUAGES),
                   help=t("cli.arg.lang", languages=", ".join(["auto"] + list(LANGUAGES))))
    p.add_argument("--version", action="version", version="%(prog)s " + __version__)
    return p


def _safe_output():
    """Never crash on a console that cannot encode a character (e.g. a legacy Windows code page)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def main(argv=None):
    """Entry point. A closed pipe (``storyboard-viewer --dump | head``) ends quietly instead of with a traceback."""
    try:
        return _run(argv)
    except BrokenPipeError:
        try:
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass
        return 0


def _run(argv=None):
    _safe_output()
    set_language(_early_language(argv))
    args = build_parser().parse_args(argv)
    set_language(args.lang)

    if args.list_themes:
        list_themes()
        return 0

    if args.dump:
        if not args.storyboard:
            sys.exit(t("cli.err.need_file"))
        sb = Storyboard(args.storyboard)
        sources = SourceIndex()
        sources.scan((project_folder(args.project) if args.project else ImageIndex.guess_root(args.storyboard)))
        sources.attach(sb)
        dump(sb)
        return 0

    if args.png:
        if not args.storyboard:
            sys.exit(t("cli.err.need_file"))
        if not HAVE_PIL:
            sys.exit(t("cli.err.no_pillow"))
        try:
            theme = get_theme(args.theme)
        except ValueError:
            sys.exit(t("cli.err.unknown_theme", theme=args.theme, available=", ".join(theme_ids())))
        sb = Storyboard(args.storyboard)
        if not 0 <= args.scene < len(sb.scenes):
            sys.exit(t("cli.err.no_scene", n=args.scene, count=len(sb.scenes)))
        idx = ImageIndex()
        idx.scan((project_folder(args.project) if args.project else ImageIndex.guess_root(args.storyboard)))
        chrome = False if args.no_chrome else None
        dark = args.dark or args.appearance == "dark"
        scene = sb.scenes[args.scene]
        focus = None
        if args.open_menu:
            focus = find_item(scene, args.open_menu)
            if focus is None:
                sys.exit(t("cli.err.no_menu", name=args.open_menu))
        img = Renderer(sb, idx, args.zoom, dark, chrome, theme=theme, accent=args.accent).render(scene, focus=focus)
        if img is None:
            sys.exit(t("cli.err.empty_scene"))
        img.save(args.png)
        print(t("cli.saved", path=args.png, size=img.size))
        return 0

    try:
        import tkinter as tk
    except ImportError:
        sys.exit(t(osutil.tk_hint_key()))
    if not HAVE_PIL:
        sys.exit(t("cli.err.no_pillow"))
    from .gui import App
    osutil.enable_hidpi()
    root = tk.Tk()
    App(root, args.storyboard, args.project)
    root.mainloop()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
