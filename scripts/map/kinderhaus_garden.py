"""Garden paths, sun sails and play equipment at Kinderhaus Regenbogen."""

import math
from itertools import pairwise

import numpy as np
from civic_models import Model
from shapely import LineString, Point, Polygon

WOOD = "976343"
STEEL = "777f82"


def surfaces():
    # The paved circuit curls around the sandpit and branches off to the two
    # south-facing terraces. Coordinates follow the DOP20, not the roof grid.
    for path in [
        [
            (287.4, 384.2),
            (289, 378.5),
            (288.7, 373.3),
            (289.6, 365.5),
            (291.1, 360.5),
            (293.4, 356.3),
            (296.6, 353.3),
            (302.5, 351),
            (309, 349.6),
            (314, 349.4),
            (319, 350.5),
            (324.7, 353.3),
            (328.6, 356.4),
            (332.4, 357),
            (337.9, 356.8),
            (341.5, 357.8),
            (346.8, 360.8),
            (357.6, 367.7),
            (368.9, 373.4),
        ],
        [(297.6, 353), (300.5, 356.4), (302.4, 363), (305.9, 367.5)],
        [(325.4, 354), (321.3, 355.5), (319.1, 359.7), (318.7, 376), (318.1, 385.6)],
        [(318.4, 366.7), (321, 367.6), (325.9, 367.8)],
    ]:
        yield "play-path", LineString(path).buffer(1.07, quad_segs=3)
    for outline in [
        [(339.2, 382.1), (338.6, 377.2), (364.3, 379.2), (364.5, 383.7)],
        [
            (363, 384.8),
            (365.3, 384.8),
            (365.9, 387.6),
            (373, 388.4),
            (371.9, 407.4),
            (363.5, 408.8),
            (363.6, 414.5),
            (360.5, 414.4),
        ],
    ]:
        yield "play-path", Polygon(outline)
    sand = Polygon(
        [
            (307.7, 352.7),
            (314.1, 352.3),
            (319, 354.1),
            (317.2, 359.5),
            (311, 361.5),
            (307.5, 359.4),
        ]
    ).buffer(1.53, quad_segs=3)
    yield "sand-edging", sand.buffer(0.26)
    yield "play-sand", sand
    for a, b, r in (
        ((295.7, 359.9), (296.05, 364.0), 2.02),
        ((291.8, 344.6), (296, 343.6), 1.96),
        ((351.6, 351.0), (357, 351.0), 1.53),
        ((355.4, 360.5), (355.7, 361.6), 3.1),
    ):
        yield "play-gravel", LineString([a, b]).buffer(r, quad_segs=5)
    yield "play-gravel", Point(347.8, 376).buffer(3.43, quad_segs=7)


def sail(m, corners):
    """High and low corners alternate. Tension curves all four edges inwards."""
    points = np.array(corners, float)
    mid = points.mean(axis=0)
    for i, p in enumerate(points):
        m.bar((*p[:2], -0.75), p + [0, 0, 0.28], 0.079, STEEL)
        q = points[(i + 1) % 4]
        edge = (p + q) * 0.45 + mid * 0.1
        for a, b in [(p, edge), (edge, q)]:
            m.face(
                [a, b, mid], ("e6c997", "f5e1ba", "ffedca", "e7cd9e")[i], shadow=True
            )
            m.bar(a, b, 0.043, "aa8860")


