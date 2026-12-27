"""Am Tennispark 23. The covered terrace, court markings and six nets."""

import math
from functools import cache

from civic_models import Model
from shapely import LineString, box
from shapely.affinity import affine_transform

SEED = 545285771
ORIGIN = (-554.52, 618.99, 12.57)
ANGLE = math.radians(-3.69)
C, S = math.cos(ANGLE), math.sin(ANGLE)
# Local net centres and DGM heights. The four western courts are clay, the
# two eastern ones quartz sand. The sixth rectangle lies by the club terrace.
CLAY = ((-29, 34, 12.27), (-9.5, 34, 12.43), (8.5, 34, 12.5), (-29, -2.5, 12.29))
QUARTZ = ((27.5, 34, 12.69), (46.5, 34, 12.67))
MOSS, STONE, GLASS = "527266", "cbc1a5", "42565d"


def point(x, y):
    return ORIGIN[0] + C * x - S * y, ORIGIN[1] + S * x + C * y


def ground_surfaces():
    """Metric rectangles in the court frame, transformed once at the site."""
    for court in (*CLAY, *QUARTZ):
        x, y, _ = court
        is_clay = court in CLAY
        yield (
            "clay-court" if is_clay else "quartz-runoff",
            box(x - 9.0, y - 18.1, x + 9.0, y + 18.1),
        )
        yield (
            "tennis" if is_clay else "quartz-court",
            box(x - 5.485, y - 11.885, x + 5.485, y + 11.885),
        )

    # The clubhouse and the entrances to the courts connect to the parking
    # row in the south. The north path crosses between the two runs of clay.
    for path in [
        [(-4, -18.2), (-4, -7)],
        [(-18.9, -2.5), (-18.9, 15), (10.3, 15), (10.3, -1.6), (6.4, -1.6)],
        [(-4.3, 8), (-4.3, 15)],
        [(10.3, 9.0), (17.9, 4.4), (25, 4.4)],
    ]:
        yield "club-path", LineString(path).buffer(0.86, quad_segs=2)
    yield "club-path", box(-11, -1, 8.6, 9.1)
    yield "club-path", box(-7, -7.5, 6.8, 0)
    # Pair of gates between courts, equipment bench by the path.
    yield "club-path", box(-20.1, 30.3, -18.45, 36.3)
    yield "club-path", box(18, 31.7, 18.6, 36.3)


def surfaces():
    for kind, geometry in ground_surfaces():
        yield kind, affine_transform(geometry, [C, -S, S, C, *ORIGIN[:2]])


def glazing(m, x, y, width, count, west=False):
    """Timber jambs, alternating sky reflections and a continuous sill."""

    def pane(distance, along, z, w, h, tone):
        if west:
            m.west(x - distance, y + along, z, w, h, tone)
        else:
            m.south(x + along, y - distance, z, w, h, tone)

    pane(0.02, 0, 3.46, width, 1.94, "705544")
    for i in range(count):
        u, span = i * width / count, width / count
        pane(0.04, u + 0.08, 3.56, span - 0.15, 1.74, (GLASS, "586f75")[i % 2])
        pane(0.06, u + 0.08, 4.92, span - 0.15, 0.06, "a59c84")
    pane(0.08, -0.07, 3.39, width + 0.14, 0.13, "e6decb")


