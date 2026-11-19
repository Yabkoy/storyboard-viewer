"""Windows / macOS / Linux support: config folders, fonts, shortcuts, DPI, install hints and the start scripts."""
import contextlib
import io
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from storyboard_viewer import cli, fonts, osutil
from support import MAC, ROOT, english

SCRIPTS = os.path.join(ROOT, "scripts")


class PlatformNameTests(unittest.TestCase):
    def test_names(self):
        for raw, name in (("win32", "windows"), ("cygwin", "windows"), ("darwin", "macos"), ("linux", "linux"),
                          ("freebsd13", "linux"), ("linux2", "linux")):
            self.assertEqual(osutil.platform_name(raw), name, raw)

    def test_defaults_to_the_running_platform(self):
        with mock.patch.object(sys, "platform", "darwin"):
            self.assertEqual(osutil.platform_name(), "macos")


class ConfigDirTests(unittest.TestCase):
    def test_per_platform_defaults(self):
        self.assertEqual(osutil.config_dir("linux", {}, "/home/u"), "/home/u/.config")
        self.assertEqual(osutil.config_dir("darwin", {}, "/Users/u"), "/Users/u/Library/Application Support")
        self.assertEqual(osutil.config_dir("win32", {"APPDATA": "C:\\Users\\u\\AppData\\Roaming"}, "C:\\Users\\u"),
                         "C:\\Users\\u\\AppData\\Roaming")

    def test_windows_without_appdata(self):
        self.assertEqual(osutil.config_dir("win32", {}, "C:\\Users\\u"), "C:\\Users\\u\\AppData\\Roaming")

    def test_xdg_wins_everywhere(self):
        for platform in ("linux", "darwin", "win32"):
            self.assertEqual(osutil.config_dir(platform, {"XDG_CONFIG_HOME": "/cfg", "APPDATA": "x"}, "/h"), "/cfg")

    def test_empty_xdg_is_ignored(self):
        self.assertEqual(osutil.config_dir("linux", {"XDG_CONFIG_HOME": ""}, "/home/u"), "/home/u/.config")


class ModifierAndHintTests(unittest.TestCase):
    def test_modifier_key(self):
        self.assertEqual(osutil.modifier_key("darwin"), "Command")
        self.assertEqual(osutil.modifier_key("win32"), "Control")
        self.assertEqual(osutil.modifier_key("linux"), "Control")

    def test_tk_hint_key_follows_the_platform(self):
        self.assertEqual(osutil.tk_hint_key("win32"), "cli.err.no_tk_windows")
        self.assertEqual(osutil.tk_hint_key("darwin"), "cli.err.no_tk_macos")
        self.assertEqual(osutil.tk_hint_key("linux"), "cli.err.no_tk")


class HiDpiTests(unittest.TestCase):
    def test_only_windows_is_affected(self):
        self.assertFalse(osutil.enable_hidpi("linux"))
        self.assertFalse(osutil.enable_hidpi("darwin"))

    def test_windows_uses_shcore(self):
        fake = mock.MagicMock()
        with mock.patch.dict(sys.modules, {"ctypes": fake}):
            self.assertTrue(osutil.enable_hidpi("win32"))
        fake.windll.shcore.SetProcessDpiAwareness.assert_called_once_with(1)

    def test_windows_falls_back_to_user32(self):
        fake = mock.MagicMock()
        fake.windll.shcore.SetProcessDpiAwareness.side_effect = OSError
        with mock.patch.dict(sys.modules, {"ctypes": fake}):
            self.assertTrue(osutil.enable_hidpi("win32"))
        fake.windll.user32.SetProcessDPIAware.assert_called_once_with()

    def test_failure_is_not_fatal(self):
        fake = mock.MagicMock()
        fake.windll.shcore.SetProcessDpiAwareness.side_effect = OSError
        fake.windll.user32.SetProcessDPIAware.side_effect = OSError
        with mock.patch.dict(sys.modules, {"ctypes": fake}):
            self.assertFalse(osutil.enable_hidpi("win32"))


