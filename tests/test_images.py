import os
import tempfile
import unittest

from storyboard_viewer.images import ImageIndex
from support import make_png, needs_pil


@needs_pil
class ImageIndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        a = os.path.join(self.root, "Assets.xcassets")
        make_png(os.path.join(a, "logo.imageset", "logo.png"), (1, 1, 1, 255))
        make_png(os.path.join(a, "logo.imageset", "logo@2x.png"), (2, 2, 2, 255), (16, 16))
        make_png(os.path.join(a, "logo.imageset", "logo@3x.png"), (3, 3, 3, 255), (24, 24))
        make_png(os.path.join(a, "logo.imageset", "logo-dark@2x.png"), (9, 9, 9, 255))
        make_png(os.path.join(a, "AppIcon.appiconset", "icon.png"))
        make_png(os.path.join(self.root, "loose.png"), (7, 7, 7, 255))
        make_png(os.path.join(self.root, ".git", "hidden.png"))
        make_png(os.path.join(self.root, "Pods", "lib", "pod.png"))
        self.idx = ImageIndex()
        self.idx.scan(self.root)

    def test_prefers_2x_and_skips_dark_variants(self):
        self.assertTrue(self.idx.path("logo").endswith("logo@2x.png"))
        img, scale = self.idx.load("logo")
        self.assertEqual(scale, 2)
        self.assertEqual(img.size, (16, 16))
        self.assertEqual(img.getpixel((0, 0))[:3], (2, 2, 2))

    def test_lookup_is_case_insensitive_and_accepts_extension(self):
        self.assertIsNotNone(self.idx.load("LOOSE"))
        self.assertIsNotNone(self.idx.load("loose.png"))

    def test_ignored_directories(self):
        for name in ("hidden", "pod", "icon"):
            self.assertIsNone(self.idx.path(name), name)

    def test_missing_and_empty_names(self):
        self.assertIsNone(self.idx.load("nie-ma"))
        self.assertIsNone(self.idx.load(None))
        self.assertIsNone(self.idx.path(""))

    def test_load_is_cached(self):
        self.assertIs(self.idx.load("logo"), self.idx.load("logo"))

    def test_broken_file_gives_none(self):
        with open(os.path.join(self.root, "broken.png"), "wb") as f:
            f.write(b"to nie jest png")
        self.idx.scan(self.root)
        self.assertIsNone(self.idx.load("broken"))


class GuessRootTests(unittest.TestCase):
    def test_finds_project_directory(self):
        with tempfile.TemporaryDirectory() as t:
            lproj = os.path.join(t, "Proj", "App", "Base.lproj")
            os.makedirs(lproj)
            os.makedirs(os.path.join(t, "Proj", "Proj.xcodeproj"))
            sb = os.path.join(lproj, "Main.storyboard")
            self.assertEqual(ImageIndex.guess_root(sb), os.path.join(t, "Proj"))

    def test_without_project_uses_storyboard_directory(self):
        with tempfile.TemporaryDirectory() as t:
            sb = os.path.join(t, "Main.storyboard")
            self.assertEqual(ImageIndex.guess_root(sb), os.path.abspath(t))

    def test_lproj_is_skipped(self):
        with tempfile.TemporaryDirectory() as t:
            lproj = os.path.join(t, "Base.lproj")
            os.makedirs(lproj)
            self.assertEqual(ImageIndex.guess_root(os.path.join(lproj, "Main.storyboard")), os.path.abspath(t))


if __name__ == "__main__":
    unittest.main()