def clubhouse(m):
    # LoD2 gives the south-high shed roof. DOP20 and nDOM1 extend it over
    # the open west terrace, with a large notch on the northeast corner.
    m.block(-5.92, -4.06, -0.28, 11.82, 6.34, 3.5, "a2947c", "dbcbb1", STONE)
    m.block(-0.37, 2.28, -0.28, 6.27, 2.14, 3.5, "a2947c", "dbcbb1", STONE)
    m.south(-5.92, -4.06, 3.2, 11.82, 3.7, "e6d6b3")
    for x, y, back in [(-5.92, -4.06, 2.28), (-0.37, 2.28, 4.42)]:
        m.face(
            [
                (x, y, 3.1),
                (x, back, 3.1),
                (x, back, 6.15 - 0.18 * back),
                (x, y, 6.15 - 0.18 * y),
            ],
            "b19470",
        )
    m.south(-5.92, 2.28, 3.12, 5.6, 2.69, "ad9270")
    m.south(-5.93, -4.09, 3, 11.84, 0.22, "806351")
    glazing(m, -5.92, -3.76, 5.65, 5, True)
    glazing(m, -0.28, -4.06, 5.32, 4)
    for x in (-5.35, -3.64, -1.93, 0.33, 2.04, 3.75):
        m.south(x, -4.09, 1.74, 1.17, 0.68, "ffefd1")
        m.south(x + 0.08, -4.14, 1.82, 1.01, 0.52, GLASS)
    for x in (-3.86, -2.11):
        m.south(x, -4.1, 3.21, 1.55, 2.33, MOSS)
        m.south(x + 0.12, -4.16, 3.72, 1.31, 1.69, GLASS)
    # An open, overhung terrace looks north across the nets and west
    # towards the isolated court. Its deck follows the cut-out in the walls.
    m.block(-9.45, -0.14, 2.88, 3.55, 7.79, 0.31, "776655", "a88f71", STONE)
    m.block(-5.92, 2.28, 2.88, 5.6, 5.37, 0.31, "776655", "a88f71", STONE)
    for a, b in [
        ((-9.35, -0.13), (-9.35, 7.58)),
        ((-9.35, 7.58), (-0.46, 7.58)),
        ((-9.35, -0.13), (-5.94, -0.13)),
    ]:
        for z in (3.4, 4.16):
            m.bar((*a, z), (*b, z), 0.052, MOSS)
        for i in range(7):
            x, y = (u + i / 6 * (v - u) for u, v in zip(a, b, strict=True))
            m.bar((x, y, 3.17), (x, y, 4.2), 0.043, MOSS)
    for x, y in ((-9.26, 0), (-9.26, 3.77), (-9.26, 7.36), (-4.32, 7.36), (-0.5, 7.36)):
        m.bar((x, y, -0.08), (x, y, 6.2 - y * 0.18), 0.115, "80624c")
    for y in (1.1, 4.97):
        m.block(-9.65, y, 3.89, 0.34, 1.53, 0.32, "93583e", "b77851", "566b40")
        for i in range(6):
            m.west(-9.68, y + 0.26 * i, 4.12, 0.23, 0.21, ("71824a", "bf4842")[i % 2])
    # Stairs and entrance hood on the parking side.
    for i in range(13):
        m.block(
            -5.5,
            -7.52 + i * 0.26,
            0.45,
            2.44,
            0.27,
            0.46 + i * 0.177,
            "847968",
            "aa9c83",
            "c6bda8",
        )
    for x in (-5.45, -3.09):
        m.bar((x, -7.45, 1.94), (x, -4.1, 4.1), 0.052, MOSS)
        for y in (-7.35, -6.1, -4.74):
            z = 0.99 + (y + 7.45) * 0.65
            m.bar((x, y, z - 0.12), (x, y, z + 0.95), 0.048, MOSS)
    m.block(-6.34, -7.11, 5.43, 5.57, 3.04, 0.18, "827661", MOSS, "d7d1bf")
    for x in (-6.14, -0.93):
        m.bar((x, -6.95, 0.23), (x, -6.95, 5.44), 0.083, MOSS)
    roof = [
        (-6.6, -4.82),
        (6.65, -4.82),
        (6.65, 5.56),
        (0.9, 5.56),
        (0.9, 8.2),
        (-9.86, 8.2),
        (-9.86, -0.25),
        (-6.6, -0.25),
    ]

    def edge(x, y):
        return x, y, 6.27 - y * 0.18

    for u, v, w, h in [
        (-6.6, -4.82, 6.65, -0.25),
        (-9.86, -0.25, 6.65, 5.56),
        (-9.86, 5.56, 0.9, 8.2),
    ]:
        m.face([edge(u, v), edge(w, v), edge(w, h), edge(u, h)], "d3d4ca", shadow=True)
    for a, b in zip(roof, roof[1:] + roof[:1], strict=True):
        m.bar(edge(*a), edge(*b), 0.11, "7b8078")
    for i in range(18):
        x = -9.5 + 0.93 * i
        front, back = (-4.8 if x >= -6.6 else -0.2), (5.54 if x > 0.9 else 8.19)
        m.bar(edge(x, front), edge(x, back), 0.026, "bfc2bb")