class FontTests(unittest.TestCase):
    def setUp(self):
        fonts.reset_font_cache()
        self.addCleanup(fonts.reset_font_cache)

    def test_windows_candidates(self):
        env = {"WINDIR": "C:\\Windows", "LOCALAPPDATA": "C:\\Users\\u\\AppData\\Local"}
        pairs = fonts.font_candidates("win32", env, "C:\\Users\\u")
        self.assertEqual(pairs[0][0], "C:\\Users\\u\\AppData\\Local\\Microsoft\\Windows\\Fonts\\Inter-Regular.ttf")
        self.assertIn(("C:\\Windows\\Fonts\\segoeui.ttf", "C:\\Windows\\Fonts\\segoeuib.ttf"), pairs)
        self.assertIn(("C:\\Windows\\Fonts\\arial.ttf", "C:\\Windows\\Fonts\\arialbd.ttf"), pairs)

    def test_macos_candidates(self):
        pairs = fonts.font_candidates("darwin", {}, "/Users/u")
        self.assertEqual(pairs[0][0], "/Users/u/Library/Fonts/Inter-Regular.ttf")
        self.assertIn(("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"), pairs)

    def test_linux_candidates(self):
        regulars = [r for r, _ in fonts.font_candidates("linux", {}, "/home/u")]
        self.assertIn("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", regulars)

    def test_first_existing_candidate_is_used(self):
        wanted = "C:\\Windows\\Fonts\\segoeui.ttf"
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.dict(os.environ, {"WINDIR": "C:\\Windows"}, clear=False), \
                mock.patch.object(os.path, "exists", lambda p: p in (wanted, "C:\\Windows\\Fonts\\segoeuib.ttf")):
            files = fonts.font_files()
        self.assertEqual(files, {"r": wanted, "b": "C:\\Windows\\Fonts\\segoeuib.ttf"})

    def test_bold_falls_back_to_regular(self):
        wanted = "C:\\Windows\\Fonts\\arial.ttf"
        with mock.patch.object(sys, "platform", "win32"), mock.patch.dict(os.environ, {"WINDIR": "C:\\Windows"}), \
                mock.patch.object(os.path, "exists", lambda p: p == wanted):
            self.assertEqual(fonts.font_files(), {"r": wanted, "b": wanted})

    def test_no_font_at_all_means_pillows_default(self):
        with mock.patch.object(sys, "platform", "win32"), mock.patch.object(os.path, "exists", lambda p: False):
            self.assertEqual(fonts.font_files(), {"r": None, "b": None})

    def test_windows_never_calls_fontconfig(self):
        with mock.patch.object(sys, "platform", "win32"), mock.patch.object(os.path, "exists", lambda p: False), \
                mock.patch.object(fonts.subprocess, "run") as run:
            fonts.font_files()
        run.assert_not_called()

    def test_missing_fontconfig_is_not_an_error(self):
        with mock.patch.object(fonts.subprocess, "run", side_effect=FileNotFoundError):
            self.assertIsNone(fonts._fc_file("Inter", "Regular"))

    def test_environment_variable_overrides_everything(self):
        with tempfile.TemporaryDirectory() as t:
            regular, bold = os.path.join(t, "My.ttf"), os.path.join(t, "MyBold.ttf")
            for p in (regular, bold):
                open(p, "wb").close()
            with mock.patch.dict(os.environ, {fonts.CUSTOM_FONT_ENV: regular, fonts.CUSTOM_BOLD_ENV: bold}):
                self.assertEqual(fonts.font_files(), {"r": regular, "b": bold})
            fonts.reset_font_cache()
            with mock.patch.dict(os.environ, {fonts.CUSTOM_FONT_ENV: regular}):
                self.assertEqual(fonts.font_files(), {"r": regular, "b": regular})

    def test_missing_custom_font_is_ignored(self):
        with mock.patch.dict(os.environ, {fonts.CUSTOM_FONT_ENV: "/no/such/font.ttf"}):
            files = fonts.font_files()
        self.assertNotEqual(files["r"], "/no/such/font.ttf")

    def test_result_is_cached(self):
        first = fonts.font_files()
        self.assertIs(fonts.font_files(), first)


