"""Cafés and restaurant elevations facing the smaller courtyards."""

import math
from functools import cache

from inn_fronts import (
    BRASS,
    CREAM,
    GLASS,
    IRON,
    WOOD,
    awning,
    casement,
    door,
    flowers,
    oval,
    panel,
    parasol,
    together,
    wall,
)

MERLOT = "8b373a"


def bistro(m, x, y, z, tones):
    """A two-seat café table. Keep the centre line free for the parasol."""
    for dx in (-0.77, 0.77):
        u = x + dx
        m.block(u - 0.23, y - 0.22, z + 0.41, 0.46, 0.44, 0.07, WOOD, WOOD, "b57543")
        for side in (-0.17, 0.17):
            m.west(u + side, y - 0.18, z - 0.11, 0.36, 0.52, IRON)
        m.west(u + math.copysign(0.22, dx), y - 0.22, z + 0.48, 0.44, 0.46, WOOD)
    m.block(x - 0.49, y - 0.37, z + 0.71, 0.98, 0.74, 0.07, "82543a", WOOD, "c6864a")
    for dx in (-0.25, 0.25):
        m.top(x + dx - 0.12, y - 0.12, x + dx + 0.12, y + 0.12, z + 0.8, CREAM)
    parasol(m, x, y, z, 1.24, tones)


def link_roof():
    """The central roof steps up above the entrance in DOP20 and nDOM1."""
    m = wall((98.94, -342.74), (114.76, -342.74), 10.876)
    m.block(0, 0, 11.29, 15.82, 9.85, 2.34, "d7cdb5", "f9f2de", "9f9680")
    for x, y, width, length in (
        (0, 0, 15.82, 0.21),
        (0, 0.21, 0.21, 9.64),
        (15.61, 0.21, 0.21, 9.64),
    ):
        m.block(x, y, 13.63, width, length, 0.16, "c4c1b4", "c4c1b4", "f9f2de")
    # A bright 3 m rectangle projects about 0.9 m above the high section.
    m.block(4.52, 3.42, 13.63, 2.9, 3.14, 0.86, "807972", "99948a", "deddd1")
    for x in (4.72, 6.05):
        m.top(x, 3.64, x + 1.16, 6.34, 14.51, "bfc8ca")
    # Follow the retained LoD2 slope over the pale southern section.
    for i in range(8):
        x = i * 1.98
        tone = ("c6c8c3", "c8cbc5")[i % 2] if i else "b2afa6"
        m.face(
            [
                (x, -12, 9.24),
                (x + 1.98, -12, 9.24),
                (x + 1.98, 0, 11.52),
                (x, 0, 11.52),
            ],
            tone,
        )
        m.bar((x, -12, 9.29), (x, 0, 11.57), 0.029, "a9b0ad")
    m.bar((15.82, -12, 9.29), (15.82, 0, 11.57), 0.069, "939c9c")
    m.block(9.03, -1.92, 11.18, 2.66, 1.94, 1.51, "8e887c", "cdc5ae", "eeeada")
    for z in (11.54, 11.78, 12.02, 12.26):
        m.south(9.22, -1.94, z, 2.28, 0.11, "858075")
    return m


