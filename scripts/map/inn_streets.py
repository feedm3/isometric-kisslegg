"""Four shop fronts in the centre, attached to the original LoD2 houses."""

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
    door(corner, 0.99, 0.06, 1.68, 2.51, rail)
    casement(corner, 0.99, 6.23, 1.08, 1.46)
    # A martini glass with a cherry hung over the corner door.
    oval(corner, 0.99, 4.38, 0.88, 1.14, 0.11, blue)
    panel(corner, [(0.33, 4.92), (0.99, 4.16), (1.65, 4.92)], 0.14, CREAM)
    panel(corner, [(0.58, 4.73), (0.99, 4.27), (1.4, 4.73)], 0.16, "e66765")
    corner.south(0.94, -0.14, 3.69, 0.1, 0.57, CREAM)
    corner.south(0.67, -0.14, 3.65, 0.64, 0.1, CREAM)
    oval(corner, 1.36, 4.99, 0.16, 0.16, 0.19, "ed6549")
    rear = wall((63.51, 103.91), (64.52, 98.53), 6.959)
    panel(rear, [(0, 0), (5.47, 0), (5.47, 8), (0, 1.89)], 0.02, "dbc599")
    casement(rear, 1.7, 0.91, 1.21, 1.28, frame=blue)
    casement(rear, 4.12, 0.91, 1.21, 1.28, frame=blue)
    casement(rear, 4.12, 3.61, 1.21, 1.46)
    return together(west, corner, front, rear)


def blossom(m, x, z):
    """A five-petal lotus on a lacquered sign."""
    oval(m, x, z, 1.33, 1.05, 0.16, "622733")
    for dx, dz, depth, colour in (
        (1.13, 0.07, 0.19, "d77879"),
        (0.74, 0.64, 0.22, "f29d91"),
    ):
        for direction in (-1, 1):
            u = dx * direction
            panel(
                m,
                [
                    (x, z - 0.54),
                    (x + 0.69 * u, z - 0.44),
                    (x + u, z + dz),
                    (x + 0.34 * u, z + dz - 0.09),
                ],
                depth,
                colour,
            )
    panel(
        m,
        [(x, z - 0.52), (x - 0.38, z + 0.17), (x, z + 0.83), (x + 0.38, z + 0.17)],
        0.25,
        CREAM,
    )
    oval(m, x, z - 0.54, 0.59, 0.13, 0.28, BRASS)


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
    for i, x in enumerate((1.57, 4.55, 7.53, 10.51, 13.49)):
        casement(m, x, 6.64 if i == 3 else 6.31, 1.43, 1.64, shutters=lacquer)
        if i != 3:
            casement(m, x, 2.47, 2.33, 1.79, frame=lacquer)
            m.south(x - 1.1, -0.16, 3.79, 2.2, 0.065, BRASS)
    door(m, 10.51, 1.58, 1.99, 2.6, lacquer)
    # Slate canopy, hanging silk lamps and a flower above the door.
    m.block(0.16, -0.94, 4.31, 14.75, 0.98, 0.22, WOOD, lacquer, "4d6265")
    for x in (2.99, 5.98, 8.96, 12.01):
        m.south(x - 0.05, -0.6, 3.16, 0.1, 1.19, BRASS)
        oval(m, x, 3.76, 0.29, 0.38, 0.64, "cf4236")
        m.south(x - 0.21, -0.66, 3.67, 0.42, 0.16, BRASS)
    blossom(m, 10.51, 5.45)
    west = wall((-79.18, 496.98), (-77.04, 488.5), 6.475)
    panel(
        west, [(0, 0), (8.75, 0), (8.75, 8.97), (4.76, 13.1), (0, 8.08)], 0.02, "d9bc97"
    )
    for x in (1.55, 4.39, 7.21):
        for z in (1.11, 3.85, 6.49):
            casement(west, x, z, 1.42, 1.51, frame=WOOD)
    blossom(west, 4.76, 9.88)
    return together(m, west)


