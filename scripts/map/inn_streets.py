"""Four shop fronts in the centre, attached to the original LoD2 houses."""

from functools import cache

from inn_fronts import (
    CREAM,
    GLASS,
    IRON,
    WOOD,
    casement,
    door,
    flowers,
    oval,
    panel,
    together,
    wall,
)


@cache
def zappa():
    """The public house wraps a 1.98 m chamfer between the two streets."""
    blue, rail = "274450", "cb9450"
    west = wall((64.45, 98.52), (66.36, 86.96), 6.959)
    front = wall((67.98, 85.82), (75.64, 86.72), 6.959)
    corner = wall((66.36, 86.96), (67.98, 85.82), 6.959)
    panel(
        west,
        [(0, 0), (11.72, 0), (11.72, 9.97), (9.02, 12.86), (4.36, 12.86), (0, 8)],
        0.02,
        "dbc599",
    )
    panel(front, [(0, 0), (7.71, 0), (7.71, 8.09), (0, 8.47)], 0.02, "efdbb4")
    panel(corner, [(0, 0), (1.98, 0), (1.98, 8.47), (0, 9.97)], 0.02, "e6ce9e")
    for m, width, count in ((west, 11.72, 4), (corner, 1.98, 0), (front, 7.71, 3)):
        m.south(0, -0.035, 0, width, 3.04, blue)
        m.south(0, -0.13, 2.84, width, 0.13, rail)
        m.top(0, -0.26, width, 0, 3.07, "45726d")
        for i in range(count):
            x = (i + 0.5) * width / count
            casement(m, x, 0.75, width / count - 0.49, 1.84, frame=rail)
            for dx in (-0.79, 0.68):
                m.south(x + dx, -0.065, 0.19, 0.11, 0.41, rail)
            for z in (3.61, 6.23):
                casement(m, x, z, 1.21, 1.46, shutters=blue if z < 5 else None)
    for x in (3.51, 6.65, 9.78):
        casement(west, x, 8.91, 1.18, 1.41)
    casement(west, 6.65, 11.19, 0.96, 1.03)
    casement(corner, 0.99, 0.75, 1.42, 1.84, frame=rail)
    for z in (3.61, 6.23):
        casement(corner, 0.99, z, 1.08, 1.46)
    rear = wall((63.51, 103.91), (64.52, 98.53), 6.959)
    panel(rear, [(0, 0), (5.47, 0), (5.47, 8), (0, 1.89)], 0.02, "dbc599")
    casement(rear, 1.7, 0.91, 1.21, 1.28, frame=blue)
    casement(rear, 4.12, 0.91, 1.21, 1.28, frame=blue)
    casement(rear, 4.12, 3.61, 1.21, 1.46)
    return together(west, corner, front, rear)


@cache
def lotus():
    # The ground rises by two metres from the garden to Schlossstraße.
    m = wall((-77.04, 488.5), (-62.42, 492.16), 6.475)
    lacquer = "812f34"
    m.south(0, -0.02, 0, 15.07, 8.97, "edd4ac")
    m.south(0, -0.04, 0, 15.07, 2.53, "8c785f")
    for x in (1.57, 4.55):
        m.south(x - 0.64, -0.07, 1.39, 1.28, 0.46, GLASS)
        for dx in (-0.42, 0, 0.42):
            m.south(x + dx - 0.04, -0.09, 1.39, 0.08, 0.46, IRON)
    for x in (1.57, 4.55, 7.53, 10.51, 13.49):
        casement(m, x, 6.31, 1.43, 1.64, shutters=lacquer)
        casement(m, x, 2.64, 2.33, 1.79, frame=lacquer)
    west = wall((-79.18, 496.98), (-77.04, 488.5), 6.475)
    panel(
        west, [(0, 0), (8.75, 0), (8.75, 8.97), (4.76, 13.1), (0, 8.08)], 0.02, "d9bc97"
    )
    for x in (1.55, 4.39, 7.21):
        for z in (1.11, 3.85, 6.49):
            casement(west, x, z, 1.42, 1.51, frame=WOOD)
    casement(west, 4.76, 9.88, 1.12, 1.19, frame=WOOD)
    return together(m, west)