@cache
def lieblings_cafe():
    """Public vestibule on Pfarrer-Lohr-Straße and the opposite garden terrace."""
    green = "517752"
    lime = "a6bf6c"
    porcelain = "f9f2de"
    # LoD2 gives the 5.46 m entrance and the 10 m garden projection as
    # separate solids. Keep both surfaces and dress the public link only.
    entry = wall((96.78, -341.16), (96.79, -346.62), 11.23)
    entry.south(0, -0.02, 0, 5.46, 3.43, porcelain)
    entry.south(0.06, -0.04, 0.27, 5.34, 2.65, green)
    door(entry, 2.73, 0.24, 2.16, 2.54, IRON)
    for x in (0.18, 3.91):
        entry.south(x, -0.08, 0.36, 1.37, 2.38, GLASS)
        entry.south(x, -0.10, 0.36, 1.37, 1.37, "7a9fa0")
    entry.block(-0.02, -0.32, 2.94, 5.5, 0.35, 0.5, green, lime, porcelain)
    # A small layer-cake poster inside the sidelight beside the doorway.
    entry.south(0.28, -0.12, 0.89, 1.16, 1.43, green)
    for i, colour in enumerate((BRASS, CREAM, MERLOT, CREAM, BRASS, CREAM)):
        entry.south(0.45, -0.14, 1.24 + i * 0.1, 0.82, 0.1, colour)
    oval(entry, 1, 1.93, 0.13, 0.13, 0.15, "e36752")
    entry.south(0.35, -0.15, 1.13, 1.02, 0.11, CREAM)
    for x in (0.16, 4.68):
        entry.block(x, -0.88, -0.14, 0.62, 0.61, 0.92, IRON, "82695a", green)
        entry.block(x - 0.07, -0.93, 0.78, 0.76, 0.74, 0.41, green, green, lime)
    link = wall((98.98, -341.16), (98.99, -346.62), 10.876)
    panel(link, [(0, 3.78), (5.46, 3.78), (5.46, 10.68), (0, 11.72)], 0.02, porcelain)
    for z in (4.39, 7.59):
        for x in (0.11, 1.89, 3.67):
            link.south(x, -0.05, z, 1.68, 2.42, IRON)
            link.south(x + 0.06, -0.07, z + 0.06, 1.56, 2.3, "698c94")
            link.south(x + 0.06, -0.09, z + 0.06, 1.56, 0.6, "93adb1")
        link.south(0, -0.12, z - 0.29, 5.46, 0.22, lime)
    # Tables on the east side of the central wing sit between its roof
    # edge and the pale garden path. Keep the chairs west of that path.
    garden = wall((117.77, -348.79), (117.76, -338.8), 11.094)
    garden.block(3.2, -2.22, 0.08, 6.72, 2.24, 0.43, "988a74", "b6a48b", "dac9ac")
    for x in (4.65, 8.29):
        bistro(garden, x, -1.69, 0.51, ("c4d28c", CREAM, green))
    return together(entry, link, link_roof(), garden)


@cache
def swagat():
    """Just the south wing of the block shared with the bank."""
    m = wall((-3.45, 191.71), (11.22, 197.17), 7.609)
    m.south(0, -0.02, 0, 15.65, 7.69, "fae1aa")
    m.south(0, -0.04, 0, 15.65, 1.32, "b76740")
    for i, x in enumerate((1.59, 4.71, 7.83, 10.95, 14.07)):
        if i != 2:
            casement(m, x, 1.41, 2.26, 2.1, frame=MERLOT)
            casement(m, x, 4.97, 1.44, 1.76, shutters=MERLOT)
        if i != 4:
            m.south(x + 1.49, -0.08, 0, 0.14, 3.82, MERLOT)
    door(m, 7.83, 0.71, 1.98, 2.73, MERLOT)
    # A steaming copper bowl over the central opening.
    oval(m, 7.83, 5.85, 1.36, 1.26, 0.1, MERLOT)
    panel(m, [(6.92, 5.91), (7.36, 5.21), (8.3, 5.21), (8.74, 5.91)], 0.14, "ed9950")
    m.south(6.78, -0.16, 5.83, 2.1, 0.15, CREAM)
    for x in (7.35, 7.76, 8.17):
        m.bar((x, -0.19, 6.14), (x + 0.16, -0.19, 6.6), 0.066, BRASS)
    cloth = (("d8943b", "b45b35"), ("f3bd55", "e7913e"))
    awning(m, 7.83, 15.18, 3.69, 1.08, 21, cloth)
    # Leave the east end of the apron clear for the produce stall and
    # its crates in the Saturday market scene.
    for x, ground in ((1.05, 0.13), (4.10, 0.21)):
        bistro(m, x, -4.06, ground, ("fee2ac", CREAM, MERLOT))
    return m


