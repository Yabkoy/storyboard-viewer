import tempfile
import unittest

from storyboard_viewer.images import ImageIndex
from storyboard_viewer.model import Storyboard
from storyboard_viewer.style import Pal
from storyboard_viewer.renderer import Renderer
from storyboard_viewer.themes import ACCENTS, THEMES, get_theme
from support import IOS, MAC, PROJECT, needs_pil

PAD, TITLE = Renderer.PAD, Renderer.TITLE


def brightness(img):
    px = img.resize((1, 1)).getpixel((0, 0))
    return sum(px[:3]) / 3


@needs_pil
class RendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sb = Storyboard(MAC)
        cls.scene = cls.sb.scenes[1]
        cls.images = ImageIndex()
        cls.images.scan(PROJECT)

    def render(self, **kw):
        r = Renderer(self.sb, kw.pop("images", self.images), **kw)
        return r, r.render(self.scene)

    def test_size_includes_window_chrome(self):
        _, img = self.render(chrome=True)
        self.assertEqual(img.size, (760 + 2 * PAD, 460 + TITLE + 2 * PAD))
        _, img = self.render(chrome=False)
        self.assertEqual(img.size, (760 + 2 * PAD, 460 + 2 * PAD))

    def test_zoom_scales_output(self):
        _, img = self.render(zoom=2.0)
        self.assertEqual(img.size, (2 * (760 + 2 * PAD), 2 * (460 + TITLE + 2 * PAD)))

    def test_hit_boxes_match_layout(self):
        r, img = self.render()
        boxes = {n.id: b for n, b in r.boxes}
        x0, y0, x1, y1 = boxes["B1"]
        self.assertAlmostEqual(x0, PAD + 650, delta=1)
        self.assertAlmostEqual(y0, PAD + TITLE + 416, delta=1)
        self.assertAlmostEqual(x1 - x0, 96, delta=1)
        self.assertAlmostEqual(y1 - y0, 32, delta=1)
        for n, (a, b, c, d) in r.boxes:
            self.assertTrue(0 <= a <= c <= img.width and 0 <= b <= d <= img.height, n.id)

    def test_prototype_cells_are_not_drawn(self):
        r, _ = self.render()
        ids = {n.id for n, _ in r.boxes}
        self.assertNotIn("TCV", ids)
        self.assertNotIn("TC1", ids)
        self.assertIn("TV1", ids)

    def test_dark_mode_is_darker(self):
        _, light = self.render(dark=False)
        _, dark = self.render(dark=True)
        self.assertGreater(brightness(light), brightness(dark) + 40)

    def test_image_from_assets_is_drawn(self):
        r, img = self.render()
        x0, y0, x1, y1 = dict((n.id, b) for n, b in r.boxes)["IV1"]
        r_, g, b = img.getpixel((int(x0 + 0.12 * (x1 - x0)), int((y0 + y1) / 2)))[:3]
        self.assertGreater(r_, 230)           # the orange logo (255, 149, 0)
        self.assertTrue(110 < g < 190)
        self.assertLess(b, 70)

    def test_missing_image_falls_back_to_placeholder(self):
        with tempfile.TemporaryDirectory() as t:
            empty = ImageIndex()
            empty.scan(t)
            r, img = self.render(images=empty)
        x0, y0, x1, y1 = dict((n.id, b) for n, b in r.boxes)["IV1"]
        px = img.getpixel((int(x0 + 0.12 * (x1 - x0)), int((y0 + y1) / 2)))[:3]
        self.assertFalse(px[0] > 230 and px[2] < 70, px)

    def test_ios_scene_has_no_chrome_by_default(self):
        sb = Storyboard(IOS)
        img = Renderer(sb, ImageIndex()).render(sb.scenes[0])
        self.assertEqual(img.size, (375 + 2 * PAD, 667 + 2 * PAD))

    def test_window_scene_renders_titled_window(self):
        r = Renderer(self.sb, self.images)
        img = r.render(self.sb.scenes[0])
        self.assertEqual(img.size, (760 + 2 * PAD, 460 + TITLE + 2 * PAD))
        self.assertEqual([n.tag for n, _ in r.boxes], ["window"])

    def test_scene_without_views_returns_none(self):
        with tempfile.NamedTemporaryFile("w", suffix=".storyboard", delete=False) as f:
            f.write('<document type="x"><scenes><scene sceneID="s"><objects>'
                    '<viewController id="a"/></objects></scene></scenes></document>')
        sb = Storyboard(f.name)
        self.assertIsNone(Renderer(sb, ImageIndex()).render(sb.scenes[0]))


