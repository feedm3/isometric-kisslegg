"""Cafés and restaurant elevations facing the smaller courtyards."""

from functools import cache

from inn_fronts import (
    CREAM,
    GLASS,
    IRON,
    WOOD,
    bistro,
    casement,
    door,
    doorway,
    flowers,
    oval,
    panel,
    parasol,
    steps,
    table,
    together,
    wall,
)

MERLOT = "8b373a"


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
    porcelain = "f9f2de"
    # LoD2 gives the 5.46 m entrance and the 10 m garden projection as
    # separate solids. Keep both surfaces and dress the public link only.
    entry = wall((96.78, -341.16), (96.79, -346.62), 11.23)
    entry.south(0, -0.02, 0, 5.46, 3.43, porcelain)
    entry.south(0.06, -0.04, 0.27, 5.34, 2.65, "878988")
    door(entry, 2.73, 0.24, 2.16, 2.54, "bfc2bd", glazed=True)
    for x in (0.18, 3.91):
        entry.south(x, -0.08, 0.36, 1.37, 2.38, GLASS)
        entry.south(x, -0.10, 0.36, 1.37, 1.37, "7a9fa0")
    entry.block(-0.02, -0.32, 2.94, 5.5, 0.35, 0.5, "a8a69e", "dddcd4", porcelain)
    entry.block(0.16, -0.88, -0.14, 0.62, 0.61, 0.92, IRON, "827d71", green)
    entry.block(0.09, -0.93, 0.78, 0.76, 0.74, 0.41, green, green, "97ac70")
    link = wall((98.98, -341.16), (98.99, -346.62), 10.876)
    panel(link, [(0, 3.78), (5.46, 3.78), (5.46, 10.68), (0, 11.72)], 0.02, porcelain)
    for z in (4.39, 7.59):
        for x in (0.11, 1.89, 3.67):
            link.south(x, -0.05, z, 1.68, 2.42, IRON)
            link.south(x + 0.06, -0.07, z + 0.06, 1.56, 2.3, "698c94")
            link.south(x + 0.06, -0.09, z + 0.06, 1.56, 0.6, "93adb1")
        link.south(0, -0.12, z - 0.29, 5.46, 0.22, "b9b8ad")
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
        casement(m, x, 1.41, 2.26, 2.1, frame=MERLOT)
        casement(m, x, 4.97, 1.44, 1.76, shutters=MERLOT)
        if i != 4:
            m.south(x + 1.49, -0.08, 0, 0.14, 3.82, MERLOT)
    # Leave the east end of the apron clear for the produce stall and
    # its crates in the Saturday market scene.
    for x, ground in ((1.05, 0.13), (4.10, 0.21)):
        bistro(m, x, -4.06, ground, ("fee2ac", CREAM, MERLOT))
    return m


