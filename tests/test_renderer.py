import tempfile
import unittest

from storyboard_viewer.images import ImageIndex
from storyboard_viewer.model import Storyboard
from storyboard_viewer.renderer import Renderer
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
        self.assertGreater(r_, 230)           # pomaranczowe logo (255, 149, 0)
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


if __name__ == "__main__":
    unittest.main()
