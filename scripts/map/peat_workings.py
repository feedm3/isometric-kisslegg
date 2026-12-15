"""Historical Burgermoos scene in native map pixels around the cart's anchor."""

import gzip
import json
from math import cos, sin, tau
from random import Random

import numpy as np
from moor_scenes import RAIL_HEAD_WIDTH, RAIL_OFFSET, TRACK_END, sod, track_point
from neighbourhood_art import INK, WOOD, Paint, person
from PIL import Image, ImageDraw, ImageFilter
from raster import SCALE, A, B, C, D
from venue_survey import PACKS, SPAN, cell, elevation, tree_models

# The treeline screens both ends of the workings. Keep the wash off the trail.
LEFT, TOP, WIDTH, HEIGHT = -114, -81, 240, 172
DENSITY = 12


class Clearing(Paint):
    def __init__(self):
        super().__init__(2 * DENSITY)
        self.image = Image.new("RGBA", (WIDTH * self.d, HEIGHT * self.d))
        self.pen = ImageDraw.Draw(self.image)
        self.height = Image.new("L", self.image.size)
        self.heights = ImageDraw.Draw(self.height)
        self.stand = Image.new("I", self.image.size)
        self.stands = ImageDraw.Draw(self.stand)
        self.rng = Random(1860)

        noise = np.random.default_rng(1860)
        self.variation = sum(
            np.asarray(
                Image.fromarray(
                    noise.normal(0, sigma, (HEIGHT // size, WIDTH // size)).astype("f")
                ).resize((WIDTH * 2, HEIGHT * 2), Image.Resampling.BICUBIC)
            )
            for size, sigma in [(5, 28), (2, 13)]
        )

    def xy(self, x, y):
        return round((x - LEFT) * self.d), round((y - TOP) * self.d)

    def shape(self, method, pts, fill, z, width=0):
        # A translucent shadow or tuft must darken what's already painted,
        # including the peat and timber. Drawing RGBA directly punches holes.
        if not isinstance(fill, tuple):
            return super().shape(method, pts, fill, z, width)
        points = [self.xy(x, y) for x, y in pts]
        xs, ys = zip(*points)
        left, top = min(xs), min(ys)
        layer = Image.new("RGBA", (max(xs) - left + 1, max(ys) - top + 1))
        getattr(ImageDraw.Draw(layer), method)(
            [(x - left, y - top) for x, y in points], fill
        )
        self.image.alpha_composite(layer, (left, top))

    def wash(self, centres, colour, blur):
        # Break up the transition using the same two scales of hummocks across
        # all the colour layers. Work at base resolution for broad shading.
        mask = Image.new("L", (WIDTH * 2, HEIGHT * 2))
        pen = ImageDraw.Draw(mask)
        for x, y, rx, ry in centres:
            pen.ellipse(
                (
                    (x - rx - LEFT) * 2,
                    (y - ry - TOP) * 2,
                    (x + rx - LEFT) * 2,
                    (y + ry - TOP) * 2,
                ),
                255,
            )
        field = np.asarray(mask.filter(ImageFilter.GaussianBlur(2 * blur)), float)
        coverage = np.clip((field - 12 + self.variation) * 1.1, 0, 255)
        alpha = np.uint8(np.minimum(coverage, field * 2) * colour[3] / 255)
        layer = Image.new("RGBA", self.image.size, colour)
        layer.putalpha(
            Image.fromarray(alpha).resize(self.image.size, Image.Resampling.BILINEAR)
        )
        self.image.alpha_composite(layer)

    def sedge(self, x, y, size, cotton=False):
        rng = self.rng
        h = 0.76 * size
        # Each blade has a dark foot, a folded face and a bent tip.
        p = self
        p.poly(
            [
                (x - h * 0.52, y),
                (x + h * 0.45, y - h * 0.35),
                (x + h * 1.1, y - h * 0.2),
                (x + h * 0.48, y + h * 0.14),
                (x - h * 0.21, y + h * 0.12),
            ],
            (62, 71, 36, 95),
        )
        tones = rng.choice(
            [
                ("#435533", "#677b38", "#98a54c", "#c3c36a"),
                ("#4e5e30", "#788537", "#b3ab4a", "#dbca75"),
                ("#385638", "#547846", "#829951", "#b3b764"),
            ]
        )
        lean = rng.uniform(-0.2, 0.28)
        for i in range(10):
            base = x + rng.uniform(-0.36, 0.36) * h
            side = rng.uniform(-1, 1)
            dy = h * rng.uniform(0.52, 1.04) * (1 - 0.42 * abs(side))
            dx = h * (lean + side * 0.69)
            root = y + rng.uniform(-0.1, 0.12) * h
            w = rng.uniform(0.06, 0.14) * h
            tip = (base + dx, root - dy)
            joint = (base + dx * 0.41, root - dy * 0.79)
            p.poly(
                [
                    (base - w, root),
                    joint,
                    tip,
                    (joint[0] + w, joint[1] + w),
                    (base + w, root),
                ],
                tones[i % 3],
            )
            if i % 2:
                p.poly(
                    [
                        (base, root - 0.04),
                        joint,
                        tip,
                        (joint[0] + w * 0.52, joint[1] + w * 0.61),
                    ],
                    tones[3],
                )
        if cotton:
            for i in range(rng.randint(2, 4)):
                off = rng.uniform(-0.5, 0.5)
                u, v = x + off, y - rng.uniform(1.16, 1.8)
                p.line(
                    [(x + off * 0.35, y), (x + off * 0.55, (v + y) / 2), (u, v)],
                    "#6a7136",
                    0.068,
                )
                p.oval(u, v, 0.135, 0.18, "#d4c397")
                p.oval(u - 0.035, v - 0.04, 0.107, 0.14, "#fff9de")

    def fringe(self, centres):
        for x, y in centres:
            for i in range(self.rng.randint(7, 14)):
                self.sedge(
                    x + self.rng.uniform(-3.3, 3.3),
                    y + self.rng.uniform(-1, 1),
                    self.rng.uniform(0.65, 1.95),
                    i == 2 and self.rng.random() < 0.72,
                )


def banks(p):
    # Damp soil spreads along the old cuts and through gaps in the canopy.
    p.wash(
        [
            (-64, -27, 34, 25),
            (-25, -42, 43, 20),
            (10, -30, 42, 24),
            (56, -24, 36, 22),
            (65, 2, 38, 27),
            (32, 26, 38, 28),
            (16, 45, 33, 23),
            (-23, 45, 38, 18),
            (-58, 23, 31, 24),
        ],
        (110, 133, 66, 143),
        6.2,
    )
    p.wash(
        [
            (-53, -38, 37, 11),
            (-21, -48, 32, 12),
            (-67, -17, 21, 10),
            (19, -34, 33, 13),
            (59, 8, 36, 12),
            (31, 24, 16, 12),
            (-51, 18, 24, 15),
            (3, 42, 48, 13),
            (17, 57, 20, 10),
        ],
        (76, 106, 65, 136),
        3.3,
    )
    p.wash(
        [
            (-46, -22, 27, 6),
            (-25, -26, 14, 7),
            (-35, -12, 6, 9),
            (6, -20, 17, 6),
            (15, -13, 6, 9),
            (44, -2, 16, 6),
            (53, -6, 9, 7),
            (14, 6, 25, 5),
            (-8, 34, 13, 6),
            (-45, 6, 8, 8),
        ],
        (157, 118, 69, 154),
        2.2,
    )
    p.wash(
        [
            (-34, 1, 39, 20),
            (-15, 13, 38, 19),
            (11, -6, 39, 19),
            (41, -12, 21, 15),
            (-50, -13, 20, 11),
            (33, 11, 17, 12),
        ],
        (123, 145, 73, 118),
        5,
    )
    p.wash(
        [
            (-29, 11, 22, 10),
            (-13, 15, 28, 8),
            (-40, -5, 24, 7),
            (-10, 6, 13, 7),
            (-46, 8, 14, 9),
            (8, 19, 21, 10),
        ],
        (88, 112, 64, 145),
        2.6,
    )
    p.wash(
        [
            (-20, -4, 18, 6),
            (2, -5, 15, 6),
            (18, -4, 14, 5),
            (37, -10, 17, 4),
            (-49, -3, 20, 3),
            (-64, 2, 15, 2.2),
            (50, -11, 9, 3),
        ],
        (158, 123, 75, 166),
        1.9,
    )
    # Russet moss, scattered grasses and occasional cotton grass. Reserve
    # the densest growth for the margins of the flooded workings.
    rng = p.rng
    for cx, cy, rx, ry in [(-44, -6, 32, 19), (-13, 10, 37, 23), (24, -5, 43, 23)]:
        for _ in range(55):
            a = rng.random() * tau
            r = rng.uniform(0.55, 1.12)
            x, y = cx + cos(a) * r * rx, cy + sin(a) * r * ry
            for i in range(rng.randint(2, 6)):
                u, v = x + rng.uniform(-2.2, 2.2), y + rng.uniform(-0.8, 0.8)
                w = rng.uniform(0.24, 0.88)
                color = rng.choice(
                    [(139, 131, 59, 86), (104, 124, 62, 107), (173, 138, 69, 105)]
                )
                if i % 2 or (-67 < u < 18 and -7 < v < 28):
                    p.oval(u, v, w * 1.3, w * 0.36, color)
                if i % 2:
                    p.sedge(u, v, rng.uniform(0.56, 1.22))
    p.fringe(
        [
            (-59, -11),
            (-34, -13),
            (-22, -9),
            (13, -15),
            (25, -11),
            (53, -14),
            (19, 10),
            (-51, 10),
            (-63, 3),
            (-17, 28),
            (22, 18),
            (43, 7),
        ]
    )


def bank_curve(points):
    # Round off eroded corners while retaining the wider bays and inlets.
    a = np.asarray(points)
    for _ in range(2):
        b = np.roll(a, -1, axis=0)
        a = np.stack([a * 0.75 + b * 0.25, a * 0.25 + b * 0.75], axis=1).reshape(-1, 2)
    return a


def cut(p, x, y, length, width, depth):
    """A stepped cut face, dark strata and shallow sky reflections below the lip."""
    rng = p.rng

    def at(u, v):
        return x + u + 0.58 * v, y + v - 0.12 * u

    def patch(points, colour):
        p.poly([at(u, v) for u, v in points], colour)

    # Spade-width notches break up the working face.
    edge = [(0, 0)]
    v = 0
    for i in range(1, round(length / 3)):
        u = i * 3 + rng.uniform(-0.5, 0.5)
        edge.append((u, v))
        v = rng.uniform(-0.66, 0.42)
        edge.append((u, v))
    edge.append((length, v))
    shore = [
        (length, width * 0.5),
        (length - 1.6, width * 0.56),
        (length - 1.9, width * 0.88),
    ]
    shore.extend(
        (u, width + rng.uniform(-0.85, 0.85)) for u in range(int(length) - 3, 1, -2)
    )
    shore.extend([(0, width * 0.73), (0, width * 0.4)])
    # Let the moss follow the rounded, flooded margin while the spade cuts
    # along the working face remain sharp.
    bank = bank_curve(edge + shore)
    patch(bank, "#74623f")
    patch(bank * (0.966, 0.94) + (length * 0.017, 0), "#493731")
    for offset, colour in [
        (depth, "#624335"),
        (depth * 0.63, "#805438"),
        (0.4, "#a27948"),
    ]:
        p.poly(
            [at(u, v) for u, v in edge]
            + [(a, b + offset) for a, b in reversed([at(u, v) for u, v in edge])],
            colour,
        )
    for u in np.arange(0.5, length, 0.83):
        a, b = at(u, 0.48)
        p.line(
            [(a, b), (a, b + depth * rng.uniform(0.2, 0.86))],
            rng.choice(("#604231", "#90603e")),
            0.12,
        )
    water = [(0.64, depth + 0.62), (length - 1, depth + 0.4)]
    patch(bank_curve(water + [(u + 0.25, v - 0.44) for u, v in shore[1:]]), "#403f32")
    patch(
        bank_curve(
            [
                (1.2, depth + 1),
                (length * 0.61, depth + 0.8),
                (length - 2.8, depth + 1.3),
                (length - 4, width - 0.83),
                (length * 0.37, width - 0.61),
                (2, width - 1.14),
            ]
        ),
        "#56594a",
    )
    for _ in range(int(length * 1.3)):
        u, v = rng.uniform(1.7, length - 3.1), rng.uniform(depth + 1.1, width - 1.15)
        a, b = at(u, v)
        p.line(
            [(a - 0.5, b), (a + rng.uniform(0.1, 1.5), b - 0.08)],
            rng.choice(("#686f5d", "#adb09a", "#42483f", "#848e7a")),
            0.14,
        )
    for u, v in shore:
        a, b = at(u, v)
        p.sedge(a, b, rng.uniform(0.72, 1.32))
        if rng.random() < 0.7:
            p.sedge(a, b, rng.uniform(0.55, 1.45), rng.random() < 0.18)
    p.fringe(
        [at(0, width * 0.5), at(length - 1, width * 0.8), at(length, width * 0.36)]
    )


def stack(p, x, y, count, rows):
    p.ground(y + 0.1 * count * 0.54)
    for row in range(rows):
        for i in range(count - row):
            dx = 1.09 * i + 0.54 * row
            sod(
                p,
                x + dx,
                y + 0.1 * dx - 0.48 * row + p.rng.uniform(-0.055, 0.055),
                0.14 + row * 0.14,
            )


def shelter(p, x, y):
    # Open timber bays under a pitched, weathered board roof.
    def at(u, v, h=0):
        return x + 1.38 * u + v * 0.57, y - 0.166 * u + 1.33 * v - 1.25 * h

    def shade(u, v, h):
        # Regional sun vector in east/north metres per metre of elevation.
        a, b = at(u, v)
        height = 1.25 * h / D
        return a + height * (A * 0.55 - B * 0.35), b - height * C * (
            B * 0.55 + A * 0.35
        )

    p.poly(
        [
            at(0, 0),
            shade(-1, -1, 7),
            shade(15, -1, 7),
            shade(15, 2.5, 10),
            shade(15, 6, 7),
            at(14, 5),
            at(0, 5),
        ],
        (53, 44, 33, 78),
    )
    p.poly([at(0, 0), at(15, 0), at(15, 0, 7), at(0, 0, 7)], "#4e392c")
    for u in range(15):
        p.line([at(u, 0), at(u, 0, 7)], "#634634", 0.13)
    p.poly([at(0, 0), at(15, 0), at(14, 5), at(0, 5)], "#635039")
    for u in (0, 7, 14):
        p.line([at(u, 5), at(u, 5, 7.5)], INK, 0.68)
        p.line([at(u - 0.14, 5), at(u - 0.14, 5, 7.5)], "#be8750", 0.25)
        for side in (-1, 1):
            if 0 <= u + side * 2 <= 14:
                p.line([at(u, 5, 4.6), at(u + side * 2, 5, 7)], "#926342", 0.44)
    for height in (0.18, 2.82):
        p.line([at(0, 5, height), at(14, 5, height)], "#362819", 0.58)
        p.line([at(0, 5, height + 0.12), at(14, 5, height + 0.12)], "#bd8953", 0.18)
        for u, rows in [(0.85, 5), (7.85, 4)]:
            x0, y0 = at(u, 5, height + 0.49)
            for row in range(rows):
                for i in range(7 - row):
                    dx = 1.09 * i + 0.54 * row
                    sod(p, x0 + dx, y0 - 0.12 * dx - 0.48 * row, height / 2)

    p.poly([at(-1, -1, 7), at(-1, 2.5, 10), at(-1, 6, 7)], "#a57041")
    p.poly([at(-1, 2.5, 10), at(15, 2.5, 10), at(15, 6, 7), at(-1, 6, 7)], "#795043")
    for i in range(-1, 15):
        for j in range(4):
            a = 2.5 + j * 0.875
            u = i + (j % 2) * 0.4

            def roof(x, v):
                return at(min(15, x), v, 10 - (v - 2.5) * 3 / 3.5)

            p.poly(
                [
                    roof(u, a),
                    roof(u + 0.97, a),
                    roof(u + 0.97, a + 0.81),
                    roof(u, a + 0.81),
                ],
                p.rng.choice(("#844d37", "#9a5d40", "#91573e", "#a96c48")),
            )
            p.line([roof(u, a + 0.79), roof(u + 0.95, a + 0.79)], "#6b4034", 0.08)
    for v, h in [(2.5, 10), (6, 7)]:
        p.line([at(-1, v, h), at(15, v, h)], "#d39b62", 0.41)
    p.line([at(-1, -1, 7), at(-1, 2.5, 10), at(-1, 6, 7)], "#efc181", 0.46)


def railway(p):
    def strip(start, end, centre, width, colour, height=0):
        points = np.linspace(start, end, max(2, int((end - start) * 8) + 1))
        p.poly(
            [track_point(s, centre - width / 2, height) for s in points]
            + [track_point(s, centre + width / 2, height) for s in reversed(points)],
            colour,
        )

    strip(-1.32, TRACK_END, 0, 1.42, (117, 94, 58, 139))
    strip(-1.32, TRACK_END, 0, 1.12, "#94764e")
    for _ in range(470):
        s = p.rng.uniform(-0.72, TRACK_END)
        offset = p.rng.uniform(-0.83, 0.83)
        u, v = track_point(s, offset)
        p.oval(
            u,
            v,
            p.rng.uniform(0.08, 0.25),
            0.09,
            p.rng.choice(("#806143", "#aa8d64", "#c1a477", "#74563e")),
        )
    for s in np.arange(-1.26, TRACK_END, 0.64):
        strip(s - 0.09, s + 0.09, 0, 1.21, "#4f3e31")
        strip(
            s - 0.085,
            s + 0.085,
            0,
            1.19,
            p.rng.choice(("#795437", "#8b6341", "#996e48")),
            0.062,
        )
        strip(s - 0.082, s - 0.057, 0, 1.19, "#c09866", 0.065)
        for side in (-1, 1):
            strip(s - 0.067, s + 0.067, side * RAIL_OFFSET, 0.19, "#433c35", 0.072)
    for side in (-1, 1):
        offset = side * RAIL_OFFSET
        strip(-1.38, TRACK_END, offset, 0.105, "#42362e", 0.077)
        strip(-1.38, TRACK_END, offset, 0.077, "#59392c", 0.12)
        strip(-1.38, TRACK_END, offset, RAIL_HEAD_WIDTH, "#d4cdb0", 0.166)

    for side in (-1, 1):
        p.line(
            [track_point(-1.28, side * 0.42), track_point(-1.28, side * 0.42, 0.44)],
            WOOD,
            0.37,
        )
    p.line([track_point(-1.28, side * 0.51, 0.42) for side in (-1, 1)], "#5b3e2e", 0.48)
    p.line([track_point(-1.28, side * 0.51, 0.49) for side in (-1, 1)], "#cf9563", 0.14)


def old_pool(p):
    # The far end has grown back in. Only a short section of the old
    # straight bank remains between the flooded shelves.
    shore = [
        (-35, 20),
        (-27, 18),
        (-21, 18.3),
        (-19, 16.9),
        (-7, 15.4),
        (-4, 16.3),
        (8, 14.7),
        (12, 12.5),
        (19, 13.2),
        (21, 15.6),
        (18, 16.3),
        (14, 20),
        (11, 20.8),
        (10, 22.4),
        (3, 23.2),
        (-2, 25.8),
        (-11, 26.4),
        (-16, 28.5),
        (-23, 27.5),
        (-25, 25),
        (-30, 25.3),
    ]
    bank = bank_curve(shore)
    p.poly(bank, "#63713c")
    p.poly(bank * (0.974, 0.925) + (-0.2, 1.52), "#46503e")
    p.poly(
        bank_curve(
            [
                (-21, 20),
                (-18, 17.4),
                (-7, 16),
                (-4, 17.4),
                (11, 15),
                (15, 14.5),
                (11, 18.9),
                (5, 20.2),
                (1, 22.6),
                (-16, 25.3),
                (-28, 22.6),
            ]
        ),
        "#677260",
    )
    p.poly([(-20, 17), (-7, 15.3), (-5, 17.2), (-18.5, 19)], "#624432")
    p.line([(-20, 17), (-7, 15.3)], "#987144", 0.51)
    p.fringe([(-19, 17), (-12, 16), (-4, 16), (1, 15), (9, 14), (-12, 26)])
    for x, y in shore:
        p.sedge(x - 0.8, y + 0.12, p.rng.uniform(0.9, 1.7))
        p.sedge(x, y, p.rng.uniform(0.9, 2), p.rng.random() < 0.32)
    p.fringe(
        [
            (-32, 21),
            (-26, 22),
            (-23, 19),
            (-19, 26),
            (16, 15),
            (20, 13),
            (4, 22),
            (-6, 25),
        ]
    )
    for _ in range(55):
        x = p.rng.uniform(-18, 10)
        y = p.rng.uniform(17.3, 20.4) - 0.14 * x
        p.line(
            [(x, y), (x + p.rng.uniform(0.3, 2.1), y - 0.1)],
            p.rng.choice(("#bac6aa", "#536050", "#879887")),
            0.13,
        )
    for x, y in [(-18, 20), (-13, 24), (-1, 17.4), (7, 19.5)]:
        for i in range(9):
            u, v = x + p.rng.uniform(-2, 2), y + p.rng.uniform(-0.9, 0.9)
            p.oval(u, v, 0.45, 0.18, p.rng.choice(("#809948", "#aab557", "#677e46")))

    # Footbridge across the flooded cut, with cross boards on two bearers.
    def bridge(t, across=0, height=0):
        return -18.4 + 8.1 * t + across, 14.2 + 14.6 * t - 0.2 * across - height

    p.poly(
        [bridge(0, -1), bridge(0, 2.7), bridge(1, 2.7), bridge(1, -1)], (34, 30, 20, 73)
    )
    for side in (-1, 1):
        p.line([bridge(0, side), bridge(1, side)], "#543722", 0.51)
    for i in range(23):
        a, b = i / 23, (i + 0.94) / 23
        p.poly(
            [
                bridge(a, -1.45, 0.28),
                bridge(a, 1.45, 0.28),
                bridge(b, 1.45, 0.28),
                bridge(b, -1.45, 0.28),
            ],
            p.rng.choice(("#b88755", "#c3955f", "#aa7b51", "#c99e6e")),
        )
        p.line([bridge(a, -1.45, 0.28), bridge(a, 1.45, 0.28)], "#e5b474", 0.08)
    for t in (0, 0.5, 1):
        p.line([bridge(t, -1.43), bridge(t, -1.43, 2.84)], WOOD, 0.42)
        p.oval(*bridge(t, -1.43, 2.84), 0.23, 0.12, "#e4be8b")
    p.line(
        [
            bridge(t, -1.43, 2.56 - 0.47 * abs(sin(t * tau)))
            for t in np.linspace(0, 1, 25)
        ],
        "#836038",
        0.16,
    )
    p.fringe([bridge(1, 2.5), bridge(0, -3.5)])


def thicket(p, x, y, scale):
    """Young scrub with the faceted leaves and shadows of the forest canopy."""
    rng = p.rng
    for dx, size in [(-1.3, 0.62), (1.1, 0.8), (0, 1)]:
        r = scale * size
        a, b = x + dx * scale, y + rng.uniform(-0.45, 0.45) * scale
        p.oval(a + r * 0.6, b - 0.35 * r, 1.24 * r, 0.55 * r, (47, 55, 33, 75))
        leaf = rng.choice(
            [
                ("#56713f", "#718945", "#889f56", "#99ae63"),
                ("#46663c", "#5a7c43", "#709350", "#84a45d"),
                ("#60753a", "#819046", "#96a450", "#abb862"),
            ]
        )

        def at(u, v, a=a, b=b, r=r):
            return a + u * r, b - v * r

        rim = [
            at(u, v)
            for u, v in [
                (-1, 0.42),
                (-0.77, 1.22),
                (-0.32, 1.57),
                (0.54, 1.49),
                (0.95, 0.89),
                (0.86, 0.26),
                (0.14, 0),
                (-0.69, 0.12),
            ]
        ]
        for j, k in enumerate([2, 3, 3, 2, 1, 0, 1, 1]):
            p.poly([rim[j], rim[(j + 1) % 8], at(0.13, 0.94)], leaf[k])


def backwater(p, x, y, length, breadth):
    """Flooded trenches with moss rafts encroaching from either end."""
    rng = p.rng
    count = round(length / 2)
    banks = []
    for side in (-1, 1):
        bank = []
        for i in range(count + 1):
            t = i / count
            a = x + length * t
            b = y - 0.12 * length * t + 1.2 * sin(t * tau)
            span = breadth * (sin(t * tau / 2) ** 0.55) * rng.uniform(0.54, 1.25)
            bank.append((a, b + side * span))
        banks.append(np.asarray(bank))
    middle = (banks[0] + banks[1]) / 2
    for fraction, tone in [(1.2, "#798345"), (1, "#48563d"), (0.72, "#616e59")]:
        far, near = [middle + (edge - middle) * fraction for edge in banks]
        p.poly(bank_curve(np.vstack((far, near[::-1]))), tone)
    for i, (a, b) in enumerate(middle[2:-2], 2):
        p.line(
            [(a - 0.7, b), (a + 0.58, b - 0.1)],
            rng.choice(("#959c75", "#414f43", "#7b8967")),
            0.12,
        )
        for bank in banks:
            u, v = bank[i]
            p.sedge(u, v, rng.uniform(0.6, 1.75), rng.random() < 0.13)
            if rng.random() < 0.52:
                p.oval(u, (v + b) * 0.5, 0.53, 0.21, "#909b48")
    p.fringe([middle[1], middle[-2]])


def outer_workings(p):
    # Long parallel hand cuts on either side of the still-working yard.
    cut(p, -82, -34, 46, 8.5, 2.1)
    cut(p, -30, -40, 48, 8, 1.55)
    cut(p, 32, 10, 49, 9, 2.35)
    cut(p, -78, 13, 29, 8, 1.85)
    cut(p, 1, 34, 44, 8, 1.45)
    backwater(p, -80, -44, 35, 3.8)
    backwater(p, -28, -54, 49, 4.2)
    backwater(p, 18, -34, 36, 3.6)
    backwater(p, -76, 27, 33, 3.4)
    backwater(p, -33, 49, 42, 4.9)
    backwater(p, -4, 59, 48, 5.6)
    backwater(p, 42, 28, 44, 3.9)
    # Fresh sods laid out in low rows, separated by working aisles.
    for x, y, n, h in [
        (-57, -19, 8, 3),
        (-46, -20, 9, 4),
        (-35, -21, 6, 3),
        (-49, -16, 5, 2),
        (-39, -17, 8, 3),
        (-29, -18, 5, 2),
        (-4, -21, 7, 3),
        (5, -22, 8, 4),
        (14, -23, 6, 3),
        (30, 4, 6, 3),
        (38, 3, 9, 3),
        (49, 2, 7, 2),
        (58, 1, 5, 2),
        (-11, 34, 6, 2),
        (-3, 32, 5, 3),
    ]:
        stack(p, x, y, n, h)
    pose = person(
        p, -26, -21, 3, hat=True, lean=-0.65, hands=((1, -2.1), (1.9, -2.3)), facing=-1
    )
    sod(p, *pose(1.45, -2.3), 0.7)
    p.ground()
    p.fringe([(-37, -40), (-31, -34), (-28, -29), (-58, -25), (-14, -38)])
    # Follow the gaps between the surveyed trees with smaller plants.
    for x, y in [
        (-94, -33),
        (-84, -13),
        (-76, -50),
        (-53, -57),
        (-44, -51),
        (-34, -63),
        (-11, -62),
        (10, -67),
        (26, -53),
        (42, -48),
        (58, -39),
        (80, -22),
        (75, -13),
        (82, -11),
        (96, -16),
        (70, -5),
        (91, -9),
        (81, 7),
        (73, 16),
        (55, 21),
        (39, 18),
        (31, 28),
        (55, 42),
        (36, 49),
        (30, 64),
        (9, 70),
        (-9, 57),
        (-39, 56),
        (-48, 44),
        (-68, 37),
        (-87, 24),
        (-90, 9),
        (-57, 6),
        (-18, -30),
        (10, -29),
    ]:
        p.fringe([(x, y), (x + 3, y + 1.6)])
        if p.rng.random() < 0.8:
            thicket(p, x, y, p.rng.uniform(1, 2.55))


def woodland(p, point):
    """Use the published regional shadow rings and tree meshes at paint density."""
    col, row = (int(value // SPAN) for value in point)
    ox, oy = col * SPAN - point[0], row * SPAN - point[1]
    _, trees, _ = cell(col, row)
    if not (
        -ox + LEFT > 0
        and -oy + TOP > 0
        and -ox + LEFT + WIDTH < SPAN
        and -oy + TOP + HEIGHT < SPAN
    ):
        raise ValueError("Check Burgermoos clearing against the new regional survey")
    shade = json.loads(
        gzip.decompress((PACKS / str(col) / f"{row}.pack").read_bytes())
    )[1]
    shadow = Image.new("L", p.image.size)
    pen = ImageDraw.Draw(shadow)
    for path in shade.split("Z"):
        if path:
            ring = [
                p.xy(ox + x, oy + y)
                for x, y in (map(float, pair.split(",")) for pair in path[1:].split())
            ]
            if len(ring) > 2:
                pen.polygon(ring, 255)
    # The base map already shades its own pixels. Darken only new pigment.
    dimmed = p.image.point([int(i * 0.76) for i in range(256)] * 3 + list(range(256)))
    p.image.paste(dimmed, mask=shadow)
    for u, v, base, h, rx, ry, variant in trees:
        x0, y0 = u + ox, v + oy
        if not (
            LEFT - 45 < x0 < LEFT + WIDTH + 45 and TOP - 20 < y0 < TOP + HEIGHT + 100
        ):
            continue
        # The regional shader hides trunk bases below terrain. Masking the
        # buried length too would leave a bright notch at the foot of the tree.
        ground = elevation(u + col * SPAN, v + row * SPAN) - 0.05
        for coords, indices, _ in tree_models()[variant]:
            x, y, z = np.array(coords).reshape(-1, 3).T
            z = np.maximum(z, (ground - base) / h)
            x, y = x * rx, y * ry
            points = [
                p.xy(a, b)
                for a, b in zip(
                    x0 + SCALE * (A * x - B * y),
                    y0 - SCALE * (C * (B * x + A * y) + D * z * h),
                )
            ]
            for i, j, k in np.array(indices).reshape(-1, 3):
                p.pen.polygon([points[i], points[j], points[k]], (0, 0, 0, 0))


def artwork(point):
    p = Clearing()
    banks(p)
    outer_workings(p)
    cut(p, -66, -8, 28, 6, 1.4)
    p.fringe([(-63, -7), (-58, -9), (-52, -6), (-47, -5), (-39, -11)])
    cut(p, -40, 4.7, 33, 9.3, 2.9)
    old_pool(p)
    p.fringe([(-29, 16), (15, 15), (-49, -1), (-32, 0), (7, 6)])

    def walk(i, side):
        x = -86 + i * 1.13
        y = -0.08 * (x + 37) - 0.008 * max(0, -x - 59) ** 2
        return x + side * 0.65, y + side * 1.16

    for side in (-1, 1):
        p.line([walk(i, side) for i in range(44)], "#63462d", 0.48)
    for i in range(43):
        p.poly(
            [walk(i, -1), walk(i, 1), walk(i + 1, 1), walk(i + 1, -1)],
            p.rng.choice(("#ba915b", "#a57e54", "#c29c68")),
        )
        p.line([walk(i, -1), walk(i, 1)], "#715134", 0.13)
        for side in (-0.75, 0.75):
            p.oval(*walk(i + 0.45, side), 0.073, 0.065, "#684531")
    for i in range(4, 44, 7):
        x, y = walk(i, -1.2)
        p.line([(x, y), (x, y - 1.42)], WOOD, 0.44)
        p.oval(x, y - 1.42, 0.22, 0.13, "#e4be8b")
    p.fringe([(-69, 4), (-54, 4), (-40, 2), (34, -11), (53, -10), (58, -22), (10, 24)])
    shelter(p, 27, -22.5)
    for x, y, n, h in [
        (-32, -5, 7, 4),
        (-24, -4, 7, 4),
        (-16, -3, 4, 3),
        (5, -10, 7, 4),
        (13, -9, 6, 3),
        (10, 4, 5, 2),
    ]:
        stack(p, x, y, n, h)
    person(p, -34, -2.8, 2, hat=True, hands=((1, -2.7), (1.6, -2.55)), lean=0.65)
    sod(p, -32.6, -5.45, 0.83)
    p.ground()
    railway(p)
    woodland(p, point)
    # The stacks and the two cutters shade the peat like the shelter does.
    # Only painted peat darkens: the gaps belong to the surveyed tree crowns.
    image = p.lit(grade=False)
    image.putalpha(p.image.getchannel("A"))
    image = image.resize((WIDTH * DENSITY, HEIGHT * DENSITY), Image.Resampling.LANCZOS)
    # Feather only the outer wash. Leave the trail west of the clearing free.
    y, x = np.ogrid[: image.height, : image.width]
    u, v = x / DENSITY + LEFT, y / DENSITY + TOP
    margin = np.minimum(
        np.minimum(np.minimum(u - LEFT, u + 111 - 0.24 * v), LEFT + WIDTH - u),
        np.minimum(v - TOP, TOP + HEIGHT - v),
    )
    t = np.clip(margin / 14, 0, 1)
    image.putalpha(
        Image.fromarray(
            np.uint8(np.asarray(image.getchannel("A")) * t * t * (3 - 2 * t))
        )
    )
    return image


def bake(folder, point):
    image = artwork(point)
    left, top = point[0] + LEFT, point[1] + TOP
    base = image.resize((WIDTH * 4, HEIGHT * 4), Image.Resampling.LANCZOS)
    base.save(folder / "moor.webp", quality=91, method=6)
    tiles = []
    x = 0
    for name, w in [
        ("moor-left.webp", 80),
        ("moor-detail.webp", 60),
        ("moor-right.webp", 52),
        ("moor-east.webp", 48),
    ]:
        tile = image.crop((x * DENSITY, 0, (x + w) * DENSITY, image.height))
        tile.save(folder / name, quality=92, method=6)
        tiles.append(
            {
                "path": f"encounters/torflore/{name}",
                "left": left + x,
                "top": top,
                "width": w,
                "height": HEIGHT,
            }
        )
        x += w
    return {
        "decor": {"left": left, "top": top, "width": WIDTH, "height": HEIGHT},
        "decorDensity": 4,
        "translucentDecor": True,
        "decorTiles": tiles,
    }
