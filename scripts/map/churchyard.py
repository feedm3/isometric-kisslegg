"""South churchyard and the stepped Kirchweg, in local survey metres."""

import math
from itertools import pairwise

from civic_models import Model
from shapely import LineString, Polygon

IRON = "4b5553"
COPING = "ddd6c2"
STONE = "b9ac96"

# DGM1 grade break south of the porch. Leave the opening for the OSM steps.
WEST = [(-43.8, 22.54), (-38.3, 22.63), (-36.1, 23.65)]
EAST = [(-34.15, 23.22), (-27.15, 26.53), (-19.4, 29.65), (-16.06, 31.03)]


def surfaces():
    # The pale yard on the orthophoto reaches the road along the south
    # elevation and wraps around the chapel. Roads paint over these marks.
    yield (
        "hall-apron",
        Polygon(
            [
                (-66.8, 38.1),
                (-65.1, 28.7),
                (-55.6, 26.9),
                (-50.4, 25.7),
                *WEST,
                *EAST,
                (-13.9, 37.4),
                (-13.5, 47.8),
                (-21.7, 48.5),
                (-42.3, 40.2),
            ]
        ),
    )
    for edge in (WEST, EAST):
        yield "apron-joint", LineString(edge).offset_curve(0.73).buffer(0.07)
    yield (
        "court-planting",
        Polygon([(-31.9, 25.10), (-26.5, 27.69), (-18, 31.11), (-22.8, 30.48)]),
    )


def handrail(m, a, b, count, *, landing=False):
    # The post at a landing already carries the sloping rail.
    for i in range(1 if landing else 0, count + 1):
        x, y, z = (u + i * (v - u) / count for u, v in zip(a, b, strict=True))
        m.bar((x, y, z - 0.16), (x, y, z + 0.86), 0.038, IRON)
    for rise in (0.36, 0.86):
        m.bar((*a[:2], a[2] + rise), (*b[:2], b[2] + rise), 0.038, IRON)


def flight(a, b, bottom, top, count, landing):
    # Local +y follows the mapped path uphill. Two flights leave a level
    # stretch over the 6.35 m contour before the steep final rise.
    dx, dy = b[0] - a[0], b[1] - a[1]
    m = Model((*a, 0), -math.atan2(dx, dy))
    run = math.hypot(dx, dy)
    step = run / count
    rise = (top - bottom) / count
    base = bottom - 0.33
    for i in range(count):
        front = i * step
        z = bottom + (i + 1) * rise
        m.block(-0.88, front, base, 1.76, step, z - base, STONE, "998f7f", "cfc8ba")
        m.top(-0.88, front, 0.88, front + 0.085, z + 0.01, "eee6d0")
    # The landing meets the last tread flush. A front face here leaves
    # a dotted riser where the two surfaces share an edge.
    m.west(-0.88, run, base, landing, top - base, STONE)
    m.top(-0.88, run, 0.88, run + landing, top, "cfc8ba")
    for x in (-0.79, 0.79):
        handrail(m, (x, 0.05, bottom + rise), (x, run, top), 3 if run < 5 else 5)
        handrail(m, (x, run, top), (x, run + landing, top), 1, landing=True)
    return m


def grounds():
    m = Model((0, 0, 0))
    for path in (WEST, EAST):
        for a, b in pairwise(path):
            angle = math.atan2(b[1] - a[1], b[0] - a[0])
            length = math.dist(a, b)
            wall = Model((*a, 0), angle)
            wall.block(0, -0.10, 5.94, length, 0.42, 2.64, STONE, "afa28c", STONE)
            wall.block(
                -0.06, -0.17, 8.58, length + 0.12, 0.56, 0.16, STONE, "988c77", COPING
            )
            handrail(
                wall,
                (0.05, 0.11, 8.74),
                (length - 0.05, 0.11, 8.74),
                math.ceil(length / 1.8),
            )
            m.faces.extend(wall.faces)
            m.roofs.extend(wall.roofs)
    for stairs in (
        flight((-39.48, 11.74), (-36.72, 18.55), 4.83, 6.50, 10, 1.23),
        flight((-36.29, 19.69), (-35.18, 23.05), 6.50, 8.48, 12, 1.22),
    ):
        # Most steps sit below the church's 8.17 m shadow plane. Projecting
        # their tops to that height would cast a backwards shadow on the road.
        m.faces.extend(stairs.faces)
    return m