@needs_pil
class ThemeRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sb = Storyboard(MAC)
        cls.scene = cls.sb.scenes[1]
        cls.images = ImageIndex()
        cls.images.scan(PROJECT)

    def render(self, theme, dark=False, accent="blue", **kw):
        r = Renderer(self.sb, self.images, dark=dark, theme=theme, accent=accent, **kw)
        return r, r.render(self.scene)

    def test_every_theme_renders_in_both_appearances(self):
        for t in THEMES:
            for dark in (False, True):
                with self.subTest(theme=t.id, dark=dark):
                    r, img = self.render(t.id, dark)
                    self.assertIsNotNone(img)
                    self.assertEqual(img.size, (760 + 2 * PAD, 460 + t.title_h + 2 * PAD))
                    self.assertTrue(r.boxes)

    def test_every_theme_produces_a_different_picture(self):
        pics = {t.id: self.render(t.id)[1].tobytes() for t in THEMES}
        self.assertEqual(len(set(pics.values())), len(THEMES))

    def test_title_bar_height_follows_theme(self):
        for tid in ("tiger", "bigsur", "tahoe"):
            r, _ = self.render(tid)
            boxes = {n.id: b for n, b in r.boxes}
            self.assertAlmostEqual(boxes["V1"][1], PAD + get_theme(tid).title_h, delta=1, msg=tid)

    def test_theme_accepts_instance_and_rejects_unknown_id(self):
        _, img = self.render(get_theme("lion"))
        self.assertIsNotNone(img)
        with self.assertRaises(ValueError):
            self.render("windows95")

    def test_accent_changes_default_button_color(self):
        def button_pixel(accent, theme="bigsur"):
            r, img = self.render(theme, accent=accent)
            x0, y0, x1, y1 = dict((n.id, b) for n, b in r.boxes)["B1"]
            return img.getpixel((int(x0 + 8), int((y0 + y1) / 2)))[:3]

        blue, red, green = button_pixel("blue"), button_pixel("red"), button_pixel("green")
        self.assertGreater(blue[2], blue[0] + 80)
        self.assertGreater(red[0], red[2] + 80)
        self.assertGreater(green[1], green[0] + 20)
        self.assertEqual(len({blue, red, green}), 3)
        self.assertEqual(sorted(ACCENTS)[0], "blue")

    def test_dark_mode_is_darker_in_every_theme(self):
        for t in THEMES:
            with self.subTest(theme=t.id):
                self.assertGreater(brightness(self.render(t.id)[1]), brightness(self.render(t.id, True)[1]) + 30)

    def test_tiger_pinstripe_alternates_in_window_background(self):
        r, img = self.render("tiger")
        x = int(PAD + 400)                      # a column inside an empty part of the window
        y0 = int(PAD + get_theme("tiger").title_h + 330)
        col = {img.getpixel((x, y))[:3] for y in range(y0, y0 + 12)}
        self.assertGreater(len(col), 1)
        _, flat = self.render("yosemite")
        col = {flat.getpixel((x, y))[:3] for y in range(y0, y0 + 12)}
        self.assertEqual(len(col), 1)

    def test_traffic_lights_style_differs_between_flat_and_gel(self):
        def lights(theme):
            _, img = self.render(theme)
            th = get_theme(theme)
            cx, cy = int(PAD + th.traffic_x), int(PAD + th.title_h / 2)
            return [img.getpixel((cx + dx, cy + dy))[:3] for dx in range(-1, 2) for dy in range(-1, 2)]

        flat = lights("yosemite")
        self.assertEqual(len(set(flat)), 1)           # a flat ball: one color
        self.assertGreater(len(set(lights("tiger"))), 2)  # a gel ball: gradient and gloss

    def test_window_corner_radius_follows_theme(self):
        def corner_is_background(theme):
            _, img = self.render(theme)
            px = img.getpixel((PAD + 3, PAD + 3))[:3]
            pal = Pal(False, theme)
            dist = lambda a, b: sum(abs(x - y) for x, y in zip(a, b))
            return dist(px, pal.canvas) < dist(px, pal.title_top)

        self.assertTrue(corner_is_background("tahoe"))        # large radius: the corner is cut off
        self.assertFalse(corner_is_background("tiger"))       # small radius: the corner is still window


