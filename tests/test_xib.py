import io
import os
import unittest

from storyboard_viewer.cli import dump
from storyboard_viewer.images import ImageIndex
from storyboard_viewer.model import Storyboard
from storyboard_viewer.renderer import Renderer
from support import IOS, MAC, PROJECT, ROOT, needs_pil

XIB_MAC = os.path.join(os.path.dirname(MAC), "PreferencesWindow.xib")
XIB_IOS = os.path.join(ROOT, "tests", "fixtures", "ios_cell.xib")


class MacXibModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sb = Storyboard(XIB_MAC)

    def test_kind_and_single_scene(self):
        self.assertEqual(self.sb.kind, "xib")
        self.assertTrue(self.sb.is_mac)
        self.assertEqual(len(self.sb.scenes), 1)
        self.assertEqual(self.sb.scenes[0].title(), "XIB: PreferencesWindow.xib")
        self.assertEqual(Storyboard(MAC).kind, "storyboard")

    def test_top_level_objects_are_children_of_the_scene(self):
        tags = [c.tag for c in self.sb.scenes[0].children]
        self.assertEqual(tags, ["customObject", "customObject", "customObject", "window"])

    def test_window_and_flipped_children(self):
        self.assertEqual(self.sb.nodes["F0z-JX-Cv5"].frame, (0.0, 0.0, 420.0, 230.0))
        ok = self.sb.nodes["OK2"]
        self.assertEqual(ok.frame, (316.0, 185.0, 90.0, 32.0))      # 230 - 13 - 32

    def test_files_owner_outlets(self):
        owner = self.sb.nodes["-2"]
        self.assertEqual(owner.el.get("customClass"), "PreferencesController")
        self.assertEqual({c.detail() for c in owner.out}, {"window", "launchCheckbox", "intervalSlider", "languagePopup"})
        self.assertIn(owner.out[0], self.sb.nodes["F0z-JX-Cv5"].inc)

    def test_actions_target_files_owner(self):
        ok = self.sb.nodes["OK2"]
        action = ok.out[0]
        self.assertIs(action.dest, self.sb.nodes["-2"])
        self.assertEqual(action.el.get("selector"), "closePreferences:")
        self.assertEqual(len(self.sb.nodes["-2"].inc), 5)  # 4 akcje (checkbox, popup, suwak, OK) + delegate okna

    def test_dump(self):
        out = io.StringIO()
        dump(self.sb, out)
        text = out.getvalue()
        self.assertIn("XIB: PreferencesWindow.xib", text)
        self.assertIn("toggleLaunch:", text)


class IosXibModelTests(unittest.TestCase):
    def test_ios_xib(self):
        sb = Storyboard(XIB_IOS)
        self.assertEqual(sb.kind, "xib")
        self.assertFalse(sb.is_mac)
        self.assertEqual(sb.nodes["B7"].frame, (16.0, 44.0, 120.0, 30.0))   # iOS: bez odwracania
        action = sb.nodes["B7"].out[0]
        self.assertIs(action.dest, sb.nodes["-1"])
        self.assertEqual(action.detail(), "touchUpInside")
        self.assertEqual({c.detail() for c in sb.nodes["-1"].out}, {"nameLabel", "view"})


@needs_pil
class XibRenderTests(unittest.TestCase):
    def test_mac_xib_renders_window_with_chrome(self):
        sb = Storyboard(XIB_MAC)
        idx = ImageIndex()
        idx.scan(PROJECT)
        r = Renderer(sb, idx)
        img = r.render(sb.scenes[0])
        self.assertEqual(img.size, (420 + 2 * Renderer.PAD, 230 + 28 + 2 * Renderer.PAD))
        ids = {n.id for n, _ in r.boxes}
        self.assertTrue({"F0z-JX-Cv5", "OK2", "CB2", "PU2", "SL2"} <= ids)

    def test_ios_xib_renders_without_chrome(self):
        sb = Storyboard(XIB_IOS)
        img = Renderer(sb, ImageIndex()).render(sb.scenes[0])
        self.assertEqual(img.size, (320 + 2 * Renderer.PAD, 80 + 2 * Renderer.PAD))

    def test_xib_without_views_returns_none(self):
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".xib", delete=False) as f:
            f.write('<document type="com.apple.InterfaceBuilder3.Cocoa.XIB"><objects>'
                    '<customObject id="-2" userLabel="File\'s Owner"/></objects></document>')
        sb = Storyboard(f.name)
        self.assertIsNone(Renderer(sb, ImageIndex()).render(sb.scenes[0]))


if __name__ == "__main__":
    unittest.main()
