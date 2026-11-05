"""Test dymny GUI: tkinter jest podmieniony atrapami, wiec dziala bez ekranu i bez Tk."""
import importlib
import os
import sys
import tempfile
import unittest
from unittest import mock

from support import MAC, needs_pil


class FakeVar:
    def __init__(self, value=None):
        self.v = value

    def get(self):
        return self.v

    def set(self, v):
        self.v = v


def fake_tk():
    m = mock.MagicMock()
    for name in ("Treeview", "Canvas", "Text", "Frame", "Label", "Notebook", "PhotoImage"):
        setattr(m, name, mock.MagicMock(side_effect=lambda *a, **k: mock.MagicMock()))
    m.BooleanVar = m.StringVar = m.DoubleVar = FakeVar
    m.TclError = Exception
    m.font.families.return_value = ["DejaVu Sans"]
    return m


@needs_pil
class GuiBase(unittest.TestCase):
    @property
    def cfg(self):
        return self.gui.cfg

    def setUp(self):
        tkm = fake_tk()
        mods = {"tkinter": tkm, "tkinter.ttk": tkm.ttk, "tkinter.filedialog": tkm.filedialog,
                "tkinter.messagebox": tkm.messagebox, "tkinter.font": tkm.font}
        patcher = mock.patch.dict(sys.modules, mods)
        patcher.start()
        self.addCleanup(patcher.stop)
        sys.modules.pop("storyboard_viewer.gui", None)
        self.addCleanup(sys.modules.pop, "storyboard_viewer.gui", None)
        self.gui = importlib.import_module("storyboard_viewer.gui")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.spath = os.path.join(tmp.name, "settings.json")
        self.app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath)


@needs_pil
class GuiSmokeTests(GuiBase):
    def test_open_populates_tree_and_renders(self):
        app = self.app
        self.assertEqual(len(app.sb.scenes), 3)
        self.assertEqual(len(app.iid2node), len(app.sb.nodes))
        self.assertIsNotNone(app.photo)
        self.assertTrue(app.drawn)
        self.assertEqual(app.settings.theme, "bigsur")
        self.assertTrue(app.settings.resolved_chrome(app.sb.is_mac))   # storyboard macOS -> ramka okna

    def test_select_shows_connections(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        rows = list(app.conn_tree._targets.values())
        self.assertIn(app.sb.nodes["VC1"], rows)
        self.assertIn(app.sb.nodes["VC2"], rows)

    def test_select_in_other_scene_switches_scene(self):
        app = self.app
        app.select(app.sb.nodes["VC2"])
        self.assertIs(app.scene, app.sb.scenes[2])

    def test_zoom_and_dark_rerender(self):
        app = self.app
        before = app.photo
        app.settings.appearance = "dark"
        app.set_zoom(1.5)
        self.assertIsNot(app.photo, before)
        self.assertAlmostEqual(app.zoom, 1.5)
        self.assertAlmostEqual(self.cfg.load(self.spath).zoom, 1.5)    # zoom zapamietany


@needs_pil
class GuiSettingsTests(GuiBase):
    def test_xib_can_be_opened(self):
        import os as _os
        xib = _os.path.join(_os.path.dirname(MAC), "PreferencesWindow.xib")
        self.app.open(xib)
        self.assertEqual(self.app.sb.kind, "xib")
        self.assertTrue(self.app.drawn)

    def test_settings_dialog_changes_theme_and_persists(self):
        app = self.app
        before = app.photo
        dlg = self.gui.SettingsDialog(app)
        dlg.var_theme.set("tiger")
        dlg.var_dark.set("dark")
        dlg.var_accent.set("purple")
        dlg.var_chrome.set("Nigdy")
        dlg.changed()
        s = app.settings
        self.assertEqual((s.theme, s.appearance, s.accent, s.chrome), ("tiger", "dark", "purple", False))
        self.assertIsNot(app.photo, before)
        loaded = self.cfg.load(self.spath)
        self.assertEqual((loaded.theme, loaded.appearance, loaded.accent, loaded.chrome),
                         ("tiger", "dark", "purple", False))
        app.theme_label = mock.MagicMock()
        app._update_theme_label()
        self.assertIn("Tiger", app.theme_label.config.call_args.kwargs["text"])

    def test_every_theme_selectable_from_dialog(self):
        dlg = self.gui.SettingsDialog(self.app)
        for t in self.gui.THEMES:
            dlg.var_theme.set(t.id)
            dlg.changed()
            self.assertEqual(self.app.settings.theme, t.id)
            self.assertTrue(self.app.drawn)

    def test_reset_restores_defaults_but_keeps_zoom(self):
        app = self.app
        dlg = self.gui.SettingsDialog(app)
        app.set_zoom(2.0)
        dlg.var_theme.set("goldengate")
        dlg.changed()
        dlg.reset()
        self.assertEqual((app.settings.theme, app.settings.appearance), ("bigsur", "light"))
        self.assertAlmostEqual(app.settings.zoom, 2.0)

    def test_saved_settings_are_loaded_on_start(self):
        self.cfg.save(self.cfg.Settings(theme="lion", appearance="dark"), self.spath)
        app2 = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath)
        self.assertEqual((app2.settings.theme, app2.settings.dark), ("lion", True))


if __name__ == "__main__":
    unittest.main()
