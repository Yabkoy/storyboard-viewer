#!/usr/bin/env python3
"""Generate the README screenshots: every theme in light and dark mode (docs/themes/*.png).

Usage (from the repository root):  python tools/make_gallery.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from storyboard_viewer.images import ImageIndex  # noqa: E402
from storyboard_viewer.menus import find_item  # noqa: E402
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
    Renderer(xib, idx, 1.0, False, theme="tahoe").render(xib.scenes[0]).save(
        os.path.join(ROOT, "docs", "xib-tahoe.png"), optimize=True)

    # the menu bar (the "Application" scene) with the File menu open, in every look; plus a cascade and a dark one
    menus_dir = os.path.join(ROOT, "docs", "menus")
    os.makedirs(menus_dir, exist_ok=True)
    app_scene = sb.scenes[3]
    for t in THEMES:
        img = Renderer(sb, idx, 1.0, False, theme=t.id).render(app_scene, focus=find_item(app_scene, "File"))
        img.save(os.path.join(menus_dir, "%s-light.png" % t.id), optimize=True)
    Renderer(sb, idx, 1.0, False, theme="bigsur").render(app_scene, focus=find_item(app_scene, "SVG")).save(
        os.path.join(menus_dir, "bigsur-cascade.png"), optimize=True)
    Renderer(sb, idx, 1.0, True, theme="tahoe").render(app_scene, focus=find_item(app_scene, "Find")).save(
        os.path.join(menus_dir, "tahoe-dark.png"), optimize=True)


if __name__ == "__main__":
    main()