@cache
def strang_bakery():
    """The bakery has its own coral-coloured gable west of the coffee house."""
    m = wall((92.38, 75.11), (93.75, 60.34), 6.558)
    m.south(0, -0.025, 0, 14.83, 8.5, "d88b79")
    m.south(0, -0.04, 0, 14.83, 0.72, "bba688")
    # Match the three upper lights visible in the municipal photograph
    # to the operator's older view of the entire west wall.
    for x in (1.93, 3.78, 5.76, 8.38, 10.37, 12.98):
        casement(m, x, 3.65, 1.17, 1.36)
        casement(m, x, 6.24, 1.19, 1.43)
    for x in (8.38, 10.37, 12.98):
        casement(m, x, 1.09, 1.2, 1.51)
    casement(m, 2.77, 1.03, 1.47, 1.43, frame=WOOD)
    m.block(1.91, -0.27, 0.95, 1.72, 0.24, 0.095, WOOD, WOOD, "9e795c")
    # A single white door with a small arched light on the courtyard side.
    doorway(m, 5.76, 0.3, 1.09, 2.16, "c4c1b6")
    m.south(5.31, -0.09, 0.37, 0.9, 2.01, "f6f1e7")
    oval(m, 5.76, 1.78, 0.25, 0.25, 0.10, GLASS)
    m.south(5.51, -0.10, 1.26, 0.5, 0.52, GLASS)
    m.south(5.74, -0.12, 1.26, 0.04, 0.77, CREAM)
    for z in (1.48, 1.74):
        m.south(5.51, -0.12, z, 0.5, 0.04, CREAM)
    m.south(6.09, -0.13, 1.23, 0.058, 0.21, IRON)
    for x in (4.92, 6.60):
        m.block(x - 0.18, -0.72, 0.15, 0.36, 0.36, 0.43, WOOD, "a96844", "525a38")
        m.block(x - 0.27, -0.79, 0.58, 0.54, 0.54, 0.36, "476038", "638346", "d2bf56")
    for y in (-1.13, -2.97):
        table(m, 1.39, y, 0.21)
    parasol(m, 2.86, -2.01, 0.21, 1.55, ("f8de93", "ffe5a0", "ddb159"))
    street = wall((99.21, 75.65), (92.38, 75.11), 6.558)
    street.south(0, -0.024, 0, 6.85, 2.73, "cab599")
    street.south(0, -0.024, 2.73, 6.85, 5.8, "df907d")
    door(street, 3.43, 0.36, 1.46, 2.23, "957246", glazed=True)
    for x in (1.57, 5.29):
        casement(street, x, 0.78, 1.91, 1.71)
        for z in (3.58, 6.41):
            casement(street, x, z, 1.17, 1.39)
        flowers(street, x, 3.35)
    return together(m, street)


@cache
def kaffeehaus():
    """The adjoining cream house has its own entrance on Herrenstraße."""
    m = wall((106.55, 76.08), (99.99, 75.42), 6.914)
    m.south(0, -0.024, 0, 6.59, 8.73, "f3e5d1")
    m.south(0.23, -0.045, 0, 6.13, 2.64, "ba7748")
    door(m, 3.29, 0.13, 1.37, 2.28, "ba7748", glazed=True)
    for x in (1.42, 5.16):
        casement(m, x, 0.42, 2.04, 1.85)
    for x in (0.95, 3.29, 5.63):
        for z in (3.41, 6.28):
            casement(m, x, z, 0.98 if x == 3.29 else 1.11, 1.41)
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
    corner = wall((60.47, 56.66), (63.27, 52.96), 6.159)
    panel(corner, [(0, 0), (4.64, 0), (4.64, 11.89), (0, 9.84)], 0.02, "f6dcb1")
    casement(corner, 2.32, 1.03, 1.95, 1.73, frame=WOOD)
    for x in (1.17, 3.47):
        casement(corner, x, 7.16, 1.19, 1.61)
        flowers(corner, x, 6.87, 1.32)
    casement(corner, 2.32, 4.11, 1.36, 1.61, shutters=pine)
    street = wall((74.89, 73.83), (59.41, 72.37), 6.159)
    door(street, 7.77, 0.59, 1.82, 2.65)
    for x in (1.62, 4.38, 11.16, 13.92):
        casement(street, x, 1.31, 1.16, 1.57)
    return together(m, corner, street)


def striped_shutters(m, x, z):
    """Pairs of diagonally striped shutters on the Bärenweiler courtyard."""
    casement(m, x, z, 1.39, 1.46)
    for left in (x - 1.29, x + 0.79):
        m.south(left, -0.07, z, 0.5, 1.46, "e6ad58")
        for bottom in (z, z + 0.48, z + 0.96):
            panel(
                m,
                [
                    (left, bottom + 0.29),
                    (left + 0.5, bottom),
                    (left + 0.5, bottom + 0.18),
                    (left, bottom + 0.47),
                ],
                0.09,
                "503b33",
            )


