"""Solar park east of Kißlegg. All coordinates in local east/north metres.

The earlier DOP20 shows the approach, solitary tree, forest and farm but
predates the panels. The contributor's view locates three banks relative to
those landmarks. Their pitch, module pattern and hardware are illustrative.
"""

import math
from itertools import pairwise

import numpy as np
import sun
from raster import project
from regional_scenery import bake, foot
from shapely import LineString, Polygon, get_parts

# Long axes, spacing and the stepped limits of each group of tables.
BANKS = (
    (
        19,
        4.8,
        [
            (1295, -553),
            (1324, -471),
            (1450, -360),
            (1512, -305),
            (1530, -272),
            (1558, -246),
            (1584, -243),
            (1580, -268),
            (1598, -258),
            (1622, -260),
            (1611, -288),
            (1592, -288),
            (1558, -321),
            (1500, -377),
            (1454, -428),
            (1309, -547),
        ],
    ),
    (47, 4.4, [(1326, -544), (1447, -434), (1535, -449), (1438, -558)]),
    (
        43,
        4.4,
        [
            (1459, -431),
            (1584, -301),
            (1643, -308),
            (1625, -331),
            (1641, -333),
            (1541, -445),
        ],
    ),
)
LANES = (
    [
        (1249.7, -547.1),
        (1285, -555),
        (1310, -556),
        (1320, -547),
        (1451, -431),
        (1588, -293),
        (1620, -298),
        (1634, -281),
    ],
    [(1451, -431), (1543, -447)],
)
WIDTH = 3.2
LOW, HIGH = 0.8, 1.8
SILVER = (129, 150, 159)
STEEL = (60, 67, 69)
GLASS = ((53, 74, 94), (58, 80, 102), (62, 83, 106), (66, 88, 110))


def rows():
    """Clip rows to the field, leaving clear lanes and distinct end gaps."""
    for angle, pitch, outline in BANKS:
        direction = math.radians(angle)
        along = np.array([math.sin(direction), math.cos(direction)])
        across = np.array([along[1], -along[0]])
        area = Polygon(outline)
        for lane in LANES:
            area = area.difference(LineString(lane).buffer(4))
        start, stop = np.array(outline) @ across, np.array(outline) @ along
        for offset in np.arange(start.min() + WIDTH / 2, start.max(), pitch):
            line = LineString(
                [offset * across + along * t for t in (stop.min(), stop.max())]
            )
            for shape in get_parts(area.intersection(line)):
                if shape.length > 8:
                    a, b = np.array(shape.coords)[[0, -1]]
                    yield a + along * 0.4, b - along * 0.4, across


def point(xy, height=0):
    u, v, z = foot(*xy)
    return np.array([u, v - sun.RISE * height, z + height, 0])


def paths():
    for lane in LANES:
        for a, b in pairwise(np.array(lane)):
            delta = b - a
            length = np.linalg.norm(delta)
            half = 1.45 * np.array([delta[1], -delta[0]]) / length
            for c, d in pairwise(np.linspace(a, b, math.ceil(length / 4) + 1)):
                yield (
                    [point(p) for p in (c - half, d - half, d + half, c + half)],
                    (201, 184, 147),
                )
    # Gravel turning space and the small service cabinet by the upper gate.
    yield (
        [point(p) for p in [(1292, -559), (1318, -546), (1341, -549), (1337, -567)]],
        (192, 176, 145),
    )
    pad = [(1618, -300), (1622, -301), (1623, -298), (1619, -297)]
    shadow = np.array([sun.EAST, sun.NORTH]) * 2
    yield [point(p + shadow) for p in pad], (0, 0, 0)
    for a, b in pairwise(pad + [pad[0]]):
        yield [point(a), point(b), point(b, 2), point(a, 2)], (176, 165, 144)
    yield [point(p, 2) for p in pad], (237, 227, 201)


def panels(a, b, across):
    """Tilt a two-module table on steel posts. Drape short spans over the hill."""
    count = round(math.dist(a, b) / 2.2)
    ends = np.linspace(a, b, count + 1)
    along = ends[1] - ends[0]
    sunward = np.array([sun.EAST, sun.NORTH])
    half = across * WIDTH / 2

    def edge(c):
        # Both ends use the same crossfall, keeping the glass planar even
        # on uneven terrain. Follow the measured slope along the row.
        z = foot(*c)[2]
        return np.array(
            [
                [*project(*(c - half), z + HIGH), z + HIGH, 0],
                [*project(*(c + half), z + LOW), z + LOW, 0],
            ]
        )

    def cell(side, index):
        return [
            side[0] + (side[1] - side[0]) * k
            for k in (index * 0.5 + 0.013, (index + 1) * 0.5 - 0.013)
        ]

    drop = np.array([0, 0.13 * sun.RISE, -0.13, 0])
    for i, (c, d) in enumerate(pairwise(ends)):
        left, right = edge(c), edge(d)
        if i % 2 == 0:
            post = c + along / 2
            for shift in (-0.85, 0.85):
                centre = post + shift * across
                # Join the underside of the actual sloping table.
                t = 0.5 + shift / WIDTH
                top = (left + right) / 2
                joint = top[0] * (1 - t) + top[1] * t
                p, q = centre - across * 0.08, centre + across * 0.08
                side = (top[1] - top[0]) * (0.08 / WIDTH)
                yield [point(p), point(q), joint + side, joint - side], STEEL
        yield (
            [
                point(p)
                for p in (
                    c - half + sunward * HIGH,
                    c + half + sunward * LOW,
                    d + half + sunward * LOW,
                    d - half + sunward * HIGH,
                )
            ],
            (0, 0, 0),
        )
        # Exposed end face and two rails below the glass.
        if i == 0:
            yield [*left, left[1] + drop, left[0] + drop], STEEL
        for p, q in zip(left, right, strict=True):
            yield [p, q, q + drop, p + drop], STEEL
        yield [*left, *right[::-1]], SILVER
        # Four 1.1 × 1.7 m modules with fine silver reveals.
        middle = (left + right) / 2
        for p, q in ((left, middle), (middle, right)):
            for j in range(2):
                yield (
                    [
                        *cell(p * 0.977 + q * 0.023, j),
                        *cell(q * 0.977 + p * 0.023, j)[::-1],
                    ],
                    GLASS[(i // 4) % 2 + 2 * j],
                )


def sections():
    yield from paths()
    for a, b, across in rows():
        yield from panels(a, b, across)


if __name__ == "__main__":
    bake("solar-field", sections(), compact=True)
