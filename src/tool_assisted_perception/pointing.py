"""The pointing task: where does a short arrow's line cross a ruler?

A scene is a blue arrow on the left and a vertical ruler on the right, numbered 0 at
the top to 100 at the bottom. The answer is the number at which the arrow's shaft,
extended in a straight line, crosses the ruler. The arrow stops well short of it.

Each scene has a mirrored twin, flipped top to bottom with the ruler's numbers left
in place, whose answer is 100 minus the original. A pair counts as one scene.

`reference_crossing` solves an image from its pixels alone. It is the check that the
answer can be recovered from what a model is actually sent.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from io import BytesIO
from random import Random

from PIL import Image, ImageDraw, ImageFont

SIZE = 1024
SCALE = 4  # drawn at four times the size and averaged down, for smooth edges
BACKGROUND = (250, 250, 247)
INK = (25, 25, 25)
ARROW = (30, 90, 200)

RULER_X = 920.0
RULER_TOP = 112.0  # the 0 mark
UNIT = 8.0  # pixels per ruler unit, so the 100 mark is at y = 912
ARROW_LENGTH = 160.0  # tail to tip, about a fifth of the way to the ruler
SHAFT_WIDTH = 6.0
HEAD_LENGTH = 26.0
HEAD_HALF_WIDTH = 11.0


@dataclass(frozen=True)
class Scene:
    id: str
    pair: str
    center_x: float
    center_y: float
    crossing: float  # ruler units, the ground truth

    @property
    def direction(self) -> tuple[float, float]:
        dx, dy = RULER_X - self.center_x, ruler_y(self.crossing) - self.center_y
        length = math.hypot(dx, dy)
        return dx / length, dy / length

    def mirrored(self) -> "Scene":
        return Scene(self.id[:-1] + "b", self.pair, self.center_x, SIZE - self.center_y,
                     100.0 - self.crossing)


def ruler_y(value: float) -> float:
    return RULER_TOP + UNIT * value


def development_scenes(count: int = 5) -> list[Scene]:
    """Scenes for probes and for building tools. Confirmatory runs need other seeds."""
    scenes = []
    # One crossing from each band of the ruler between 8 and 45, so that the answers
    # are spread out. Near 50 a scene and its mirror would have almost the same answer.
    band = (45.0 - 8.0) / count
    for index in range(1, count + 1):
        rng = Random(f"tap-pointing-dev-v1-{index}")
        crossing = rng.uniform(8.0 + band * (index - 1), 8.0 + band * index)
        if rng.random() < 0.5:  # which of the pair gets the low answer
            crossing = 100.0 - crossing
        scene = Scene(f"dev{index:02d}a", f"dev{index:02d}", rng.uniform(140.0, 300.0),
                      rng.uniform(262.0, 762.0), crossing)
        scenes += [scene, scene.mirrored()]
    return scenes


def render(scene: Scene) -> bytes:
    """PNG bytes for a scene. Coordinates are continuous, with pixel centres at .5."""
    s = SCALE
    image = Image.new("RGB", (SIZE * s, SIZE * s), BACKGROUND)
    draw = ImageDraw.Draw(image)

    def box(x0: float, y0: float, x1: float, y1: float) -> None:
        draw.rectangle([round(x0 * s), round(y0 * s), round(x1 * s) - 1, round(y1 * s) - 1], fill=INK)

    box(RULER_X - 1.5, RULER_TOP - 1.5, RULER_X + 1.5, ruler_y(100) + 1.5)
    font = ImageFont.load_default(size=22 * s)
    for value in range(101):
        y = ruler_y(value)
        if value % 10 == 0:
            box(RULER_X, y - 1.5, RULER_X + 22, y + 1.5)
            draw.text(((RULER_X + 30) * s, y * s), str(value), fill=INK, font=font, anchor="lm")
        elif value % 5 == 0:
            box(RULER_X, y - 1, RULER_X + 14, y + 1)
        else:
            box(RULER_X, y - 1, RULER_X + 8, y + 1)

    ux, uy = scene.direction
    px, py = -uy, ux  # across the shaft

    def at(along: float, across: float) -> tuple[float, float]:
        return ((scene.center_x + along * ux + across * px) * s,
                (scene.center_y + along * uy + across * py) * s)

    half, neck = ARROW_LENGTH / 2, ARROW_LENGTH / 2 - HEAD_LENGTH
    draw.polygon([at(-half, -SHAFT_WIDTH / 2), at(neck, -SHAFT_WIDTH / 2),
                  at(neck, SHAFT_WIDTH / 2), at(-half, SHAFT_WIDTH / 2)], fill=ARROW)
    draw.polygon([at(neck, -HEAD_HALF_WIDTH), at(half, 0), at(neck, HEAD_HALF_WIDTH)], fill=ARROW)

    output = BytesIO()
    image.resize((SIZE, SIZE), Image.Resampling.BOX).save(output, format="PNG", optimize=True)
    return output.getvalue()


def reference_crossing(png: bytes) -> float:
    """Solve an image from its pixels: fit the arrow's axis, find the ruler, intersect."""
    image = Image.open(BytesIO(png)).convert("RGB")
    width, height = image.size
    pixels = image.load()

    # Arrow: weight each pixel by how blue it is, then take the principal axis.
    total = sx = sy = sxx = sxy = syy = 0.0
    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            if b - r > 20:  # the background and the ink are both near zero
                w = (b - r) / (ARROW[2] - ARROW[0])
                cx, cy = x + 0.5, y + 0.5
                total += w
                sx += w * cx
                sy += w * cy
                sxx += w * cx * cx
                sxy += w * cx * cy
                syy += w * cy * cy
    mx, my = sx / total, sy / total
    cxx, cxy, cyy = sxx / total - mx * mx, sxy / total - mx * my, syy / total - my * my
    angle = 0.5 * math.atan2(2 * cxy, cxx - cyy)
    ux, uy = math.cos(angle), math.sin(angle)

    # Ruler: the columns that are dark for most of the image's height, then the rows
    # where a long tick leaves the line. The first and last are the 0 and 100 marks.
    def dark(x: int, y: int) -> bool:
        return max(pixels[x, y]) < 128

    columns = [x for x in range(width) if sum(dark(x, y) for y in range(height)) > height // 2]
    line_x = (columns[0] + columns[-1] + 1) / 2
    probe = columns[-1] + 18  # past the short and medium ticks, inside the long ones
    rows = [y for y in range(height) if dark(probe, y)]
    top = [y for y in rows if y - rows[0] < 6]
    bottom = [y for y in rows if rows[-1] - y < 6]
    y0, y100 = (top[0] + top[-1] + 1) / 2, (bottom[0] + bottom[-1] + 1) / 2

    y_cross = my + (line_x - mx) * uy / ux
    return (y_cross - y0) / (y100 - y0) * 100.0


ANSWER = re.compile(r"^\s*CROSSING:\s*(-?\d+(?:\.\d+)?)\s*$", re.MULTILINE)


def parse_answer(text: str) -> float | None:
    """The last line of the form `CROSSING: 12.3`, or nothing."""
    found = ANSWER.findall(text or "")
    return float(found[-1]) if found else None


def angular_error(scene: Scene, answer: float) -> float:
    """Degrees between the true line and the line from the arrow to the answered mark.

    Positive when the answer is further down the ruler than the truth.
    """
    dx = RULER_X - scene.center_x
    true = math.atan2(ruler_y(scene.crossing) - scene.center_y, dx)
    given = math.atan2(ruler_y(answer) - scene.center_y, dx)
    return math.degrees(given - true)


def score(scene: Scene, text: str) -> dict:
    answer = parse_answer(text)
    if answer is None:
        return {"outcome": "no_answer"}
    return {
        "outcome": "answered",
        "answer": answer,
        "error_units": round(answer - scene.crossing, 3),
        "error_degrees": round(angular_error(scene, answer), 3),
    }