@needs_pil
class MenuRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sb = Storyboard(MAC)
        cls.scene = cls.sb.scenes[3]
        cls.images = ImageIndex()

    def item(self, title):
        return next(n for n in self.sb.nodes.values() if n.tag == "menuItem" and n.el.get("title") == title)

    def render(self, theme="bigsur", dark=False, focus=None, **kw):
        r = Renderer(self.sb, self.images, dark=dark, theme=theme, **kw)
        return r, r.render(self.scene, focus=focus)

    def titles(self, r):
        return [n.el.get("title") for n, _ in r.boxes if n.tag == "menuItem"]

    def test_a_scene_with_only_a_menu_is_drawn(self):
        r, img = self.render()
        self.assertIsNotNone(img)
        self.assertGreaterEqual(img.width, 640 + 2 * PAD)

    def test_menu_bar_titles_and_the_first_menu_are_drawn_by_default(self):
        r, _ = self.render()
        titles = self.titles(r)
        self.assertEqual(titles[:6], ["My App", "File", "Edit", "View", "Window", "Help"])
        self.assertIn("Quit My App", titles)                 # the application menu is open
        self.assertNotIn("Save…", titles)
        self.assertIn("menu", {n.tag for n, _ in r.boxes})

    def test_focus_decides_which_menu_is_open(self):
        for menu, shown, hidden in (("File", "Save…", "Quit My App"), ("Edit", "Paste", "Save…"), ("View", "Show Toolbar", "Paste")):
            r, _ = self.render(focus=self.item(menu))
            titles = self.titles(r)
            self.assertIn(shown, titles, menu)
            self.assertNotIn(hidden, titles, menu)

    def test_focus_on_a_nested_item_opens_the_cascade(self):
        r, _ = self.render(focus=self.item("SVG"))
        titles = self.titles(r)
        for expected in ("Export As", "PNG Image", "More Formats", "SVG", "WebP"):
            self.assertIn(expected, titles)
        boxes = {n.el.get("title"): b for n, b in r.boxes if n.tag == "menuItem"}
        self.assertGreater(boxes["PNG Image"][0], boxes["Export As"][0])         # each level is further right
        self.assertGreater(boxes["SVG"][0], boxes["PNG Image"][0])

    def test_focus_from_another_scene_is_ignored(self):
        r, img = self.render(focus=self.sb.nodes["B1"])
        self.assertIn("Quit My App", self.titles(r))

    def test_dropdown_is_aligned_with_its_title(self):
        r, _ = self.render(focus=self.item("File"))
        boxes = {n.el.get("title"): b for n, b in r.boxes if n.tag == "menuItem"}
        inset = 5                                                                 # Big Sur item inset
        self.assertAlmostEqual(boxes["New"][0] - inset, boxes["File"][0], delta=2)
        self.assertGreater(boxes["New"][1], boxes["File"][3])                     # the panel starts below the bar

    def test_selected_item_is_painted_with_the_accent_color(self):
        r, img = self.render(focus=self.item("Save…"))
        x0, y0, x1, y1 = next(b for n, b in r.boxes if n is self.item("Save…"))
        px = img.getpixel((int(x0 + 4), int((y0 + y1) / 2)))[:3]
        self.assertGreater(px[2], px[0] + 80)                                     # blue
        other = next(b for n, b in r.boxes if n is self.item("New"))
        self.assertLess(img.getpixel((int(other[0] + 4), int((other[1] + other[3]) / 2)))[2] - img.getpixel((int(other[0] + 4), int((other[1] + other[3]) / 2)))[0], 40)

    def test_accent_color_is_used_for_the_selection(self):
        r, img = self.render(focus=self.item("Save…"), accent="green")
        x0, y0, x1, y1 = next(b for n, b in r.boxes if n is self.item("Save…"))
        px = img.getpixel((int(x0 + 4), int((y0 + y1) / 2)))[:3]
        self.assertGreater(px[1], px[2] + 30)

    def test_every_theme_and_mode_renders_the_menu(self):
        sizes = {}
        for t in THEMES:
            for dark in (False, True):
                with self.subTest(theme=t.id, dark=dark):
                    r, img = self.render(t.id, dark, focus=self.item("File"))
                    self.assertIsNotNone(img)
                    self.assertIn("Save…", self.titles(r))
                    sizes[(t.id, dark)] = img.size
        self.assertEqual(sizes[("tahoe", False)], sizes[("tahoe", True)])

    def test_looks_differ(self):
        pics = {t.id: self.render(t.id, focus=self.item("Edit"))[1].tobytes() for t in THEMES}
        self.assertEqual(len(set(pics.values())), len(THEMES))
        self.assertNotEqual(self.render("bigsur")[1].tobytes(), self.render("bigsur", True)[1].tobytes())

    def test_bar_height_follows_the_theme(self):
        for tid, height in (("tiger", 22), ("bigsur", 24), ("tahoe", 26)):
            r, _ = self.render(tid)
            bar = next(b for n, b in r.boxes if n.tag == "menu")
            self.assertAlmostEqual(bar[3] - bar[1], height, delta=1, msg=tid)

    def test_zoom_scales_the_menu(self):
        _, one = self.render()
        _, two = self.render(zoom=2.0)
        self.assertEqual(two.size, (2 * one.width, 2 * one.height))

    def test_layout_geometry(self):
        r = Renderer(self.sb, self.images, theme="bigsur")
        lay = r.menu_layout(self.scene and __import__("storyboard_viewer.menus", fromlist=["x"]).main_menus(self.scene)[0], self.item("SVG"))
        self.assertEqual(len(lay["panels"]), 3)
        self.assertEqual(len(lay["titles"]), 6)
        self.assertIn(id(self.item("SVG")), lay["hot"])
        self.assertIn(id(self.item("File")), lay["hot"])
        self.assertGreaterEqual(lay["w"], 640)
        for a, b in zip(lay["panels"], lay["panels"][1:]):
            self.assertGreater(b["x0"], a["x0"])

    def test_text_measuring_and_shortcut_labels(self):
        r = Renderer(self.sb, self.images)
        self.assertEqual(r.measure(""), 0.0)
        self.assertGreater(r.measure("Hello"), 0)
        self.assertGreaterEqual(r.measure("Hello", bold=True), r.measure("Hello"))
        item = self.item("Redo")
        r.has_glyph = lambda ch, pt=13: True
        self.assertEqual(r.shortcut_label(item), "⇧⌘Z")
        r.has_glyph = lambda ch, pt=13: False
        self.assertEqual(r.shortcut_label(item), "Shift+Cmd+Z")
        self.assertEqual(r.shortcut_label(self.item("About My App")), "")

    def test_glyph_detection_tells_missing_symbols_from_letters(self):
        r = Renderer(self.sb, self.images)
        self.assertTrue(r.has_glyph("A"))
        self.assertFalse(r.has_glyph("\uffff"))

    def test_stand_alone_menu_is_drawn_without_a_bar(self):
        import tempfile
        xib = ('<document type="com.apple.InterfaceBuilder3.Cocoa.XIB"><objects><menu title="Context" id="ctx"><items>'
               '<menuItem title="Copy" keyEquivalent="c" id="i1"/><menuItem isSeparatorItem="YES" id="i2"/>'
               '<menuItem title="Paste" keyEquivalent="v" id="i3"/></items></menu></objects></document>')
        with tempfile.NamedTemporaryFile("w", suffix=".xib", delete=False) as f:
            f.write(xib)
        sb = Storyboard(f.name)
        r = Renderer(sb, ImageIndex())
        img = r.render(sb.scenes[0])
        self.assertIsNotNone(img)
        self.assertEqual([n.el.get("title") for n, _ in r.boxes], ["Copy", "Paste"])


if __name__ == "__main__":
    unittest.main()
