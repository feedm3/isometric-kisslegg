"""The narrow gables at Dolomiti, Linde and the Waaghaus."""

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
    together,
    wall,
)

LINEN = ("fff4d8", "d2b992")
ROSE = ("ed8c78", "c65b51")
PINE = "286154"


def cone(m, x, z):
    """The striped sign over the side window echoes the ice-cream scene."""
    oval(m, x, z, 0.93, 1.02, 0.16, PINE)
    panel(m, [(x - 0.43, z + 0.09), (x, z - 0.87), (x + 0.43, z + 0.09)], 0.19, BRASS)
    panel(
        m, [(x - 0.43, z + 0.09), (x, z - 0.87), (x - 0.14, z + 0.09)], 0.21, "de863a"
    )
    for dx, dz, depth, colour in (
        (-0.21, 0.19, 0.24, "f68d9c"),
        (0.21, 0.19, 0.26, "b7d894"),
        (0, 0.55, 0.28, CREAM),
    ):
        oval(m, x + dx, z + dz, 0.27, 0.27, depth, colour)


@cache
def dolomiti():
    m = wall((27.75, 134.26), (39.56, 139.48), 7.597)
    # Two flat links (1774543185 and 516051399) fill the entire gap from
    # this gable to the next house. Only the upper floors face the camera.
    panel(
        m,
        [(0, 3), (12.91, 3), (12.91, 6.91), (8.27, 11.55), (0, 3.12)],
        0.022,
        "f4e3bf",
    )
    for x in (4.38, 7.91, 11.29):
        casement(m, x, 4.29, 1.24, 1.69, shutters="54918a")
    casement(m, 8.29, 7.63, 1.31, 1.66, shutters="54918a")
    cone(m, 6.14, 4.57)
    side = wall((26.1, 138.15), (27.75, 134.26), 7.597)
    side.south(0, -0.02, 0, 4.23, 3.13, "feeace")
    casement(side, 2.11, 0.69, 3.1, 1.76, frame=PINE)
    for i, tint in enumerate(("daad6c", "ee8887", "f7da7d", "b3ce78", "a46d4a", CREAM)):
        oval(side, 0.91 + i * 0.48, 1.08, 0.21, 0.19, 0.17, tint)
    side.south(0.54, -0.22, 0.52, 3.14, 0.34, ROSE[1])
    side.block(0.41, -0.35, 0.8, 3.4, 0.36, 0.09, WOOD, PINE, LINEN[1])
    awning(side, 2.15, 3.84, 2.52, 1.08, 9, (ROSE, LINEN))
    # Follow the exposed, stepped west edge of the first link into the
    # courtyard. Its last 2.04 m face has just enough room for a door.
    porch = wall((29.93, 133.05), (30.67, 131.15), 7.462)
    corner = wall((27.98, 133.71), (29.93, 133.05), 7.462)
    short = wall((27.75, 134.26), (27.98, 133.71), 7.462)
    for face, width, left, span in (
        (short, 0.60, 0, 0.66),
        (corner, 2.06, -0.06, 2.07),
        (porch, 2.04, 0.05, 1.99),
    ):
        face.south(0, -0.02, 0, width, 3.14, "feeace")
        face.block(left, -0.12, 2.81, span, 0.22, 0.38, PINE, PINE, "66867e")
        face.south(left, -0.14, 2.84, span, 0.07, BRASS)
    door(porch, 1.06, 0.05, 1.62, 2.39, PINE)
    return together(m, side, short, corner, porch)


