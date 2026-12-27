"""Florian Kißlegg 1/44 at a standstill during the children's water drill."""

import math

from dressing_models import Mesh, wheels

RED = (239, 42, 31)
TRIM = (246, 245, 231)
DARK = (30, 43, 53)
STEEL = (167, 181, 190)
GLASS = (60, 94, 110)
BLUE = (22, 89, 226)


def cab(m, pulse):
    """Short forward-control cab, white wheel arch and inset blue roof lights."""
    m.box(0.52, 3.40, -1.13, 1.13, 0.77, 1.52, RED)
    m.prism([(1.57, 1.38), (3.4, 1.38), (3.22, 2.94), (1.57, 2.94)], -1.13, 1.13, RED)
    m.box(0.52, 1.56, -1.21, 1.21, 1.15, 3.04, RED)
    m.box(1.47, 1.68, -1.23, 1.23, 1.04, 3.07, TRIM)
    m.box(1.68, 3.21, -1.09, 1.09, 2.93, 3.01, TRIM)
    m.box(1.97, 2.68, -0.5, 0.5, 3.01, 3.12, STEEL)

    # The windshield follows the rake of the cab.
    def front(a, b, low, high, tone):
        m.face(
            [
                (3.58 - 0.115 * z, y, z)
                for y, z in [(a, low), (b, low), (b, high), (a, high)]
            ],
            tone,
            plain=True,
        )

    front(-1.07, 1.07, 1.7, 2.85, DARK)
    front(-1.01, 1.01, 1.76, 2.71, GLASS)
    front(-1.01, 1.01, 2.52, 2.63, (110, 142, 152))
    m.box(3.39, 3.44, -0.86, 0.86, 0.93, 1.43, DARK)
    m.box(3.41, 3.46, -0.86, 0.86, 1.34, 1.39, STEEL)
    m.box(3.19, 3.63, -1.18, 1.18, 0.39, 0.87, TRIM)
    m.box(3.61, 3.65, -0.56, 0.56, 0.45, 0.76, DARK)
    m.box(0.59, 1.42, -1.226, 1.226, 1.11, 2.85, DARK)
    m.box(0.65, 1.36, -1.23, 1.23, 1.19, 2.77, GLASS)
    # A fleck of green and white for the shield on the driver's door.
    m.face(
        [
            (2.27, 1.15, 1.63),
            (2.59, 1.15, 1.63),
            (2.59, 1.15, 1.38),
            (2.43, 1.15, 1.27),
            (2.27, 1.15, 1.38),
        ],
        (50, 141, 93),
        plain=True,
    )
    m.rod((2.30, 1.16, 1.55), (2.55, 1.16, 1.55), 0.04, TRIM)
    m.rod((2.43, 1.16, 1.55), (2.43, 1.16, 1.38), 0.04, TRIM)
    for sign in (-1, 1):
        m.rod((3.40, sign * 0.90, 1.78), (3.38, sign * 0.13, 1.93), 0.025, DARK)
        side = sign * 1.14
        m.face(
            [
                (1.83, side, 1.83),
                (3.20, side, 1.83),
                (3.10, side, 2.75),
                (1.83, side, 2.75),
            ],
            GLASS,
            plain=True,
        )
        m.rod((2.72, side, 1.82), (2.72, side, 2.76), 0.034, DARK)
        m.rod((1.83, side, 1.62), (2.07, side, 1.62), 0.036, DARK)
        m.rod((3.05, side, 1.85), (3.18, 1.37 * sign, 2.06), 0.045, DARK)
        m.rod((3.18, 1.37 * sign, 2.0), (3.18, 1.37 * sign, 2.56), 0.095, DARK)
        m.rod(
            (3.66, 0.75 * sign, 0.66), (3.66, 1.08 * sign, 0.66), 0.088, (249, 226, 160)
        )
        spot = sign * 0.54
        m.box(3.06, 3.27, spot - 0.13, spot + 0.13, 2.95, 3.16, DARK)
        m.box(3.26, 3.28, spot - 0.09, spot + 0.09, 3.01, 3.13, TRIM)
        y = 0.89 * sign
        lamp = (56, 186, 249) if sign == pulse else BLUE
        m.box(2.83, 3.24, y - 0.21, y + 0.21, 2.9, 3.16, lamp)
        if sign == pulse:
            m.box(2.90, 3.22, y - 0.12, y + 0.12, 3.15, 3.19, (192, 244, 249))


