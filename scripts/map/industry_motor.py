"""Stützenberger showroom, workshop and the filling station across the road."""

import math
from functools import cache

from industry_models import CREAM, FRAME, ZINC, Works

NAVY = "244761"
RED = "b73e32"
YELLOW = "f1ba40"


def display_car(m, x, paint):
    """A 4.26 m saloon seen through the showroom glass."""
    m.south(x, -0.22, 0.53, 4.26, 0.43, paint)
    m.face(
        [
            (x, -0.22, 0.95),
            (x + 4.26, -0.22, 0.95),
            (x + 2.92, -0.22, 1.3),
            (x + 0.32, -0.22, 1.3),
        ],
        paint,
    )
    m.face(
        [
            (x + 0.29, -0.22, 1.3),
            (x + 2.96, -0.22, 1.3),
            (x + 2.24, -0.22, 1.81),
            (x + 0.63, -0.22, 1.81),
        ],
        paint,
    )
    m.face(
        [
            (x + 0.57, -0.29, 1.29),
            (x + 2.73, -0.29, 1.29),
            (x + 2.19, -0.29, 1.69),
            (x + 0.74, -0.29, 1.69),
        ],
        NAVY,
    )
    m.south(x + 1.49, -0.35, 1.25, 0.11, 0.48, paint)
    m.south(x + 3.78, -0.29, 0.87, 0.44, 0.14, "eee5b9")
    for cx in (x + 0.79, x + 3.42):
        for r, y, colour in ((0.34, -0.29, "252f36"), (0.18, -0.35, "bec7ca")):
            m.face(
                [
                    (cx + r * math.cos(a), y, 0.63 + r * math.sin(a))
                    for a in (i * math.tau / 12 for i in range(12))
                ],
                colour,
            )


@cache
def dealership():
    m = Works((651.199, -1812.145), (674.77, -1810.94), 18.39)
    # Keep the three surveyed fields and the eight banks in vehicle_yard.py.
    # Just fill the gaps at the west step and beside the service openings.
    for x, y, right, back in (
        (0.17, 11.1, 5.38, 12.92),
        (17.53, 23.94, 22.94, 25.23),
        (7.24, 37.82, 12.51, 40.94),
    ):
        m.field(x, y, right, back, 24.234 - 18.39)
    m.field(-2.31, 0.74, -0.19, 8.44, 24.185 - 18.39)
    m.field(-1.39, 11.1, -0.19, 13.42, 24.185 - 18.39)

    m.south(-3.2, -0.09, -0.38, 26.8, 6.14, CREAM)
    m.south(-3.2, -0.16, -1.71, 26.8, 2.07, ZINC)
    m.south(-3.2, -0.16, 5.36, 26.8, 0.41, NAVY)
    m.south(-2.74, -0.13, 0.21, 17.63, 3.07, FRAME)
    m.south(-2.59, -0.18, 0.34, 17.33, 2.78, "74909f")
    for x, paint in ((-1.85, "e3dfce"), (3.99, "ac4a3e"), (9.83, "375c73")):
        display_car(m, x, paint)
    for i in range(7):
        m.south(-2.74 + i * 2.91, -0.42, 0.22, 0.17, 3.07, FRAME)
    m.sign("STUTZENBERGER", -1.84, -0.23, 3.76, 15.75, 1.04, NAVY)
    for x in (0.73, 1.27):
        m.south(x, -0.23, 4.92, 0.19, 0.19, NAVY)
    m.shutter(17.39, -0.18, 4.62, 4.02, NAVY)
    m.west(-3.32, 0, -1.71, 14.67, 7.48, "c4cfd2")
    m.west(-3.39, 0, 5.36, 14.67, 0.41, NAVY)
    for y in (0.52, 4.11, 7.7, 11.29):
        m.west(-3.4, y, 0.34, 2.94, 3.11, FRAME)
        m.west(-3.46, y + 0.12, 0.5, 2.7, 2.79, "63808f")
    # The service yard climbs almost two metres to the north.
    m.west(-0.09, 14.7, -1.71, 49.51, 7.48, "bfc9c6")
    m.west(-0.15, 14.7, 5.36, 49.51, 0.41, NAVY)
    for i in range(7):
        y = 16.09 + i * 6.82
        sill = min(1.86, 0.3 + i * 0.38)
        m.west(-0.18, y, sill, 4.46, 5.05 - sill, FRAME)
        m.west(-0.24, y + 0.19, sill, 4.08, 4.86 - sill, "82949b")
        for z in (2.99, 3.74, 4.49):
            m.west(-0.31, y + 0.26, z, 3.94, 0.19, NAVY)
    return m