@cache
def kaffeehaus():
    """Baker's side of the square. A pretzel hangs above the bread window."""
    m = wall((92.38, 75.11), (93.75, 60.34), 6.558)
    m.south(0, -0.025, 0, 14.83, 8.5, "efcd9f")
    m.south(0, -0.04, 0, 14.83, 3.09, MERLOT)
    for i, x in enumerate((1.42, 4.41, 7.4, 10.39, 13.38)):
        if i:
            casement(m, x, 3.89, 1.29, 1.47, shutters=MERLOT)
        casement(m, x, 6.24, 1.19, 1.43)
    casement(m, 2.22, 0.82, 3.52, 1.77)
    door(m, 5.09, 0.26, 1.66, 2.42)
    casement(m, 7.98, 0.82, 3.26, 1.77)
    for x in (10.91, 13.49):
        casement(m, x, 0.98, 1.53, 1.58)
    for i in range(5):
        oval(m, 0.96 + 0.62 * i, 1.19, 0.27, 0.16, 0.19, ("d68d40", BRASS)[i % 2])
    awning(m, 5.07, 9.79, 2.82, 0.88, 15, (("f6ead0", "cfab77"),))
    oval(m, 1.47, 4.71, 1.26, 1.05, 0.14, MERLOT)
    for x in (1.01, 1.93):
        oval(m, x, 4.81, 0.52, 0.44, 0.17, BRASS)
        oval(m, x, 4.81, 0.28, 0.23, 0.19, MERLOT)
        end = 2.94 - x
        m.bar((x, -0.21, 4.37), (end, -0.21, 4.99), 0.1, BRASS)
    m.south(0.83, -0.23, 4.24, 1.28, 0.18, BRASS)
    bistro(m, 2.28, -2.57, 0.24, ("b74b4b", "d47257", MERLOT))
    return m


@cache
def dolce_vita():
    """The west wall and the angled return of the tall hipped building."""
    pine = "376956"
    m = wall((59.41, 72.37), (60.47, 56.66), 6.159)
    panel(m, [(0, 0), (15.75, 0), (15.75, 9.84), (0, 10.19)], 0.02, "ecce9f")
    for i in range(5):
        x = 1.56 + i * 3.15
        for z in (4.11, 7.16):
            casement(m, x, z, 1.36, 1.61, shutters=pine)
        casement(m, x, 1.03, 1.95, 1.73, frame=WOOD)
        flowers(m, x, 0.77, 1.79)
    awning(m, 12.59, 5.84, 2.97, 0.99, 11, (("c45c49", MERLOT), ("faf1d1", "cbaf89")))
    corner = wall((60.47, 56.66), (63.27, 52.96), 6.159)
    panel(corner, [(0, 0), (4.64, 0), (4.64, 11.89), (0, 9.84)], 0.02, "f6dcb1")
    door(corner, 2.32, 0.17, 1.89, 2.56)
    for x in (1.17, 3.47):
        casement(corner, x, 7.16, 1.19, 1.61)
        flowers(corner, x, 6.87, 1.32)
    corner.block(0.9, -0.83, 2.87, 2.84, 0.84, 0.19, WOOD, MERLOT, "b25d47")
    # A fork twirling strands of pasta.
    oval(corner, 2.32, 4.94, 1.28, 1.42, 0.13, pine)
    corner.south(2.23, -0.17, 4.97, 0.18, 1.11, CREAM)
    corner.south(1.95, -0.17, 4.96, 0.74, 0.16, CREAM)
    for x in (1.95, 2.26, 2.57):
        corner.south(x, -0.17, 4.46, 0.12, 0.54, CREAM)
    for i in range(3):
        oval(corner, 2.32, 4.37 + 0.2 * i, 0.84 - 0.08 * i, 0.14, 0.21, BRASS)
    oval(corner, 2.32, 4.03, 0.86, 0.12, 0.19, CREAM)
    oval(corner, 2.87, 4.29, 0.2, 0.18, 0.25, "ee563e")
    return together(m, corner)


