"""Original low-poly woodland animals. Local axes in metres: nose, flank, up."""

import gzip
import json
import math
from random import Random
from typing import NamedTuple

import numpy as np
from lossless_webp import save_lossless_webp
from PIL import Image, ImageDraw
from raster import SCALE, A, B, C, D
from scipy.interpolate import CubicSpline
from venue_survey import elevation, foreground, world
from world_time import WORLD_LOOP_SECONDS


class Animal(NamedTuple):
    name: str
    size: float
    hide: tuple[int, int, int]
    laps: int
    # Distance samples at guide time and at potential resting places.
    preview: float
    stops: tuple[int, ...]
    # Native map pixels from the reviewed anchor. Order sets travel direction.
    trail: list[tuple[int, int]]


HERD = [
    Animal(
        "t-rex",
        1.04,
        (157, 101, 63),
        12,
        190.13,
        (26, 61, 97, 128, 165),
        [(3, 6), (-16, 1), (-18, -16), (4, -28), (17, -15), (22, 1)],
    ),
    Animal(
        "sauropod-1",
        1.4,
        (117, 129, 111),
        6,
        17.28,
        (55, 80, 105, 143, 181),
        [(-51, -54), (-70, -54), (-100, -64), (-104, -81), (-65, -95), (-39, -78)],
    ),
    Animal(
        "sauropod-2",
        1.24,
        (151, 135, 101),
        7,
        94.33,
        (19, 43, 78, 118, 136, 164),
        [(18, -105), (32, -125), (72, -127), (97, -114), (81, -84), (39, -86)],
    ),
    Animal(
        "stegosaurus-1",
        1,
        (117, 119, 72),
        8,
        187,
        (14, 81, 104, 121, 172, 187),
        [
            (-134, -88),
            (-137, -65),
            (-167, -69),
            (-184, -99),
            (-174, -120),
            (-135, -109),
        ],
    ),
    Animal(
        "stegosaurus-2",
        0.86,
        (145, 128, 77),
        9,
        149.46,
        (3, 54, 78, 91, 135, 176),
        [(-185, -14), (-155, -24), (-129, -16), (-137, 12), (-164, 24), (-193, 5)],
    ),
    Animal(
        "triceratops-1",
        1,
        (128, 107, 86),
        9,
        61,
        (9, 48, 61, 91, 99, 172),
        [(-67, -19), (-51, -4), (-60, 11), (-85, 8), (-96, -12), (-81, -25)],
    ),
    Animal(
        "triceratops-2",
        0.82,
        (145, 119, 88),
        10,
        83.69,
        (14, 45, 103, 127, 162),
        [(-91, 37), (-72, 26), (-43, 21), (-16, 30), (-18, 42), (-57, 48)],
    ),
    Animal(
        "raptor-1",
        0.36,
        (138, 82, 50),
        15,
        69.35,
        (2, 86, 109, 173),
        [
            (55, -33),
            (87, -48),
            (113, -37),
            (122, -18),
            (102, -21),
            (74, -12),
            (56, -16),
        ],
    ),
    Animal(
        "raptor-2",
        0.32,
        (116, 77, 50),
        17,
        111,
        (9, 28, 95, 111, 145, 176),
        [(-12, -87), (5, -83), (-3, -68), (-20, -47), (-24, -56), (-21, -74)],
    ),
    Animal(
        "raptor-3",
        0.35,
        (165, 111, 58),
        18,
        156,
        (14, 40, 95, 120, 156, 182),
        [(104, -80), (126, -99), (139, -85), (132, -62), (112, -55), (92, -66)],
    ),
]

HORN = (225, 203, 151)
DARK = (48, 40, 33)
EYE = (225, 152, 57)
SIDES = 10
ANGLES = np.arange(SIDES) * math.tau / SIDES
COS, SIN = np.cos(ANGLES), np.sin(ANGLES)