def lockers(m):
    """Three ribbed shutters, a box roof with a nested ladder and two hose reels."""
    m.box(-3.13, 0.54, -1.235, 1.235, 0.56, 3.04, RED)
    m.box(-3.15, 1.53, -1.25, 1.25, 2.93, 3.09, TRIM)
    m.box(-3.03, 1.43, -1.10, 1.10, 3.09, 3.11, STEEL)
    m.box(-3.14, 1.51, -1.25, 1.25, 0.76, 0.86, TRIM)
    # Only the left side faces the atlas camera.
    for a, b, sill in [(-3.06, -2.29, 0.94), (-2.22, -0.85, 1.23), (-0.78, 0.48, 0.94)]:
        m.box(a, b, 1.23, 1.25, sill, 2.89, DARK)
        m.box(a + 0.04, b - 0.04, 1.25, 1.26, sill + 0.08, 2.84, (201, 202, 195))
        for i in range(1, 10):
            z = sill + i * (2.84 - sill) / 10
            m.rod((a + 0.04, 1.27, z), (b - 0.04, 1.27, z), 0.014, STEEL)
        mid = (a + b) / 2
        m.box(mid - 0.21, mid + 0.21, 1.25, 1.29, sill, sill + 0.1, DARK)
    for y in (-0.72, 0.72):
        m.box(-3.32, -3.11, y - 0.14, y + 0.14, 0.47, 1.35, STEEL)
        m.lathe(
            [
                (-3.82, 0.34),
                (-3.74, 0.35),
                (-3.69, 0.28),
                (-3.40, 0.28),
                (-3.37, 0.35),
                (-3.31, 0.35),
            ],
            1.03,
            RED,
            side=y,
            bands={2: TRIM},
        )
        m.box(-3.63, -3.43, y - 0.045, y + 0.045, 1.29, 1.82, STEEL)
    m.box(-2.87, -0.12, -0.11, 0.88, 3.10, 3.29, (206, 214, 215))
    for y in (-0.92, -0.30):
        m.box(-3.27, 1.49, y - 0.055, y + 0.055, 3.11, 3.34, TRIM)
    for i in range(15):
        x = -3.16 + 0.32 * i
        m.rod((x, -0.94, 3.29), (x, -0.3, 3.29), 0.045, TRIM)
    for x in (-2.89, 1.08):
        m.box(x, x + 0.14, -1, -0.21, 3.33, 3.38, RED)


def engine(p, t):
    """A parked LF 20, about 7.5 by 2.5 m, projecting out from the middle bay."""
    m = Mesh(p, -0.65, 0, math.pi + 0.07)
    m.box(-3.09, 3.21, -0.84, 0.84, 0.42, 1.0, DARK)
    pulse = (-1, 0, 1, 0)[int(t * 16) % 4]
    cab(m, pulse)
    lockers(m)
    for x in (-1.54, 2.42):
        m.prism(
            [(x - 0.7, 0.58), (x + 0.7, 0.58), (x + 0.55, 1.18), (x - 0.55, 1.18)],
            -1.26,
            1.26,
            TRIM,
        )
    wheels(m, [(-1.54, 1.29), (2.42, 1.29)], 0.535, 0.33, hub=STEEL)
    m.paint()
    if pulse:
        x, y = m.at(3.03, pulse * 0.89, 3.18)
        p.ground()
        p.oval(x, y, 0.93, 0.7, "#108eff", 3.18)
        p.line([(x - 1.42, y), (x + 1.42, y)], "#50dcff", 0.16, 3.21)
        p.line([(x, y - 1.06), (x, y + 1.06)], "#7deeff", 0.16, 3.21)
        p.oval(x, y, 0.45, 0.32, "#f5ffff", 3.22)
