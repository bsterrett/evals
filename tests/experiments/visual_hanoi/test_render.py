from importlib.util import find_spec
from io import BytesIO
import unittest

if find_spec("PIL") is not None:
    from PIL import Image

    from visual_hanoi.render import render_pair, render_png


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

    def test_pair_matches_original_board(self):
        # Seed 28 assigns purple to the 52 px disk and teal to the 72 px disk.
        for view in ("diagram", "camera"):
            self.assertEqual(render_pair(view, "AB", (52, 72), ("purple", "teal")),
                             render_png("AB", view, 28))

    def test_pair_width_reversal_keeps_colors_on_pegs(self):
        rgb = {"purple": (147, 95, 201), "teal": (19, 163, 142), "yellow": (240, 169, 42)}
        for pegs, colors, widths in (
            ("AB", ("purple", "teal"), (52, 172)),
            ("BC", ("teal", "yellow"), (124, 142)),
            ("AC", ("yellow", "purple"), (72, 92)),
        ):
            for view in ("diagram", "camera"):
                for sizes in (widths, widths[::-1]):
                    image = Image.open(BytesIO(render_pair(view, pegs, sizes, colors)))
                    for peg, x, base in zip("ABC", (128, 320, 512), (292, 286, 280)):
                        # Count saturated pixels across the disk, excluding the gray rod and base.
                        y = base - 11 if view == "camera" else 270
                        row = [image.getpixel((col, y)) for col in range(x - 91, x + 92)]
                        width = sum(max(p) - min(p) > 55 for p in row)
                        if peg not in pegs:
                            self.assertEqual(width, 0)
                            continue
                        i = pegs.index(peg)
                        self.assertAlmostEqual(width, sizes[i], delta=1)
                        face = image.getpixel((x, base - 4 if view == "camera" else y))
                        self.assertLess(max(abs(a - b) for a, b in zip(face, rgb[colors[i]])), 12)

    def test_invalid_pair(self):
        for pegs, widths, colors in (
            ("AA", (52, 72), ("purple", "teal")), ("BA", (52, 72), ("purple", "teal")),
            ("AB", (50, 72), ("purple", "teal")), ("AB", (53, 72), ("purple", "teal")),
            ("AB", (52, 174), ("purple", "teal")), ("AB", (52, 72), ("red", "teal")),
        ):
            with self.assertRaises(ValueError):
                render_pair("diagram", pegs, widths, colors)