class CliPlatformTests(unittest.TestCase):
    def setUp(self):
        english(self)

    def no_tk(self, platform, *args):
        with mock.patch.dict(sys.modules, {"tkinter": None}), mock.patch.object(sys, "platform", platform), \
                self.assertRaises(SystemExit) as cm:
            cli.main(list(args))
        return str(cm.exception)

    def test_missing_tkinter_hint_per_platform(self):
        self.assertIn("tcl/tk and IDLE", self.no_tk("win32"))
        self.assertIn("brew install python-tk", self.no_tk("darwin"))
        linux = self.no_tk("linux")
        self.assertIn("sudo apt install python3-tk", linux)
        self.assertIn("dnf", linux)

    def test_hints_are_translated(self):
        self.assertIn("Brak tkintera", self.no_tk("linux", "--lang", "pl"))
        self.assertIn("tcl/tk and IDLE", self.no_tk("win32", "--lang", "de"))
        self.assertIn("tkinter est absent", self.no_tk("darwin", "--lang", "fr"))

    def test_closed_pipe_ends_quietly(self):
        with mock.patch.object(cli, "list_themes", side_effect=BrokenPipeError):
            self.assertEqual(cli.main(["--list-themes"]), 0)

    def test_unencodable_output_does_not_crash(self):
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="ascii")
        with contextlib.redirect_stdout(stream):
            cli._safe_output()
            print("Zażółć gęślą jaźń")
            stream.flush()
        self.assertIn(b"Za", raw.getvalue())

    def test_dpi_awareness_is_requested_before_the_window_is_created(self):
        tk = mock.MagicMock()
        order = []
        tk.Tk.side_effect = lambda: order.append("Tk") or mock.MagicMock()
        gui = mock.MagicMock()
        with mock.patch.dict(sys.modules, {"tkinter": tk, "storyboard_viewer.gui": gui}), \
                mock.patch.object(osutil, "enable_hidpi", side_effect=lambda *a: order.append("dpi")):
            self.assertEqual(cli.main([]), 0)
        self.assertEqual(order, ["dpi", "Tk"])


@unittest.skipIf(sys.platform == "win32", "POSIX shell script")
class StartScriptTests(unittest.TestCase):
    def test_run_sh_is_executable_and_valid(self):
        path = os.path.join(SCRIPTS, "run.sh")
        self.assertTrue(os.stat(path).st_mode & stat.S_IXUSR)
        self.assertEqual(subprocess.run(["sh", "-n", path]).returncode, 0)

    def test_run_sh_starts_the_program_from_any_directory(self):
        with tempfile.TemporaryDirectory() as cwd:
            p = subprocess.run([os.path.join(SCRIPTS, "run.sh"), "--version"], capture_output=True, text=True, cwd=cwd)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("storyboard-viewer", p.stdout)

    def test_run_sh_passes_arguments_through(self):
        p = subprocess.run([os.path.join(SCRIPTS, "run.sh"), "--dump", MAC], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("loginTapped:", p.stdout)


class WindowsScriptTests(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(SCRIPTS, "run.bat"), "rb") as f:
            self.raw = f.read()
        self.text = self.raw.decode("ascii")

    def test_uses_crlf_line_endings(self):
        self.assertNotIn(b"\n", self.raw.replace(b"\r\n", b""))

    def test_runs_the_module_with_all_arguments(self):
        self.assertIn("-m storyboard_viewer %*", self.text)
        self.assertIn("PYTHONPATH=%HERE%\\src", self.text)

    def test_creates_a_venv_with_pillow_when_missing(self):
        self.assertIn("-m venv", self.text)
        self.assertIn("pip install --quiet pillow", self.text)
        self.assertIn(".venv\\Scripts\\python.exe", self.text)

    def test_prefers_the_py_launcher(self):
        self.assertIn("py -3", self.text)
        self.assertIn("where py", self.text)


if __name__ == "__main__":
    unittest.main()
