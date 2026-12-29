"""Sontag's Schlossparkrestaurant and the shaded Schlossgarten tables."""

import math
from functools import cache
from itertools import pairwise

from inn_fronts import (
    BRASS,
    CREAM,
    GLASS,
    IRON,
    casement,
    door,
    flowers,
    oval,
    parasol,
    table,
    together,
    wall,
)

BASE = 6.198
SAGE = "3a6256"
VERDIGRIS = "81a394"
LIME = "e9d8b8"


def round_bay(m):
    """Follow the curved LoD2 wall and the fall of the roof towards the park."""
    angles = [math.radians(-85.1 + i * 4.78) for i in range(21)]

    def arc(radius, angle):
        return 9.68 + radius * math.cos(angle), 5.15 + radius * math.sin(angle)

    def edge(angle, radius):
        x, y = arc(radius, angle)
        return x, y, 6.46 - 0.1 * y

    for i, (a, b) in enumerate(pairwise(angles)):
        # Set the lights just outside the original quarter cylinder. Tall
        # glazing wraps the end of the room, below the copper fascia.
        for radius, low, high, shade in (
            (5.09, 0.15, 2.59, "9e9282"),
            (5.09, 2.59, 5.91, "4c6571" if i // 3 % 2 == 0 else "61818a"),
            (5.13, 2.59, 2.82, SAGE),
            (5.13, 4.92, 5.02, SAGE),
        ):
            u, v = arc(radius, a), arc(radius, b)
            m.face([(*u, low), (*v, low), (*v, high), (*u, high)], shade)
        u, v = edge(a, 5.19), edge(b, 5.19)
        m.face([u, v, (*v[:2], 5.62), (*u[:2], 5.62)], SAGE)
        m.face([u, v, (9.68, 5.15, 5.945)], VERDIGRIS, shadow=True)
    for a in angles[::3]:
        x, y = arc(5.14, a)
        m.bar((x, y, 2.64), (x, y, 5.65), 0.058, "ded0aa")
        m.bar((9.68, 5.15, 5.945), edge(a, 5.19), 0.045, SAGE)


def terrace(m):
    """The low eastern wing reaches street-floor level on the sloping site."""
    floor = 2.77
    m.top(12.36, 7.27, 19.86, 14.39, floor, "c4ae8c")
    for y in (7.36, 14.29):
        for x in (12.52, 14.32, 16.12, 17.92, 19.72):
            m.bar((x, y, floor), (x, y, floor + 1.04), 0.04, IRON)
        for z in (0.44, 1.04):
            m.bar((12.52, y, floor + z), (19.72, y, floor + z), 0.043, IRON)
    for z in (0.44, 1.04):
        m.bar((19.72, 7.36, floor + z), (19.72, 14.29, floor + z), 0.043, IRON)
    for y in (9.1, 10.83, 12.56):
        m.bar((19.72, y, floor), (19.72, y, floor + 1.04), 0.04, IRON)
    for x in (14.63, 17.95):
        table(m, x, 9.73, floor)
        parasol(m, x, 11.29, floor, 1.55, ("f1dfb8", CREAM, "c4ab80"))
        m.top(x - 0.36, 9.39, x + 0.36, 10.07, floor + 0.79, "ae4738")
        for dx in (-0.25, 0.25):
            m.top(x + dx - 0.1, 9.62, x + dx + 0.1, 9.84, floor + 0.82, CREAM)
    for x in (14.12, 16.52, 18.51):
        m.south(x - 0.63, 7.18, 0.71, 1.26, 1.44, SAGE)
        m.south(x - 0.54, 7.14, 0.8, 1.08, 1.26, GLASS)


@cache
def sontags():
    m = wall((-29.55, 376.58), (-20.97, 378.04), BASE)
    m.south(0, -0.02, 0.25, 8.7, 7.06, LIME)
    m.south(0, -0.045, 0.25, 8.7, 2.38, "a69b83")
    for x in (1.45, 4.35, 7.25):
        casement(m, x, 2.89, 2.35, 2.1, frame=SAGE)
        casement(m, x, 5.51, 1.32, 1.18, frame=SAGE)
        flowers(m, x, 2.63, 1.75)
    m.south(0, -0.08, 5.22, 8.7, 0.12, SAGE)
    m.south(0, -0.15, 7.01, 8.7, 0.37, SAGE)
    m.top(0, -0.15, 8.7, 0.04, 7.38, VERDIGRIS)
    # The gable is above the flat front wing, set back by about six metres.
    for x in (3.77, 6.42):
        m.south(x - 0.74, 6.03, 8.92, 1.48, 1.87, LIME)
        m.south(x - 0.6, 6.0, 9.03, 1.2, 1.6, SAGE)
        m.south(x - 0.52, 5.97, 9.11, 1.04, 1.44, GLASS)
        m.south(x - 0.04, 5.94, 9.03, 0.08, 1.6, CREAM)
    round_bay(m)
    terrace(m)
    # The ground rises by over two metres towards Schlossstraße.
    street = wall((-32.37, 393.2), (-30.53, 382.6), BASE)
    street.south(0, -0.025, 1.65, 10.76, 7.85, "f2e4c9")
    street.south(0, -0.04, 1.65, 10.76, 1.31, "c0ae97")
    for x in (1.65, 4.14, 6.62, 9.11):
        casement(street, x, 6.37, 1.22, 1.73, shutters=SAGE)
    for x in (1.68, 4.21, 6.75):
        casement(street, x, 3.18, 1.78, 2.0, frame=SAGE)
    door(street, 9.14, 2.23, 1.78, 2.46)
    street.block(7.86, -0.89, 4.86, 2.56, 0.9, 0.17, SAGE, SAGE, VERDIGRIS)
    corner = wall((-30.34, 381.23), (-29.55, 376.58), BASE)
    corner.south(0, -0.02, 1.61, 4.72, 5.15, LIME)
    for x in (1.22, 3.53):
        casement(corner, x, 2.92, 1.84, 2.06, frame=SAGE)
    # A plate, fork and knife facing the street.
    corner.south(1.13, -0.07, 5.19, 2.52, 1.48, SAGE)
    for i, colour in enumerate((CREAM, VERDIGRIS, CREAM)):
        radius = 0.56 - 0.11 * i
        oval(corner, 2.39, 5.93, radius, radius, 0.11 + 0.03 * i, colour)
    for x in (1.57, 3.13):
        corner.south(x, -0.12, 5.42, 0.095, 0.98, BRASS)
    for x in (1.49, 1.65):
        corner.south(x, -0.12, 6.16, 0.08, 0.26, BRASS)
    corner.south(3.21, -0.12, 5.92, 0.09, 0.48, BRASS)
    return together(m, street, corner)


@cache
def schlossgarten():
    """A few tables on the lawn west of the castle path, under the tall trees."""
    m = wall((77.6, 138.9), (83.6, 139.5), 8.115)
    for x in (-2.67, 1.03, 4.65):
        for y in (2.43, 5.3):
            table(m, x, y, 0)
            for dx in (-0.69, 0.41):
                m.block(
                    x + dx,
                    y - 0.12,
                    0.78,
                    0.18,
                    0.18,
                    0.24,
                    "d99436",
                    "b3672c",
                    "fff9df",
                )
        if x != 1.03:
            parasol(m, x, 3.86, 0, 1.57, ("fff1d2", "d6b77c", "884c37"))
    # A sagging line of cloth pennants marks the far edge of the pop-up garden.
    for x in (-4.2, 6.26):
        m.bar((x, 6.73, -0.34), (x, 6.73, 2.91), 0.056, "684935")
    points = [
        (-4.2 + 10.46 * i / 16, 6.69, 2.8 - 0.54 * math.sin(math.pi * i / 16))
        for i in range(17)
    ]
    for i, (a, b) in enumerate(pairwise(points)):
        m.bar(a, b, 0.025, IRON)
        m.face(
            [a, b, (a[0] + 0.33, 6.68, a[2] - 0.63)], ("b7523e", CREAM, "51879e")[i % 3]
        )
    return m
