import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest

from storyboard_viewer import __version__, i18n
from storyboard_viewer.cli import main
from support import MAC, ROOT, english, needs_pil


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        english(self)

    def test_dump(self):
        code, out = run("--dump", MAC)
        self.assertEqual(code, 0)
        self.assertIn("loginTapped:", out)

    def test_dump_requires_file(self):
        with self.assertRaises(SystemExit):
            run("--dump")

    def test_version(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as cm:
            main(["--version"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn(__version__, out.getvalue())

    @needs_pil
    def test_png_export(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            png = os.path.join(t, "o.png")
            code, out = run("--png", png, MAC, "--scene", "1", "--dark")
            self.assertEqual(code, 0)
            self.assertIn("saved", out)
            with Image.open(png) as im:
                self.assertEqual(im.size, (820, 548))
            run("--png", png, MAC, "--scene", "1", "--no-chrome")
            with Image.open(png) as im:
                self.assertEqual(im.size, (820, 520))

    @needs_pil
    def test_png_errors(self):
        with tempfile.TemporaryDirectory() as t:
            png = os.path.join(t, "o.png")
            with self.assertRaises(SystemExit):
                run("--png", png)                      # no file given
            with self.assertRaises(SystemExit):
                run("--png", png, MAC, "--scene", "9")  # no such scene

    def test_list_themes(self):
        code, out = run("--list-themes")
        self.assertEqual(code, 0)
        for tid in ("tiger", "leopard", "lion", "yosemite", "bigsur", "tahoe"):
            self.assertIn(tid, out)
        self.assertNotIn("goldengate", out)
        self.assertIn("Liquid Glass", out)

    @needs_pil
    def test_theme_appearance_and_accent_flags(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            sizes = {}
            for theme in ("tiger", "tahoe"):
                png = os.path.join(t, theme + ".png")
                run("--png", png, MAC, "--scene", "1", "--theme", theme, "--appearance", "dark", "--accent", "green")
                with Image.open(png) as im:
                    sizes[theme] = im.size
            self.assertEqual(sizes["tiger"][1], 460 + 22 + 60)
            self.assertEqual(sizes["tahoe"][1], 460 + 34 + 60)
            a, b = os.path.join(t, "a.png"), os.path.join(t, "b.png")
            run("--png", a, MAC, "--scene", "1", "--dark")
            run("--png", b, MAC, "--scene", "1", "--appearance", "dark")
            with open(a, "rb") as fa, open(b, "rb") as fb:
                self.assertEqual(fa.read(), fb.read())      # --dark == --appearance dark

    @needs_pil
    def test_unknown_theme_is_an_error(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(SystemExit) as cm:
                run("--png", os.path.join(t, "o.png"), MAC, "--theme", "windows95")
            self.assertIn("windows95", str(cm.exception))

    def test_invalid_accent_is_rejected_by_argparse(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["--png", "x.png", MAC, "--accent", "neon"])

    def test_removed_theme_is_rejected(self):
        with self.assertRaises(SystemExit) as cm:
            run("--png", "x.png", MAC, "--theme", "goldengate")
        self.assertIn("goldengate", str(cm.exception))

    def test_dump_shows_source_file_and_line(self):
        code, out = run("--dump", MAC)
        swift = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(MAC))), "MacApp", "MainViewController.swift")
        with open(swift, encoding="utf-8") as f:
            lines = f.read().splitlines()
        outlet = next(i for i, l in enumerate(lines, 1) if "@IBOutlet weak var loginField" in l)
        action = next(i for i, l in enumerate(lines, 1) if "func loginTapped" in l)
        self.assertIn("outlet loginField -> textField \"jdoe\"  [MainViewController.swift:%d]" % outlet, out)
        self.assertIn("loginTapped:  [MainViewController.swift:%d]" % action, out)

    def test_project_option_points_to_another_folder(self):
        with tempfile.TemporaryDirectory() as t:
            code, out = run("--dump", MAC, "--project", t)          # an empty folder: nothing to link
            self.assertNotIn("MainViewController.swift", out)

    def test_project_option_accepts_an_xcodeproj_bundle(self):
        bundle = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(MAC))), "MacApp.xcodeproj")
        _, out = run("--dump", MAC, "--project", bundle)
        self.assertIn("[MainViewController.swift:", out)
        self.assertIn("[AppDelegate.swift:", out)                    # the whole project folder was indexed

    def test_language_option_translates_output(self):
        _, out = run("--list-themes", "--lang", "pl")
        self.assertIn("Zaokrąglone kontrolki", out)
        _, out = run("--dump", MAC, "--lang", "de")
        self.assertIn("Szene:", out)
        i18n.set_language("en")
        _, out = run("--dump", MAC, "--lang", "en")
        self.assertIn("Scene:", out)

    def test_help_is_translated(self):
        for lang, word in (("en", "Preview"), ("pl", "Podgląd"), ("de", "Vorschau"), ("es", "Vista previa"), ("fr", "Aperçu")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                main(["--help", "--lang", lang])
            self.assertIn(word, out.getvalue(), lang)

    def test_error_messages_are_translated(self):
        with self.assertRaises(SystemExit) as cm:
            run("--dump", "--lang", "pl")
        self.assertIn("Podaj plik", str(cm.exception))

    def test_dump_lists_menu_items_with_shortcuts_and_sources(self):
        _, out = run("--dump", MAC)
        self.assertIn('menuItem "Quit My App" [Cmd+Q]', out)
        self.assertIn("menuItem (separator)", out)
        self.assertIn("terminate:", out)
        delegate = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(MAC))), "MacApp", "AppDelegate.swift")
        with open(delegate, encoding="utf-8") as f:
            line = next(i for i, l in enumerate(f.read().splitlines(), 1) if "func showPreferences" in l)
        self.assertIn("showPreferences:  [AppDelegate.swift:%d]" % line, out)

    @needs_pil
    def test_menu_scene_png_and_open_menu(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            files = {}
            for name, extra in (("default", []), ("file", ["--open-menu", "File"]), ("nested", ["--open-menu", "svg"])):
                png = os.path.join(t, name + ".png")
                code, out = run("--png", png, MAC, "--scene", "3", *extra)
                self.assertEqual(code, 0)
                with open(png, "rb") as f:
                    files[name] = f.read()
            self.assertEqual(len(set(files.values())), 3)           # a different menu is open every time
            with Image.open(os.path.join(t, "default.png")) as im:
                self.assertGreaterEqual(im.width, 640 + 60)

    @needs_pil
    def test_open_menu_with_unknown_name_is_an_error(self):
        with tempfile.TemporaryDirectory() as t, self.assertRaises(SystemExit) as cm:
            run("--png", os.path.join(t, "o.png"), MAC, "--scene", "3", "--open-menu", "Nope")
        self.assertIn("Nope", str(cm.exception))

    @needs_pil
    def test_main_menu_xib_png(self):
        xib = os.path.join(os.path.dirname(MAC), "MainMenu.xib")
        with tempfile.TemporaryDirectory() as t:
            code, _ = run("--png", os.path.join(t, "m.png"), xib, "--theme", "tiger", "--open-menu", "Edit")
            self.assertEqual(code, 0)

    def test_xib_dump(self):
        xib = os.path.join(os.path.dirname(MAC), "PreferencesWindow.xib")
        code, out = run("--dump", xib)
        self.assertEqual(code, 0)
        self.assertIn("XIB: PreferencesWindow.xib", out)
        self.assertIn("languageChanged:", out)

    @needs_pil
    def test_xib_png(self):
        from PIL import Image
        xib = os.path.join(os.path.dirname(MAC), "PreferencesWindow.xib")
        with tempfile.TemporaryDirectory() as t:
            png = os.path.join(t, "x.png")
            code, _ = run("--png", png, xib, "--theme", "tahoe")
            self.assertEqual(code, 0)
            with Image.open(png) as im:
                self.assertEqual(im.size, (420 + 60, 230 + 34 + 60))

    def test_module_entry_point(self):
        env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
        p = subprocess.run([sys.executable, "-m", "storyboard_viewer", "--dump", MAC],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("segue/show", p.stdout)


if __name__ == "__main__":
    unittest.main()
