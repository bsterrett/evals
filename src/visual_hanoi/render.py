"""Render the same three-peg board side-on or through an orthographic camera."""

from functools import lru_cache
from io import BytesIO
from math import cos, radians, sin, sqrt
from random import Random

from PIL import Image, ImageDraw, ImageFont

from .board import stacks


_COLORS = (
    (43, 122, 206), (235, 98, 70), (19, 163, 142), (147, 95, 201),
    (240, 169, 42), (199, 72, 136), (128, 173, 47),
)
# Change hue at each palette index, keeping the rounded base gray value.
# The gray version changes the disks only. The rest of the scene stays fixed.
_ALTERNATE = (
    (169, 95, 16), (36, 174, 201), (216, 72, 94), (99, 150, 44),
    (156, 178, 216), (35, 163, 98), (158, 125, 216),
)
_GRAY = tuple((round(.299*r + .587*g + .114*b),) * 3 for r, g, b in _COLORS)
_PALETTES = {"original": _COLORS, "alternate": _ALTERNATE, "grayscale": _GRAY}
_PAIR_COLORS = {"purple": _COLORS[3], "teal": _COLORS[2], "yellow": _COLORS[4]}


def _shade(color, light):
    return tuple(min(255, round(c * light)) for c in color)


@lru_cache(maxsize=160)
def ordered_png(state: str, view: str, order: tuple[int, ...], shuffled: tuple[int, ...]) -> bytes:
    """Render a frozen rank-to-shade assignment. Cache only deterministic PNG bytes."""
    ramp = sorted(shuffled)
    if view in ("gray-lighter", "gray-darker", "gray-shuffled"):
        levels = {"gray-lighter": ramp, "gray-darker": ramp[::-1], "gray-shuffled": shuffled}[view]
        colors = [(y, y, y) for y in levels]
    else:
        palette = {"gray-original": _GRAY, "gray-reversed": _GRAY,
                   "color-original": _COLORS, "color-reversed": _COLORS,
                   "color-alternate": _ALTERNATE}[view]
        colors = [palette[i] for i in (order[::-1] if view.endswith("-reversed") else order)]
    return _render("camera", {
        peg: [(16 + 10 * disk, colors[disk - 1], None) for disk in disks]
        for peg, disks in stacks(state).items()
    })


def render_png(state: str, view: str, palette: int, *, numbered: bool = False,
               diameter_step: int = 20, disk_palette: str = "original") -> bytes:
    """Each character gives one disk's peg. Optional size ranks start at 1 for the smallest."""
    board = stacks(state)
    if len(state) < 2:
        raise ValueError("Expected at least two disks")
    if diameter_step not in (20, 24) or 52 + diameter_step * (len(state) - 1) > 172:
        raise ValueError("Unsupported disk spacing for this board")
    colors = list(_PALETTES[disk_palette])
    Random(palette).shuffle(colors)
    # Hold the smallest diameter at 52 px when changing the gap between ranks.
    radii = [26 + i * (diameter_step // 2) for i in range(len(state))]
    return _render(view, {
        peg: [(radii[disk - 1], colors[disk - 1], str(disk) if numbered else None) for disk in disks]
        for peg, disks in board.items()
    })


def render_pair(view: str, pegs: str, diameters: tuple[int, int], colors: tuple[str, str]) -> bytes:
    """Draw two isolated disks. Diameters and colors follow peg order, independent of size."""
    if pegs not in ("AB", "AC", "BC"):
        raise ValueError("Expected two pegs in left-to-right order")
    if len(diameters) != 2 or any(not isinstance(d, int) or d % 2 or not 52 <= d <= 172 for d in diameters):
        raise ValueError("Expected two even diameters from 52 to 172 pixels")
    if len(colors) != 2 or any(color not in _PAIR_COLORS for color in colors):
        raise ValueError("Expected two colors chosen from purple, teal and yellow")
    return _render(view, {
        peg: [(width // 2, _PAIR_COLORS[color], None)]
        for peg, width, color in zip(pegs, diameters, colors)
    })


def _render(view, board):
    """Draw each occupied peg's (radius, RGB, optional rank) triples from bottom to top."""
    if view not in ("diagram", "camera"):
        raise ValueError("Expected diagram or camera")
    scale = 3
    image = Image.new("RGB", (640 * scale, 400 * scale), "#f7f9fb")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=29 * scale)
    rank_font = ImageFont.load_default(size=22 * scale)
    yaw, elevation = (radians(6), radians(16)) if view == "camera" else (0, 0)

    def project(x, depth, height):
        # Orthographic projection preserves relative disk diameters across pegs.
        u = x * cos(yaw) + depth * sin(yaw)
        v = (depth * cos(yaw) - x * sin(yaw)) * sin(elevation) - height * cos(elevation)
        return round((320 + u) * scale), round((286 + v) * scale)

    def cylinder(x, bottom, top, radius, color, *, peg=False):
        cx, base = project(x, 0, bottom)
        _, rim = project(x, 0, top)
        r = radius * scale
        if view == "diagram":
            # Only the free end of a peg is rounded. Its shaft enters the stack or base.
            draw.rounded_rectangle((cx - r, rim, cx + r, base), 4 * scale, color,
                                   outline=_shade(color, 0.78), width=scale,
                                   corners=(True, True, False, False) if peg else None)
            return
        # A vertical cylinder projects to two elliptical caps joined by the
        # visible half of its wall. Shade by the wall normal in camera space.
        rise = round(r * sin(elevation))
        for dx in range(-r, r + 1):
            nx = dx / r
            nz = sqrt(1 - nx * nx)
            offset = round(rise * nz)
            light = 0.65 + 0.39 * max(0, 0.84 * nz - 0.54 * nx)
            draw.line((cx + dx, rim, cx + dx, base + offset), fill=_shade(color, light))
        draw.ellipse((cx - r, rim - rise, cx + r, rim + rise), _shade(color, 1.09),
                     outline=_shade(color, 1.18), width=scale)
        draw.arc((cx - r, base - rise, cx + r, base + rise), 0, 180, _shade(color, 0.63), scale)

    corners = [(-294, -94), (294, -94), (294, 94), (-294, 94)]
    upper = [project(x, z, 0) for x, z in corners]
    lower = [project(x, z, -14) for x, z in corners]
    draw.polygon(upper[2:] + lower[2:][::-1], "#9daebe")
    draw.polygon([upper[0], upper[3], lower[3], lower[0]], "#8194a9")
    draw.polygon(upper, "#d5dfe8")
    for peg, x in zip("ABC", (-192, 0, 192)):
        disks = board.get(peg, ())
        for level, (radius, color, rank) in enumerate(disks):
            cylinder(x, 31 * level, 31 * (level + 1), radius, color)
            if rank:
                # At the center of the visible wall, the surface is one radius nearer the camera.
                cx, cy = project(x, 0, 31 * (level + 0.5))
                cy += round(radius * scale * sin(elevation))
                draw.text((cx, cy), rank, "#13253b", font=rank_font, anchor="mm",
                          stroke_width=5, stroke_fill="white")
        cylinder(x, 31 * len(disks), 243, 9, (113, 133, 151), peg=True)
        cx, _ = project(x, 0, 0)
        draw.text((cx, 358 * scale), peg, "#26384a", font=font, anchor="mm", stroke_width=scale)

    out = BytesIO()
    image.resize((640, 400), Image.Resampling.LANCZOS).save(out, format="PNG")
    return out.getvalue()