class Model:
    def __init__(self, animal, phase, stride):
        self.phase = phase
        self.stride = stride
        self.skin = np.array(animal.hide)
        self.light = self.skin * 0.65 + np.array([76, 67, 51])
        self.dark = self.skin * 0.68
        self.nod = math.sin(math.tau * phase)
        self.turn = math.cos(math.tau * phase)
        self.parts = []
        self.colours = []

    def loft(self, colour, rings, *, upright=False, markings=False):
        """Join elliptical sections. The two radii are lateral and vertical
        for a spine, lateral and fore-aft for legs, crests and horns."""
        x, y, z, width, radius = np.array(rings, float).T[:, :, None]
        tube = np.empty((len(rings), SIDES, 3))
        tube[:, :, 0] = x + (radius * SIN if upright else 0)
        tube[:, :, 1] = y + width * COS
        tube[:, :, 2] = z + (0 if upright else radius * SIN)
        following = np.roll(tube, -1, axis=1)
        faces = np.stack((tube[:-1], following[:-1], following[1:], tube[1:]), axis=2)
        colours = np.broadcast_to(colour, faces.shape[:2] + (3,)).astype(float)
        if markings:
            colours[:, 6:9] = self.light
            colours[1::2, 1:4] *= 0.79
            colours[1::4, 2] *= 0.88
            colours[::4, 2] *= 0.86
        self.parts.append(faces.reshape(-1, 4, 3))
        self.colours.append(colours.reshape(-1, 3))

    def vertical(self, colour, rings):
        self.loft(colour, rings, upright=True)

    def eye_pair(self, x, y, z, width, r):
        for side in (-1, 1):
            for colour, offset, s in (
                (DARK, 0, r),
                (EYE, r * 0.55, r * 0.54),
                (DARK, r, r * 0.29),
            ):
                b = y + side * (width + offset)
                self.loft(
                    colour, [(x - s, b, z, 0, 0), (x, b, z, s, s), (x + s, b, z, 0, 0)]
                )

    def foot(self, offset):
        # The supporting foot travels back at exactly the forward body speed.
        # Swing forward on a smooth arc with continuous velocity at both ends.
        t = (self.phase + offset) % 1
        stance = 0.58
        u = max(0, (t - stance) / (1 - stance))
        return (
            self.stride * (stance / 2 - t + u * u * (3 - 2 * u)),
            self.stride * 0.078 * math.sin(math.pi * u) ** 2,
        )

    def legs(self, hip, shoulder, width, radius):
        for side in (-1, 1):
            for i, (x, height) in enumerate((hip, shoulder)):
                y = side * width
                step, lift = self.foot((0.5 if side == 1 else 0) + i * 0.27)
                foot = x + step
                r = radius * (0.82 if i else 1)
                self.vertical(
                    self.skin,
                    [
                        (foot, y, lift, r * 0.54, r * 0.7),
                        (foot, y, lift + 0.21, r * 0.56, r * 0.67),
                        (
                            foot - 0.03,
                            y,
                            height * 0.27 + lift * 0.8,
                            r * 0.45,
                            r * 0.46,
                        ),
                        (
                            x + step * 0.5 + (0.12 if not i else -0.12),
                            y,
                            height * 0.53 + lift * 0.55,
                            r * 0.61,
                            r * 0.7,
                        ),
                        (x, y * 0.94, height * 0.8, r * 0.8, r * 1.1),
                        (x, y * 0.85, height * 1.14, r * 0.53, r * 0.87),
                        (x, y * 0.75, height * 1.29, 0, 0),
                    ],
                )
                for toe in (-1, 0, 1):
                    a, b = foot + r * 0.47, y + toe * r * 0.26
                    self.loft(
                        self.light,
                        [
                            (a, b, lift + 0.095, r * 0.16, 0.11),
                            (a + r * 0.34, b, lift + 0.055, 0, 0),
                        ],
                    )

    def sauropod(self, low, bite):
        self.legs((-1.55, 3.55), (1.6, 3.95), 0.89, 0.81)
        self.spine = len(self.parts)
        h = (7.5 if low else 9.0) + 0.15 * self.nod
        x = (7.5 if low else 5.85) - 0.12 * self.nod
        y = 0.18 * self.turn
        self.loft(
            self.skin,
            [
                (-9.4, -1.7, 1.35, 0, 0),
                (-8, -1.4, 1.25, 0.12, 0.13),
                (-6.3, -0.74, 1.6, 0.24, 0.25),
                (-4.65, -0.27, 2.4, 0.39, 0.45),
                (-3.2, 0, 3.06, 0.7, 0.76),
                (-2.2, 0, 3.45, 1.08, 1.26),
                (-1.25, 0, 3.52, 1.33, 1.59),
                (0, 0, 3.54, 1.49, 1.68),
                (1, 0, 3.8, 1.38, 1.64),
                (1.85, 0, 4.14, 1.16, 1.45),
                (2.6, 0, 4.85, 0.88, 1.21),
                (3.15, 0, 5.38, 0.68, 1.01),
                (
                    3.75,
                    y * 0.1,
                    5.44 + (h - 5.44) * (0.25 if low else 0.31),
                    0.53,
                    0.85,
                ),
                (
                    x - 1.42,
                    y * 0.39,
                    h - (0.43 if low else 0.91),
                    0.42,
                    0.51 if low else 0.67,
                ),
                (x - 0.81, y * 0.74, h - 0.23, 0.34, 0.43),
                (x - 0.32, y, h, 0.30, 0.32),
                (x + 0.08, y, h, 0.27, 0.25),
            ],
            markings=True,
        )
        self.loft(
            self.skin,
            [
                (x - 0.52, y, h, 0, 0),
                (x - 0.22, y, h + 0.12, 0.35, 0.42),
                (x + 0.13, y, h + 0.14, 0.37, 0.45),
                (x + 0.42, y, h, 0.31, 0.3),
                (x + 0.81, y, h - 0.05, 0.26, 0.23),
                (x + 0.89, y, h - 0.08, 0, 0),
            ],
        )
        self.eye_pair(x + 0.22, y, h + 0.21, 0.35, 0.068)
        self.loft(
            self.dark,
            [
                (x + 0.23, y, h - 0.12, 0.31, 0.042),
                (x + 0.82, y, h - 0.17 - 0.06 * bite, 0.25, 0.034),
            ],
        )
        self.loft(
            self.skin,
            [
                (x + 0.18, y, h - 0.18, 0.26, 0.12),
                (x + 0.7, y, h - 0.24 - 0.09 * bite, 0.21, 0.08),
                (x + 0.83, y, h - 0.21 - 0.1 * bite, 0, 0),
            ],
        )
        # A small spray of leaves folds into the mouth after each reach.
        for side, colour in ((-1, (116, 153, 55)), (1, (78, 118, 45))):
            tip = x + 0.75
            self.loft(
                colour,
                [
                    (tip, y, h - 0.2, 0, 0),
                    (
                        tip + 0.24 * bite,
                        y + side * 0.18 * bite,
                        h - 0.2,
                        0.13 * bite,
                        0.05 * bite,
                    ),
                    (
                        tip + 0.43 * bite,
                        y + side * 0.31 * bite,
                        h - 0.2 - 0.18 * bite,
                        0,
                        0,
                    ),
                ],
            )

    def theropod(self, small):
        # The weight-bearing toes stay flat. The heel is raised behind the knee.
        for side in (-1, 1):
            y = side * 0.64
            step, lift = self.foot(0.5 if side == 1 else 0)
            self.vertical(
                self.skin,
                [
                    (step, y, lift + 0.14, 0.21, 0.23),
                    (step - 0.43, y, 1.04 + lift, 0.2, 0.24),
                    (step - 0.42, y, 1.3 + lift, 0.25, 0.26),
                    (step * 0.58, y, 1.74 + lift * 0.7, 0.34, 0.43),
                    (step * 0.42 + 0.54, y, 2.22 + lift * 0.52, 0.39, 0.51),
                    (0.16, y, 2.85, 0.49, 0.79),
                    (-0.23, y * 0.78, 3.5, 0.4, 0.73),
                    (-0.31, y * 0.66, 3.93, 0, 0),
                ],
            )
            for toe in (-1, 0, 1):
                a = step + 0.81 - 0.19 * abs(toe)
                b = y + toe * 0.3
                self.loft(
                    self.skin,
                    [
                        (step - 0.23, y, lift + 0.15, 0, 0),
                        (step, y, lift + 0.16, 0.22, 0.15),
                        (a - 0.15, b, lift + 0.1, 0.12, 0.1),
                        (a, b, lift + 0.08, 0.08, 0.08),
                    ],
                )
                self.loft(
                    DARK,
                    [
                        (a - 0.07, b, lift + 0.09, 0.09, 0.095),
                        (a + 0.18, b, lift + 0.02, 0, 0),
                    ],
                )
            reach = 1.0 if small else 0.42
            self.vertical(
                self.skin,
                [
                    (1.75 + reach, y, 1.52 if small else 1.94, 0, 0),
                    (1.58 + reach, y, 2.1, 0.09, 0.12),
                    (1.38, y, 2.24, 0.12, 0.12),
                    (1.53, y, 2.85, 0.21, 0.21),
                    (1.33, y * 0.8, 3.21, 0, 0),
                ],
            )
            for i in (-1, 1):
                self.loft(
                    DARK,
                    [
                        (1.56 + reach, y + i * 0.07, 2.14, 0.046, 0.05),
                        (1.81 + reach, y + i * 0.08, 2.04, 0, 0),
                    ],
                )
        self.spine = len(self.parts)
        y = 0.10 * self.turn
        h = 3.64 + 0.10 * self.nod
        self.loft(
            self.skin,
            [
                (-7.15, -1.21, 2.72, 0, 0),
                (-6.14, -1.1, 2.54, 0.12, 0.14),
                (-5.3, -0.81, 2.46, 0.21, 0.21),
                (-4.35, -0.53, 2.55, 0.3, 0.31),
                (-3.59, -0.3, 2.79, 0.39, 0.39),
                (-2.74, -0.14, 3, 0.52, 0.52),
                (-1.92, 0, 3.14, 0.65, 0.66),
                (-1.04, 0, 3.17, 0.79, 0.87),
                (-0.28, 0, 3.12, 0.87, 1.04),
                (0.55, 0, 3.02, 0.92, 1.03),
                (1.32, 0, 2.99, 0.79, 0.91),
                (1.88, 0, 3.11, 0.63, 0.74),
                (2.31, y * 0.36, h - 0.23, 0.56, 0.64),
                (2.85, y, h, 0.47, 0.52),
                (3.23, y, h, 0, 0),
            ],
            markings=True,
        )
        if small:
            # A narrow feather fan extends the counterbalance behind the hips.
            for vane in range(-2, 3):
                self.loft(
                    self.dark if vane % 2 else self.skin,
                    [
                        (-7.85, -1.23 + vane * 0.26, 2.88, 0, 0),
                        (-6.83, -1.18 + vane * 0.16, 2.71, 0.19, 0.075),
                        (-5.53, -0.90, 2.52, 0, 0),
                    ],
                )
            self.loft(
                self.dark,
                [
                    (1.98, 0, 3.59, 0, 0),
                    (2.5, y * 0.52, h + 0.51, 0.24, 0.29),
                    (3.26, y, h + 0.32, 0, 0),
                ],
            )
        # Deep cheek, brow ridges, tapered maxilla and articulated lower jaw.
        gape = 0.18 + 0.1 * max(0, self.nod) ** 2
        self.loft(
            self.skin,
            [
                (2.55, y, h, 0, 0),
                (2.87, y, h + 0.04, 0.56, 0.62),
                (3.29, y, h + 0.07, 0.61, 0.59),
                (3.68, y, h + 0.05, 0.5, 0.4),
                (4.38, y, h - 0.05, 0.39, 0.32),
                (4.59, y, h - 0.13, 0.31, 0.22),
                (4.65, y, h - 0.19, 0, 0),
            ],
        )
        self.loft(
            DARK,
            [
                (3.1, y, h - 0.31, 0.51, 0.19),
                (4.47, y, h - 0.34 - gape * 0.49, 0.3, 0.08),
            ],
        )
        self.loft(
            self.light,
            [
                (2.96, y, h - 0.34, 0.49, 0.23),
                (3.39, y, h - 0.5, 0.49, 0.23),
                (4.25, y, h - 0.34 - gape, 0.34, 0.15),
                (4.54, y, h - 0.33 - gape, 0.25, 0.09),
                (4.58, y, h - 0.35 - gape, 0, 0),
            ],
        )
        for side in (-1, 1):
            self.loft(
                self.dark,
                [
                    (3.03, y + 0.48 * side, h + 0.24, 0, 0),
                    (3.38, y + 0.51 * side, h + 0.38, 0.15, 0.15),
                    (3.79, y + 0.39 * side, h + 0.27, 0, 0),
                ],
            )
            for i in range(7):
                x = 3.65 + i * 0.126
                b = y + side * (0.45 - i * 0.019)
                self.vertical(
                    HORN,
                    [
                        (x, b, h - 0.26, 0.045, 0.055),
                        (x - 0.02, b, h - 0.42 - 0.05 * (i % 2), 0, 0),
                    ],
                )
        self.eye_pair(3.43, y, h + 0.19, 0.57, 0.095)
        for side in (-1, 1):
            b = y + side * 0.36
            self.loft(
                DARK,
                [
                    (4.25, b, h + 0.08, 0, 0),
                    (4.32, b, h + 0.08, 0.055, 0.047),
                    (4.39, b, h + 0.08, 0, 0),
                ],
            )

    def stegosaurus(self):
        self.legs((-0.58, 1.95), (1.25, 1.2), 0.59, 0.53)
        self.spine = len(self.parts)
        h = 0.78 + 0.10 * self.nod
        self.loft(
            self.skin,
            [
                (-5.32, -0.8, 1.71, 0, 0),
                (-4, -0.54, 1.49, 0.22, 0.21),
                (-2.96, -0.24, 1.6, 0.34, 0.39),
                (-2, 0, 1.84, 0.5, 0.61),
                (-1.25, 0, 1.88, 0.8, 0.93),
                (-0.52, 0, 1.86, 0.98, 1.12),
                (0.25, 0, 1.72, 0.92, 1.08),
                (1, 0, 1.49, 0.77, 0.89),
                (1.62, 0, 1.23, 0.58, 0.67),
                (2.07, 0, 1.14, 0.36, 0.37),
                (2.66, 0.14 * self.turn, h, 0.22, 0.22),
                (3.04, 0.14 * self.turn, h, 0, 0),
            ],
            markings=True,
        )
        y = 0.14 * self.turn
        self.loft(
            self.skin,
            [
                (2.48, y, h, 0, 0),
                (2.92, y, h, 0.31, 0.29),
                (3.43, y, h - 0.08, 0.21, 0.15),
                (3.54, y, h - 0.11, 0, 0),
            ],
        )
        self.eye_pair(3.01, y, h + 0.065, 0.29, 0.052)
        for i, (x, z, r) in enumerate(
            [
                (-3.67, 1.6, 0.32),
                (-3.19, 1.8, 0.46),
                (-2.73, 2, 0.56),
                (-2.18, 2.23, 0.76),
                (-1.63, 2.54, 1.04),
                (-1.04, 2.78, 1.21),
                (-0.36, 2.84, 1.08),
                (0.24, 2.66, 1),
                (0.78, 2.39, 0.87),
                (1.24, 2.09, 0.68),
                (1.64, 1.79, 0.53),
                (2, 1.42, 0.37),
                (2.31, 1.2, 0.23),
            ]
        ):
            b = 0.14 * (-1) ** i - 0.22 * max(0, -x - 1.9)
            self.vertical(
                (167, 77, 45) if i % 2 else (138, 63, 42),
                [
                    (x, b, z - 0.17, 0.1, 0.22 * r),
                    (x - 0.09 * r, b, z + 0.38 * r, 0.14 * r, 0.46 * r),
                    (x - 0.28 * r, b * 1.24, z + 0.78 * r, 0.08 * r, 0.25 * r),
                    (x - 0.29 * r, b * 1.32, z + r, 0, 0),
                ],
            )
        for i in (0, 1):
            for s in (-1, 1):
                self.loft(
                    HORN,
                    [
                        (-4.83 + i * 0.5, -0.69, 1.61, 0.12, 0.15),
                        (-5.29 + i * 0.47, -0.7 + s * 0.79, 2.19, 0, 0),
                    ],
                )

    def triceratops(self):
        self.legs((-0.96, 1.78), (1.04, 1.56), 0.64, 0.57)
        self.spine = len(self.parts)
        self.loft(
            self.skin,
            [
                (-4.21, 0.86, 1.03, 0, 0),
                (-3.3, 0.48, 1.32, 0.23, 0.26),
                (-2.25, 0.16, 1.67, 0.43, 0.45),
                (-1.5, 0, 1.75, 0.72, 0.81),
                (-0.75, 0, 1.7, 0.95, 0.99),
                (0.2, 0, 1.58, 1.05, 1.02),
                (1, 0, 1.61, 0.9, 0.91),
                (1.71, 0, 1.67, 0.73, 0.77),
                (2.28, 0, 1.52, 0, 0),
            ],
            markings=True,
        )
        h = 1.49 + 0.11 * self.nod
        y = 0.09 * self.turn
        self.vertical(
            (144, 83, 56),
            [
                (2, y, h - 0.47, 0.43, 0.25),
                (1.91, y, h, 0.97, 0.37),
                (1.7, y, h + 0.61, 1.18, 0.29),
                (1.47, y, h + 1.23, 0.97, 0.22),
                (1.4, y, h + 1.48, 0.55, 0.12),
                (1.36, y, h + 1.55, 0, 0),
            ],
        )
        for i in range(-4, 5):
            angle = i * 0.35
            b = y + 1.04 * math.sin(angle)
            z = h + 0.49 + 0.96 * math.cos(angle)
            x = 1.87 - 0.46 * math.cos(angle)
            self.vertical(
                self.light,
                [
                    (x, b, z - 0.06, 0.16, 0.12),
                    (
                        x - 0.07,
                        b + 0.16 * math.sin(angle),
                        z + 0.23 * math.cos(angle),
                        0,
                        0,
                    ),
                ],
            )
        self.loft(
            self.skin,
            [
                (1.47, y, h, 0, 0),
                (2.26, y, h, 0.85, 0.77),
                (2.79, y, h - 0.19, 0.64, 0.59),
                (3.44, y, h - 0.52, 0.4, 0.39),
                (3.68, y, h - 0.61, 0, 0),
            ],
        )
        self.loft(DARK, [(3.42, y, h - 0.53, 0.38, 0.32), (3.83, y, h - 0.83, 0, 0)])
        self.eye_pair(2.64, y, h - 0.02, 0.72, 0.081)
        for s in (-1, 1):
            self.loft(
                HORN,
                [
                    (2.39, y + s * 0.5, h + 0.29, 0.24, 0.29),
                    (2.91, y + s * 0.58, h + 0.59, 0.16, 0.17),
                    (3.55, y + s * 0.64, h + 0.87, 0.08, 0.09),
                    (4.03, y + s * 0.61, h + 1.23, 0, 0),
                ],
            )
        self.vertical(HORN, [(3.37, y, h - 0.3, 0.17, 0.19), (3.61, y, h + 0.28, 0, 0)])


