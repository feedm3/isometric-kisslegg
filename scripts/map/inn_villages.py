"""The pizzeria and skittle alley in Zaisenhofen and the Oberriedgarten inn."""

import math
from functools import cache

from inn_fronts import (
    BRASS,
    CREAM,
    IRON,
    WOOD,
    awning,
    casement,
    door,
    flowers,
    oval,
    panel,
    parasol,
    table,
    together,
    wall,
)


def pizza(m, x, z):
    """A round pie with a slice ready to go."""
    oval(m, x, z, 1.29, 1.29, 0.1, "762e26")
    for radius, depth, colour in (
        (1.11, 0.15, "e3ac56"),
        (0.98, 0.18, "c4432d"),
        (0.89, 0.21, "ffde7f"),
    ):
        oval(m, x, z, radius, radius, depth, colour)
    for i in range(1, 8):
        a = i * math.pi / 4
        oval(
            m,
            x + 0.61 * math.cos(a),
            z + 0.61 * math.sin(a),
            0.16,
            0.16,
            0.24,
            "c8462e",
        )
    panel(m, [(x, z), (x + 1.1, z - 0.46), (x + 1.1, z + 0.46)], 0.26, "762e26")
    panel(
        m, [(x + 0.25, z), (x + 1.24, z - 0.38), (x + 1.24, z + 0.38)], 0.29, "ffdc73"
    )
    oval(m, x + 0.95, z, 0.14, 0.14, 0.31, "c8462e")


@cache
def salvatore():
    # This is the eastern hall at 7/1. Keep the runner's line from
    # (943, -1579.8) to the Punto and the three existing parasols free.
    m = wall((936.6, -1576.34), (947.53, -1580.53), 12.608)
    green = "30634a"
    m.south(0, -0.024, 0, 11.71, 6.7, "e8c096")
    m.south(0, -0.04, 0, 11.71, 1.06, "915341")
    for x in (1.66, 4.3, 10.02):
        casement(m, x, 0.91, 2.25, 1.89, frame=green)
        casement(m, x, 4.12, 1.37, 1.18, frame=WOOD)
    door(m, 7.21, 0.22, 2.18, 2.56, green)
    pizza(m, 7.21, 4.28)
    for x in (5.9, 8.53):
        m.block(x - 0.13, -0.29, 2.06, 0.26, 0.29, 0.38, "cf8440", "ffd278", IRON)
    # The low canvas is restricted to the windows. The separate clay
    # overhang is high above the loading point, at the surveyed roof edge.
    cloth = (("428766", green), ("fcf2d9", "e3bd93"), ("d85b42", "a5362b"))
    awning(m, 2.89, 5.39, 2.91, 1.21, 9, cloth)
    awning(m, 10.07, 2.66, 2.91, 1.21, 6, cloth)
    m.face(
        [(0, -1.04, 6.35), (11.71, -1.04, 6.35), (11.71, 0.1, 6.74), (0, 0.1, 6.74)],
        "b56843",
        tile=True,
    )
    m.south(0, -1.04, 6.17, 11.71, 0.18, WOOD)
    # The pitched hall shares this wall up to z=18.35. Only the exposed
    # band beneath the pizzeria roof is visible above it.
    side = wall((938.12, -1572.31), (936.6, -1576.34), 12.608)
    side.south(0, -0.025, 5.75, 4.31, 0.95, "d6af87")
    return together(m, side)


def pins(m):
    oval(m, 2.2, 3.94, 1.47, 1.11, 0.16, "2f5368")
    for x, z in ((1.48, 3.39), (2.92, 3.39), (2.2, 3.6)):
        panel(
            m,
            [
                (x - 0.19, z),
                (x + 0.19, z),
                (x + 0.24, z + 0.4),
                (x + 0.09, z + 0.93),
                (x - 0.09, z + 0.93),
                (x - 0.24, z + 0.4),
            ],
            0.2,
            CREAM,
        )
        oval(m, x, z + 1, 0.13, 0.16, 0.22, CREAM)
        m.south(x - 0.15, -0.24, z + 0.71, 0.3, 0.13, "e05645")
    oval(m, 2.11, 3.47, 0.39, 0.39, 0.26, "d34833")
    oval(m, 1.99, 3.6, 0.11, 0.08, 0.28, "fc9f72")


