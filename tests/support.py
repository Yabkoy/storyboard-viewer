"""Wspolne stale i pomocnicze funkcje testow."""
import os
import unittest

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = os.path.join(ROOT, "examples", "MacApp")
MAC = os.path.join(PROJECT, "MacApp", "Base.lproj", "Main.storyboard")
IOS = os.path.join(ROOT, "tests", "fixtures", "ios.storyboard")

needs_pil = unittest.skipUnless(Image is not None, "wymaga Pillow")


def make_png(path, color=(255, 0, 0, 255), size=(8, 8)):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGBA", size, color).save(path)