@cache
def heimat_terrace():
    """The low link between the two steep roofs at Bärenweiler."""
    m = wall((-1039.847, -1321.489), (-1031.92, -1318.02), 16.619)
    sage = "507866"
    floor = 1.27
    m.south(0, -0.025, 0, 8.65, 4.18, "efe2c6")
    for x in (1.51, 7.14):
        casement(m, x, 1.56, 2.52, 2.07, frame=sage)
    door(m, 4.33, floor, 1.81, 2.44, sage)
    m.block(0.08, -0.71, 3.76, 8.49, 0.75, 0.24, WOOD, sage, "67877a")
    m.block(0.12, -6.48, 0.21, 8.38, 6.5, floor - 0.21, "a99576", "8b7b68", "d0b894")
    for i in range(3):
        m.block(
            3.35,
            -7.53 + 0.35 * i,
            0.29,
            1.95,
            0.36,
            0.46 + 0.17 * i,
            "977e67",
            "947e66",
            "cba982",
        )
    for x in (1.82, 6.85):
        bistro(m, x, -3.58, floor, ("f7dda7", CREAM, "ce956d"))
        for dx in (-1.14, 1.14):
            m.block(
                x + dx - 0.23, -6.31, floor, 0.46, 0.46, 0.63, WOOD, "ac6847", "82503b"
            )
            for dz, radius, tint in ((0.62, 0.36, "507148"), (0.95, 0.27, "809446")):
                m.block(
                    x + dx - radius,
                    -6.09 - radius,
                    floor + dz,
                    2 * radius,
                    2 * radius,
                    0.37,
                    "466c45",
                    tint,
                    "849f53",
                )
        for dz in (0.41, 0.94):
            m.bar(
                (x - 1.14, -6.07, floor + dz),
                (x + 1.14, -6.07, floor + dz),
                0.046,
                IRON,
            )
    return m


@cache
def heimat_roof():
    """The regular dormer run along the courtyard-facing slope."""
    m = wall((-1023.93, -1328.0), (-986.92, -1311.67), 15.663)
    for i in range(9):
        x = 4.36 + i * 3.59
        m.south(x - 0.73, 0.53, 9.13, 1.46, 2.29, "ddcbb0")
        m.south(x - 0.53, 0.49, 9.52, 1.06, 1.43, CREAM)
        m.south(x - 0.44, 0.46, 9.61, 0.88, 1.24, GLASS)
        m.south(x - 0.05, 0.42, 9.58, 0.1, 1.31, CREAM)
        m.face(
            [(x - 0.73, 0.53, 9.13), (x - 0.73, 3.37, 12.29), (x - 0.73, 0.53, 11.42)],
            "bfa78b",
        )
        m.face(
            [
                (x - 0.88, 0.33, 11.36),
                (x + 0.88, 0.33, 11.36),
                (x + 0.88, 3.37, 12.29),
                (x - 0.88, 3.37, 12.29),
            ],
            "6b625b",
            shadow=True,
        )
    gable = wall((-1027.676, -1319.512), (-1023.93, -1328.0), 15.663)
    for x in (-4.65, -1.55, 1.55, 4.65):
        casement(gable, x, 9.46, 1.18, 1.55, shutters="567364")
    for x in (-1.55, 1.55):
        casement(gable, x, 12.62, 1.1, 1.42)
    oval(gable, 0, 15.91, 0.51, 0.51, 0.07, CREAM)
    oval(gable, 0, 15.91, 0.36, 0.36, 0.09, GLASS)
    return together(m, gable)
