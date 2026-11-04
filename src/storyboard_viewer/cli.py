"""Interfejs wiersza polecen."""
import argparse
import sys

from . import __version__
from .images import ImageIndex
from .model import Storyboard
from .renderer import HAVE_PIL, Renderer


def dump(sb, out=None):
    """Wypisuje drzewo widokow wraz z polaczeniami (outlet/action/segue) jako tekst."""
    out = out or sys.stdout

    def rec(n, d):
        fr = "  frame=(%g, %g, %g, %g)" % n.frame if n.frame else ""
        print("  " * (d + 1) + n.title() + fr, file=out)
        for c in n.out:
            print("  " * (d + 2) + "-> %s %s -> %s" % (c.type_name(), c.detail(), c.target()), file=out)
        for ch in n.children:
            rec(ch, d + 1)

    for sn in sb.scenes:
        print(sn.title(), file=out)
        for ch in sn.children:
            rec(ch, 0)


def build_parser():
    p = argparse.ArgumentParser(
        prog="storyboard-viewer",
        description="Podglad plikow Xcode .storyboard w stylu macOS (dziala na Linuxie).")
    p.add_argument("storyboard", nargs="?", help="plik .storyboard do otwarcia")
    p.add_argument("--assets", metavar="DIR", help="katalog z obrazkami / Assets.xcassets")
    p.add_argument("--dump", action="store_true", help="wypisz drzewo i polaczenia jako tekst (bez GUI)")
    p.add_argument("--png", metavar="PLIK", help="wyrenderuj scene do PNG (bez GUI)")
    p.add_argument("--scene", type=int, default=0, metavar="N", help="numer sceny dla --png (od 0)")
    p.add_argument("--zoom", type=float, default=1.0, help="powiekszenie dla --png (domyslnie 1.0)")
    p.add_argument("--dark", action="store_true", help="tryb ciemny dla --png")
    p.add_argument("--no-chrome", action="store_true", help="bez ramki okna macOS dla --png")
    p.add_argument("--version", action="version", version="%(prog)s " + __version__)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.dump:
        if not args.storyboard:
            sys.exit("Podaj plik .storyboard")
        dump(Storyboard(args.storyboard))
        return 0

    if args.png:
        if not args.storyboard:
            sys.exit("Podaj plik .storyboard")
        if not HAVE_PIL:
            sys.exit("Brak Pillow. Zainstaluj: pip install pillow")
        sb = Storyboard(args.storyboard)
        if not 0 <= args.scene < len(sb.scenes):
            sys.exit("Nie ma sceny %d (plik ma %d scen)" % (args.scene, len(sb.scenes)))
        idx = ImageIndex()
        idx.scan(args.assets or ImageIndex.guess_root(args.storyboard))
        chrome = False if args.no_chrome else None
        img = Renderer(sb, idx, args.zoom, args.dark, chrome).render(sb.scenes[args.scene])
        if img is None:
            sys.exit("Ta scena nie ma widokow do narysowania")
        img.save(args.png)
        print("zapisano %s %s" % (args.png, img.size))
        return 0

    try:
        import tkinter as tk
    except ImportError:
        sys.exit("Brak tkintera. Zainstaluj: sudo apt install python3-tk")
    if not HAVE_PIL:
        sys.exit("Brak Pillow. Zainstaluj: pip install pillow")
    from .gui import App
    root = tk.Tk()
    App(root, args.storyboard, args.assets)
    root.mainloop()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
