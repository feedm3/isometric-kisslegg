"""The planned shingled exterior of the former Gasthaus Löwen, Herrenstraße 15."""

import math
from functools import cache

import numpy as np
from civic_models import Model
from shapely import Polygon

SEED = 4039913707
WIDTH = math.hypot(16.47, 1.92)
CENTRE = WIDTH / 2
LEFT, RIGHT = CENTRE - 1.92, CENTRE + 1.92
SILL = 7.32
FRAME, METAL, FLASHING = "3e4543", "3e4143", "6e7774"
MASONRY, STONE = "f2ede1", "acaaa1"


def surfaces():
    # The stone treads project into a paved strip that meets the sidewalk.
    yield (
        "council-path",
        Polygon(
            [
                (34.17, 81.51),
                (34.21, 79.54),
                (55.9, 81.76),
                (55.44, 85.08),
                (39.14, 83.12),
                (35.56, 106.9),
                (33.06, 106.4),
                (35.79, 81.62),
            ]
        ),
    )


def shingles(m, x, y, z, width, height, *, west=False):
    """Stagger the joints like the roof courses, with a round-cut bottom edge."""

    def at(u, h, d):
        return (x - d, y + u, z + h) if west else (x + u, y - d, z + h)

    m.face(
        [
            at(0, 0, 0.05),
            at(width, 0, 0.05),
            at(width, height, 0.01),
            at(0, height, 0.01),
        ],
        "dab183" if west else "c89467",
    )
    # Use the atlas' clay tile pattern on a finer vertical pitch. The narrow
    # apron sheds water, but casts no separate building shadow.
    points, triangles, rgb, *_ = m.faces[-1]
    m.faces[-1] = (
        points,
        triangles,
        rgb,
        16 * round(height / 0.26),
        m.origin[2] + z,
        height,
    )
    count = round(width / 0.32)
    pitch = width / count
    for i in range(count):
        centre = (i + 0.5) * pitch
        m.face(
            [
                at(centre + u * pitch, h, 0.07)
                for u, h in [
                    (-0.48, 0.13),
                    (-0.48, 0),
                    (-0.27, -0.07),
                    (0.27, -0.07),
                    (0.48, 0),
                    (0.48, 0.13),
                ]
            ],
            ("c8976d", "be8c5e", "d1a06f")[i % 3],
        )


def window(m, x, z, *, upper=False, arched=False):
    height = 1.38 if upper else 1.44
    m.south(
        x - 0.77, -0.085, z - 0.08, 1.54, height + 0.14, "a78f78" if upper else "d7cab9"
    )
    m.south(x - 0.70, -0.11, z, 1.4, height, FRAME)
    if arched:
        for r, d, tint in ((0.7, 0.12, FRAME), (0.59, 0.15, "29353a")):
            m.face(
                [
                    (x + r * math.cos(a), -d, z + height + 0.34 * r * math.sin(a))
                    for a in np.linspace(0, math.pi, 11)
                ],
                tint,
            )
    for side in (-1, 1):
        m.south(
            x + side * 0.326 - 0.279,
            -0.14,
            z + 0.1,
            0.558,
            height - 0.20,
            "647981" if side < 0 else "475f6b",
        )
        m.south(x + side * 0.326 - 0.26, -0.16, z + height - 0.43, 0.52, 0.33, "92a7ad")
        if upper:
            left = x + 0.75 if side > 0 else x - 1.37
            m.south(left, -0.10, z - 0.03, 0.62, height + 0.06, "31594f")
            m.south(left + 0.03, -0.13, z + 0.02, 0.56, height - 0.02, "43836c")
            m.south(left + 0.12, -0.15, z + 0.13, 0.34, height - 0.25, "3e7367")
            for h in (0.18, height - 0.19):
                m.south(
                    left + (0.04 if side > 0 else 0.30),
                    -0.17,
                    z + h,
                    0.27,
                    0.055,
                    METAL,
                )
    if arched:
        # The central opening is left clear for the little lion's head.
        m.south(x - 0.61, -0.18, z + 0.08, 1.22, height - 0.1, "29353a")
    else:
        for h in [0.49, 0.89] if upper else [0.88]:
            m.south(x - 0.62, -0.18, z + h, 1.24, 0.067, FRAME)
    m.block(x - 0.79, -0.28, z - 0.10, 1.58, 0.28, 0.10, FLASHING, FLASHING, "b5b4ac")


