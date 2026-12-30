"""The narrow gables at Dolomiti, Linde and the Waaghaus."""

from functools import cache

from inn_fronts import IRON, WOOD, casement, doorway, flowers, panel, together, wall

PINE = "286154"


def square_front():
    """The photographed timber gable faces the tree and square, out of view."""
    m = wall((35, 149.8), (26.52, 146.04), 7.597)
    beam = "433e3c"
    panel(
        m, [(0, 0), (9.28, 0), (9.28, 6.85), (4.64, 11.55), (0, 6.85)], 0.02, "faf4e9"
    )
    for a, b, z in (
        (0, 9.28, 3.19),
        (0, 9.28, 3.56),
        (0, 9.28, 4.46),
        (0, 9.28, 6.24),
        (0, 9.28, 6.62),
        (2.43, 6.85, 9.24),
    ):
        m.south(a, -0.04, z, b - a, 0.12, beam)
    for x, top in (
        (1.38, 8.13),
        (2.73, 9.46),
        (4.58, 11.27),
        (6.43, 9.46),
        (7.78, 8.13),
    ):
        m.south(x, -0.045, 3.19, 0.12, top - 3.19, beam)
    for x in (3.68, 5.61):
        casement(m, x, 4.61, 1.12, 1.41, frame=beam)
    casement(m, 4.64, 7.36, 1.96, 1.39, frame=beam)
    casement(m, 4.64, 9.52, 0.68, 0.77, frame=beam)
    # Double opening in the municipal view. The glazed right leaf has
    # a visible handle, the left half is open towards the tables.
    doorway(m, 5.21, 0.30, 1.92, 2.20, beam)
    m.south(4.33, -0.15, 0.35, 0.9, 2.04, "242328")
    for x in (5.34, 5.69):
        for z in (0.91, 1.38, 1.85):
            m.south(x, -0.17, z, 0.30, 0.4, "6a838a")
    m.south(6.045, -0.18, 1.09, 0.055, 0.27, "c1ac85")
    return m


@cache
def dolomiti():
    m = wall((27.75, 134.26), (39.56, 139.48), 7.597)
    # Two flat links (1774543185 and 516051399) fill the entire gap from
    # this gable to the next house. Only the upper floors face the camera.
    panel(
        m,
        [(0, 3), (12.91, 3), (12.91, 6.91), (8.27, 11.55), (0, 3.12)],
        0.022,
        "faf4e9",
    )
    # No photo establishes exposed timber or a counter on the rear.
    for x in (4.38, 7.91, 11.29):
        casement(m, x, 4.29, 1.24, 1.69, frame=WOOD)
    casement(m, 8.29, 7.63, 1.31, 1.46, frame=WOOD)
    side = wall((26.1, 138.15), (27.75, 134.26), 7.597)
    side.south(0, -0.02, 0, 4.23, 3.13, "faf4e9")
    for x in (1.14, 3.09):
        casement(side, x, 1.04, 1.22, 1.49, frame=WOOD)
    return together(m, side, square_front())


@cache
def linde():
    m = wall((13.36, 141.35), (19.74, 137.96), 7.61)
    panel(
        m, [(0, 0), (7.22, 0), (7.22, 6.34), (3.64, 9.67), (0, 6.21)], 0.023, "ead299"
    )
    m.south(0, -0.04, 0, 7.22, 0.67, "b69a79")
    m.south(0, -0.06, 3.12, 7.22, 0.18, "ce9a5c")
    for x in (1.7, 5.53):
        casement(m, x, 4.04, 1.46, 1.53, shutters=PINE)
        flowers(m, x, 3.78, 1.47)
        casement(m, x, 0.99, 1.6, 1.56, shutters=PINE)
    casement(m, 3.63, 6.54, 1.12, 1.28)
    annex = wall((19.82, 138.1), (22.1, 136.88), 7.61)
    panel(annex, [(0, 0), (2.59, 0), (2.59, 3.96), (0, 6.36)], 0.024, "e0c58e")
    casement(annex, 1.25, 1.12, 1.48, 1.44, frame=PINE)
    flowers(annex, 1.25, 0.86)
    return together(m, annex)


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
    casement(m, 4.5, 6.57, 1.08, 1.23, frame=WOOD)
    for x in (1.54, 4.49, 7.4):
        casement(m, x, 1.93, 1.91, 1.55, frame="793f33")
    # nDOM1 resolves a high stack near the south end of the broad west slope.
    m.block(2.53, 1.15, 7.69, 0.91, 1.1, 4.13, "b98967", "a57351", "c9996c")
    m.block(2.4, 1.03, 11.82, 1.17, 1.35, 0.19, IRON, IRON, "cca77e")
    m.top(2.62, 1.28, 3.35, 2.11, 12.04, IRON)
    # Keep the lean-to behind the main gable. The two surveyed walls step
    # back separately. Leave the low service side clear of projecting signs.
    west = wall((-70.42, 456.26), (-68.43, 445.03), 7.194)
    west.south(0, -0.025, 0, 11.4, 2.66, "e3cca3")
    for x in (1.31, 3.94, 6.93, 9.86):
        casement(west, x, 0.93, 1.64, 1.32, frame=WOOD)
    return together(m, west)
