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


if __name__ == "__main__":
    unittest.main()
