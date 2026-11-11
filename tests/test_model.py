import io
import unittest

from storyboard_viewer.cli import dump
from storyboard_viewer import i18n
from storyboard_viewer.model import Storyboard
from support import IOS, MAC, english


class MacModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sb = Storyboard(MAC)

    def test_detects_platform_and_scenes(self):
        self.assertTrue(self.sb.is_mac)
        self.assertEqual(len(self.sb.scenes), 4)       # window, main view, home view, application (menu bar)
        self.assertIn("MainViewController", self.sb.scenes[1].title())

    def test_appkit_coordinates_are_flipped_to_top_left(self):
        # in the XML: y=12 from the bottom, height 32, the parent is 460 tall
        b1 = self.sb.nodes["B1"]
        self.assertEqual(b1.frame, (650.0, 416.0, 96.0, 32.0))
        self.assertEqual(b1.abs, (650.0, 416.0))

    def test_window_uses_content_rect_without_screen_position(self):
        win = self.sb.nodes["WIN1"]
        self.assertEqual(win.frame, (0.0, 0.0, 760.0, 460.0))

    def test_flipped_views_keep_their_children_unflipped(self):
        # NSTableView is "flipped": a child at y=0 stays at the top
        self.assertEqual(self.sb.nodes["TV1"].frame[1], 0.0)

    def test_action_with_target_attribute_resolves(self):
        b1, vc = self.sb.nodes["B1"], self.sb.nodes["VC1"]
        action = next(c for c in b1.out if c.kind == "action")
        self.assertIs(action.dest, vc)
        self.assertEqual(action.el.get("selector"), "loginTapped:")
        self.assertIn(action, vc.inc)
        self.assertIn("loginTapped:", action.target())

    def test_segue_and_outlets(self):
        b1 = self.sb.nodes["B1"]
        segue = next(c for c in b1.out if c.kind == "segue")
        self.assertEqual(segue.type_name(), "segue/show")
        self.assertEqual(segue.dest, self.sb.nodes["VC2"])
        self.assertIn("identifier=toHome", segue.detail())
        outlet = next(c for c in self.sb.nodes["VC1"].out if c.detail() == "loginField")
        self.assertIs(outlet.dest, self.sb.nodes["T4"])
        self.assertIn(outlet, self.sb.nodes["T4"].inc)

    def test_cells_are_not_nodes_but_menu_items_are(self):
        tags = {n.tag for n in self.sb.nodes.values()}
        self.assertNotIn("textFieldCell", tags)
        self.assertNotIn("buttonCell", tags)
        self.assertIn("menuItem", tags)

    def test_text_placeholder_and_image_helpers(self):
        self.assertEqual(self.sb.nodes["B1"].text(), "Log In")
        self.assertEqual(self.sb.nodes["T4"].placeholder(), "e.g. jane.doe")
        self.assertEqual(self.sb.nodes["IV1"].image_name(), "logo")
        self.assertEqual(self.sb.image_pts("logo"), (128.0, 128.0))
        self.assertIsNone(self.sb.image_pts("nie-ma"))

    def test_iter_nodes_covers_whole_scene(self):
        ids = {n.id for n in Storyboard.iter_nodes(self.sb.scenes[1])}
        self.assertTrue({"V1", "B1", "T4", "SV1", "TV1"} <= ids)

    def test_scene_titles_follow_the_language(self):
        english(self)
        self.assertTrue(self.sb.scenes[1].title().startswith("Scene: "))
        i18n.set_language("pl")
        self.assertTrue(self.sb.scenes[1].title().startswith("Scena: "))
        i18n.set_language("de")
        self.assertTrue(self.sb.scenes[1].title().startswith("Szene: "))

    def test_connections_have_no_source_until_indexed(self):
        conn = self.sb.nodes["B1"].out[0]
        self.assertEqual(conn.refs, [])
        self.assertIsNone(conn.src)

    def test_dump_lists_connections(self):
        out = io.StringIO()
        dump(self.sb, out)
        text = out.getvalue()
        self.assertIn("loginTapped:", text)
        self.assertIn("segue/show", text)
        self.assertIn("outlet loginField", text)


class IosModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sb = Storyboard(IOS)

    def test_ios_is_not_flipped(self):
        self.assertFalse(self.sb.is_mac)
        self.assertEqual(self.sb.nodes["B1"].frame, (20.0, 200.0, 335.0, 44.0))

    def test_ios_connections_use_destination(self):
        b1 = self.sb.nodes["B1"]
        self.assertEqual([c.kind for c in b1.out], ["action", "segue"])
        self.assertIs(b1.out[0].dest, self.sb.nodes["VC1"])
        self.assertEqual(b1.out[0].detail(), "touchUpInside")

    def test_ios_text_sources(self):
        self.assertEqual(self.sb.nodes["L1"].text(), "Welcome")
        self.assertEqual(self.sb.nodes["B1"].text(), "Log In")
        self.assertEqual(self.sb.nodes["TF1"].placeholder(), "Login")


if __name__ == "__main__":
    unittest.main()