def porch(m):
    """Paired stair flights and the small iron balcony between them."""
    c = CENTRE
    m.south(c - 1, -0.04, 0.74, 2, 2.52, "c5b8a2")
    m.south(c - 0.91, -0.08, 0.8, 1.82, 2.40, FRAME)
    for side in (-1, 1):
        x = c + side * 0.42
        m.south(x - 0.39, -0.1, 0.82, 0.78, 2.03, "606f66")
        for u in (-0.17, 0.17):
            m.south(x + u - 0.132, -0.13, 1.74, 0.264, 0.96, "495952")
            m.south(x + u - 0.132, -0.13, 1.02, 0.264, 0.48, "495952")
        m.south(x - 0.36, -0.12, 2.93, 0.72, 0.19, "839a9b")
        m.south(c + side * 0.11 - 0.04, -0.15, 1.61, 0.08, 0.23, "dcbc72")
        x = c + side * 1.04
        m.block(x - 0.11, -0.36, 2.56, 0.22, 0.22, 0.41, METAL, METAL, METAL)
        m.south(x - 0.07, -0.38, 2.6, 0.14, 0.33, "ffe5a0")
        m.block(x - 0.16, -0.40, 2.96, 0.32, 0.31, 0.06, METAL, METAL, FLASHING)
    m.block(c - 1.03, -1.47, -0.15, 2.06, 1.49, 0.98, "b6ad9e", "bdb4a0", "a19b92")
    m.block(c - 1.03, -1.49, 0.74, 2.06, 1.51, 0.1, FLASHING, FLASHING, "cac3b3")
    for side in (-1, 1):
        for i in range(5):
            x = c + side * (1.19 + i * 0.31)
            h = 0.695 - i * 0.14
            m.block(
                x - 0.16, -1.46, -0.2, 0.32, 1.45, h + 0.2, "918678", "84796f", "c5bfae"
            )
            m.bar((x, -1.38, h), (x, -1.38, h + 0.84), 0.027, METAL)
        a, b = c + side, c + side * 2.83
        m.bar((a, -1.38, 0.8), (a, -1.38, 1.63), 0.041, METAL)
        m.bar((a, -1.38, 1.63), (b, -1.38, 0.84), 0.041, METAL)
        m.bar((b, -1.38, -0.1), (b, -1.38, 0.84), 0.038, METAL)
    for h in (0.94, 1.63):
        m.bar((c - 1, -1.38, h), (c + 1, -1.38, h), 0.042, METAL)
    for i in range(4):
        x = c - 0.75 + i * 0.5
        for sign in (-1, 1):
            m.bar(
                (x + sign * 0.17, -1.38, 0.94),
                (x - sign * 0.17, -1.38, 1.63),
                0.028,
                METAL,
            )


def elevations(m):
    m.south(0, 0, -0.17, WIDTH, 3.54, MASONRY)
    m.west(0, 0, -0.17, 24.48, 3.54, "e4dbca")
    m.south(0, -0.03, -0.17, WIDTH, 0.98, STONE)
    m.west(-0.03, 0, -0.17, 24.48, 0.98, "b9b6aa")
    shingles(m, 0, 0, 3.39, WIDTH, 3.19)
    shingles(m, 0, 0, 3.39, 24.48, 3.19, west=True)
    for x in (2.14, 4.81, CENTRE, 11.56, 14.31):
        window(m, x, 4.49, upper=True)
        if x != CENTRE:
            window(m, x, 1.56)
    # Cellar grille and the narrow service passage next to the west wall.
    m.south(3.21, -0.055, 0.03, 0.87, 0.61, FRAME)
    for i in range(4):
        m.south(3.35 + i * 0.19, -0.08, 0.04, 0.043, 0.6, "9a9d90")
    for z in (0.19, 0.44):
        m.south(3.24, -0.1, z, 0.82, 0.045, FLASHING)
    for y in (4.72, 10.96, 15.46, 19.04):
        m.west(-0.07, y, 4.52, 1.02, 1.28, FRAME)
        m.west(-0.10, y + 0.08, 4.6, 0.86, 1.12, "69808a")
        m.west(-0.13, y + 0.45, 4.6, 0.08, 1.12, FRAME)
        m.west(-0.13, y + 0.06, 5.34, 0.9, 0.09, FRAME)
        m.west(-0.08, y - 0.07, 4.39, 1.16, 0.13, "9a9382")
    for x, y in ((-0.09, 0.21), (-0.09, 24.01), (WIDTH - 0.21, -0.12)):
        m.bar((x, y, 0.04), (x, y, 6.13), 0.089, FLASHING)
        m.bar(
            (x, y, 6.12),
            (x if x > 0 else -0.54, y if x < 0 else -0.56, 6.5),
            0.09,
            FLASHING,
        )
    porch(m)


