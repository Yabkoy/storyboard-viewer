"""Test dymny GUI: tkinter jest podmieniony atrapami, wiec dziala bez ekranu i bez Tk."""
import importlib
import sys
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
    m.BooleanVar = FakeVar
    m.TclError = Exception
    m.font.families.return_value = ["DejaVu Sans"]
    return m


@needs_pil
class GuiSmokeTests(unittest.TestCase):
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
        self.app = self.gui.App(mock.MagicMock(), MAC)

    def test_open_populates_tree_and_renders(self):
        app = self.app
        self.assertEqual(len(app.sb.scenes), 3)
        self.assertEqual(len(app.iid2node), len(app.sb.nodes))
        self.assertIsNotNone(app.photo)
        self.assertTrue(app.drawn)
        self.assertTrue(app.chrome.get())       # storyboard macOS -> ramka okna wlaczona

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
        app.dark.set(True)
        app.set_zoom(1.5)
        self.assertIsNot(app.photo, before)
        self.assertAlmostEqual(app.zoom, 1.5)


if __name__ == "__main__":
    unittest.main()
