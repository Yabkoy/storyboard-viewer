#!/usr/bin/env python3
"""Generuje screenshoty do README: kazdy motyw w trybie jasnym i ciemnym (docs/themes/*.png).

Uzycie (z katalogu glownego repozytorium):  python tools/make_gallery.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from storyboard_viewer.images import ImageIndex  # noqa: E402
from storyboard_viewer.model import Storyboard  # noqa: E402
from storyboard_viewer.renderer import Renderer  # noqa: E402
from storyboard_viewer.themes import THEMES  # noqa: E402

PROJECT = os.path.join(ROOT, "examples", "MacApp")
STORYBOARD = os.path.join(PROJECT, "MacApp", "Base.lproj", "Main.storyboard")
XIB = os.path.join(PROJECT, "MacApp", "Base.lproj", "PreferencesWindow.xib")


def main():
    out = os.path.join(ROOT, "docs", "themes")
    os.makedirs(out, exist_ok=True)
    idx = ImageIndex()
    idx.scan(PROJECT)
    sb = Storyboard(STORYBOARD)
    xib = Storyboard(XIB)
    for t in THEMES:
        for dark in (False, True):
            tag = "dark" if dark else "light"
            Renderer(sb, idx, 1.0, dark, theme=t.id).render(sb.scenes[1]).save(
                os.path.join(out, "%s-%s.png" % (t.id, tag)), optimize=True)
        print("ok", t.id)
    Renderer(xib, idx, 1.0, False, theme="goldengate").render(xib.scenes[0]).save(
        os.path.join(ROOT, "docs", "xib-goldengate.png"), optimize=True)


if __name__ == "__main__":
    main()
