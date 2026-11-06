"""Shared constants and helpers for the tests."""
import os
import unittest

from storyboard_viewer import i18n

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT = os.path.join(ROOT, "examples", "MacApp")
MAC = os.path.join(PROJECT, "MacApp", "Base.lproj", "Main.storyboard")
IOS = os.path.join(ROOT, "tests", "fixtures", "ios.storyboard")

needs_pil = unittest.skipUnless(Image is not None, "requires Pillow")

# the tests assume the default (English) interface language
i18n.set_language("en")


def english(testcase):
    """Make sure a test case starts and ends with English texts (the language is process-wide state)."""
    i18n.set_language("en")
    testcase.addCleanup(i18n.set_language, "en")


def make_png(path, color=(255, 0, 0, 255), size=(8, 8)):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGBA", size, color).save(path)
