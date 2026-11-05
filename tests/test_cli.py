import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest

from storyboard_viewer import __version__
from storyboard_viewer.cli import main
from support import MAC, ROOT, needs_pil


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = main(list(argv))
    return code, out.getvalue()


class CliTests(unittest.TestCase):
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
            self.assertIn("zapisano", out)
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
                run("--png", png)                      # brak pliku
            with self.assertRaises(SystemExit):
                run("--png", png, MAC, "--scene", "9")  # nie ma takiej sceny

    def test_list_themes(self):
        code, out = run("--list-themes")
        self.assertEqual(code, 0)
        for tid in ("tiger", "leopard", "lion", "yosemite", "bigsur", "tahoe", "goldengate"):
            self.assertIn(tid, out)
        self.assertIn("Golden Gate", out)

    @needs_pil
    def test_theme_appearance_and_accent_flags(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            sizes = {}
            for theme in ("tiger", "goldengate"):
                png = os.path.join(t, theme + ".png")
                run("--png", png, MAC, "--scene", "1", "--theme", theme, "--appearance", "dark", "--accent", "green")
                with Image.open(png) as im:
                    sizes[theme] = im.size
            self.assertEqual(sizes["tiger"][1], 460 + 22 + 60)
            self.assertEqual(sizes["goldengate"][1], 460 + 32 + 60)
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
