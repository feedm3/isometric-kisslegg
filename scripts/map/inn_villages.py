"""The pizzeria and skittle alley in Zaisenhofen and the Oberriedgarten inn."""

from functools import cache

from inn_fronts import (
    CREAM,
    WOOD,
    bistro,
    casement,
    door,
    flowers,
    panel,
    parasol,
    table,
    together,
    wall,
)


@cache
def salvatore():
    # This is the eastern hall at 7/1. Keep the runner's line from
    # (943, -1579.8) to the Punto and the three existing parasols free.
    m = wall((936.6, -1576.34), (947.53, -1580.53), 12.608)
    green = "30634a"
    m.south(0, -0.024, 0, 11.71, 6.7, "e8c096")
    m.south(0, -0.04, 0, 11.71, 1.06, "915341")
    for x in (1.66, 4.3, 7.21, 10.02):
        casement(m, x, 0.91, 2.25, 1.89, frame=green)
        casement(m, x, 4.12, 1.37, 1.18, frame=WOOD)
    # nDOM1 resolves the full roof edge. The driver starts on the apron,
    # which gives no evidence for a particular entrance or serving hatch.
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


@cache
def kegelstueble():
    """Dark timber gable and an entrance after three lights on the south wall."""
    plaster, timber = "e8e4ba", "424038"
    m = wall((945.97, -1696.23), (950.37, -1696.27), 13.675)
    m.south(0, -0.025, 0, 4.4, 5.31, plaster)
    m.south(0, -0.052, 3.32, 4.4, 1.99, timber)
    west = wall((946, -1691.52), (945.97, -1696.23), 13.675)
    west.south(0, -0.02, 0, 4.71, 3.38, plaster)
    panel(west, [(0, 3.38), (4.71, 3.38), (4.71, 5.32)], 0.02, timber)
    side = wall((950.37, -1696.27), (950.34, -1700.17), 13.675)
    side.south(0, -0.025, 0, 3.9, 3.38, plaster)
    panel(side, [(0, 3.38), (3.9, 3.38), (0, 4.97)], 0.025, timber)
    wing = wall((950.34, -1700.17), (965.1, -1700.42), 13.675)
    wing.south(0, -0.02, 0, 14.76, 3.38, plaster)
    wing.south(0, -0.04, 0, 14.76, 0.57, "a79c81")
    wing.south(0, -0.19, 3.09, 14.76, 0.24, timber)
    for face, xs in ((side, (0.66, 1.95, 3.24)), (wing, (1.54, 3.54, 5.54))):
        for x in xs:
            casement(face, x, 1.71, 0.98 if face is side else 1.39, 1.06, frame=timber)
    for x in (10.53, 13.04):
        casement(wing, x, 1.19, 1.78, 1.54, frame=timber)
    door(wing, 7.67, 0.55, 1.38, 2.17, timber, glazed=True)
    wing.block(6.39, -1.15, 0.17, 2.56, 1.16, 0.38, "a79c81", "98866e", "cac3ae")
    for x in (6.1, 9.18):
        wing.block(x - 0.21, -1.14, 0.2, 0.42, 0.4, 0.54, "835440", "a66d50", "578253")
    # The sheltered corner faces the yard, clear of the main entrance.
    for x in (0.15, 2.34, 4.34):
        m.bar((x, -3.76, 0.15), (x, -3.76, 3.23), 0.08, timber)
    # The canopy continues the red south slope over the west recess.
    # LoD2 split the shorter north slope into its own roof surface.
    m.face(
        [(-0.15, 0, 5.37), (4.42, 0, 5.37), (4.42, 4.71, 3.48), (-0.15, 4.71, 3.48)],
        "9d6043",
        tile=True,
    )
    m.face(
        [(-0.15, -3.95, 3.39), (4.52, -3.95, 3.39), (4.52, 0, 5.32), (-0.15, 0, 5.32)],
        "ae6745",
        tile=True,
    )
    m.face([(0, 0, 3.23), (0, -3.95, 3.23), (0, -3.95, 3.39), (0, 0, 5.32)], timber)
    m.south(0, -3.95, 3.21, 4.52, 0.18, timber)
    m.block(0, -3.88, 0.04, 4.4, 3.88, 0.32, "b69f7e", "b19a79", "d7c5ad")
    bistro(m, 2.4, -2.13, 0.36)
    return together(m, west, side, wing)


def veranda(m):
    """Covered seating on the strip south of the gable, then one open table."""
    floor = 0.43
    # Leave the service road clear at the west corner and the gap between
    # the covered tables and the open part of the terrace unobstructed.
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
    for x in (1.91, 5.22, 8.53, 11.77, 14.01):
        casement(m, x, 1.37, 1.57, 1.61, frame=WOOD)
    for x in (5.26, 10.04):
        casement(m, x, 7.69, 1.23, 1.46)
    veranda(m)
    return m
