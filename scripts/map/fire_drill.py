"""The visiting Füchse practise with a hose. One duck takes the express route."""

from dressing_props import ease
from fire_engine import engine
from keeper_dressing import window
from neighbourhood_art import INK, LINEN, person
from scene_dressing import Dressing, Part

HOSE, TRACER = "#b74129", "#ff9141"
HELMET, STRIP = "#fffaad", "#e3ef45"
WATER, FOAM = "#189cd6", "#d9ffff"
POOL, HELM = (3.4, -0.75), (10.4, -6.62)


def hardhat(p, at, size):
    p.oval(*at(0.01, -6.02), 0.85 * size, 0.54 * size, "#a89f58", 1.73 * size)
    p.oval(*at(0.06, -6.04), 0.81 * size, 0.6 * size, HELMET, 1.8 * size)
    p.line([at(-0.74, -5.69), at(0.97, -5.56)], INK, 0.24 * size, 1.66 * size)
    p.line([at(-0.81, -5.59), at(1.09, -5.47)], HELMET, 0.18 * size, 1.69 * size)


def firefighter(p, x, y, facing, hands, surprise=0):
    at = person(p, x, y, 3, facing=facing, hands=(None, None), gaze=-0.09 * surprise)
    p.poly(
        [at(-0.76, -4.58), at(0.66, -4.53), at(0.77, -2.36), at(-0.7, -2.36)],
        "#233745",
        1.1,
    )
    for h in (-3.81, -2.72):
        p.line([at(-0.71, h), at(0.69, h + 0.07)], STRIP, 0.23, -h / 3)
    p.line([at(0.18, -4.5), at(0.21, -2.44)], "#abbabd", 0.1, 1.07)
    for side, hand in zip((-1, 1), hands, strict=True):
        a, b = hand
        p.line([at(side * 0.57, -4.31), at(a, b)], "#2b4255", 0.49, 1.1)
        p.oval(*at(a * 0.73 + side * 0.15, b * 0.73 - 1.15), 0.27, 0.22, STRIP, 1.08)
        p.oval(*at(a, b), 0.27, 0.27, "#4c3730", 1.01)
        p.line(
            [at(side * 0.42 - 0.21, -0.98), at(side * 0.42 + 0.27, -0.98)],
            STRIP,
            0.21,
            0.3,
        )
    hardhat(p, at, 1)


def duck(p, x, y):
    """Large fairground bath duck, about half a metre across, anchored at its base."""
    z = max(0.1, -y / 3)
    p.ground(0)
    p.poly(
        [(x + 0.18, y - 0.57), (x + 1.05, y - 0.98), (x + 0.78, y - 0.23)], "#ffbb15", z
    )
    p.oval(x, y - 0.47, 0.92, 0.49, "#ffbe00", z + 0.13)
    p.oval(x + 0.11, y - 0.52, 0.53, 0.29, "#ffed47", z + 0.16)
    p.oval(x - 0.57, y - 1.11, 0.55, 0.53, "#ffda12", z + 0.34)
    p.oval(x - 1.10, y - 1.00, 0.36, 0.17, "#fa5313", z + 0.31)
    p.oval(x - 0.74, y - 1.25, 0.11, 0.12, "#302322", z + 0.39)


def flight(t):
    # The stream launches the duck. It bobs once on the helmet, then the
    # firefighter tosses it back with a flick of both hands.
    if t < 0.25 or t >= 0.91:
        return POOL
    if 0.5 <= t < 0.71:
        return HELM[0], HELM[1] - 0.49 * window(t, 0.5, 0.54, 0.55, 0.59)
    u = (t - 0.25) / 0.25 if t < 0.5 else (0.91 - t) / 0.20
    height = 6.3 if t < 0.5 else 3.8
    return (
        POOL[0] + (HELM[0] - POOL[0]) * u,
        POOL[1] + (HELM[1] - POOL[1]) * u - height * 4 * u * (1 - u),
    )


def jet(p, t, nozzle):
    """An advancing front and trailing end keep the jet attached at full pressure."""
    start, stop = ease(t, 0.36, 0.47), ease(t, 0.07, 0.21)
    if stop <= start:
        return
    p.ground()

    def drop(u):
        return (
            nozzle[0] + (POOL[0] - nozzle[0]) * u,
            nozzle[1] + (POOL[1] - nozzle[1]) * u - 2.45 * 4 * u * (1 - u),
        )

    line = [drop(start + (stop - start) * i / 22) for i in range(23)]
    p.line(line, WATER, 0.48, 1.04)
    p.line([(x, y - 0.11) for x, y in line], "#7de8ff", 0.26, 1.05)
    for i in range(9):
        u = (i / 9 + 4 * t) % 1
        if start < u < stop:
            x, y = drop(u)
            p.oval(x, y - 0.1, 0.21, 0.12, FOAM, 1.07)
            p.oval(x + 0.14, y + 0.33 + 0.14 * (i % 3), 0.12, 0.10, "#6ee4ff", 1.0)


def foxes(p, t):
    """Three visitors follow the flight. The last one jumps a beat late."""
    for i, colour in enumerate((2, 1, 4)):
        cheer = window(t - 0.036 * i, 0.31, 0.46, 0.61, 0.79)
        hop = 0.81 * window(t, 0.51, 0.58, 0.60, 0.68) if i == 2 else 0
        at = person(
            p,
            -10.31 + 2.8 * i,
            -7.25 - hop,
            colour,
            size=0.65,
            airborne=hop,
            gaze=-0.13 * cheer,
            lean=0.22 * cheer,
            hands=(
                (-0.81 - 0.66 * cheer, -2.59 - 2.87 * cheer),
                (1.63, -3.49 - 2.38 * cheer),
            ),
        )
        # A pair of felt ears on the orange headband.
        p.line([at(-0.57, -5.69), at(0.54, -5.77)], "#ff7634", 0.19, 1.17)
        for side in (-1, 1):
            p.poly(
                [at(side * 0.1, -5.84), at(side * 0.68, -6.73), at(side * 0.63, -5.67)],
                "#f46721",
                1.27,
            )


