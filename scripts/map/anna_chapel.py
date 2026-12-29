"""St Anna cemetery chapel. LoD2 dimensions in local east/north metres."""

import math
from functools import cache
from itertools import pairwise

from anna_grounds import SOUTH, wall
from civic_models import Model
from parish_church import arch, disc, stroke

SEED = 1803858636
ORIGIN = (-488.85, 335.63, 0)
BEARING = math.atan2(-0.50, 21.88)
PLASTER = "f1efdf"
STONE = "c9c4b8"
SLATE = "465054"
SASH = "414b50"
GLASS = "778b8f"


def end_wall(m, x):
    """Local right follows the west front towards the south."""
    origin = (x, 5.15, 0) @ m.axes + m.origin
    return Model(origin, BEARING - math.pi / 2)


def join(m, section):
    m.faces.extend(section.faces)
    m.roofs.extend(section.roofs)


def oculus(m, x, z, radius):
    for r, depth, tint in (
        (radius + 0.15, 0.05, STONE),
        (radius + 0.07, 0.08, "fcf7e6"),
        (radius, 0.10, SASH),
        (radius - 0.10, 0.11, GLASS),
    ):
        disc(m, x, z, r, depth, tint)
    m.south(x - 0.04, -0.13, z - radius, 0.08, radius * 2, SASH)
    m.south(x - radius, -0.13, z - 0.04, radius * 2, 0.08, SASH)


def nave(m):
    m.south(0, 0, 12, 21.88, 10.73, PLASTER)
    m.south(0, -0.03, 12, 21.88, 1.72, "cbc6b4")
    for i in range(24):
        length = 0.63 if i % 2 else 0.40
        for x in (0, 21.88 - length):
            m.south(x, -0.06, 13.78 + i * 0.35, length, 0.30, STONE)
    for x in (3.66, 10.94, 18.22):
        arch(m, x, 15.03, 20.48, 1.08, 0.06, STONE)
        arch(m, x, 15.16, 20.48, 0.96, 0.08, SASH)
        arch(m, x, 15.25, 20.48, 0.85, 0.10, GLASS)
        m.south(x - 0.055, -0.12, 15.23, 0.11, 6.14, SASH)
        for z in (16.52, 17.85, 19.18, 20.48):
            m.south(x - 0.9, -0.13, z, 1.8, 0.085, SASH)
        m.block(x - 1.12, -0.22, 14.99, 2.24, 0.25, 0.15, STONE, "a9a69a", PLASTER)
    for x in (7.30, 14.58):
        oculus(m, x, 20.29, 0.68)
    m.block(-0.07, -0.28, 22.34, 22.02, 0.29, 0.24, STONE, "aba79e", PLASTER)
    m.bar((0, -0.32, 22.59), (21.88, -0.32, 22.59), 0.12, "625e58")
    for y, tint in ((-0.24, "8c7059"), (10.54, "a99076")):
        m.face(
            [(0, y, 22.53), (21.88, y, 22.53), (21.88, 5.15, 28.18), (0, 5.15, 28.18)],
            tint,
            tile=True,
        )
    m.bar((0, 5.15, 28.20), (21.88, 5.15, 28.20), 0.12, "ac9071")


def gable(panel, width):
    # Split the outline at the two ledges. Each panel is convex and has
    # a stone cap running over the wall thickness.
    half = [
        (5.34, 22.56),
        (5.00, 23.48),
        (4.38, 24.27),
        (3.63, 24.85),
        (2.91, 25.13),
        (2.39, 25.22),
        (2.39, 25.53),
        (2.29, 25.78),
        (2.09, 26.00),
        (1.51, 26.29),
        (1.05, 26.59),
        (0.77, 26.92),
        (0.60, 27.31),
        (0.60, 27.54),
        (0.26, 27.67),
        (0, 28.07),
    ]
    for side in (-1, 1):
        for (u, a), (v, b) in pairwise(half):
            x, y = u * side, v * side
            panel.face(
                [(x, -0.03, a), (y, -0.03, b), (y, width, b), (x, width, a)],
                "b9ac93",
                shadow=True,
            )
            stroke(panel, (x, a), (y, b), 0.17, 0.06, "9e998c")
            if u == v:
                continue
            front = [(x, -0.02, 22.43), (x, -0.02, a), (y, -0.02, b), (y, -0.02, 22.43)]
            panel.face(front, "e3dfd1")
    panel.block(-5.49, -0.15, 22.36, 10.98, 0.42, 0.21, STONE, "8a8b81", "b3ae9f")
    panel.south(-2.44, -0.07, 25.11, 4.88, 0.12, STONE)


