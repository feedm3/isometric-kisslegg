"""The pink Schloßmetzgerei and its low service wing on Schloßstraße."""

from functools import cache

from inn_fronts import BRASS, CREAM, GLASS, IRON, casement, oval, panel, together, wall

SEED = 813689354
BASE = 5.922
ROSE = "e59791"
BURGUNDY = "7e3f40"


def crest(m):
    """A pig under three little battlements on the courtyard gable."""
    oval(m, 4.51, 10.64, 1.49, 1.33, 0.07, CREAM)
    oval(m, 4.51, 10.64, 1.37, 1.21, 0.09, BURGUNDY)
    for x, z in ((3.85, 11.28), (4.39, 11.54), (4.93, 11.28)):
        m.south(x, -0.12, 11.01, 0.24, z - 11.01, BRASS)
    m.south(3.85, -0.12, 10.89, 1.32, 0.12, BRASS)
    oval(m, 4.56, 10.4, 0.78, 0.39, 0.12, CREAM)
    for x in (4.12, 4.81):
        m.south(x, -0.14, 9.84, 0.14, 0.29, CREAM)
    m.south(3.59, -0.15, 10.17, 0.29, 0.24, "f3b998")
    panel(m, [(3.94, 10.57), (3.85, 10.87), (4.21, 10.69)], 0.14, CREAM)
    oval(m, 4, 10.47, 0.06, 0.06, 0.16, IRON)
    oval(m, 5.37, 10.6, 0.14, 0.15, 0.13, CREAM)
    oval(m, 5.37, 10.6, 0.065, 0.07, 0.15, BURGUNDY)


def street_house(m):
    """Shop windows face away. The camera sees the lane and rear gable."""
    m.south(9.18, 0, 0, 12.58, 9.38, ROSE)
    m.south(9.18, -0.03, 0, 12.58, 2.81, "b87671")
    m.south(9.18, -0.05, 5.44, 12.58, 0.21, CREAM)
    for x in (10.91, 13.95, 16.99, 20.03):
        casement(m, x, 6.43, 1.25, 1.74, shutters=BURGUNDY)
    m.bar((21.54, -0.13, 2.23), (21.54, -0.13, 9.42), 0.075, "786c61")
    # Keep the 9 m span, eaves and ridge of the street-facing LoD2 gable.
    for y, shade in ((-0.18, "ce7957"), (9.21, "9e5746")):
        m.face(
            [
                (8.9, y, 9.21),
                (22.05, y, 9.21),
                (22.05, 4.51, 13.55),
                (8.9, 4.51, 13.55),
            ],
            shade,
            tile=True,
        )
        m.face(
            [(8.9, y, 9.21), (8.9, y, 9.04), (8.9, 4.51, 13.38), (8.9, 4.51, 13.55)],
            "794c42",
        )
    m.bar((8.85, 4.51, 13.55), (22.1, 4.51, 13.55), 0.095, "e2966f")
    m.south(8.9, -0.18, 9.04, 13.15, 0.17, "8c594d")
    # A small dark return high on the tiled slope in DOP20.
    for a, b, low, high, lift, tone in (
        (12.88, 14.11, 2.99, 4.06, 0.08, "895546"),
        (12.99, 14.0, 3.08, 3.97, 0.10, GLASS),
    ):
        m.face(
            [
                (x, y, 9.21 + (y + 0.18) * 4.34 / 4.69 + lift)
                for x, y in ((a, low), (b, low), (b, high), (a, high))
            ],
            tone,
        )
    a = (9.18, 9.02, 0) @ m.axes + m.origin
    b = (9.18, 0, 0) @ m.axes + m.origin
    end = wall(a[:2], b[:2], BASE)
    panel(
        end,
        [(0, 5.5), (9.02, 5.5), (9.02, 9.38), (4.51, 13.55), (0, 9.38)],
        0,
        "dc8988",
    )
    end.south(0, -0.04, 9, 9.02, 0.19, CREAM)
    crest(end)
    return end


def service_wing(m):
    # nDOM1 falls abruptly at x=9. The low roof continues into the thin
    # strip behind the gable that LoD2 already records at 5.50–5.57 m.
    panel(m, [(3.81, 0), (9.18, 0), (9.18, 8.44), (3.81, 5.74)], 0, "da8a83")
    m.face(
        [(0, 0, 0), (-0.19, 10.14, 0), (-0.19, 10.14, 5.74), (0, 0, 5.74)],
        "ca827b",
    )
    m.south(0, 0, 0, 3.81, 5.74, "da8a83")
    m.top(-0.22, -0.14, 3.81, 10.14, 5.74, "958b7e", shadow=True)
    m.south(-0.22, -0.14, 5.56, 4.03, 0.18, "705948")
    m.face(
        [
            (3.81, -0.14, 5.74),
            (9.18, -0.14, 8.44),
            (9.18, 9.02, 8.44),
            (3.81, 9.02, 5.74),
        ],
        "726f6d",
        shadow=True,
    )
    panel(m, [(3.81, 5.74), (3.81, 5.56), (9.18, 8.26), (9.18, 8.44)], 0.14, "574944")
    m.top(3.81, 9.02, 9.18, 10.41, 5.54, "a69b8a", shadow=True)
    for y in (0.03, 2.25, 4.46, 6.67, 8.89):
        m.bar((3.81, y, 5.78), (9.18, y, 8.48), 0.036, "a69b8a")
    # Two light vents on the lower roof and a shuttered service opening.
    for y in (2.03, 6.73):
        m.block(0.54, y, 5.74, 1.96, 1.34, 0.22, IRON, "74685e", "cac4ad")
        for x in (0.67, 1.58):
            m.top(x, y + 0.12, x + 0.79, y + 1.22, 5.99, "91a6af")
    m.south(0, -0.03, 0, 9.18, 0.89, "af8776")
    m.south(0.45, -0.04, 0.21, 2.75, 2.85, BURGUNDY)
    for i in range(8):
        m.south(0.58, -0.06, 0.32 + i * 0.33, 2.49, 0.29, "af7461")
    for x in (1.12, 2.56, 4.46, 5.9):
        casement(m, x, 3.74, 0.92, 1.21)
    casement(m, 4.91, 1.27, 2.14, 1.49, frame=BURGUNDY)


@cache
def schlossmetzgerei():
    m = wall((-102.06, 571.76), (-81.55, 579.02), BASE)
    end = street_house(m)
    service_wing(m)
    return together(m, end)
