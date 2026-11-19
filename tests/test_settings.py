import json
import os
import sys
import tempfile
import unittest
from unittest import mock

from storyboard_viewer import settings as cfg
from storyboard_viewer.settings import Settings


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "sub", "settings.json")

    def test_defaults(self):
        s = Settings()
        self.assertEqual((s.theme, s.appearance, s.accent), ("bigsur", "light", "blue"))
        self.assertIsNone(s.chrome)
        self.assertFalse(s.dark)

    def test_language_defaults_to_auto_and_is_validated(self):
        self.assertEqual(Settings().language, "auto")
        self.assertEqual(Settings(language="pl").validated().language, "pl")
        self.assertEqual(Settings(language="klingon").validated().language, "auto")

    def test_language_roundtrip(self):
        cfg.save(Settings(language="de"), self.path)
        self.assertEqual(cfg.load(self.path).language, "de")

    def test_saved_theme_that_no_longer_exists_falls_back(self):
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w") as f:
            json.dump({"theme": "goldengate", "appearance": "dark"}, f)
        loaded = cfg.load(self.path)
        self.assertEqual((loaded.theme, loaded.appearance), ("bigsur", "dark"))

    def test_chrome_resolution(self):
        self.assertTrue(Settings().resolved_chrome(True))
        self.assertFalse(Settings().resolved_chrome(False))
        self.assertFalse(Settings(chrome=False).resolved_chrome(True))
        self.assertTrue(Settings(chrome=True).resolved_chrome(False))

    def test_save_and_load_roundtrip(self):
        s = Settings(theme="tiger", appearance="dark", accent="graphite", chrome=False, zoom=1.5,
                     show_connections=False)
        saved = cfg.save(s, self.path)
        self.assertEqual(saved, self.path)
        self.assertEqual(cfg.load(self.path), s)
        self.assertFalse(os.path.exists(self.path + ".tmp"))

    def test_missing_or_corrupt_file_gives_defaults(self):
        self.assertEqual(cfg.load(self.path), Settings())
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w") as f:
            f.write("{nie json")
        self.assertEqual(cfg.load(self.path), Settings())
        with open(self.path, "w") as f:
            f.write("[1, 2]")
        self.assertEqual(cfg.load(self.path), Settings())

    def test_invalid_values_are_reset_and_unknown_keys_ignored(self):
        os.makedirs(os.path.dirname(self.path))
        with open(self.path, "w") as f:
            json.dump({"theme": "win95", "appearance": "sepia", "accent": "neon", "chrome": "tak",
                       "zoom": "duzo", "przyszla_opcja": 1, "show_connections": 0}, f)
        s = cfg.load(self.path)
        self.assertEqual((s.theme, s.appearance, s.accent, s.chrome, s.zoom), ("bigsur", "light", "blue", None, 1.0))
        self.assertFalse(s.show_connections)

    def test_zoom_is_clamped(self):
        self.assertEqual(Settings(zoom=99).validated().zoom, 4.0)
        self.assertEqual(Settings(zoom=0).validated().zoom, 0.25)

    def test_default_path_follows_xdg(self):
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": "/x/cfg"}):
            self.assertEqual(cfg.default_path(), os.path.join("/x/cfg", "storyboard-viewer", "settings.json"))

    def test_default_path_per_platform(self):
        tail = os.path.join("storyboard-viewer", "settings.json")
        env = {"XDG_CONFIG_HOME": "", "APPDATA": "/win/appdata"}
        with mock.patch.dict(os.environ, env), mock.patch.object(sys, "platform", "linux"):
            self.assertTrue(cfg.default_path().endswith(os.path.join(".config", tail)))
        with mock.patch.dict(os.environ, env), mock.patch.object(sys, "platform", "darwin"):
            self.assertTrue(cfg.default_path().endswith(os.path.join("Library", "Application Support", tail)))
        with mock.patch.dict(os.environ, env), mock.patch.object(sys, "platform", "win32"):
            self.assertEqual(cfg.default_path(), os.path.join("/win/appdata", tail))

    def test_save_validates_before_writing(self):
        cfg.save(Settings(theme="nieznany"), self.path)
        with open(self.path) as f:
            self.assertEqual(json.load(f)["theme"], "bigsur")


if __name__ == "__main__":
    unittest.main()
