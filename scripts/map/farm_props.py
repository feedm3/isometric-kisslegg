"""Props shared by the dressed farm scenes: fences, marks, machines, a dog.

Sizes are native pixels. A metre across the screen spans 3.8, a metre into
the scene 2.34 and a metre of height 2.99 (see docs/rendering.md).
"""

import math
from itertools import pairwise

from dressing_props import RAIL, RAIL_DARK
from neighbourhood_art import INK, LINEN

UP = 2.99  # native pixels per metre of height
EARTH = (150, 132, 92)
STEEL, STEEL_DARK = "#aab4b5", "#7d898b"
TYRE, RIM = "#3b3836", "#d9cfae"


def ease(t, start, end):
    a = min(1, max(0, (t - start) / (end - start)))
    return a * a * (3 - 2 * a)


def pulse(t, start, full, hold, end):
    """Rises from `start` to `full`, holds and has faded by `end`."""
    return ease(t, start, full) - ease(t, hold, end)


class Repaint:
    """Another coat for a finished painter: `colours(fill, z)` picks the tone.

    With `pin`, the parts keep the footing set before: a hop leaves the
    shadow on the ground.
    """

    def __init__(self, p, colours=None, pin=False):
        self.p, self.colours, self.pin = p, colours or (lambda fill, z: fill), pin

    def __getattr__(self, name):
        return getattr(self.p, name)

    def poly(self, pts, fill, z=0.1):
        self.p.poly(pts, self.colours(fill, z), z)

    def line(self, pts, fill, width=0.25, z=0.7):
        self.p.line(pts, self.colours(fill, z), width, z)

    def oval(self, x, y, rx, ry, fill, z=0.1):
        self.p.oval(x, y, rx, ry, self.colours(fill, z), z)

    def ground(self, y=None, rise=None):
        if not self.pin:
            self.p.ground(y, rise)

    def scaled(self, factor, x=0, y=0, z=0):
        return Repaint(self.p.scaled(factor, x, y, z), self.colours, self.pin)


def along(a, b, t):
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def rail_fence(p, a, b, *, bay=7.0, rails=(1.5, 2.9), height=3.6, skip=()):
    """A post-and-rail fence between two ground points, 1.2 m tall.

    Rails are painted in short pieces that each meet the ground beneath
    them, so the shadow of a run across the slope stays parallel to it.
    `skip` names the bays that stay open, for a gate.
    """
    count = max(1, round(math.dist(a, b) / bay))
    posts = [along(a, b, i / count) for i in range(count + 1)]
    for i, (start, end) in enumerate(pairwise(posts)):
        if i in skip:
            continue
        for j in range(6):
            (x0, y0), (x1, y1) = (
                along(start, end, j / 6),
                along(start, end, (j + 1) / 6),
            )
            p.ground((y0 + y1) / 2)
            for rail in rails:
                p.line([(x0, y0 - rail), (x1, y1 - rail)], RAIL_DARK, 0.42, rail / UP)
                p.line(
                    [(x0, y0 - rail - 0.1), (x1, y1 - rail - 0.1)],
                    RAIL,
                    0.22,
                    rail / UP,
                )
    for x, y in posts:
        p.ground(y)
        p.line([(x, y), (x, y - height)], RAIL_DARK, 0.62, height / UP)
        p.line([(x - 0.12, y), (x - 0.12, y - height)], RAIL, 0.3, height / UP)
        p.oval(x, y - height, 0.31, 0.16, "#b89268", height / UP)
    return posts


def tube_gate(p, a, b, *, height=3.5):
    """A galvanised field gate between two posts, 1.17 m tall, with a brace."""
    bars = (0.5, 1.5, 2.5, height)
    for j in range(8):
        (x0, y0), (x1, y1) = along(a, b, j / 8), along(a, b, (j + 1) / 8)
        p.ground((y0 + y1) / 2)
        for bar in bars:
            p.line(
                [(x0, y0 - bar), (x1, y1 - bar)],
                STEEL,
                0.26 if bar in (0.5, height) else 0.16,
                bar / UP,
            )
        # The brace climbs from the hinge to the latch.
        low, high = 0.5 + (height - 0.5) * j / 8, 0.5 + (height - 0.5) * (j + 1) / 8
        p.line([(x0, y0 - low), (x1, y1 - high)], STEEL_DARK, 0.16, low / UP)
    for x, y in (a, b):
        p.ground(y)
        p.line([(x, y - 0.3), (x, y - height)], STEEL, 0.3, height / UP)


def hoofprints(p, points, tone=(*EARTH, 200)):
    """Paired prints along a path of ground points, a stride apart."""
    p.ground()
    for i, ((x0, y0), (x1, y1)) in enumerate(pairwise(points)):
        length = math.dist((x0, y0), (x1, y1))
        for k in range(max(1, round(length / 1.9))):
            x, y = along((x0, y0), (x1, y1), k / max(1, round(length / 1.9)))
            side = 0.42 if (i + k) % 2 else -0.42
            nx, ny = -(y1 - y0) / length, (x1 - x0) / length
            p.oval(x + side * nx, y + side * ny * 0.6, 0.3, 0.2, tone, 0.02)


def droppings(p, x, y):
    p.ground()
    for dx, dy in ((0, 0), (0.42, 0.1), (-0.36, 0.14), (0.1, -0.2), (0.2, 0.3)):
        p.oval(x + dx, y + dy, 0.26, 0.19, "#6b5236", 0.04)
    p.oval(x + 0.05, y - 0.12, 0.2, 0.12, "#8a6d49", 0.05)


