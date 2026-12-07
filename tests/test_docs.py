"""Guards for the documentation and for the 'English first' rule of the code base."""
import ntpath
import os
import posixpath
import re
import unittest

from storyboard_viewer import fonts, osutil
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

    def test_projects_and_tabs_are_documented_in_both_readmes(self):
        for name, heading in (("README.md", "## Projects and tabs"), ("README.pl.md", "## Projekty i zakładki")):
            text = read(name)
            self.assertIn(heading, text, name)
            for word in (".xcodeproj", ".storyboard", ".xib", "Ctrl+W", "Ctrl+Tab", "Ctrl+Shift+O"):
                self.assertIn(word, text, (name, word))

    def test_background_indexing_and_source_diagnostics_are_documented(self):
        for name in ("README.md", "README.pl.md"):
            text = read(name)
            self.assertIn("Indexing" if name == "README.md" else "Indeksowanie", text, name)
            self.assertIn("NSResponder", text, name)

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


def slug(heading):
    """GitHub's anchor for a heading: lower case, punctuation removed, spaces become hyphens."""
    text = re.sub(r"[^\w\s-]", "", heading.strip().lower())
    return re.sub(r"\s", "-", text)


class InstallGuideTests(unittest.TestCase):
    GUIDES = ("docs/INSTALL.md", "docs/INSTALL.pl.md")

    def test_both_guides_exist_and_are_linked_from_the_readmes(self):
        for path in self.GUIDES:
            self.assertTrue(os.path.exists(os.path.join(ROOT, path)), path)
        self.assertIn("docs/INSTALL.md", read("README.md"))
        self.assertIn("docs/INSTALL.pl.md", read("README.pl.md"))
        self.assertIn("INSTALL.pl.md", read("docs", "INSTALL.md"))
        self.assertIn("INSTALL.md", read("docs", "INSTALL.pl.md"))

    def test_language_of_the_guides(self):
        self.assertIsNone(POLISH.search(read("docs", "INSTALL.md")))
        self.assertIsNotNone(POLISH.search(read("docs", "INSTALL.pl.md")))

    def test_every_platform_has_its_own_section(self):
        for path in self.GUIDES:
            headings = re.findall(r"^## (.+)$", read(*path.split("/")), re.M)
            for system in ("Windows", "Linux", "macOS"):
                self.assertIn(system, headings, (path, system))

    def test_key_commands_are_in_both_guides(self):
        for path in self.GUIDES:
            text = read(*path.split("/"))
            for command in ("py -m pip install pillow", "scripts\\run.bat", "./scripts/run.sh", "brew install python python-tk",
                            "sudo apt install python3 python3-tk", "python3 src/storyboard_viewer", "py src\\storyboard_viewer",
                            "PYTHONPATH", "--version", "--list-themes", "--dump"):
                self.assertIn(command, text, (path, command))

    def test_in_page_links_point_at_existing_headings(self):
        for path in self.GUIDES:
            text = read(*path.split("/"))
            anchors = {slug(h) for h in re.findall(r"^#{1,6} (.+)$", text, re.M)}
            for fragment in re.findall(r"\]\(#([^)]+)\)", text):
                self.assertIn(fragment, anchors, (path, fragment))

    def test_relative_links_resolve(self):
        for path in self.GUIDES:
            base = os.path.dirname(os.path.join(ROOT, *path.split("/")))
            for target in re.findall(r"\]\((?!https?:|#)([^)#]+)", read(*path.split("/"))):
                self.assertTrue(os.path.exists(os.path.normpath(os.path.join(base, target))), (path, target))

    def test_documented_settings_locations_match_the_code(self):
        win = ntpath.join(osutil.config_dir("win32", {"APPDATA": "%APPDATA%"}, "~"), "storyboard-viewer", "settings.json")
        mac = posixpath.join(osutil.config_dir("darwin", {}, "~"), "storyboard-viewer", "settings.json")
        linux = posixpath.join(osutil.config_dir("linux", {}, "~"), "storyboard-viewer", "settings.json")
        for name in list(self.GUIDES) + ["README.md", "README.pl.md"]:
            text = read(*name.split("/"))
            for expected in (win, mac, linux):
                self.assertIn(expected, text, (name, expected))

    def test_documented_environment_variables_exist(self):
        for path in self.GUIDES:
            text = read(*path.split("/"))
            for var in (fonts.CUSTOM_FONT_ENV, fonts.CUSTOM_BOLD_ENV, "XDG_CONFIG_HOME", "LC_ALL", "PYTHONPATH", "PYTHON"):
                self.assertIn(var, text, (path, var))

    def test_start_scripts_are_documented_and_exist(self):
        for script in ("scripts/run.sh", "scripts/run.bat"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, script)), script)
        for name in ("README.md", "README.pl.md"):
            text = read(name)
            self.assertIn("scripts/run.sh", text)
            self.assertIn("scripts\\run.bat", text)

    def test_troubleshooting_covers_the_known_errors(self):
        for path in self.GUIDES:
            text = read(*path.split("/"))
            for symptom in ("No module named storyboard_viewer", "attempted relative import", "No module named 'tkinter'",
                            "No module named 'PIL'", "externally-managed-environment"):
                self.assertIn(symptom, text, (path, symptom))

    def test_documented_commands_use_real_cli_options(self):
        from storyboard_viewer.cli import build_parser
        help_text = build_parser().format_help()
        ours = ("storyboard-viewer", "storyboard_viewer", "run.sh", "run.bat")
        for path in self.GUIDES:
            for line in read(*path.split("/")).splitlines():
                if not any(word in line for word in ours):
                    continue                                  # other tools (wsl --install, pip --user ...) are not ours
                for option in re.findall(r" (--[a-z][a-z-]+)", line):
                    self.assertIn(option, help_text, (path, option))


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
        # the tests may contain Polish *expected translations* and one non-ASCII sample for the console test
        allowed = {"tests/test_cli.py", "tests/test_gui_smoke.py", "tests/test_i18n.py", "tests/test_model.py",
                   "tests/test_platform.py"}
        bad = [o for o in offenders if o.split(":")[0] not in allowed]
        self.assertEqual(bad, [])

    def test_locales_only_in_locales_dir(self):
        locales = os.listdir(os.path.join(ROOT, "src", "storyboard_viewer", "locales"))
        for code in LANGUAGES:
            self.assertIn(code + ".py", locales)


if __name__ == "__main__":
    unittest.main()
