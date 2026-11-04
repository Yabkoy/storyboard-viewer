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
            self.assertEqual(Image.open(png).size, (820, 548))
            run("--png", png, MAC, "--scene", "1", "--no-chrome")
            self.assertEqual(Image.open(png).size, (820, 520))

    @needs_pil
    def test_png_errors(self):
        with tempfile.TemporaryDirectory() as t:
            png = os.path.join(t, "o.png")
            with self.assertRaises(SystemExit):
                run("--png", png)                      # brak pliku
            with self.assertRaises(SystemExit):
                run("--png", png, MAC, "--scene", "9")  # nie ma takiej sceny

    def test_module_entry_point(self):
        env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
        p = subprocess.run([sys.executable, "-m", "storyboard_viewer", "--dump", MAC],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("segue/show", p.stdout)


if __name__ == "__main__":
    unittest.main()