@cache
def herrenstrasse_7():
    """Coffee and local handicrafts at the former florist's."""
    teal = "3a6966"
    m = wall((-28.65, 74.01), (-21.97, 75.15), 7.123)
    panel(m, [(0, 0), (6.78, 0), (6.78, 13.08), (0, 6.27)], 0.021, "f7e3b8")
    m.south(0, -0.04, 0, 6.78, 3.14, teal)
    casement(m, 5.53, 0.62, 1.58, 1.96)
    casement(m, 2.47, 0.62, 3.98, 1.96)
    for x, z in ((1.22, 3.7), (5.56, 3.7), (3.39, 6.96), (5.39, 6.96), (5.39, 9.53)):
        casement(m, x, z, 1.26, 1.54, shutters=teal if z < 5 else None)
        if z < 5:
            flowers(m, x, 3.41, 1.39)
    for i, shade in enumerate(("fcac4c", "ed715c", "679d8c", "eed09e", "d8835d")):
        x, h = 1.01 + 0.69 * i, 0.3 + 0.17 * (i % 3)
        oval(m, x, 0.76 + h / 2, 0.23, h / 2, 0.16, shade)
        m.south(x - 0.09, -0.17, 0.7 + h, 0.18, 0.2, shade)
    side = wall((-30.36, 83.55), (-28.65, 74.01), 7.123)
    side.south(0, -0.025, 0, 9.69, 6.13, "e4cfaa")
    for x in (1.61, 4.84, 8.07):
        casement(side, x, 3.7, 1.26, 1.54, shutters=teal)
        casement(side, x, 0.98, 1.84, 1.51, frame=teal)
        flowers(side, x, 0.72)
    return together(m, side)


@cache
def sontag_deli():
    """Butcher's on Jägerstraße. Keep the delivery-side wing and rear as built."""
    m = wall((224.21, 22.39), (242.76, 15.18), 6.846)
    m.south(0, -0.025, 0, 19.9, 5.64, "a19d94")
    m.south(0, -0.04, 0, 19.9, 0.43, "867867")
    for x in (1.64, 4.94, 8.24, 11.54, 18.14):
        casement(m, x, 3.99, 1.17, 1.26)
    for x in (1.64, 4.94, 8.24):
        casement(m, x, 1.19, 1.19, 1.34)

    # The downpipe is just beyond the stone surround. The next ground
    # window in the shop photo is on the adjoining wall.
    m.bar((19.77, -0.11, 0.21), (19.77, -0.11, 5.57), 0.063, "605949")
    # The tiled porch projects beyond the eaves on the Jägerstraße
    # orthophoto. The operator's shop photograph shows two lights either side.
    x = 14.84
    stone = "d3c09d"
    m.south(x - 3.49, -0.045, 0.25, 6.98, 2.42, stone)
    for dx in (-2.85, -1.74, 1.74, 2.85):
        u = x + dx
        m.south(u - 0.49, -0.065, 0.79, 0.98, 1.74, CREAM)
        m.south(u - 0.43, -0.082, 0.85, 0.86, 1.62, GLASS)
        m.south(u - 0.43, -0.094, 1.54, 0.86, 0.92, "79938a")
    door(m, x, 0.32, 2.04, 2.24, IRON, glazed=True)
    for sign in (-1, 1):
        u = x + sign * 1.61
        m.face(
            [(x, -1.42, 3.56), (u, -1.42, 3.04), (u, 0, 3.04), (x, 0, 3.56)],
            "ae6445",
            tile=True,
        )
        m.bar((x, -1.42, 3.5), (u, -1.42, 2.98), 0.08, WOOD)
        u = x + sign * 1.12
        m.bar((u, -1.35, 3.07), (u, 0, 3.07), 0.079, WOOD)
        m.bar((u, -1.19, 3.05), (u, 0, 2.08), 0.072, WOOD)
        m.block(u - 0.2, -0.98, 0.08, 0.4, 0.4, 0.56, "817767", "988e7c", "4d714b")
    m.bar((x - 1.16, -1.33, 3.05), (x + 1.16, -1.33, 3.05), 0.081, WOOD)
    m.bar((x, -1.33, 3.05), (x, -1.33, 3.5), 0.072, WOOD)
    return m