def undergrowth(folder, anchor, bounds, forage):
    """Sparse fern banks, grass and windfall on the surveyed forest floor."""
    l, t, r, b = bounds
    density = 5
    image = Image.new("RGBA", ((r - l) * density, (b - t) * density))
    pen = ImageDraw.Draw(image)
    rng = Random(1726)

    def polygon(colour, *points):
        pen.polygon(
            [
                ((anchor[0] + x - l) * density, (anchor[1] + y - t) * density)
                for x, y in points
            ],
            colour,
        )

    # A fallen branch along the back of the conifer, partly hidden by bracken.
    polygon((54, 53, 28, 64), (-77, -27), (-63, -34), (-59, -34), (-73, -26))
    polygon("#68503a", (-76, -27), (-76, -29), (-63, -35), (-62, -33))
    polygon("#947450", (-76, -29), (-75, -30), (-63, -35), (-63, -34))
    polygon("#73573c", (-70, -31), (-69, -31), (-71, -34))
    polygon(
        "#b09265", (-76, -27), (-76.5, -28.3), (-76, -29), (-75, -28.8), (-75, -27.5)
    )

    # Locations in native map pixels keep openings at the animals' feet.
    banks = [
        (-74, -28, 3.8),
        (-65, -32, 2.1),
        (-53, -37, 2.6),
        (-39, -34, 1.4),
        (-10, -52, 2.8),
        (-5, -50, 1.8),
        (-17, -31, 1.6),
        (29, -21, 3.4),
        (-78, 6, 2.3),
        (-62, 16, 2.6),
        (-56, 15, 1.5),
        (-36, 6, 3.3),
        (-41, 8, 2),
        (-17, 6, 2.1),
        (8, 2, 1.4),
        (31, 19, 3.2),
        (25, 20, 1.6),
        (7, 25, 2.2),
        (-23, 34, 3.1),
        (-17, 37, 1.4),
    ]
    banks.extend(
        [
            (-164, -45, 3.8),
            (-147, -119, 2.7),
            (-113, -87, 3.6),
            (-91, -45, 3.2),
            (-101, 21, 3.5),
            (-124, 12, 2.3),
            (-7, -109, 2.4),
            (23, -75, 3.7),
            (61, -58, 3.1),
            (89, -13, 2.3),
            (80, 20, 2.8),
            (116, -57, 2.5),
            (126, -93, 2.5),
            (49, 28, 2.4),
            (-55, 35, 2.4),
            (-26, -98, 3.4),
        ]
    )
    for x, y, size in banks + forage:
        for _ in range(19):
            u, v = rng.gauss(x, 3.4), rng.gauss(y, 1.95)
            if not (l + 2 < anchor[0] + u < r - 2 and t + 2 < anchor[1] + v < b - 2):
                continue
            shade = rng.choice(("#748945", "#647e42", "#a2af61", "#8b814b"))
            h = rng.uniform(0.22, 0.96)
            polygon(
                shade,
                (u - 0.21, v),
                (u - 0.45, v - h * 0.7),
                (u, v - 0.22),
                (u + 0.19, v - h),
                (u + 0.2, v),
            )
        for dx, dy, k in [(-1, -0.8, 0.72), (1.6, -0.25, 0.57), (0, 0.3, 1)]:
            u, v, s = x + dx, y + dy, size * k
            polygon(
                (42, 59, 28, 77),
                (u - s, v),
                (u + s * 0.7, v - s * 0.7),
                (u + s * 1.52, v - 0.21 * s),
                (u, v + 0.25 * s),
            )
            for i in range(7):
                angle = math.tau * i / 7 + rng.random() * 0.42
                a = s * math.cos(angle)
                h = s * rng.uniform(0.45, 0.87)
                tip = (u + a, v - h * 0.55 + s * 0.51 * math.sin(angle))
                mid = (u + 0.54 * a, v - h + s * 0.25 * math.sin(angle))
                edge = (mid[0] + 0.14 * s, mid[1] - 0.12 * s)
                polygon(
                    rng.choice(("#436440", "#54753b", "#608142")),
                    (u, v),
                    (mid[0] - 0.16 * s, mid[1]),
                    tip,
                    mid,
                )
                polygon(
                    rng.choice(("#89a34f", "#749645", "#95aa54")),
                    (u, v),
                    mid,
                    tip,
                    edge,
                )
    # Reject any ground samples behind the existing regional crowns and trunks.
    pixels = np.array(image)
    mask = foreground(
        l,
        t,
        (np.arange(image.width) + 0.5) / density,
        (np.arange(image.height) + 0.5) / density,
    )
    pixels[mask > -10000] = 0
    save_lossless_webp(Image.fromarray(pixels), folder / "undergrowth.rgba.webp")
    return {"left": l, "top": t, "width": r - l, "height": b - t}