def west_front(m):
    front = end_wall(m, 0)
    front.south(-5.15, 0, 12, 10.30, 10.73, "e3dfd1")
    gable(front, 0.26)
    oculus(front, 0, 21.14, 0.77)
    arch(front, 0, 13.23, 15.85, 1.18, 0.06, "b8ad96")
    arch(front, 0, 13.31, 15.85, 1.04, 0.09, "4b4032")
    for side in (-1, 1):
        for i in range(4):
            z = 13.45 + 0.62 * i
            stroke(front, (0, z), (side * 0.94, z + 0.65), 0.19, 0.11, "ce9e43")
    front.south(-0.045, -0.12, 13.34, 0.09, 3.42, "776651")
    front.south(-0.73, -0.15, 18.16, 1.46, 1.10, "7b786c")
    for x, tint in ((-0.34, "a89158"), (0.34, "cdc2ac")):
        front.south(x - 0.26, -0.175, 18.34, 0.52, 0.62, tint)
    arch(front, 0, 23.50, 24.07, 0.50, 0.11, "403e39")
    for z in (23.55, 23.88):
        for side in (-1, 1):
            stroke(front, (0, z + 0.19), (side * 0.46, z), 0.13, 0.14, "d3a250")
    front.bar((0, 0, 27.99), (0, 0, 29.08), 0.055, "675b46")
    front.bar((-0.34, 0, 28.76), (0.34, 0, 28.76), 0.055, "a78844")
    join(m, front)


def sacristy(m):
    m.south(21.86, 1.47, 11.89, 6.01, 6.16, PLASTER)
    m.south(21.86, 1.44, 11.89, 6.01, 1.06, STONE)
    m.south(21.85, 1.33, 17.89, 6.22, 0.15, "655647")
    for x in (22.68, 25.45):
        m.south(x, 1.41, 14.39, 1.16, 2.26, STONE)
        m.south(x + 0.10, 1.39, 14.47, 0.96, 2.09, SASH)
        m.south(x + 0.54, 1.38, 14.47, 0.08, 2.09, "839397")
    a, b = (21.87, 5.15, 21.51), (24.08, 5.15, 21.51)
    c, d = (28.05, 1.28, 17.86), (28.05, 10.52, 16.51)
    m.face([(21.88, 1.28, 17.86), c, b, a], "896c52", tile=True)
    m.face([c, d, b], "947e68", tile=True)
    m.face([(21.88, 10.52, 16.51), a, b, d], "a1886c", tile=True)


def belfry(m):
    # The 1 m height raster puts the little copper dome at 33 m above
    # the atlas datum. The thin finial and cross project beyond the grid.
    centre, axis = 21.79, 5.15
    rings = [
        (26.77, 1.20, "d0caba"),
        (28.42, 1.20, "a7a597"),
        (28.49, 1.39, "e0d9c5"),
        (28.68, 1.31, "cec9ba"),
        (31.22, 1.27, "aeab9c"),
        (31.38, 1.46, "556061"),
        (31.56, 1.31, "4f5c60"),
        (32.06, 1.21, "566464"),
        (32.55, 0.96, "626f6e"),
        (32.88, 0.61, "77807b"),
        (33.09, 0.23, "434847"),
    ]
    for i in range(8):
        angle = math.tau * i / 8

        def corner(radius, z, side, angle=angle):
            t = angle + side * math.pi / 8
            return (centre + radius * math.cos(t), axis + radius * math.sin(t), z)

        for (z, r, tint), (h, s, _) in pairwise(rings):
            m.face(
                [corner(r, z, -1), corner(r, z, 1), corner(s, h, 1), corner(s, h, -1)],
                tint,
                shadow=r != s,
            )
        if i not in (4, 5, 6):
            continue
        offset = 1.22
        here = centre + offset * math.cos(angle), axis + offset * math.sin(angle), 0
        vent = Model(here @ m.axes + m.origin, BEARING + angle + math.pi / 2)
        arch(vent, 0, 28.97, 30.47, 0.37, 0.02, "f2ebda")
        arch(vent, 0, 29.03, 30.47, 0.29, 0.04, "303c40")
        for z in (29.14, 29.36, 29.58, 29.80, 30.02, 30.24):
            vent.south(-0.27, -0.07, z, 0.54, 0.06, "897b64")
        join(m, vent)
    m.top(centre - 0.21, axis - 0.21, centre + 0.21, axis + 0.21, 33.09, SLATE)
    m.bar((centre, axis, 33.02), (centre, axis, 35.67), 0.076, SLATE)
    m.bar((centre - 0.53, axis, 35.1), (centre + 0.53, axis, 35.1), 0.069, "a28239")
    m.bar((centre, axis, 34.56), (centre, axis, 35.63), 0.066, "b1964f")
    m.bar((centre, axis, 33.65), (centre, axis, 33.98), 0.16, SLATE)


@cache
def chapel():
    m = Model(ORIGIN, BEARING)
    nave(m)
    west_front(m)
    sacristy(m)
    east = end_wall(m, 21.61)
    gable(east, 0.51)
    join(m, east)
    belfry(m)
    wall(m, *SOUTH[0])
    return m
