"""Stützenberger service hall and the filling station across the road."""

from functools import cache
from itertools import pairwise

from industry_models import CREAM, FRAME, ZINC, Works

RED = "b73e32"
YELLOW = "f1ba40"


def roof_light(m):
    """The short barrel light between the two rear arrays in the aerial."""
    m.block(11.98, 0.71, 5.84, 3.12, 8.1, 0.17, ZINC, ZINC, "dce0db")
    crown = ((12.1, 6), (12.52, 6.42), (13.54, 6.62), (14.56, 6.42), (14.98, 6))
    m.face([(x, 0.84, z) for x, z in crown], "d5dddd")
    for (a, b), tint in zip(pairwise(crown), ("a8b8bf", "cad7da", "e6ebe7", "bac9ce")):
        m.face(
            [(x, y, z) for (x, z), y in ((a, 0.84), (a, 8.68), (b, 8.68), (b, 0.84))],
            tint,
        )


@cache
def dealership():
    m = Works((651.199, -1812.145), (674.77, -1810.94), 18.39)
    # Keep the three surveyed fields and the eight banks in vehicle_yard.py.
    # Fill the gaps at the west step and between the existing banks.
    for x, y, right, back in (
        (0.17, 11.1, 5.38, 12.92),
        (17.53, 23.94, 22.94, 25.23),
        (7.24, 37.82, 12.51, 40.94),
    ):
        m.field(x, y, right, back, 24.234 - 18.39)
    m.field(-2.31, 0.74, -0.19, 8.44, 24.185 - 18.39)
    m.field(-1.39, 11.1, -0.19, 13.42, 24.185 - 18.39)
    roof_light(m)

    # The operator's aerial faces southwest from the roundabout. The
    # showroom and its cantilever are on the north end beside service
    # way 1285259274. Survey canopy 1034069314 carries the PV bank there.
    # South and west are the backs of the premises. Neither the east
    # workshop doors nor the dealership name is on either of these walls.
    m.cladding(-3.2, -0.09, -0.38, 26.8, 6.14, "edeee9")
    m.south(-3.2, -0.16, -1.71, 26.8, 2.07, ZINC)
    m.south(-3.2, -0.16, 5.55, 26.8, 0.21, ZINC)
    for x in (-2.32, 4.12, 10.56, 17):
        m.ribbon(x, -0.15, 2.74, 5.62, 1.49, 3)
    # The western bank rises almost two metres above the southern yard.
    for x, y, length in ((-3.32, 0, 14.67), (-0.09, 14.7, 49.51)):
        m.cladding(x, y, -1.71, length, 7.47, "ced9db", west=True)
        m.west(x - 0.07, y, 5.55, length, 0.21, FRAME)
    for i in range(7):
        y = 16.09 + i * 6.82
        m.west(-0.18, y, 3.42, 4.46, 1.35, FRAME)
        for j in range(3):
            m.west(-0.24, y + 0.12 + j * 1.44, 3.54, 1.33, 1.11, "71909b")
    return m


@cache
def petrol_shop():
    m = Works((742.82, -1743.85), (757.52, -1744.63), 15.67)
    m.south(0, -0.07, -0.26, 14.72, 4.02, CREAM)
    m.south(0, -0.14, 3.13, 14.72, 0.64, YELLOW)
    m.south(0, -0.19, 3.04, 14.72, 0.19, RED)
    # The forecourt is north of the shop. The pump lanes do not locate
    # a shop entrance, particularly on the opposite wall.
    for x in (1.43, 8.52):
        m.ribbon(x, -0.14, 1.48, 4.77, 1.16, 3)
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