def walk(animal, anchor):
    # Reparameterise a closed spline by distance on the surveyed ground.
    controls = np.array(animal.trail + [animal.trail[0]])
    spline = CubicSpline(np.arange(len(controls)), controls, bc_type="periodic")
    uv = spline(np.linspace(0, len(controls) - 1, 1025)) + anchor
    xy = np.array([world(point) for point in uv])
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    total = lengths[-1]
    samples = np.linspace(0, total, 192, endpoint=False)
    path = np.column_stack([np.interp(samples, lengths, a) for a in uv.T])
    ground = np.array([world(point) for point in path])
    dx, dy = (np.roll(ground, -1, axis=0) - np.roll(ground, 1, axis=0)).T
    # Forward and lateral axes match the camera basis in raster.project.
    heading = np.column_stack((A * dx - B * dy, -B * dx - A * dy))
    heading /= np.linalg.norm(heading, axis=1)[:, None]
    heights = [elevation(*point) for point in path]
    track = np.column_stack((path, heights, heading))
    kind = animal.name.split("-")[0]
    stride = {
        "sauropod": 3.3,
        "t": 3.55,
        "raptor": 4.05,
        "stegosaurus": 1.95,
        "triceratops": 2.1,
    }[kind]
    cycles = round(total / (stride * animal.size))
    return track, cycles, total / cycles / animal.size