@cache
def herrenstrasse_7():
    """Coffee and local handicrafts at the former florist's."""
    teal = "3a6966"
    m = wall((-28.65, 74.01), (-21.97, 75.15), 7.123)
    panel(m, [(0, 0), (6.78, 0), (6.78, 13.08), (0, 6.27)], 0.021, "f7e3b8")
    m.south(0, -0.04, 0, 6.78, 3.14, teal)
    door(m, 5.53, 0.14, 1.58, 2.39)
    casement(m, 2.47, 0.62, 3.98, 1.96)
    for x, z in ((1.22, 3.7), (5.56, 3.7), (3.39, 6.96), (5.39, 6.96), (5.39, 9.53)):
        casement(m, x, z, 1.26, 1.54, shutters=teal if z < 5 else None)
        if z < 5:
            flowers(m, x, 3.41, 1.39)
    for i, shade in enumerate(("fcac4c", "ed715c", "679d8c", "eed09e", "d8835d")):
        x, h = 1.01 + 0.69 * i, 0.3 + 0.17 * (i % 3)
        oval(m, x, 0.76 + h / 2, 0.23, h / 2, 0.16, shade)
        m.south(x - 0.09, -0.17, 0.7 + h, 0.18, 0.2, shade)
    awning(m, 3.39, 6.23, 2.69, 0.89, 11, (("f5e1b5", "cba170"),))
    # A small cup and two steam curls on the gable.
    oval(m, 3.39, 4.54, 0.84, 0.97, 0.15, teal)
    oval(m, 3.85, 4.4, 0.23, 0.23, 0.17, CREAM)
    oval(m, 3.85, 4.4, 0.12, 0.12, 0.19, teal)
    panel(m, [(2.86, 4.66), (3.03, 4.1), (3.64, 4.1), (3.8, 4.66)], 0.21, CREAM)
    m.south(2.84, -0.21, 3.99, 1.1, 0.09, BRASS)
    for x in (3.15, 3.49):
        m.bar((x, -0.21, 4.79), (x + 0.14, -0.21, 5.13), 0.054, BRASS)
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
    red = "8f353a"
    m = wall((224.21, 22.39), (242.76, 15.18), 6.846)
    m.south(0, -0.025, 0, 19.9, 5.64, "f1d8ae")
    m.south(0, -0.04, 0, 19.9, 0.91, "867867")
    for x in (1.64, 4.94, 8.24, 11.54, 18.14):
        casement(m, x, 3.64, 1.32, 1.43, shutters=red)
    for x in (1.64, 4.94):
        casement(m, x, 0.91, 2.06, 1.56, frame=red)
        flowers(m, x, 0.65)
    door(m, 14.84, 0.34, 1.97, 2.25, red)
    for x, width in ((9.97, 6.44), (17.91, 3.15)):
        casement(m, x, 0.98, width, 1.61, frame=red)
        m.south(x - width / 2, -0.16, 1.14, width, 0.21, "ead4a6")
        for i in range(round(width / 0.81)):
            u = x - width / 2 + i * 0.8 + 0.39
            oval(m, u, 1.5, 0.32, 0.15, 0.17, ("b15039", "d77b4e", "bb5633")[i % 3])
        m.south(x - width / 2, -0.19, 1.41, width, 0.07, CREAM)
    # Flush-mounted butcher's cleaver. The narrow kerb leaves no room
    # for freestanding furniture or a deep shop canopy here.
    oval(m, 14.84, 4.31, 1.21, 1.03, 0.12, red)
    m.south(14.03, -0.17, 4.53, 1.61, 0.17, BRASS)
    m.south(14.02, -0.19, 3.97, 1.03, 0.78, GLASS)
    m.south(14.04, -0.21, 3.95, 0.98, 0.75, CREAM)
    oval(m, 14.23, 4.5, 0.08, 0.08, 0.23, IRON)
    awning(m, 13.2, 12.84, 2.77, 0.75, 21, (("b74a3d", "8f353a"), ("fbe9bf", "dcb484")))
    return m
