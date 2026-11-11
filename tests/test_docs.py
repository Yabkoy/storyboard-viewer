"""Guards for the documentation and for the 'English first' rule of the code base."""
import os
import re
import unittest

from storyboard_viewer.i18n import LANGUAGES
from storyboard_viewer.themes import ACCENTS, theme_ids
from support import ROOT

POLISH = re.compile("[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class ReadmeTests(unittest.TestCase):
    def test_main_readme_is_english_and_complete(self):
        text = read("README.md")
        self.assertIn("## Installation", text)
        self.assertIn("## Usage", text)
        self.assertIn("### Source linking", text)
        self.assertIn("## How it works", text)
        self.assertIsNone(POLISH.search(text), POLISH.search(text))

    def test_every_theme_language_and_accent_is_documented(self):
        for name in ("README.md", "README.pl.md"):
            text = read(name)
            for tid in theme_ids():
                self.assertIn("`%s`" % tid, text, (name, tid))
            for accent in ACCENTS:
                self.assertIn(accent, text, (name, accent))
        english = read("README.md")
        for lang in LANGUAGES.values():
            self.assertIn(lang, english, lang)

    def test_removed_theme_is_not_advertised(self):
        for name in ("README.md", "README.pl.md"):
            self.assertNotIn("goldengate", read(name).lower())

    def test_polish_readme_exists_and_is_linked(self):
        self.assertIn("README.pl.md", read("README.md"))
        self.assertIn("README.md", read("README.pl.md"))
        self.assertIsNotNone(POLISH.search(read("README.pl.md")))

    def test_linked_images_exist(self):
        for name in ("README.md", "README.pl.md"):
            for path in re.findall(r'(?:src="|\()(docs/[^")]+\.png)', read(name)):
                self.assertTrue(os.path.exists(os.path.join(ROOT, path)), (name, path))

    def test_every_theme_has_screenshots(self):
        for tid in theme_ids():
            for mode in ("light", "dark"):
                self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", "themes", "%s-%s.png" % (tid, mode))), (tid, mode))

    def test_every_theme_has_a_menu_screenshot(self):
        for tid in theme_ids():
            self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", "menus", "%s-light.png" % tid)), tid)
        for name in ("bigsur-cascade.png", "tahoe-dark.png"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", "menus", name)), name)

    def test_menu_bar_is_documented_in_both_readmes(self):
        for name in ("README.md", "README.pl.md"):
            text = read(name)
            self.assertIn("--open-menu", text, name)
            self.assertIn("MainMenu.xib", text, name)

    def test_documented_options_exist_in_the_cli(self):
        from storyboard_viewer.cli import build_parser
        help_text = build_parser().format_help()
        for option in re.findall(r"^\| `(--[a-z-]+)", read("README.md"), re.M):
            self.assertIn(option, help_text, option)

    def test_changelog_mentions_the_current_version(self):
        from storyboard_viewer import __version__
        self.assertIn("## %s" % __version__, read("CHANGELOG.md"))
        self.assertIsNone(POLISH.search(read("CHANGELOG.md")))


class EnglishFirstTests(unittest.TestCase):
    def test_source_code_comments_and_strings_are_english(self):
        offenders = []
        for base in ("src", "tests", "tools"):
            for dp, _dns, fns in os.walk(os.path.join(ROOT, base)):
                if os.sep + "locales" in dp:
                    continue
                for fn in fns:
                    if not fn.endswith(".py"):
                        continue
                    path = os.path.join(dp, fn)
                    with open(path, encoding="utf-8") as f:
                        for i, line in enumerate(f, 1):
                            if POLISH.search(line) and "test_docs.py" not in path:
                                offenders.append("%s:%d" % (os.path.relpath(path, ROOT), i))
        # the tests may contain Polish *expected translations*, nothing else
        allowed = {"tests/test_cli.py", "tests/test_gui_smoke.py", "tests/test_i18n.py", "tests/test_model.py"}
        bad = [o for o in offenders if o.split(":")[0] not in allowed]
        self.assertEqual(bad, [])

    def test_locales_only_in_locales_dir(self):
        locales = os.listdir(os.path.join(ROOT, "src", "storyboard_viewer", "locales"))
        for code in LANGUAGES:
            self.assertIn(code + ".py", locales)


if __name__ == "__main__":
    unittest.main()