@cache
def petrol_shop():
    m = Works((742.82, -1743.85), (757.52, -1744.63), 15.67)
    m.south(0, -0.07, -0.26, 14.72, 4.02, CREAM)
    m.south(0, -0.14, 3.13, 14.72, 0.64, YELLOW)
    m.south(0, -0.19, 3.04, 14.72, 0.19, RED)
    m.ribbon(0.73, -0.14, 0.56, 8.19, 1.98, 5)
    m.ribbon(9.46, -0.14, 0, 2.64, 2.54, 2)
    m.south(12.61, -0.14, 0.47, 1.54, 2.08, RED)
    for i in range(3):
        m.south(12.83, -0.2, 1.14 + i * 0.41, 1.09, 0.16, CREAM)
    m.west(-0.08, 0, -0.37, 8.16, 4.14, "d2d7cf")
    m.west(-0.14, 0, 3.13, 8.16, 0.64, "d69931")
    m.west(-0.19, 0, 3.04, 8.16, 0.19, RED)
    m.west(-0.15, 0.72, 0.91, 6.98, 1.72, FRAME)
    for i in range(4):
        m.west(-0.21, 0.86 + 1.71 * i, 1.03, 1.56, 1.43, "5e7684")
    return m


def dispenser(m, x, y):
    m.block(x - 1.05, y - 0.5, -0.2, 2.1, 1, 0.37, ZINC, ZINC, CREAM)
    m.block(x - 0.71, y - 0.3, 0.17, 1.42, 0.6, 1.9, ZINC, CREAM, YELLOW)
    m.south(x - 0.71, y - 0.36, 0.17, 1.42, 0.65, YELLOW)
    m.south(x - 0.57, y - 0.37, 1.28, 1.14, 0.54, FRAME)
    m.south(x - 0.42, y - 0.44, 1.49, 0.84, 0.22, "b9daca")
    for side in (-1, 1):
        u = x + 0.63 * side
        v = x + 0.91 * side
        m.line([(u, 1.33), (v, 1.1), (v, 0.44), (u, 0.32)], y - 0.42, 0.08, FRAME)
        m.south(u - 0.05, y - 0.48, 1.2, 0.1, 0.38, RED)


@cache
def forecourt():
    """Open the four walls of the LoD2 canopy, retaining its roof plane."""
    m = Works((749.04, -1736.01), (765.02, -1736.87), 16.08)
    roof = 21.411 - 16.08
    m.face(
        [(0, 0, roof), (16, 0, roof), (16.12, 20.02, roof), (0.1, 20.05, roof)],
        "e6e5dc",
        shadow=True,
    )
    m.south(0, 0, roof - 0.97, 16, 0.97, YELLOW)
    m.south(0, -0.06, roof - 1.06, 16, 0.24, RED)
    m.west(0, 0, roof - 0.97, 20.05, 0.97, "dca537")
    m.west(-0.06, 0, roof - 1.06, 20.05, 0.24, RED)
    m.sign("SHELL", 10.23, -0.08, roof - 0.68, 4.41, 0.58, RED)
    for x in (2.31, 8, 13.69):
        m.top(x, 0.15, x + 0.11, 19.9, roof + 0.08, "c5c6bf")
    # OSM service ways 365550083 and 365550084 cross the roof east–west
    # near y=6 and y=12. Keep columns and islands between their kerbs.
    for x in (2.4, 11.67):
        for y in (2.65, 9.0):
            dispenser(m, x, y)
        for y in (2.65, 15.6):
            m.block(
                x + 1.38, y - 0.21, -0.23, 0.42, 0.42, roof + 0.22, FRAME, ZINC, ZINC
            )
    return m