# Local neck hinge and distance along the spine over which rotation blends in.
NECK = {
    "sauropod": (2.6, 4.85, 1.4),
    "stegosaurus": (1.65, 1.22, 0.85),
    "triceratops": (1.26, 1.56, 0.5),
    "t": (1.7, 3.1, 0.9),
    "raptor": (1.7, 3.1, 0.9),
}

# Surveyed crowns reachable from these track samples. Pitch and yaw in radians.
BROWSE = {
    "sauropod-1": {105: (0.32, -0.2), 181: (0.64, -0.4)},
    "sauropod-2": {19: (0.32, -0.4), 118: (0.32, -0.4), 136: (0.24, -0.3)},
}


def itinerary(animal, samples):
    """Vary stops, walking speeds and dwell times over the full atlas loop."""
    # Fixed seed chosen to stagger activity across the ten animals.
    rng = Random(animal.name + "36")
    crowns = BROWSE.get(animal.name, {})
    kind = animal.name.split("-")[0]
    choices = []
    for lap in range(animal.laps):
        stops = set(rng.sample(animal.stops, rng.choice((2, 3, 4))))
        # Keep at least one stop on either side of the loop.
        if not any(x < samples / 2 for x in stops):
            stops.add(animal.stops[0])
        if not any(x >= samples / 2 for x in stops):
            stops.add(animal.stops[-1])
        if crowns:
            stops.add(rng.choice(list(crowns)))
        if lap == 0 and animal.preview in animal.stops:
            stops.add(int(animal.preview))
        for spot in sorted(stops):
            if spot in crowns:
                pitch, yaw = crowns[spot]
            elif kind in ("triceratops", "stegosaurus") and rng.random() < 0.78:
                pitch = 0.20 if kind == "triceratops" else 0.27
                yaw = rng.uniform(-0.19, 0.19)
            else:
                pitch = rng.uniform(-0.11, 0.08)
                yaw = rng.choice((-1, 1)) * rng.uniform(0.18, 0.43)
            dwell = rng.uniform(0.65, 1.6) * (1.6 if spot in crowns else 1)
            choices.append((spot, pitch, yaw, dwell))

    # Reserve roughly half the loop for walking. Longer stretches take
    # proportionally longer, with a little extra time to brake at both ends.
    stops = []
    walk = [
        (2 + (following[0] - here[0]) % samples) * rng.uniform(0.84, 1.15)
        for here, following in zip(choices, choices[1:] + choices[:1])
    ]
    moving = WORLD_LOOP_SECONDS * (0.43 if crowns else 0.54)
    waiting = WORLD_LOOP_SECONDS - moving
    total = sum(choice[3] for choice in choices)
    travel = sum(walk)
    time = 0
    for i, (spot, pitch, yaw, dwell) in enumerate(choices):
        start = time
        time += waiting * dwell / total
        stops.append(
            [round(start, 3), round(time, 3), spot, round(pitch, 3), round(yaw, 3)]
        )
        time += moving * walk[i] / travel

    # Align the guide shot with a clear view of all ten. Solve the constant
    # speed part of the trapezoidal travel profile between two stops.
    for i, (start, end, spot, *_) in enumerate(stops):
        following = stops[(i + 1) % len(stops)]
        if spot == animal.preview:
            offset = start + (end - start) * rng.uniform(0.2, 0.65)
            break
        fraction = (animal.preview - spot) % samples / ((following[2] - spot) % samples)
        if fraction < 1:
            duration = (following[0] - end) % WORLD_LOOP_SECONDS
            ramp = min(duration * 0.2, 1.4)
            offset = end + ramp / 2 + fraction * (duration - ramp)
            break
    return stops, round((offset - 1.5) % WORLD_LOOP_SECONDS, 5)


