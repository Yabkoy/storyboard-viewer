import os
import tempfile
import unittest
import xml.etree.ElementTree as ET

from storyboard_viewer import menus
from storyboard_viewer.model import Node, Storyboard
from support import MAC

MAIN_MENU_XIB = os.path.join(os.path.dirname(MAC), "MainMenu.xib")


def item(xml):
    return Node(ET.fromstring(xml), None, None)


def by_title(sb, title):
    return next(n for n in sb.nodes.values() if n.tag == "menuItem" and n.el.get("title") == title)


class ShortcutTests(unittest.TestCase):
    def test_default_modifier_is_command(self):
        self.assertEqual(menus.shortcut_text(item('<menuItem title="Quit" keyEquivalent="q" id="1"/>')), "Cmd+Q")

    def test_explicit_modifier_mask(self):
        it = item('<menuItem title="x" keyEquivalent="z" id="1"><modifierMask key="keyEquivalentModifierMask" shift="YES" command="YES"/></menuItem>')
        self.assertEqual(menus.shortcut_text(it), "Shift+Cmd+Z")
        self.assertEqual(menus.shortcut_text(it, ascii_only=False), "\u21e7\u2318Z")

    def test_all_modifiers_in_macos_order(self):
        it = item('<menuItem title="x" keyEquivalent="a" id="1"><modifierMask key="keyEquivalentModifierMask" '
                  'command="YES" shift="YES" option="YES" control="YES"/></menuItem>')
        self.assertEqual(menus.shortcut_text(it), "Ctrl+Opt+Shift+Cmd+A")

    def test_empty_mask_means_no_modifier(self):
        it = item('<menuItem title="x" keyEquivalent="a" id="1"><modifierMask key="keyEquivalentModifierMask"/></menuItem>')
        self.assertEqual(menus.shortcut_text(it), "A")

    def test_no_key_equivalent(self):
        it = item('<menuItem title="About" id="1"><modifierMask key="keyEquivalentModifierMask"/></menuItem>')
        self.assertEqual(menus.shortcut_tokens(it), [])
        self.assertEqual(menus.shortcut_text(it), "")

    def test_special_keys(self):
        self.assertEqual(menus.shortcut_text(item('<menuItem title="x" keyEquivalent="&#13;" id="1"/>')), "Cmd+Return")
        # special keys can also be stored as a base64 child element ("DQ" is a carriage return)
        base64_key = '<menuItem title="x" id="1"><string key="keyEquivalent" base64-UTF8="YES">DQ</string></menuItem>'
        self.assertEqual(menus.shortcut_text(item(base64_key)), "Cmd+Return")
        self.assertEqual(menus.shortcut_text(item('<menuItem title="x" keyEquivalent="&#xF708;" id="1"/>')), "Cmd+F5")
        self.assertEqual(menus.shortcut_text(item('<menuItem title="x" keyEquivalent="&#xF700;" id="1"/>'), ascii_only=False), "\u2318\u2191")
        self.assertEqual(menus.shortcut_text(item('<menuItem title="x" keyEquivalent="," id="1"/>')), "Cmd+,")


class StructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sb = Storyboard(MAC)
        cls.scene = cls.sb.scenes[3]
        cls.menu = menus.main_menus(cls.scene)[0]

    def test_main_menu_is_found_only_in_the_application_scene(self):
        self.assertEqual(len(menus.main_menus(self.scene)), 1)
        for i in (0, 1, 2):
            self.assertEqual(menus.main_menus(self.sb.scenes[i]), [])
        self.assertTrue(menus.is_main_menu(self.menu))

    def test_top_level_titles(self):
        self.assertEqual([i.el.get("title") for i in menus.menu_items(self.menu)],
                         ["My App", "File", "Edit", "View", "Window", "Help"])

    def test_submenus_and_separators(self):
        file_menu = menus.submenu(by_title(self.sb, "File"))
        items = menus.menu_items(file_menu)
        self.assertEqual([menus.is_separator(i) for i in items], [False, False, False, True, False, False, False])
        self.assertIsNotNone(menus.submenu(by_title(self.sb, "Export As")))
        self.assertIsNone(menus.submenu(by_title(self.sb, "Save…")))

    def test_hidden_alternate_and_untitled_items_are_skipped(self):
        xml = ('<menu key="mainMenu" title="M" systemMenu="main" id="m"><items>'
               '<menuItem title="A" id="a"/><menuItem title="B" hidden="YES" id="b"/>'
               '<menuItem title="C" alternate="YES" id="c"/><menuItem id="d"/><menuItem isSeparatorItem="YES" id="e"/>'
               '</items></menu>')
        root = Node(ET.fromstring("<scene/>"), None, None)
        menu = Node(ET.fromstring(xml), root, root)
        for ch in ET.fromstring(xml).iter("menuItem"):
            menu.children.append(Node(ch, menu, root))
        self.assertEqual([i.el.get("id") for i in menus.menu_items(menu)], ["a", "e"])

    def test_top_level_item_of_a_nested_item(self):
        self.assertEqual(menus.top_level_item(by_title(self.sb, "SVG")).el.get("title"), "File")
        self.assertEqual(menus.top_level_item(by_title(self.sb, "File")).el.get("title"), "File")
        self.assertIsNone(menus.top_level_item(self.sb.nodes["B1"]))

    def test_find_item(self):
        self.assertIs(menus.find_item(self.scene, "  save… "), by_title(self.sb, "Save…"))
        self.assertIsNone(menus.find_item(self.scene, "Nope"))
        self.assertIsNone(menus.find_item(self.scene, ""))

    def test_is_menu_node(self):
        self.assertTrue(menus.is_menu_node(self.menu))
        self.assertTrue(menus.is_menu_node(by_title(self.sb, "File")))
        self.assertFalse(menus.is_menu_node(self.sb.nodes["B1"]))

    def test_titles_show_separators_and_shortcuts(self):
        self.assertEqual(by_title(self.sb, "Quit My App").title(), 'menuItem "Quit My App" [Cmd+Q]')
        self.assertEqual(by_title(self.sb, "Redo").title(), 'menuItem "Redo" [Shift+Cmd+Z]')
        sep = menus.menu_items(menus.submenu(by_title(self.sb, "My App")))[1]
        self.assertEqual(sep.title(), "menuItem (separator)")

    def test_menu_item_connections(self):
        quit_item = by_title(self.sb, "Quit My App")
        action = quit_item.out[0]
        self.assertEqual(action.el.get("selector"), "terminate:")
        self.assertEqual(action.dest.el.get("userLabel"), "First Responder")
        prefs = by_title(self.sb, "Preferences…").out[0]
        self.assertEqual(prefs.dest.el.get("customClass"), "AppDelegate")


class StandaloneMenuTests(unittest.TestCase):
    def test_context_menu_in_a_xib_is_standalone_but_menus_of_controls_are_not(self):
        xib = ('<document type="com.apple.InterfaceBuilder3.Cocoa.XIB"><objects>'
               '<menu title="Context" id="ctx"><items><menuItem title="Copy" id="i1"/></items></menu>'
               '<window title="W" id="w"><rect key="contentRect" x="0" y="0" width="100" height="100"/>'
               '<view key="contentView" id="v"><rect key="frame" x="0" y="0" width="100" height="100"/><subviews>'
               '<popUpButton id="p"><rect key="frame" x="0" y="0" width="50" height="20"/>'
               '<popUpButtonCell key="cell" title="X" id="pc"><menu key="menu" id="pm"><items><menuItem title="One" id="i2"/>'
               '</items></menu></popUpButtonCell></popUpButton></subviews></view></window></objects></document>')
        with tempfile.NamedTemporaryFile("w", suffix=".xib", delete=False) as f:
            f.write(xib)
        sb = Storyboard(f.name)
        self.addCleanup(os.unlink, f.name)
        standalone = menus.standalone_menus(sb.scenes[0])
        self.assertEqual([m.el.get("id") for m in standalone], ["ctx"])
        self.assertEqual(menus.main_menus(sb.scenes[0]), [])


class MainMenuXibTests(unittest.TestCase):
    def test_main_menu_xib(self):
        sb = Storyboard(MAIN_MENU_XIB)
        self.assertEqual(sb.kind, "xib")
        menu = menus.main_menus(sb.scenes[0])[0]
        self.assertEqual(menu.el.get("title"), "AMainMenu")
        self.assertEqual(len(menus.menu_items(menu)), 6)
        quit_item = by_title(sb, "Quit My App")
        self.assertEqual(quit_item.out[0].dest.el.get("userLabel"), "First Responder")


if __name__ == "__main__":
    unittest.main()