def dormer(m):
    """The broad hipped Zwerchhaus faces Herrenstraße, directly over the steps."""
    shingles(m, LEFT, 0, 6.50, RIGHT - LEFT, 2.89)
    m.west(LEFT, 0, 6.35, 1.12, 3.04, "d5a77a")
    window(m, CENTRE, SILL, upper=True, arched=True)
    m.top(LEFT - 0.22, -0.41, RIGHT + 0.22, 1.54, 9.37, FLASHING)
    a, b = (LEFT - 0.22, -0.41, 9.39), (RIGHT + 0.22, -0.41, 9.39)
    tip, ridge = (CENTRE, 1.02, 11.02), (CENTRE, 3.98, 11.02)
    m.face([a, b, tip], "ae5e3c", tile=True)
    for side, x, colour in ((a, a[0], "b96944"), (b, b[0], "9e5135")):
        m.face([side, (x, 3.98, 9.39), ridge, tip], colour, tile=True)
        m.bar(side, tip, 0.085, "cd774e")
    m.bar(tip, ridge, 0.092, "d37c50")
    m.bar(a, b, 0.076, FLASHING)


def roof(m):
    # The survey fits straight hips right down to the walls. The municipal
    # section puts a steep, flared mansard below the upper roof's break.
    def corners(d, z):
        return [
            (-d, -d, z),
            (WIDTH + d, -d, z),
            (15.46 + d, 23.84 + d, z),
            (-0.08 - d, 24.48 + d, z),
        ]

    eave = corners(0.58, 6.49)
    flare = corners(0.09, 6.91)
    cornice = corners(-0.84, 9.29)
    upper = corners(-0.68, 9.43)
    ridge = [
        (8.06, 7.97, 14.22),
        (8.18, 7.97, 14.22),
        (7.96, 16.63, 14.22),
        (7.84, 16.63, 14.22),
    ]
    for i, tint in enumerate(("aa5737", "9c543a", "b66840", "bf6b42")):
        j = (i + 1) % 4
        for outer, inner in ((eave, flare), (flare, cornice), (cornice, upper)):
            a, b, c, d = outer[i], outer[j], inner[j], inner[i]
            strips = [(a, b, c, d)]
            if i == 0:
                # The eave stops on both sides of the raised bay.
                strips = [
                    (a, (LEFT, *a[1:]), (LEFT, *d[1:]), d),
                    ((RIGHT, *b[1:]), b, c, (RIGHT, *c[1:])),
                ]
            for strip in strips:
                if outer is eave:
                    m.bar(strip[0], strip[1], 0.083, FLASHING)
                if outer is flare:
                    m.face(strip, tint, tile=True)
                else:
                    m.face(strip, FLASHING if outer is cornice else tint, shadow=True)
        m.face([upper[i], upper[j], ridge[j], ridge[i]], tint, tile=True)
        m.bar(upper[i], ridge[i], 0.105, "cd7650")
        m.bar(eave[i], flare[i], 0.087, "ca774c")
        m.bar(flare[i], cornice[i], 0.087, "ca774c")
    m.face(ridge, "cf8256", shadow=True)
    # Snow guards stand proud of the lowest courses on both visible sides.
    for a, b in ((-0.03, LEFT - 0.08), (RIGHT + 0.08, WIDTH)):
        m.bar((a, -0.25, 7.08), (b, -0.25, 7.08), 0.035, METAL)
        for x in np.linspace(a, b, 8):
            m.bar((x, -0.17, 6.78), (x, -0.27, 7.13), 0.032, FLASHING)
    m.bar((-0.29, 0.03, 7.08), (-0.37, 24.44, 7.08), 0.038, METAL)
    for y in np.linspace(0.03, 24.44, 26):
        x = -0.17 - 0.08 * y / 24.48
        m.bar((x, y, 6.78), (x - 0.13, y, 7.13), 0.033, FLASHING)
    dormer(m)
    for x, y, h in ((4.31, 17.1, 13.87), (9.17, 9.91, 14.98)):
        m.block(
            x - 0.27, y - 0.28, 10.9, 0.54, 0.56, h - 10.9, "dcc8aa", "c5b49d", "9c8b7b"
        )
        m.block(x - 0.33, y - 0.34, h, 0.66, 0.68, 0.12, FLASHING, METAL, "adaaa1")


def frame():
    """Surveyed southwest corner and the line of the Herrenstraße elevation."""
    return Model((38.21, 82.52, 6.645), math.atan2(1.92, 16.47))


@cache
def community_house():
    m = frame()
    elevations(m)
    roof(m)
    return m


def window_sill(offset=0):
    m = frame()
    return tuple(np.array([CENTRE + offset, -0.28, SILL]) @ m.axes + m.origin)
