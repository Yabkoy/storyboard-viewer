import os
import subprocess
import sys
import unittest

from support import MAC, ROOT

PKG = os.path.join(ROOT, "src", "storyboard_viewer")


def run(args, cwd=None, pythonpath=True):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    if pythonpath:
        env["PYTHONPATH"] = os.path.join(ROOT, "src")
    return subprocess.run([sys.executable] + args, capture_output=True, text=True, env=env, cwd=cwd)


class EntryPointTests(unittest.TestCase):
    def check(self, p):
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("segue/show", p.stdout)

    def test_dash_m_with_pythonpath(self):
        self.check(run(["-m", "storyboard_viewer", "--dump", MAC]))

    def test_dash_m_from_src_directory(self):
        self.check(run(["-m", "storyboard_viewer", "--dump", MAC], cwd=os.path.join(ROOT, "src"), pythonpath=False))

    def test_package_directory_as_script(self):
        self.check(run([PKG, "--dump", MAC], pythonpath=False))

    def test_main_file_as_script(self):
        self.check(run([os.path.join(PKG, "__main__.py"), "--dump", MAC], pythonpath=False))


if __name__ == "__main__":
    unittest.main()