def geometry(animal, stride, count, coarse):
    # Share vertices with identical trajectories. The renderer interpolates
    # one gait cycle, independent of route length and the camera scale.
    poses = []
    # Include the planted pose in vertex deduplication so the feet and toes
    # can settle together even when a stop falls in the middle of a stride.
    browsing = animal.name in BROWSE
    for frame in range(count + 1 + browsing):
        standing = frame >= count
        model = Model(animal, frame / count, 0 if standing else stride)
        if standing:
            model.nod = model.turn = 0
        kind = animal.name.split("-")[0]
        if kind == "sauropod":
            model.sauropod(animal.name.endswith("2"), frame > count)
        elif kind == "triceratops":
            model.triceratops()
        elif kind == "stegosaurus":
            model.stegosaurus()
        else:
            model.theropod(kind == "raptor")
        faces = np.concatenate(model.parts)
        if coarse:
            # Join adjacent facets around each section in the overview.
            faces = np.concatenate(
                (faces[::2, :1], faces[1::2, 1:3], faces[::2, 3:]), axis=1
            )
        poses.append(
            np.rint(faces.reshape(-1, 3) * animal.size * 1000).astype(np.int16)
        )
    colours = np.concatenate(model.colours).astype(int)
    if coarse:
        colours = colours[::2]
    vertices, indices = np.unique(np.array(poses), axis=1, return_inverse=True)
    quads = np.column_stack((indices.reshape(-1, 4), colours))
    hinge, _, blend = NECK[kind]
    weight = np.clip((vertices[-1, :, 0] / (1000 * animal.size) - hinge) / blend, 0, 1)
    legs = sum(len(part) for part in model.parts[: model.spine])
    weight[quads[: legs // (2 if coarse else 1), :4]] = 0
    # Most vertices are stationary. Encode displacement from the first pose.
    if browsing:
        bite = vertices[-1] - vertices[-2]
        vertices = vertices[:-1]
    vertices[1:] -= vertices[0]
    return {
        "poses": vertices[:-1].reshape(count, -1).tolist(),
        "standing": vertices[-1].ravel().tolist(),
        **({"bite": bite.ravel().tolist()} if browsing else {}),
        "neck": np.rint(weight * 255).astype(int).tolist(),
        "faces": quads.ravel().tolist(),
    }


def pack(path, data):
    path.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )


def grazing_banks(animal, track, stops, samples_per_metre, anchor):
    """Place low ferns just beneath each stegosaur or Triceratops muzzle."""
    kind = animal.name.split("-")[0]
    if kind not in ("stegosaurus", "triceratops"):
        return []
    reach = (3.3 if kind == "stegosaurus" else 3.6) * animal.size
    spots = sorted({s for _, _, s, pitch, _ in stops if pitch > 0.15})
    banks = []
    for spot in spots:
        point = (spot + reach * samples_per_metre) % len(track)
        i = int(point)
        u, v = track[i, :2] + (point - i) * (
            track[(i + 1) % len(track), :2] - track[i, :2]
        )
        banks.append((u - anchor[0], v - anchor[1], 2.4 * animal.size))
    return banks


def bake(folder, anchor):
    routes = []
    forage = []
    for animal in HERD:
        track, cycles, stride = walk(animal, anchor)
        detail = geometry(animal, stride, 16, False)
        pack(folder / f"{animal.name}.pack", detail)
        # Restore the relative keyframes before bounding all poses. Keep room
        # for the ground slope under the shadow as the body turns.
        poses = np.array([*detail["poses"], detail["standing"]])
        poses[1:] += poses[0]
        vertices = poses.reshape(-1, 3) / 1000
        radius = np.linalg.norm(vertices[:, :2], axis=1)
        height = vertices[:, 2]
        shadow_x = 0.55 * A - 0.35 * B
        extent = max(radius + height * shadow_x)
        hinge, rise, _ = NECK[animal.name.split("-")[0]]
        if "bite" in detail:
            # The snout can turn beyond every walking pose. Bound the shadow
            # of the entire neck arc, including leaves at full jaw extension.
            pivot = np.array([hinge, 0, rise]) * animal.size
            neck = np.array(detail["neck"]) > 0
            standing = poses[-1].reshape(-1, 3)
            biting = standing + np.array(detail["bite"]).reshape(-1, 3)
            tips = np.vstack((standing[neck], biting[neck])) / 1000
            reach = np.linalg.norm(tips - pivot, axis=1).max()
            extent = max(extent, pivot[0] + pivot[2] * shadow_x + reach * math.hypot(1, shadow_x))
        width = math.ceil(SCALE * extent) + 2
        above = math.ceil(SCALE * max(radius * C + height * D)) + 2
        below = math.ceil(SCALE * max(radius * C)) + 2
        x, y = track[:, :2].T
        bounds = [
            math.floor(x.min()) - width,
            math.floor(y.min()) - above,
            math.ceil(x.max()) + width,
            math.ceil(y.max()) + below,
        ]
        stops, offset = itinerary(animal, len(track))
        samples_per_metre = len(track) / (cycles * stride * animal.size)
        forage.extend(grazing_banks(animal, track, stops, samples_per_metre, anchor))
        routes.append(
            {
                "id": animal.name,
                "stops": stops,
                "offset": offset,
                "hinge": [hinge * animal.size, rise * animal.size],
                "cycles": cycles,
                "stiffness": 0.16 if animal.name.startswith("sauropod") else 0.45,
                "samplesPerMetre": samples_per_metre,
                "track": track.round(4).tolist(),
                "bounds": bounds,
                "width": width,
                "above": above,
                "below": below,
                "base": geometry(animal, stride, 6, True),
            }
        )
    bounds = [
        fn(values)
        for fn, values in zip((min, min, max, max), zip(*(r["bounds"] for r in routes)))
    ]
    l, t, r, b = bounds
    # Store foreground height in decimetres above a local datum. Reserve zero
    # for unobstructed ground and retain the survey's two samples per pixel.
    depth = foreground(
        l, t, (np.arange((r - l) * 2) + 0.5) / 2, (np.arange((b - t) * 2) + 0.5) / 2
    )
    canopy = np.maximum(0, np.rint((depth - 10) * 10)).astype("<u2")
    (folder / "canopy.pack").write_bytes(gzip.compress(canopy.tobytes(), mtime=0))
    pack(
        folder / "herd.pack",
        {
            "routes": routes,
            "scale": SCALE,
            "vertical": D,
            "ground": C,
            "shadowX": 0.55 * A - 0.35 * B,
            "shadowY": -0.55 * B - 0.35 * A,
        },
    )
    undergrowth(folder, anchor, bounds, forage)
    return bounds


SCENE = (
    "wald-dinos",
    "Saurier im Wald",
    "Im Wald nördlich von Burg",
    (-1246, 1726),
    None,
    bake,
)
