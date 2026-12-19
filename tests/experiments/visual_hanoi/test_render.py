from importlib.util import find_spec
from io import BytesIO
import unittest

if find_spec("PIL") is not None:
    from PIL import Image

    from visual_hanoi.render import render_png


@unittest.skipUnless(find_spec("PIL"), "Pillow is required for visual Hanoi rendering")
class RenderTests(unittest.TestCase):
    def test_repeatable_png_and_seeded_palette(self):
        for view in ("diagram", "camera"):
            data = render_png("CBBCAB", view, 17)
            self.assertEqual(data, render_png("CBBCAB", view, 17))
            self.assertNotEqual(data, render_png("CBBCAB", view, 18))
            with Image.open(BytesIO(data)) as image:
                self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGB", (640, 400)))
                self.assertFalse(image.text)

    def test_disk_order_and_colors_across_views_and_pegs(self):
        # Sample the centers of all seven disk faces from the top down.
        diagram = Image.open(BytesIO(render_png("BBBBBBB", "diagram", 5)))
        camera = Image.open(BytesIO(render_png("BBBBBBB", "camera", 5)))
        rows = [84 + 31 * i for i in range(7)]
        colors = [diagram.getpixel((320, y)) for y in rows]
        self.assertEqual(len(set(colors)), 7)
        for i, (y, color) in enumerate(zip(rows, colors)):
            width = sum(diagram.getpixel((x, y)) == color for x in range(640))
            self.assertAlmostEqual(width, 52 + 20 * i, delta=8)
            # Directional lighting shades each camera-facing center slightly.
            shaded = camera.getpixel((320, 99 + round(32.5 * i)))
            self.assertLess(max(abs(a - b) for a, b in zip(shaded, color)), 12)

        spread = Image.open(BytesIO(render_png("CBA", "diagram", 5)))
        self.assertEqual([spread.getpixel((x, 270)) for x in (512, 320, 128)], colors[:3])

    def test_invalid_board_or_view(self):
        for state in ("", "A", "B" * 8, "ABD"):
            with self.assertRaises(ValueError):
                render_png(state, "diagram", 0)
        with self.assertRaises(ValueError):
            render_png("AB", "text", 0)
