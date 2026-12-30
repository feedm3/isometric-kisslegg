"""Gleis Neun, in the station building and on the terrace by the platforms."""

import math
from functools import cache

from inn_fronts import (
    CREAM,
    GLASS,
    IRON,
    casement,
    door,
    oval,
    panel,
    parasol,
    steps,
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
    casement(m, width / 2, 1.49, 1.68, 1.92)
    m.south(0, -0.055, 10.91, width, 0.18, SANDSTONE)
    oval(m, peak, 11.91, 0.52, 0.52, 0.08, SANDSTONE)
    oval(m, peak, 11.91, 0.37, 0.37, 0.1, GLASS)
    return m


def entrance():
    """Two timber doors under the middle pair of four arches, station square."""
    m = wall((47.07, 707.29), (58.05, 706.61), BASE)
    m.south(0, -0.02, 0, 11, 11.06, PLASTER)
    cornice(m, 11)
    for i, x in enumerate((1.38, 4.13, 6.87, 9.62)):
        for z in (5.21, 8.11):
            casement(m, x, z, 1.22, 1.81, shutters=MYRTLE)
        for width, rise, depth, tone in (
            (2.18, 0.62, 0.052, SANDSTONE),
            (1.89, 0.48, 0.062, GLASS),
        ):
            panel(
                m,
                [
                    (
                        x + width / 2 * math.cos(j * math.pi / 12),
                        3.2 + rise * math.sin(j * math.pi / 12),
                    )
                    for j in range(13)
                ],
                depth,
                tone,
            )
        for dx in (-1.09, 0.95):
            m.south(x + dx, -0.065, 0.74, 0.14, 2.47, SANDSTONE)
        if i in (1, 2):
            door(m, x, 0.88, 1.9, 2.32)
        else:
            casement(m, x, 1.39, 1.89, 1.81)
    steps(m, 5.5, 0.88, 5.04, 5)
    for radius, depth, colour in ((0.43, 0.12, IRON), (0.35, 0.14, CREAM)):
        oval(m, 5.5, 4.53, radius, radius, depth, colour)
    for dx, dz in ((-0.21, 0.13), (0.20, 0.22)):
        m.bar((5.5, -0.18, 4.53), (5.5 + dx, -0.18, 4.53 + dz), 0.033, IRON)
    return m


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
    west = wall((42.10, 720.04), (41.21, 707.02), BASE)
    panel(west, [(0, 0), (13.05, 0), (13.05, 11.28), (0, 11.41)], 0.02, PLASTER)
    cornice(west, 13.05)
    for x in (1.71, 4.92, 8.13, 11.34):
        for z in (4.82, 8.11):
            casement(west, x, z, 1.21, 1.99, shutters=MYRTLE)
        if x > 6:
            casement(west, x, 1.02, 1.74, 2.14)
    return together(entrance(), left, right, west, terrace())