def drill(p, t):
    foxes(p, t)
    surprised = window(t, 0.4, 0.51, 0.76, 0.88)
    toss = window(t, 0.59, 0.69, 0.73, 0.81)
    pump = window(t, 0.01, 0.13, 0.38, 0.48)
    firefighter(
        p,
        HELM[0],
        0,
        -1,
        (
            (
                -0.92 - 0.99 * surprised + 1.16 * toss,
                -2.37 - 2.56 * surprised - 1.72 * toss,
            ),
            (
                1.01 + 0.81 * surprised - 1.08 * toss,
                -2.39 - 2.86 * surprised - 1.55 * toss,
            ),
        ),
        surprised,
    )
    firefighter(p, -9.6, -0.57, 1, ((1.28, -2.05), (1.54, -2.61)), surprised)
    # The child and instructor hold the same branch pipe.
    p.ground(0)
    hose = [
        (-11.5, 0.48),
        (-10.22, 0.57),
        (-9.28, -0.16),
        (-8.74, -2.14),
        (-7.3, -2.41),
    ]
    p.line(hose, HOSE, 0.46, 0.44)
    p.line(hose, TRACER, 0.18, 0.46)
    grip = (1.61, -3.18 - 0.88 * pump)
    child = person(
        p,
        -7.72,
        0.36,
        0,
        size=0.68,
        lean=-0.24 * pump,
        hands=((0.45, -3.61), grip),
        gaze=-0.13 * surprised,
    )
    hardhat(p, child, 0.68)
    x, y = child(*grip)
    tip = (x + 0.84, y - 0.28 * pump)
    p.line([(-7.74, -2.06), tip], INK, 0.46, 0.81)
    p.line([(-7.44, -2.19), (x, y - 0.13)], "#abc5cf", 0.17, 0.87)
    p.oval(*tip, 0.24, 0.29, "#c32f22", 0.9)
    # Low blue paddling pool.
    p.ground(0.51)
    p.oval(3.4, 0, 2.38, 1.08, "#285389", 0.21)
    p.oval(3.4, -0.64, 2.4, 1.11, "#55cef7", 0.24)
    p.oval(3.4, -0.64, 2.04, 0.8, "#197fb3", 0.27)
    p.oval(3.4, -0.52, 1.85, 0.55, "#68ccef", 0.29)
    jet(p, t, tip)
    splash = window(t, 0.18, 0.24, 0.44, 0.54) + window(t, 0.89, 0.92, 0.94, 1)
    if splash:
        p.ground()
        for i in range(12):
            u = (t * 5 + i * 0.17) % 1
            r = splash * (1.9 + 0.44 * (i % 3))
            p.oval(
                POOL[0] + (-1) ** i * r * u,
                POOL[1] - (i % 4 + 1) * 0.84 * 4 * u * (1 - u) * splash,
                0.13,
                0.20,
                FOAM if i % 3 else WATER,
                0.94,
            )
    duck(p, *flight(t))


def apron(p):
    p.ground()
    p.wash(p.ring(3.35, 0.46, 5.6, 2.44), (46, 104, 144, 82), 0.48)
    for x, y in [(4.18, 1.61), (6.8, 0.45), (0.14, 0.2), (2.57, 2.05)]:
        p.line([(x - 0.43, y), (x + 0.55, y - 0.16)], "#c5e0e3", 0.13, 0.02)
    # Trace the hose to the rear coupling of the LF 20, behind the children.
    line = [
        (12.74, -24.65),
        (13.45, -22.67),
        (16.3, -21.5),
        (17.2, -19.94),
        (16.92, -18.48),
        (14.3, -16.29),
        (9.31, -14.53),
        (4.87, -14.07),
        (-8.51, -12.68),
        (-12.6, -11.51),
        (-14.69, -9.94),
        (-15.27, -7.47),
        (-14.87, -4.81),
        (-15.56, -2.87),
        (-15.1, -1.23),
        (-14.16, -0.19),
        (-13.04, 0.26),
        (-11.48, 0.48),
    ]
    p.line(line, HOSE, 0.47, 0.05)
    p.line(line, TRACER, 0.2, 0.06)
    p.line([(-3.52, -13.21), (-2.78, -13.27)], "#515f62", 0.49, 0.08)
    for x, y in [(-14.03, 3.8), (13.66, 3.1), (14.01, -10.65)]:
        p.ground(y)
        p.oval(x, y, 0.82, 0.39, INK, 0.06)
        p.poly(
            [(x - 0.53, y), (x - 0.09, y - 1.9), (x + 0.1, y - 1.9), (x + 0.5, y)],
            "#ff5227",
            0.36,
        )
        p.line([(x - 0.26, y - 0.93), (x + 0.27, y - 0.93)], LINEN, 0.28, 0.4)


SCENES = [
    (
        "feuerwehr",
        "Löschübung mit Badeente",
        "Feuerwehrhaus Kißlegg",
        (244.6, 276.6),
        6,
        drill,
    )
]
DRESSING = {
    "feuerwehr": Dressing(
        area=(-19, -26, 39, 33),
        ground=apron,
        parts=(Part("lf20", (4, 7.7), engine, frames=16),),
    )
}