@cache
def linde():
    m = wall((13.36, 141.35), (19.74, 137.96), 7.61)
    panel(
        m, [(0, 0), (7.22, 0), (7.22, 6.34), (3.64, 9.67), (0, 6.21)], 0.023, "ead299"
    )
    m.south(0, -0.04, 0, 7.22, 3.13, WOOD)
    m.south(0, -0.06, 3.12, 7.22, 0.18, "ce9a5c")
    for x in (1.7, 5.53):
        casement(m, x, 4.04, 1.46, 1.53, shutters=PINE)
        flowers(m, x, 3.78, 1.47)
        casement(m, x, 0.75, 2.18, 1.83, frame="e3aa62")
        # A few tinted bottles on the sill.
        for i, colour in enumerate(("9fa649", "da8933", "7cb1ab")):
            u = x - 0.7 + 0.21 * i
            m.south(u, -0.17, 0.89, 0.15, 0.28 + i * 0.04, colour)
            m.south(u + 0.043, -0.17, 1.17 + i * 0.04, 0.065, 0.1, colour)
    door(m, 3.62, 0.1, 1.45, 2.41, PINE)
    casement(m, 3.63, 6.54, 1.12, 1.28)
    # An illustrated lime tree above the door.
    oval(m, 3.62, 4.69, 0.67, 0.85, 0.08, BRASS)
    oval(m, 3.62, 4.69, 0.59, 0.77, 0.11, PINE)
    m.south(3.57, -0.15, 4.13, 0.1, 0.64, CREAM)
    for x, z in ((3.41, 4.74), (3.82, 4.74), (3.62, 5.03)):
        oval(m, x, z, 0.23, 0.27, 0.18, "b9d26c")
    awning(m, 3.62, 6.8, 2.65, 1.18, 13, (("3e7766", "255144"), LINEN))
    annex = wall((19.82, 138.1), (22.1, 136.88), 7.61)
    panel(annex, [(0, 0), (2.59, 0), (2.59, 3.96), (0, 6.36)], 0.024, "e0c58e")
    casement(annex, 1.25, 1.12, 1.48, 1.44, frame=PINE)
    flowers(annex, 1.25, 0.86)
    return together(m, annex)


def scales(m):
    """A pair of hanging pans on the gable of the former weighing house."""
    m.south(4.44, -0.22, 6.36, 0.12, 1.84, IRON)
    m.south(3.23, -0.22, 7.67, 2.55, 0.12, IRON)
    oval(m, 4.5, 7.75, 0.18, 0.18, 0.27, BRASS)
    for x in (3.58, 5.42):
        for dx in (-0.43, 0.43):
            m.bar((x, -0.23, 7.67), (x + dx, -0.23, 6.92), 0.032, IRON)
        panel(
            m,
            [(x - 0.5, 6.94), (x - 0.27, 6.62), (x + 0.27, 6.62), (x + 0.5, 6.94)],
            0.26,
            "ba6d21",
        )
        m.south(x - 0.5, -0.28, 6.91, 1, 0.09, BRASS)


@cache
def waaghaus():
    m = wall((-64.92, 445.25), (-56.16, 446.58), 7.194)
    panel(
        m, [(0, 0), (8.86, 0), (8.86, 6.24), (4.57, 9.74), (0, 5.76)], 0.026, "f2dfb6"
    )
    m.south(0, -0.04, 0.62, 8.86, 1.02, "b4a08a")
    for x in (1.54, 4.49, 7.4):
        casement(m, x, 4.24, 1.19, 1.41, shutters=PINE)
    m.south(0, -0.095, 3.93, 8.86, 0.13, WOOD)
    m.south(0.32, -0.095, 5.99, 8.18, 0.18, WOOD)
    scales(m)
    casement(m, 2.73, 1.83, 4.33, 1.5, frame="793f33")
    m.block(0.46, -0.33, 1.76, 4.55, 0.36, 0.14, WOOD, WOOD, "b48553")
    door(m, 6.18, 1.26, 1.74, 2.19)
    awning(m, 4.46, 8.31, 3.56, 1.3, 11, (("c86345", "8f4039"), LINEN))
    m.south(7.43, -0.15, 1.95, 1.05, 1.28, WOOD)
    m.south(7.51, -0.17, 2.04, 0.89, 1.11, "3c5044")
    for i in range(4):
        m.south(7.62, -0.19, 2.24 + 0.21 * i, 0.55 + 0.13 * (i % 2), 0.06, CREAM)
    # nDOM1 resolves a high stack near the south end of the broad west slope.
    m.block(2.53, 1.15, 7.69, 0.91, 1.1, 4.13, "b98967", "a57351", "c9996c")
    m.block(2.4, 1.03, 11.82, 1.17, 1.35, 0.19, IRON, IRON, "cca77e")
    m.top(2.62, 1.28, 3.35, 2.11, 12.04, IRON)
    # Keep the lean-to behind the main gable. The two surveyed walls step
    # back separately. Leave the low service side clear of projecting signs.
    west = wall((-70.42, 456.26), (-68.43, 445.03), 7.194)
    west.south(0, -0.025, 0, 11.4, 2.66, "e3cca3")
    for x in (1.31, 3.94, 9.86):
        casement(west, x, 0.93, 1.64, 1.32, frame=WOOD)
    door(west, 6.93, 0.21, 1.62, 2.17)
    return together(m, west)
