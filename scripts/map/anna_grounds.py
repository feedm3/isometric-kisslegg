"""South and east courtyard, St Anna. All coordinates in local survey metres."""

import math
import random
from functools import cache

from civic_models import Model
from shapely import LineString, Point, Polygon, box, union_all
from sources import cemetery_paths

EAST_HALL = 478380634
COLORS = {
    "anna-gravel": "#cfc2a9",
    "anna-margin": "#958f74",
    "anna-edging": "#d9d0b9",
    "anna-bed": "#a7ad85",
    "anna-bed-light": "#bfb895",
    "anna-hedge": "#637f50",
    "anna-foliage": "#9cac6b",
    "anna-bloom": "#d59883",
    "anna-flower": "#f0d99c",
    "anna-lilac": "#bd9eaa",
    "anna-cream": "#f5ecd4",
}

# Broad blocks of planting between the paths, drawn as garden beds. No
# individual burials are mapped. The western rows disappear under the trees.
BEDS = [
    (-466, 349, 365),
    (-458, 350, 364),
    (-458, 368, 382),
    (-451.5, 367, 382),
    (-442.4, 351, 381),
    (-434, 351, 367),
    (-434, 370, 381),
    (-426.8, 349, 381),
    (-417.2, 347.5, 379),
    (-409.8, 347.5, 371),
    (-402.9, 347, 364),
    (-452, 392, 404),
    (-446, 392, 404),
    (-437, 389.5, 403),
    (-429, 388, 401),
    (-417, 390, 399),
    (-409, 391, 398),
    (-462, 411, 423),
    (-455, 411, 423),
    (-445, 410, 423),
    (-436.4, 408, 418),
    (-428, 408, 416),
    (-462, 443, 452),
    (-453, 445, 457),
    (-444, 444, 457),
    (-438, 446, 462),
    (-430.5, 445, 459),
]


def surfaces():
    approach = LineString([(-423.8, 383.8), (-412.5, 383), (-405.6, 381.9)])
    paths = union_all(
        [LineString(p).buffer(1.25) for p in cemetery_paths()] + [approach.buffer(1.25)]
    )
    yield "anna-gravel", approach.buffer(0.94)
    yield (
        "anna-gravel",
        Polygon(
            [
                (-463, 346),
                (-462, 334),
                (-452, 335),
                (-451, 343),
                (-439, 344),
                (-439, 348),
                (-453, 349),
            ]
        ),
    )
    yield "anna-gravel", box(-407.6, 373, -398.4, 391.6)
    yield "anna-gravel", box(-480.6, 467.8, -464.9, 484.5)
    for a, b, _ in SOUTH + EAST:
        yield "anna-margin", LineString([a[:2], b[:2]]).buffer(0.43)
    for i, (x, start, end) in enumerate(BEDS):
        # Give each bed its own repeatable mixture, independent of list order.
        rng = random.Random(x * 1000 + start)
        belt = box(x - 2.1, start, x + 2.1, end).difference(paths)
        yield "anna-edging", belt
        soil = "anna-bed-light" if i % 3 or x > -420 else "anna-bed"
        yield soil, belt.buffer(-0.31, join_style="mitre")
        border = "anna-hedge" if i % 3 else "anna-edging"
        yield border, box(x - 0.36, start, x + 0.36, end).intersection(belt)
        # Offset small groups of low shrubs and flowers on the two verges.
        flowers = ("anna-bloom", "anna-flower", "anna-lilac", "anna-cream")
        for side in (-1, 1):
            y = start + rng.uniform(0.9, 1.7)
            while y < end - 0.5:
                centre = x + side * rng.uniform(0.84, 1.19)
                radius = rng.uniform(0.41, 0.81)
                shrub = Point(centre, y).buffer(radius, quad_segs=2)
                if belt.contains(shrub):
                    yield rng.choice(("anna-foliage", "anna-hedge")), shrub
                    if rng.random() < 0.68:
                        pos = Point(centre + side * 0.32, y - 0.38)
                        patch = pos.buffer(rng.uniform(0.22, 0.44), quad_segs=2)
                        if belt.contains(patch):
                            yield rng.choice(flowers), patch
                y += rng.uniform(1.39, 2.84)
    for a, b in [
        ((-455.9, 411.2), (-455.9, 421.8)),
        ((-443.7, 411.2), (-443.7, 419.8)),
        ((-449.9, 442), (-449.9, 459)),
        ((-449.9, 459), (-447.3, 464.4)),
        ((-441.1, 396), (-440.8, 401.4)),
    ]:
        yield "anna-hedge", LineString([a, b]).buffer(0.64).difference(paths)


# The east line meets the hipped hall. Leave the openings by the paved
# approach to the chapel and the entry from the parking area.
SOUTH = [
    ((-460, 344.6, 12.85), (-450, 344.25, 11.64), 3),
    ((-444.6, 344.0, 11.26), (-421.4, 343.25, 8.93), 6),
    ((-421.4, 343.25, 8.93), (-397.9, 342.35, 7.38), 6),
]
EAST = [
    ((-397.9, 342.35, 7.38), (-397.05, 374.74, 7.09), 8),
    ((-396.6, 388.8, 6.99), (-396.23, 400.9, 6.77), 3),
]


