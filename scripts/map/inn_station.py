"""Gleis Neun, in the station building and on the terrace by the platforms."""

import math
from functools import cache

from inn_fronts import (
    BRASS,
    CREAM,
    GLASS,
    IRON,
    awning,
    casement,
    door,
    oval,
    panel,
    parasol,
    table,
    together,
    wall,
)

BASE = 8.932
PLASTER = "f1ecd9"
MYRTLE = "28654f"
SANDSTONE = "baa78b"
RED = "af4736"


def cornice(m, width):
    m.south(0, -0.035, 0, width, 0.79, SANDSTONE)
    m.south(0, -0.08, 3.94, width, 0.17, "bfaf96")
    m.south(0, -0.09, 4.11, width, 0.09, CREAM)
    for x in (0.03, width - 0.32):
        m.south(x, -0.06, 0.79, 0.29, 3.15, "ddcdb5")


def pavilion(a, b, peak):
    """A projecting gable either side of the recessed centre entrance."""
    m = wall(a, b, BASE)
    width = math.dist(a, b)
    panel(
        m,
        [(0, 0), (width, 0), (width, 11.31), (peak, 13.55), (0, 11.24)],
        0.02,
        PLASTER,
    )
    cornice(m, width)
    for x in (1.55, width - 1.55):
        for z in (4.82, 8.11):
            casement(m, x, z, 1.21, 1.99, shutters=MYRTLE)
        casement(m, x, 0.87, 2.28, 1.65, frame=MYRTLE)
    m.south(0, -0.055, 10.91, width, 0.18, SANDSTONE)
    oval(m, peak, 11.91, 0.52, 0.52, 0.08, SANDSTONE)
    oval(m, peak, 11.91, 0.37, 0.37, 0.1, GLASS)
    awning(m, width / 2, width - 0.4, 2.78, 1.32, 7, (("dfc492", "9f6b49"),))
    return m


def clock(m):
    """Painted station clock above the arch, with a red seconds hand."""
    x, z = 5.5, 5.64
    for radius, depth, colour in (
        (1.18, 0.14, SANDSTONE),
        (1.08, 0.17, IRON),
        (0.95, 0.20, CREAM),
    ):
        oval(m, x, z, radius, radius, depth, colour)
    for i in range(12):
        c, s = math.cos(i * math.pi / 6), math.sin(i * math.pi / 6)
        m.bar(
            (x + 0.78 * c, -0.23, z + 0.78 * s),
            (x + 0.91 * c, -0.23, z + 0.91 * s),
            0.036,
            IRON,
        )
    for dx, dz in ((-0.44, 0.26), (0.59, 0.36)):
        m.bar((x, -0.25, z), (x + dx, -0.25, z + dz), 0.062, IRON)
    m.bar((x, -0.28, z), (x + 0.26, -0.28, z - 0.71), 0.031, RED)
    oval(m, x, z, 0.11, 0.11, 0.31, RED)


def entrance():
    m = wall((47.07, 707.29), (58.05, 706.61), BASE)
    m.south(0, -0.02, 0, 11, 11.06, PLASTER)
    cornice(m, 11)
    for x in (1.81, 5.5, 9.19):
        casement(m, x, 8.11, 1.44, 1.99, shutters=MYRTLE)
        if x != 5.5:
            casement(m, x, 4.82, 1.44, 1.99, shutters=MYRTLE)
            casement(m, x, 0.93, 2.56, 2.28, frame=MYRTLE)
    # The clear centre faces the pedestrian crossing on Bahnhofstraße.
    for radius, depth, tone in (
        (1.49, 0.04, SANDSTONE),
        (1.31, 0.055, GLASS),
    ):
        oval(m, 5.5, 2.39, radius, radius, depth, tone)
    for x in (4.01, 6.81):
        m.south(x, -0.06, 0, 0.18, 2.39, SANDSTONE)
    door(m, 5.5, 0.15, 2.62, 2.32, MYRTLE)
    for dx in (-0.89, 0, 0.89):
        m.bar(
            (5.5, -0.09, 2.49), (5.5 + dx, -0.09, 3.69 - abs(dx) * 0.37), 0.043, CREAM
        )
    clock(m)
    return m


def bakery(m):
    """A red number nine and a cup on the side nearest the beer garden."""
    m.south(0.42, -0.10, 3.44, 5.01, 1.23, "673b30")
    m.south(0.51, -0.12, 3.53, 4.83, 1.05, "dbbc84")
    oval(m, 1.52, 4.13, 0.39, 0.29, 0.16, RED)
    oval(m, 1.52, 4.13, 0.21, 0.15, 0.19, CREAM)
    m.bar((1.84, -0.2, 4.13), (1.48, -0.2, 3.67), 0.09, RED)
    oval(m, 4.10, 4.02, 0.24, 0.18, 0.16, CREAM)
    oval(m, 4.10, 4.02, 0.13, 0.09, 0.18, "995b3b")
    panel(m, [(2.67, 4.27), (2.92, 3.81), (3.74, 3.81), (4.01, 4.27)], 0.21, CREAM)
    oval(m, 3.34, 4.27, 0.61, 0.085, 0.23, "673b30")
    m.south(2.48, -0.24, 3.72, 1.73, 0.095, CREAM)
    for x in (0.85, 1.57, 2.29, 3.59, 4.31, 5.03):
        oval(m, x, 1.21, 0.29, 0.18, 0.17, BRASS)


def terrace():
    """Leave the southern approach clear for the station reunion."""
    m = wall((66.8, 704.9), (79.4, 704.2), BASE)
    for x, y, ground in (
        (2.45, 8.39, 0.54),
        (4.39, 11.57, 0.70),
        (6.34, 8.39, 0.58),
        (8.29, 11.57, 0.69),
        (12.18, 11.57, 0.70),
        (18.1, 11.57, 0.74),
        (19.92, 8.39, 0.72),
    ):
        table(m, x, y, ground)
        for dx in (-0.59, 0.59):
            m.top(
                x + dx - 0.17, y - 0.14, x + dx + 0.17, y + 0.14, ground + 0.79, CREAM
            )
            m.block(
                x + dx - 0.08,
                y - 0.07,
                ground + 0.80,
                0.16,
                0.16,
                0.16,
                RED,
                RED,
                "7a4538",
            )
    for x, floor in ((2.45, 0.63), (10.23, 0.67), (16.15, 0.72)):
        parasol(m, x, 9.98, floor, 1.66, (CREAM, "e3d6c1", "b67c56"))
    for x in (4.39, 8.29, 12.18, 18.1):
        m.block(x - 1.49, 12.88, 0.55, 2.98, 0.43, 0.69, "684935", "9f6b49", "51794e")
        for i in range(7):
            m.south(x - 1.35 + i * 0.4, 12.94, 1.24, 0.3, 0.21, (RED, "e67854")[i % 2])
    return m


@cache
def gleis_neun():
    left = pavilion((41.21, 707.02), (47.04, 706.66), 2.99)
    right = pavilion((58.01, 705.99), (63.85, 705.63), 2.96)
    bakery(right)
    west = wall((42.10, 720.04), (41.21, 707.02), BASE)
    panel(west, [(0, 0), (13.05, 0), (13.05, 11.28), (0, 11.41)], 0.02, PLASTER)
    cornice(west, 13.05)
    for x in (1.71, 4.92, 8.13, 11.34):
        for z in (4.82, 8.11):
            casement(west, x, z, 1.21, 1.99, shutters=MYRTLE)
        if x > 6:
            casement(west, x, 1.02, 1.74, 2.14)
    return together(entrance(), left, right, west, terrace())