def net(m, x, y, elevation):
    """Two low panels meet at the centre strap. Keep the clay visible through them."""
    base = elevation - ORIGIN[2]
    for sign in (-1, 1):
        u = x + sign * 6.398
        m.bar((u, y, base - 0.19), (u, y, base + 1.11), 0.071, "355944")
        for height in (0.18, 0.44, 0.7, 1):
            m.bar(
                (u, y, base + 1.07 * height),
                (x, y, base + 0.914 * height),
                0.055 if height == 1 else 0.023,
                "fcf1d8" if height == 1 else "635c4e",
            )
    m.bar((x, y, base - 0.05), (x, y, base + 0.92), 0.046, "f5e4ce")


def fences(m):
    """Keep the backstops see-through. Gaps open onto the paths between courts."""
    for a, b in [
        ((-38, -20.6), (-20, -20.6)),
        ((-38, -20.6), (-38, 52.1)),
        ((-20, -20.6), (-20, -1.1)),
        ((-20, 0.5), (-20, 30.3)),
        ((-20, 31.7), (-20, 52.1)),
        ((-38, 15.65), (-20, 15.65)),
        ((-38, 52.1), (55.5, 52.1)),
        ((55.5, 52.1), (55.5, 15.9)),
        ((-18.5, 15.9), (-18.5, 30.3)),
        ((-18.5, 31.7), (-18.5, 52.1)),
        ((-18.5, 15.9), (-5.1, 15.9)),
        ((-3.5, 15.9), (17.5, 15.9)),
        ((18, 15.9), (18, 52.1)),
        ((19.8, 15.9), (55.5, 15.9)),
    ]:
        # The site climbs about half a metre from the west to the east.
        n = math.ceil(math.dist(a, b) / 5)
        heads = [(x, y, min(0.06, x * 0.008 - 0.1) + 2.7) for x, y in (a, b)]
        for i in range(n + 1):
            x, y, top = (u + i / n * (v - u) for u, v in zip(*heads, strict=True))
            # The coarse WebGL ground grid dips almost a metre below the
            # measured north-east corner. Both painters clip the buried end.
            m.south(x - 0.052, y, top - 3.9, 0.104, 3.91, "476755")
        m.bar(*heads, 0.041, "64816b")


@cache
def tennis_club():
    m = Model(ORIGIN, ANGLE)
    clubhouse(m)
    fences(m)
    for x, y, z in (*CLAY, *QUARTZ):
        net(m, x, y, z)
    for x, y, z in [(-20.4, 34, -0.3), (17.41, 34, 0.04), (-20.34, -2.5, -0.27)]:
        # A courtside bench and its backrest.
        for u in (-0.86, 0.86):
            m.block(x - 0.27, y + u - 0.08, z - 0.25, 0.56, 0.16, 0.7, MOSS, MOSS, MOSS)
        m.block(x - 0.29, y - 1.2, z + 0.43, 0.65, 2.4, 0.11, MOSS, MOSS, "ebdfc6")
        m.block(x + 0.29, y - 1.2, z + 0.53, 0.09, 2.4, 0.43, "e7d8b8", MOSS, MOSS)
    return m