def heimat_link():
    """Glazing, seating and a roof rail to the right of the west house."""
    m = wall((-1039.847, -1321.489), (-1031.92, -1318.02), 16.619)
    deck = 1.31
    steel = "747875"
    # The west house obscures part of the link. The photograph establishes
    # the height of the raised terrace but no particular door in the glass.
    m.block(0.09, -5.43, 0.31, 8.35, 5.45, deck - 0.31, "776657", "938475", "ccc1ac")
    m.south(0, -0.023, deck, 8.64, 4.18 - deck, "d8ccba")
    for x in (0.17, 3.01, 5.85):
        m.south(x, -0.052, deck, 2.58, 2.38, CREAM)
        for i in range(3):
            u = x + 0.07 + 0.84 * i
            m.south(u, -0.07, deck + 0.07, 0.76, 2.24, GLASS)
            m.south(u, -0.09, deck + 0.71, 0.76, 1.60, "77929a")
    # Closed light-coloured awning casing just below the dark roof edge.
    m.block(0.02, -0.22, 3.71, 8.59, 0.25, 0.14, steel, CREAM, "d7c8ae")
    m.south(0, -0.08, 3.86, 8.64, 0.32, "666461")
    silver = "bdc1bf"
    for z in (4.24, 5.09):
        m.bar((0.05, 0.07, z), (8.59, 0.07, z), 0.046, silver)
    for i in range(41):
        x = 0.05 + i * 0.2135
        width = 0.088 if i % 8 == 0 else 0.038
        m.south(x - width / 2, 0.07, 4.15, width, 0.95, silver)
    # A low rail follows the west edge of the deck beside the rising path.
    for z in (deck + 0.1, deck + 0.97):
        m.bar((0.18, -5.35, z), (0.18, -1.03, z), 0.041, steel)
    for i in range(19):
        y = -1.03 - 0.24 * i
        m.west(0.18, y - 0.028, deck, 0.056, 0.97, steel)
    for x in (1.86, 5.68):
        table(m, x, -2.82, deck)
    return m


@cache
def heimat_terrace():
    """The west house in the estate photograph, facing the fork in the path."""
    m = wall((-1062.05, -1332.46), (-1039.4, -1322.51), 16.619)
    m.south(0, -0.025, 0, 24.74, 8.04, "f6f1e4")
    m.south(0, -0.04, 0, 24.74, 1.11, "d3cdbf")
    for i in range(7):
        x = 2.11 + 3.42 * i
        striped_shutters(m, x, 5.64)
        if i != 3:
            striped_shutters(m, x, 2.69)
        if i > 3:
            casement(m, x, 0.26, 0.93, 0.61, frame="aaa28f")
    door(m, 12.37, 1.36, 1.52, 2.61, CREAM, glazed=True)
    # Only two narrow vertical lights interrupt the white leaves.
    for left in (11.65, 12.63):
        m.south(left, -0.12, 1.39, 0.46, 2.54, CREAM)
    m.south(11.62, -0.12, 1.39, 1.5, 0.74, CREAM)
    steps(m, 12.37, 1.36, 2.48, 8, 0.17)
    # A continuous shed dormer with six window pairs, unlike the nine
    # separately roofed dormers on the neighbouring house.
    m.south(2.21, 0.51, 8.58, 20.32, 1.87, "8c7d70")
    for i in range(6):
        for dx in (-0.68, 0.68):
            x = 3.84 + i * 3.41 + dx
            m.south(x - 0.59, 0.46, 8.96, 1.18, 1.14, CREAM)
            for u in (x - 0.50, x + 0.04):
                m.south(u, 0.42, 9.03, 0.46, 0.99, GLASS)
    m.face([(2.21, 0.51, 8.58), (2.21, 3.51, 12.02), (2.21, 0.51, 10.45)], "725e51")
    m.face(
        [
            (1.95, 0.32, 10.42),
            (22.79, 0.32, 10.42),
            (22.79, 3.6, 12.08),
            (1.95, 3.6, 12.08),
        ],
        "b66345",
        tile=True,
    )
    m.south(1.95, 0.32, 10.29, 20.84, 0.13, WOOD)
    return together(m, heimat_link())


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