def wheel(p, x, y, radius, *, tread=0.55, hub=RIM, z=0.3):
    """A tyre seen side-on, standing on row y. `radius` is across the screen."""
    ry = radius * UP / 3.8
    p.ground(y)
    p.oval(x, y - ry, radius, ry, TYRE, z)
    p.oval(x, y - ry, radius - tread, ry - tread * 0.8, hub, z + 0.01)
    p.oval(x, y - ry, 0.3, 0.26, INK, z + 0.02)


def wheelbarrow(p, x, y, load="#6b5236"):
    """A muck barrow, 1.5 m from wheel to handles, with a fork stuck in."""
    p.ground(y)
    p.line([(x + 1.2, y - 0.95), (x + 3.6, y - 1.75)], "#6d7b7a", 0.2, 0.4)
    p.line([(x + 2.0, y - 0.9), (x + 2.15, y)], "#6d7b7a", 0.2, 0.2)
    p.poly(
        [
            (x - 0.9, y - 2.0),
            (x + 2.3, y - 2.0),
            (x + 1.7, y - 0.8),
            (x - 0.2, y - 0.8),
        ],
        "#4f8f6b",
        0.4,
    )
    p.line([(x - 0.9, y - 2.0), (x + 2.3, y - 2.0)], "#3f7557", 0.2, 0.62)
    if load:
        p.oval(x + 0.7, y - 2.1, 1.3, 0.5, load, 0.66)
        p.oval(x + 0.4, y - 2.3, 0.6, 0.3, "#8a6d49", 0.68)
    p.oval(x - 1.0, y - 0.62, 0.66, 0.62, TYRE, 0.2)
    p.oval(x - 1.0, y - 0.62, 0.3, 0.28, "#c9c2a8", 0.21)
    # The fork stands in the load.
    p.line([(x + 1.0, y - 2.2), (x + 1.9, y - 5.1)], "#a9824f", 0.2, 1.2)
    for dx in (-0.3, 0, 0.3):
        p.line([(x + 1.0 + dx, y - 2.75), (x + 0.88 + dx, y - 2.1)], INK, 0.1, 0.8)


def bathtub(p, x, y, *, length=6.4):
    """An old enamel bath as a drinking trough, 1.7 m long and 0.6 m tall."""
    half = length / 2
    p.ground(y)
    for side in (-1, 1):
        p.line(
            [(x + side * (half - 0.9), y), (x + side * (half - 0.9), y - 0.5)],
            INK,
            0.3,
            0.1,
        )
    p.poly(
        [
            (x - half, y - 1.8),
            (x + half, y - 1.8),
            (x + half - 0.5, y - 0.4),
            (x - half + 0.7, y - 0.4),
        ],
        "#dfe3da",
        0.4,
    )
    p.ground(y, rise=1.8)
    p.oval(x, y - 1.8, half, 0.7, LINEN, 0.6)
    p.oval(x, y - 1.76, half - 0.35, 0.48, "#7fb7c9", 0.61)
    p.line([(x - 1.4, y - 1.86), (x + 0.5, y - 1.9)], "#d6eef2", 0.12, 0.62)
    p.ground(y)
    p.line(
        [(x + half - 0.5, y - 1.9), (x + half - 0.5, y - 2.5)], STEEL_DARK, 0.16, 0.8
    )
    p.line([(x + half - 0.9, y - 2.5), (x + half - 0.2, y - 2.5)], STEEL, 0.16, 0.84)


def dog(p, x, y, *, look=1.0, up=0.0, bark=0.0, wag=0.0):
    """A sitting dog. Scale it to 0.72 for a collie, 0.7 m to the ears.

    `look` turns the muzzle from -1 (left) to 1 (right), `up` raises the
    forehand onto straight legs and `bark` opens the mouth.
    """
    lift = 0.8 * up
    black, white = "#3d3a38", "#f1ead8"
    p.ground(y)
    p.line([(x - 1.1, y - 0.3), (x - 1.9, y - 0.55 - 0.6 * wag)], black, 0.3, 0.12)
    p.oval(x - 1.95, y - 0.6 - 0.6 * wag, 0.2, 0.18, white, 0.13)
    p.oval(x - 0.5, y - 0.62, 0.95, 0.62, black, 0.2)
    p.line([(x - 0.4, y - 0.8), (x + 0.3, y - 1.45 - lift)], black, 1.0, 0.4)
    for dx in (0.2, 0.62):
        p.line([(x + dx, y - 1.3 - lift), (x + dx + 0.05, y - 0.05)], white, 0.26, 0.3)
        p.oval(x + dx + 0.12, y - 0.07, 0.22, 0.12, white, 0.05)
    p.oval(x + 0.4, y - 1.3 - lift, 0.42, 0.5, white, 0.42)
    hx, hy = x + 0.5 + 0.2 * look, y - 2.05 - lift
    for side in (-1, 1):
        p.poly(
            [
                (hx + side * 0.2, hy - 0.35),
                (hx + side * 0.52, hy - 0.86),
                (hx + side * 0.56, hy - 0.2),
            ],
            black,
            0.72,
        )
    p.oval(hx, hy, 0.55, 0.5, black, 0.7)
    nx, ny = hx + 0.62 * look, hy + 0.16 - 0.22 * bark
    p.line([(hx, hy + 0.12), (nx, ny)], white, 0.44, 0.72)
    if bark > 0.3:
        p.line([(hx + 0.3 * look, hy + 0.4), (nx, ny + 0.4)], "#b4483c", 0.16, 0.71)
    p.oval(nx + 0.12 * look, ny - 0.05, 0.14, 0.12, INK, 0.74)
    p.oval(hx + 0.2 * look, hy - 0.1, 0.08, 0.09, LINEN, 0.75)