def slide(m):
    # Timber platform and two metal flanges following the chute.
    for x in (309.24, 310.79):
        for y in (360.4, 362.02):
            m.bar((x, y, -0.5), (x, y, 2.1), 0.105, "668692")
        for i in range(5):
            y = 360.62 + i * 0.3
            m.bar((x, y, 1.08), (x, y, 1.99), 0.081, WOOD)
        m.bar((x, 360.4, 2.03), (x, 362.02, 2.03), 0.083, "547888")
    m.block(309.15, 360.34, 0.96, 1.74, 1.81, 0.18, WOOD, WOOD, "d09b65")
    for x, xx, z, zz in (
        (309.25, 308.9, 1.15, 1.14),
        (308.9, 306.65, 1.14, 0.53),
        (306.65, 305.99, 0.53, 0.51),
    ):
        m.face(
            [(x, 360.81, z), (x, 361.62, z), (xx, 361.62, zz), (xx, 360.81, zz)],
            "d8dfe2",
            shadow=True,
        )
        for y in (360.81, 361.62):
            m.face(
                [(x, y, z), (xx, y, zz), (xx, y, zz + 0.18), (x, y, z + 0.18)], "798d91"
            )
    for i in range(5):
        m.block(
            310.8 + i * 0.29,
            360.67,
            0.79 - i * 0.19,
            0.30,
            1.03,
            0.19,
            WOOD,
            WOOD,
            "c69155",
        )


def swing(m):
    # Red A frame, two pairs of suspension lines and blue nest seat.
    for x in (350.52, 354.03):
        for y in (350.12, 352.70):
            m.bar((x, y, -1.02), (x, 351.4, 1.96), 0.096, "c93f2c")
    m.bar((350.34, 351.4, 1.96), (354.21, 351.4, 1.96), 0.104, "db4934")
    for dx in (-1, 1):
        for dy in (-1, 1):
            m.bar(
                (352.28 + dx * 1.03, 351.4, 1.9),
                (352.28 + dx * 0.59, 351.4 + dy * 0.44, -0.17),
                0.037,
                "524636",
            )
    for r, z, tone in [(0.8, -0.17, "2586a9"), (0.6, -0.14, "424d51")]:
        m.face(
            [
                (352.28 + r * math.cos(t), 351.4 + r * math.sin(t), z)
                for t in np.arange(12) * math.tau / 12
            ],
            tone,
            shadow=True,
        )


def shed(m):
    # Small yellow garden store beside the nest swing, behind the street trees.
    m.block(363.2, 349.4, -0.6, 3.8, 2.9, 2.34, "d6a53f", "f0c153", "84503c")
    for x in (363.5, 364.55, 365.6, 366.65):
        m.south(x, 349.34, -0.29, 0.12, 2.0, "656c6c")
    for y, shade in [(349.2, "be6e51"), (352.5, "874831")]:
        m.face(
            [
                (363.02, y, 1.76),
                (367.18, y, 1.76),
                (367.18, 350.85, 2.44),
                (363.02, 350.85, 2.44),
            ],
            shade,
            tile=True,
        )
    m.face(
        [(363.2, 349.4, 1.74), (363.2, 352.3, 1.74), (363.2, 350.85, 2.44)], "ba8937"
    )
    m.west(363.16, 350.04, -0.39, 1.38, 1.92, "80634a")
    m.west(363.13, 350.18, 0.41, 1.1, 0.82, "618187")


def pots(m):
    # Bright buckets and spades where the sand meets the loop path.
    for x, y, z, tone in [
        (312.4, 351, 0.15, "da4335"),
        (313.03, 351.22, 0.12, "2483a4"),
        (314.18, 351.2, 0.11, "eda434"),
        (316.55, 351.8, 0.02, "30868a"),
    ]:
        m.block(x, y, z - 0.12, 0.42, 0.38, 0.39, tone, tone, tone)
        m.top(x + 0.07, y + 0.06, x + 0.35, y + 0.32, z + 0.28, "7b5b39")
        m.bar(
            (x + 0.2, y + 0.18, z + 0.28),
            (x + 0.31, y + 0.15, z + 0.62),
            0.041,
            "eedb9e",
        )
        m.bar(
            (x + 0.22, y + 0.15, z + 0.62),
            (x + 0.4, y + 0.15, z + 0.62),
            0.048,
            "efe5b9",
        )
    # Little blue and red tippers lined up on the timber lip of the sandpit.
    for x, y, z, cab, bed in (
        (314.98, 351.15, 0.09, "148cbb", "f7b02f"),
        (317.43, 352.01, -0.06, "ca3226", "d79a45"),
    ):
        m.block(x, y, z + 0.12, 0.3, 0.4, 0.32, cab, cab, cab)
        m.south(x + 0.04, y - 0.01, z + 0.29, 0.19, 0.10, "92c8d1")
        m.block(x + 0.30, y, z + 0.11, 0.52, 0.41, 0.22, bed, bed, bed)
        m.top(x + 0.36, y + 0.06, x + 0.77, y + 0.35, z + 0.34, "986345")
        for dx in (0.18, 0.64):
            m.face(
                [
                    (
                        x + dx + 0.12 * math.cos(a),
                        y - 0.03,
                        z + 0.12 + 0.12 * math.sin(a),
                    )
                    for a in np.arange(10) * math.tau / 10
                ],
                "3a4039",
            )