def wall(m, a, b, count):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    angle = math.atan2(dy, dx)
    side = Model(a, angle)
    rise = b[2] - a[2]
    front = -0.18 if dx > dy else 0.18
    facing = 1 if front > 0 else -1
    span = length / count
    side.face(
        [
            (0, front, -0.6),
            (length, front, rise - 0.6),
            (length, front, rise + 1.44),
            (0, front, 1.44),
        ],
        "efe5d0",
    )
    for i in range(count):
        x = i * span
        level = rise * (i + 0.5) / count
        side.south(x, front + facing * 0.02, level + 0.66, span, 0.66, "b77051")
        # Open brickwork reads as a band of small lozenges at zoom six.
        d = front + facing * 0.04
        for j in range(7):
            c, z = x + (j + 0.5) * span / 7, level + 1
            side.face(
                [
                    (c - 0.14, d, z),
                    (c, d, z + 0.18),
                    (c + 0.14, d, z),
                    (c, d, z - 0.18),
                ],
                "594e42",
            )
        side.south(x, front + facing * 0.01, level + 1.32, span, 0.22, "ece2cb")
        side.south(x, 0.27 * facing, level + 1.54, span, 0.11, "975a40")
        side.top(x, -0.27, x + span, 0.27, level + 1.65, "c77e52")
    for i in range(count + 1):
        x = i * span
        level = rise * i / count
        side.block(
            x - 0.25, -0.25, level - 0.46, 0.5, 0.50, 2.12, "b99a79", "e2d4b8", "e4d8c6"
        )
        side.south(x - 0.25, 0.25, level - 0.46, 0.50, 2.12, "d8c8ab")
        side.block(
            x - 0.32,
            -0.32,
            level + 1.66,
            0.64,
            0.64,
            0.18,
            "995e41",
            "b16a4a",
            "cf895c",
        )
    # Keep the low garden furniture out of the hall's roof shadow. Its
    # reference plane sits up to six metres below the foot of the wall.
    m.faces.extend(side.faces)


def hedges(m):
    # Clipped hedges inside the garden beds. Levels come from the DGM1
    # centreline. The dark lower edge follows the fall across the site.
    for x, y, length, ground in [
        (-451.5, 367.9, 13.2, 12.15),
        (-442.4, 366.4, 13.7, 11.1),
        (-434, 370.3, 10.1, 10.15),
        (-426.8, 359.2, 21.1, 9.40),
        (-455.9, 411.2, 10.6, 12.88),
        # Stop just before the bank rises at y = 420 m.
        (-443.7, 411.2, 8.6, 11.5),
    ]:
        hedge = Model((x, y, ground))
        hedge.west(-0.47, 0, -0.24, length, 0.94, "4c693e")
        hedge.south(-0.47, 0, -0.24, 0.94, 0.94, "607946")
        hedge.face(
            [
                (-0.47, 0, 0.70),
                (-0.47, length, 0.70),
                (-0.28, length - 0.19, 0.88),
                (-0.28, 0.19, 0.88),
            ],
            "63804a",
        )
        hedge.face(
            [
                (-0.47, 0, 0.70),
                (0.47, 0, 0.70),
                (0.28, 0.19, 0.88),
                (-0.28, 0.19, 0.88),
            ],
            "779352",
        )
        hedge.top(-0.28, 0.19, 0.28, length - 0.19, 0.88, "8ea85b")
        m.faces.extend(hedge.faces)


@cache
def east_hall():
    # LoD2 west eave 10.6 m, eastern eave 10.9 m, ridge at 14.6 m.
    m = Model((-402.93, 374.94, 0), math.atan2(-0.20, 6.43))
    m.south(0, 0, 6.6, 6.43, 4.15, "f0eadc")
    m.west(0, 0, 6.6, 14.10, 4.11, "e6e1d3")
    m.south(0, -0.05, 6.8, 6.43, 0.65, "c4bcac")
    m.west(-0.05, 0, 6.8, 14.1, 0.65, "b5af9c")
    for y in (1.47, 3.73, 9.16, 11.52):
        m.west(-0.06, y, 9.05, 0.92, 0.92, "b7af9d")
        m.west(-0.08, y + 0.07, 9.17, 0.78, 0.73, "55656a")
        m.west(-0.10, y + 0.43, 9.17, 0.08, 0.73, "e9e3d6")
    m.west(-0.07, 5.84, 6.94, 2.40, 2.91, "b5a48b")
    m.west(-0.12, 6.01, 7.02, 2.06, 2.66, "705441")
    m.west(-0.14, 6.98, 7.02, 0.12, 2.66, "4c3a2f")
    a, b = (-0.17, -0.18, 10.57), (6.6, -0.18, 10.8)
    c, d = (6.6, 14.28, 10.8), (-0.17, 14.28, 10.57)
    u, v = (3.3, 3.15, 14.61), (3.3, 10.75, 14.61)
    for points, tone in [
        ((a, b, u), "86634e"),
        ((b, c, v, u), "89664f"),
        ((c, d, v), "966e55"),
        ((d, a, u, v), "9c7960"),
    ]:
        m.face(points, tone, tile=True)
    for segment in SOUTH[1:] + EAST:
        wall(m, *segment)
    hedges(m)
    return m