@cache
def kegelstueble():
    # The tall entrance projects from the west end of the lower dining room.
    # The long lane building continues east beside the industrial hall.
    m = wall((945.97, -1696.23), (950.37, -1696.27), 13.675)
    m.south(0, -0.025, 0, 4.4, 5.31, "e7d4a9")
    for x in (0.22, 4.03):
        m.south(x, -0.055, 0.12, 0.15, 5.14, WOOD)
    door(m, 2.2, 0.21, 1.91, 2.34)
    m.block(0.79, -0.84, 2.65, 2.82, 0.88, 0.18, WOOD, WOOD, "b56b4a")
    pins(m)
    west = wall((946, -1691.52), (945.97, -1696.23), 13.675)
    panel(west, [(0, 0), (4.71, 0), (4.71, 5.32), (0, 3.41)], 0.02, "d2b88e")
    casement(west, 2.39, 1.1, 2.97, 1.61, frame=WOOD)
    wing = wall((950.34, -1700.17), (965.1, -1700.42), 13.675)
    wing.south(0, -0.02, 0, 14.76, 3.38, "f3dfb2")
    wing.south(0, -0.04, 0, 14.76, 1.09, "a36b4c")
    wing.south(0, -0.19, 3.09, 14.76, 0.24, WOOD)
    for i in range(5):
        x = 1.49 + 2.94 * i
        casement(wing, x, 1.18, 1.48, 1.57, shutters="3e7762")
        flowers(wing, x, 0.92, 1.51)
        wing.south(x - 1.46, -0.07, 0, 0.13, 3.09, WOOD)
    side = wall((950.37, -1696.27), (950.34, -1700.17), 13.675)
    panel(side, [(0, 0), (3.9, 0), (3.9, 3.39), (0, 4.97)], 0.025, "d2b88e")
    casement(side, 1.93, 1.18, 1.49, 1.57, shutters="3e7762")
    flowers(side, 1.93, 0.92, 1.51)
    return together(m, west, side, wing)


def veranda(m):
    """Covered seating on the strip south of the gable, then one open table."""
    floor = 0.43
    # Leave the service road clear at the west corner and the aisle between
    # the steps and the entrance unobstructed.
    m.block(0.23, -3.48, -0.35, 12.97, 3.5, floor + 0.35, "8c785f", "907e6b", "c4ae88")
    for x in (1.91, 5.22, 11.77):
        table(m, x, -1.96, floor)
        m.top(x - 0.24, -2.3, x + 0.24, -1.62, floor + 0.79, "a04338")
        for dx in (-0.5, 0.5):
            m.top(x + dx - 0.14, -2.1, x + dx + 0.14, -1.82, floor + 0.81, CREAM)
    parasol(m, 11.77, -3.01, floor, 1.31, ("f7ebd8", CREAM, "d8b484"))
    for x in (0.51, 3.83, 7.15, 10.47):
        m.bar((x, -3.31, floor), (x, -3.31, 3.28), 0.09, WOOD)
        m.bar((x, -3.31, 3.32), (x, 0, 4.02), 0.08, WOOD)
    for i in range(6):
        a = 0.51 + 1.66 * i
        b = a + 1.66
        m.face(
            [(a, -3.31, 3.28), (b, -3.31, 3.28), (b, 0, 3.98), (a, 0, 3.98)],
            ("87a4a8", "a5bcbb")[i % 2],
            shadow=True,
        )
    m.south(0.43, -3.36, 3.07, 10.12, 0.21, WOOD)
    m.top(0.43, -3.36, 10.55, -3.31, 3.28, WOOD)
    for x in (1.92, 5.24):
        m.block(x - 1.29, -3.48, floor, 2.58, 0.32, 0.54, "995635", "78462c", "4f7146")
        for i in range(9):
            m.south(
                x - 1.26 + 0.28 * i,
                -3.41,
                0.97,
                0.23,
                0.17,
                ("c93941", "efc764", "f58c68")[i % 3],
            )
    m.block(7.5, -4.26, -0.33, 2.01, 0.39, 0.45, "99816b", "8c7865", "bfa78a")
    m.block(7.5, -3.87, -0.33, 2.01, 0.39, 0.6, "99816b", "8c7865", "bfa78a")


@cache
def burgermoos():
    m = wall((-2258.79, -495.15), (-2244.71, -501.13), 24.297)
    m.south(0, -0.02, 0, 15.3, 6.92, "ece0bc")
    panel(m, [(0, 6.92), (15.3, 6.92), (7.61, 13.2)], 0.02, "895037")
    for i in range(1, 25):
        x = 0.61 * i
        m.south(x, -0.04, 6.92, 0.08, 0.81 * min(x, 15.3 - x), "673e2f")
    for x in (1.74, 4.74, 7.72, 10.69, 13.58):
        casement(m, x, 4.69, 1.39, 1.6, shutters="38685a")
        flowers(m, x, 4.41)
    for x in (1.91, 5.22, 11.77, 14.01):
        casement(m, x, 1.37, 1.57, 1.61, frame=WOOD)
    door(m, 8.53, 0.46, 1.92, 2.42)
    for x in (5.26, 10.04):
        casement(m, x, 7.69, 1.23, 1.46)
    # A horseshoe above the veranda for this stop on the riding trail.
    oval(m, 7.61, 8.64, 1.01, 1.15, 0.09, "4c342e")
    for dx in (-0.62, 0.62):
        m.south(7.47 + dx, -0.12, 8.44, 0.28, 0.83, BRASS)
    oval(m, 7.61, 8.46, 0.76, 0.68, 0.12, BRASS)
    oval(m, 7.61, 8.54, 0.49, 0.49, 0.15, "4c342e")
    m.south(7.13, -0.17, 8.56, 0.96, 0.62, "4c342e")
    for x in (6.99, 8.23):
        m.south(x - 0.2, -0.2, 9.18, 0.4, 0.14, BRASS)
        for z in (8.47, 8.83):
            oval(m, x, z, 0.058, 0.058, 0.2, "4c342e")
    veranda(m)
    return m
