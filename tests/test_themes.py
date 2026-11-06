import unittest

from storyboard_viewer.style import Pal, hexrgb, mix
from storyboard_viewer.themes import ACCENTS, DEFAULT_THEME, THEMES, Theme, get_theme, theme_ids

EXPECTED = ["tiger", "leopard", "lion", "yosemite", "bigsur", "tahoe"]


class ThemeCatalogTests(unittest.TestCase):
    def test_order_runs_from_tiger_to_tahoe(self):
        self.assertEqual(theme_ids(), EXPECTED)
        self.assertEqual(len(set(theme_ids())), len(THEMES))

    def test_default_theme_exists(self):
        self.assertEqual(DEFAULT_THEME, "bigsur")
        self.assertEqual(get_theme().id, "bigsur")
        self.assertEqual(get_theme(None).id, "bigsur")

    def test_removed_theme_is_gone(self):
        self.assertNotIn("goldengate", theme_ids())
        with self.assertRaises(ValueError):
            get_theme("goldengate")

    def test_get_theme_accepts_instance_and_rejects_unknown(self):
        th = get_theme("tiger")
        self.assertIs(get_theme(th), th)
        with self.assertRaises(ValueError) as cm:
            get_theme("windows95")
        self.assertIn("tahoe", str(cm.exception))

    def test_metadata_is_complete(self):
        for t in THEMES:
            self.assertIsInstance(t, Theme)
            self.assertTrue(t.name and t.os and t.desc, t.id)
            self.assertIn(t.family, ("aqua", "lion", "flat", "modern", "glass"))
            self.assertIn(t.btn_style, ("gel", "grad", "flat", "modern", "glass"))
            self.assertIn(t.traffic, ("gel", "flat", "modern"))
            self.assertIn(t.check, ("classic", "accent"))
            self.assertIn(t.slider, ("groove", "fill", "glass"))
            self.assertIn(t.progress, ("aqua", "thin", "glass"))
            self.assertEqual(len(t.blue), 2)

    def test_historical_traits(self):
        tiger, leopard = get_theme("tiger"), get_theme("leopard")
        self.assertTrue(tiger.pinstripe)
        self.assertFalse(leopard.pinstripe)
        self.assertIsNone(tiger.btn_radius)                       # kapsulowe przyciski Aqua
        self.assertEqual(get_theme("bigsur").title_h, 28)
        self.assertGreater(get_theme("tahoe").win_radius, get_theme("bigsur").win_radius)    # Liquid Glass: rounder windows
        self.assertGreater(get_theme("tahoe").ctrl_h, get_theme("bigsur").ctrl_h)             # ... and taller controls
        self.assertEqual(get_theme("yosemite").traffic, "flat")


class PaletteTests(unittest.TestCase):
    def test_every_theme_has_light_and_dark_palette(self):
        for t in THEMES:
            light, dark = Pal(False, t), Pal(True, t)
            self.assertGreater(sum(light.win[:3]), sum(dark.win[:3]) + 150, t.id)
            self.assertGreater(sum(dark.text[:3]), sum(light.text[:3]), t.id)

    def test_themes_differ_from_each_other(self):
        wins = {t.id: Pal(False, t).win for t in THEMES}
        self.assertNotEqual(wins["tiger"], wins["bigsur"])
        self.assertNotEqual(Pal(False, "tiger").title_bot, Pal(False, "tahoe").title_bot)

    def test_default_pal_matches_bigsur(self):
        self.assertEqual(Pal(False).win, Pal(False, "bigsur").win)
        self.assertEqual(Pal(True).win, hexrgb("#323232"))

    def test_tiger_has_blue_alternate_rows_and_pinstripe(self):
        p = Pal(False, "tiger")
        self.assertGreater(p.alt[2], p.alt[0])
        self.assertGreater(p.pin[3], 0)
        self.assertEqual(Pal(False, "bigsur").pin[3], 0)

    def test_accent_colors(self):
        for name in ACCENTS:
            p = Pal(False, "bigsur", name)
            self.assertEqual(p.accent, hexrgb(ACCENTS[name][0]))
            self.assertEqual(Pal(True, "bigsur", name).accent, hexrgb(ACCENTS[name][1]))
            self.assertGreaterEqual(sum(p.accent_top[:3]), sum(p.accent[:3]))
        # "blue" depends on the theme, the other accents do not
        self.assertNotEqual(Pal(False, "tiger", "blue").accent, Pal(False, "bigsur", "blue").accent)
        self.assertEqual(Pal(False, "tiger", "red").accent, Pal(False, "tahoe", "red").accent)

    def test_unknown_accent_falls_back_to_blue(self):
        self.assertEqual(Pal(False, "bigsur", "neon").accent, Pal(False, "bigsur", "blue").accent)
        self.assertEqual(Pal(False, "bigsur", "neon").accent_name, "blue")

    def test_mix(self):
        self.assertEqual(mix((0, 0, 0, 255), (100, 200, 50, 255), 0.5), (50, 100, 25, 255))
        self.assertEqual(mix((10, 10, 10, 77), (20, 20, 20, 255), 0), (10, 10, 10, 77))


if __name__ == "__main__":
    unittest.main()
