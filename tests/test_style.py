import unittest
import xml.etree.ElementTree as ET

from storyboard_viewer.model import Node
from storyboard_viewer.style import Pal, font_of, hexrgb, named_color, rgba_of


def el(xml):
    return ET.fromstring(xml)


class ColorTests(unittest.TestCase):
    def setUp(self):
        self.light, self.dark = Pal(False), Pal(True)

    def test_hexrgb(self):
        self.assertEqual(hexrgb("#ff8000"), (255, 128, 0, 255))
        self.assertEqual(hexrgb("0a7aff", 10), (10, 122, 255, 10))

    def test_rgb_white_and_alpha(self):
        e = el('<v><color key="backgroundColor" red="1" green="0.5" blue="0" alpha="0.5"/></v>')
        self.assertEqual(rgba_of(e, "backgroundColor", self.light), (255, 127, 0, 127))
        e = el('<v><color key="backgroundColor" white="1" alpha="1"/></v>')
        self.assertEqual(rgba_of(e, "backgroundColor", self.light), (255, 255, 255, 255))

    def test_named_colors_follow_appearance(self):
        e = el('<v><color key="textColor" name="labelColor" catalog="System" colorSpace="catalog"/></v>')
        self.assertEqual(rgba_of(e, "textColor", self.light), self.light.text)
        self.assertEqual(rgba_of(e, "textColor", self.dark), self.dark.text)
        self.assertNotEqual(self.light.text, self.dark.text)

    def test_named_color_alpha_is_applied(self):
        e = el('<v><color key="c" name="labelColor" alpha="0.5"/></v>')
        self.assertEqual(rgba_of(e, "c", self.light)[3], self.light.text[3] // 2)

    def test_unknown_or_missing_colors(self):
        e = el('<v><color key="c" name="MojKolorZAssetow"/></v>')
        self.assertIsNone(rgba_of(e, "c", self.light))
        self.assertIsNone(rgba_of(e, "inny", self.light))
        self.assertIsNone(named_color("nieistniejacy", self.light))

    def test_ios_system_color_attribute(self):
        e = el('<v><color key="c" systemColor="systemRedColor"/></v>')
        self.assertEqual(rgba_of(e, "c", self.light), hexrgb("#ff3b30"))


class FontTests(unittest.TestCase):
    def node(self, xml):
        return Node(el(xml), None, None)

    def test_meta_fonts(self):
        n = self.node('<textField><textFieldCell key="cell"><font key="font" metaFont="systemBold"/></textFieldCell></textField>')
        self.assertEqual(font_of(n), (13, True))
        n = self.node('<textField><font key="font" metaFont="smallSystem"/></textField>')
        self.assertEqual(font_of(n), (11, False))

    def test_explicit_size_wins(self):
        n = self.node('<textField><font key="font" metaFont="system" size="20"/></textField>')
        self.assertEqual(font_of(n)[0], 20.0)

    def test_ios_font_description(self):
        n = self.node('<label><fontDescription key="fontDescription" type="boldSystem" pointSize="17"/></label>')
        self.assertEqual(font_of(n), (17.0, True))

    def test_default(self):
        self.assertEqual(font_of(self.node("<label/>")), (13.0, False))


if __name__ == "__main__":
    unittest.main()