def equipment():
    # Height datum 10 m above 640 m. Posts continue into the local DGM.
    m = Model((0, 0, 10))
    for corners in [
        [
            (307.4, 351, 3.54),
            (315.1, 351.6, 2.3),
            (314.6, 358.3, 3.49),
            (307.2, 357.5, 2.45),
        ],
        [
            (315.8, 352.2, 2.2),
            (320.3, 353.6, 3.17),
            (318.9, 359.1, 2.34),
            (315.1, 361.7, 3.5),
        ],
        [
            (330.7, 397.1, 2.83),
            (336.6, 397.6, 3.8),
            (336.3, 402.4, 2.77),
            (330.2, 402.1, 3.73),
        ],
        [
            (297.7, 406.1, 3.6),
            (304.2, 406.4, 2.65),
            (303.6, 411.7, 3.52),
            (297.8, 411.6, 2.65),
        ],
        [
            (291.1, 379.1, 3.65),
            (295.8, 379.3, 2.76),
            (295.6, 383.6, 3.53),
            (290.8, 383.1, 2.76),
        ],
    ]:
        sail(m, corners)
    slide(m)
    shed(m)
    pots(m)
    swing(m)
    # A climbing frame with a rope ladder on the gravel.
    for x in (354.4, 356.5):
        for y in (360.0, 362.12):
            m.bar((x, y, -1.05), (x, y, 1.68), 0.13, WOOD)
        m.bar((x, 360, 1.6), (x, 362.12, 1.6), 0.13, "aa7750")
    for i in range(6):
        m.bar(
            (354.4, 360, i * 0.31 - 0.27),
            (354.4, 362.12, i * 0.31 - 0.27),
            0.045,
            "4e6870",
        )
    m.bar((354.4, 360, 0.54), (356.5, 360, 0.54), 0.075, "af2f25")
    m.west(354.3, 361.04, -0.5, 1.06, 2.12, "907862")
    for i, c in enumerate(("cf4c3f", "eac15a", "36899a", "eac15a", "cf4c3f")):
        m.west(354.23, 361.19 + (i % 2) * 0.43, -0.2 + i * 0.36, 0.23, 0.14, c)
    # Picnic benches by the terraces.
    for x, y, z in [
        (306.58, 365.68, 0.4),
        (330.45, 366.05, 0.23),
        (343.6, 372.5, 0.34),
    ]:
        for dy in (-0.3, 0.77):
            m.block(x, y + dy, z + 0.26, 1.94, 0.31, 0.12, WOOD, WOOD, "c38d5e")
        for dx in (0.32, 1.5):
            m.block(
                x + dx, y - 0.24, z - 0.47, 0.15, 1.27, 0.75, WOOD, "885c3b", "b88452"
            )
        m.block(x, y, z + 0.52, 1.94, 0.74, 0.12, WOOD, WOOD, "cb9664")
    # A gently curved concrete seat at the gravel edge.
    rim = [
        (347.8 + 3.45 * math.cos(a), 376 + 3.45 * math.sin(a))
        for a in np.linspace(2.24, 5.51, 13)
    ]
    for a, b in pairwise(rim):
        m.bar((*a, 0.53), (*b, 0.53), 0.19, "cec4ab")
        m.face([(*a, -0.21), (*b, -0.21), (*b, 0.5), (*a, 0.5)], "9e9686")
    return m
