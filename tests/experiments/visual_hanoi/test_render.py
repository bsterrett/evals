from importlib.util import find_spec
from io import BytesIO
import unittest
from unittest.mock import patch

if find_spec("PIL") is not None:
    from PIL import Image, ImageChops, ImageDraw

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

    def test_diagram_pegs_keep_rounded_tops_and_flat_contacts(self):
        # The exposed shaft meets the top disk or the platform at full width.
        cases = [
            (render_png("CBCBAB", "diagram", 42, numbered=numbered), (1, 3, 2))
            for numbered in (False, True)
        ]
        cases.append((render_pair("diagram", "AB", (72, 92), ("purple", "teal")), (1, 1, 0)))
        for data, heights in cases:
            with Image.open(BytesIO(data)) as image:
                for x, height in zip((128, 320, 512), heights):
                    contact = 286 - 31 * height
                    for edge in (x - 9, x + 8):
                        self.assertGreater(min(image.getpixel((edge, 43))), 210)
                        self.assertLess(max(image.getpixel((edge, contact - 1))), 180)

    def test_optional_ranks_only_change_disk_faces(self):
        # Disk ranks and projected front centers in drawing order, bottom to top per peg.
        for state, ranks, diagram_y, camera_y in (
            ("CBBCAB", "563241", (271, 271, 240, 209, 271, 240), (295, 292, 254, 221, 281, 243)),
            ("CBCBAB", "564231", (271, 271, 240, 209, 271, 240), (295, 292, 257, 221, 278, 243)),
            ("AAAAAAA", "7654321", (271, 240, 209, 178, 147, 116, 85), (300, 268, 236, 203, 171, 138, 106)),
        ):
            for view, rows in (("camera", camera_y), ("diagram", diagram_y)):
                plain = render_png(state, view, 42)
                self.assertEqual(plain, render_png(state, view, 42, numbered=False))
                with patch.object(ImageDraw.ImageDraw, "text", autospec=True,
                                  side_effect=ImageDraw.ImageDraw.text) as draw:
                    numbered = render_png(state, view, 42, numbered=True)
                labels = [c.args[2] for c in draw.call_args_list if c.args[2].isdigit()]
                self.assertEqual(labels, list(ranks))
                diff = ImageChops.difference(Image.open(BytesIO(plain)), Image.open(BytesIO(numbered)))
                for rank, y in zip(ranks, rows):
                    x = {"A": 128, "B": 320, "C": 512}[state[int(rank) - 1]]
                    box = (x - 13, y - 14, x + 13, y + 14)
                    self.assertIsNotNone(diff.crop(box).getbbox(), (view, state, rank))
                    diff.paste((0, 0, 0), box)
                self.assertIsNone(diff.getbbox(), (view, state))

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
