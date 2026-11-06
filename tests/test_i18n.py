import string
import unittest

from storyboard_viewer import i18n
from storyboard_viewer.i18n import DEFAULT_LANGUAGE, LANGUAGES, catalog, detect_language, resolve, set_language, t
from storyboard_viewer.themes import ACCENTS, theme_ids
from support import english


def fields(text):
    return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)


class CatalogTests(unittest.TestCase):
    def test_english_is_the_default_language(self):
        self.assertEqual(DEFAULT_LANGUAGE, "en")
        self.assertEqual(list(LANGUAGES)[0], "en")

    def test_supported_languages(self):
        self.assertEqual(set(LANGUAGES), {"en", "pl", "de", "es", "fr"})

    def test_every_catalog_has_exactly_the_english_keys(self):
        reference = set(catalog("en"))
        for code in LANGUAGES:
            with self.subTest(language=code):
                self.assertEqual(set(catalog(code)), reference)

    def test_placeholders_match_the_english_ones(self):
        en = catalog("en")
        for code in LANGUAGES:
            for key, text in catalog(code).items():
                with self.subTest(language=code, key=key):
                    self.assertEqual(fields(text), fields(en[key]))

    def test_no_empty_translations(self):
        for code in LANGUAGES:
            for key, text in catalog(code).items():
                self.assertTrue(text.strip(), (code, key))

    def test_every_theme_and_accent_is_described_in_every_language(self):
        for code in LANGUAGES:
            c = catalog(code)
            for tid in theme_ids():
                self.assertIn("theme.%s.desc" % tid, c, code)
            for accent in ACCENTS:
                self.assertIn("accent.%s" % accent, c, code)

    def test_translations_really_differ(self):
        for code in ("pl", "de", "es", "fr"):
            self.assertNotEqual(catalog(code)["settings.title"], catalog("en")["settings.title"], code)

    def test_unsupported_language_raises(self):
        with self.assertRaises(ValueError):
            catalog("tlh")


class TranslateTests(unittest.TestCase):
    def setUp(self):
        english(self)

    def test_translate_and_format(self):
        self.assertEqual(t("toolbar.open"), "Open…")
        self.assertEqual(t("src.header", path="a.swift", line=3), "a.swift  ·  line 3")
        set_language("pl")
        self.assertEqual(t("toolbar.open"), "Otwórz…")
        self.assertEqual(t("src.header", path="a.swift", line=3), "a.swift  ·  linia 3")
        set_language("de")
        self.assertEqual(t("col.file"), "Datei")

    def test_unknown_key_returns_the_key(self):
        self.assertEqual(t("no.such.key"), "no.such.key")

    def test_missing_key_falls_back_to_english(self):
        original = i18n.catalog("pl").pop("toolbar.open")
        self.addCleanup(i18n.catalog("pl").__setitem__, "toolbar.open", original)
        set_language("pl")
        self.assertEqual(t("toolbar.open"), "Open…")

    def test_set_language_returns_resolved_code(self):
        self.assertEqual(set_language("fr"), "fr")
        self.assertEqual(i18n.current_language(), "fr")
        self.assertEqual(set_language("klingon"), "en")

    def test_language_choices_start_with_auto(self):
        choices = i18n.language_choices()
        self.assertEqual(choices[0][0], "auto")
        self.assertEqual([c for c, _ in choices[1:]], list(LANGUAGES))
        self.assertEqual(dict(choices)["pl"], "Polski")


class DetectTests(unittest.TestCase):
    def test_detect_from_environment(self):
        self.assertEqual(detect_language({"LANG": "pl_PL.UTF-8"}), "pl")
        self.assertEqual(detect_language({"LC_ALL": "de_DE@euro"}), "de")
        self.assertEqual(detect_language({"LANGUAGE": "xx:fr:en"}), "fr")
        self.assertEqual(detect_language({"LANG": "ES_es.utf8"}), "es")

    def test_lc_all_wins_over_lang(self):
        self.assertEqual(detect_language({"LC_ALL": "fr_FR.UTF-8", "LANG": "pl_PL.UTF-8"}), "fr")

    def test_unknown_or_missing_falls_back_to_english(self):
        self.assertEqual(detect_language({"LANG": "ja_JP.UTF-8"}), "en")
        self.assertEqual(detect_language({"LANG": "C"}), "en")
        self.assertEqual(detect_language({}), "en")

    def test_resolve(self):
        self.assertEqual(resolve("pl"), "pl")
        self.assertEqual(resolve("tlh"), "en")
        self.assertIn(resolve("auto"), LANGUAGES)
        self.assertIn(resolve(None), LANGUAGES)


if __name__ == "__main__":
    unittest.main()
