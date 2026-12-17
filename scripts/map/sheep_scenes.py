"""Grazing on Blumenstraße and a race for the last tuft by the solar panels."""

import math

from dressing_props import ease
from neighbourhood_art import GOLD, INK, LINEN

FLEECE = "#fff8dc"
MUZZLE = "#b57664"
CHASSIS = "#ff6937"
CLOVER = "#378345"
BLOOM = "#d94e74"


def sheep(p, facing, dip, phase, *, spring=0):
    """Stand at (0, 0). The tip of the muzzle carries the stolen tuft."""
    p.ground(0)
    wave = math.sin(math.tau * 3 * phase)
    lift = 1.65 * spring
    rise = lift / 3
    for side in (-1, 1):
        for end in (-1, 1):
            hip = end * (0.66 + 0.39 * abs(facing)) + side * 0.19
            x = hip + end * 0.39 * spring
            y = -0.18 + side * 0.08 - lift - 0.26 * spring
            p.line([(hip, -1.32 - lift), (x, y)], "#77584d", 0.24, 0.25 + rise)
            p.oval(x, y, 0.19, 0.11, INK, 0.05 + rise)

    # About a metre of fleece. Foreshorten it as the lamb turns head-on.
    width = 0.61 + 0.39 * abs(facing)
    back = -1.68 - lift
    p.oval(-1.78 * facing, back + 0.18 * wave, 0.32, 0.32, FLEECE, 0.6 + rise)
    p.oval(0, back, 1.66 * width, 0.86, FLEECE, 0.58 + rise)
    for i in range(12):
        angle = math.tau * i / 12
        dx, dy = 1.38 * width * math.cos(angle), 0.62 * math.sin(angle)
        p.oval(
            dx, back + dy, 0.48, 0.45, "#d5bda2" if dy > 0.25 else FLEECE, 0.6 + rise
        )
    p.oval(0, back, 1.56 * width, 0.79, FLEECE, 0.65 + rise)
    for x, y in ((-0.8, 0.04), (-0.25, 0.27), (0.5, -0.12)):
        p.oval(x * width, back + y, 0.24, 0.16, "#ecdbbd", 0.63 + rise)
        p.oval(x * width, back + y - 0.12, 0.24, 0.16, FLEECE, 0.7 + rise)

    # The neck swings forward as the sheep reaches down.
    x = facing * (1.55 + 0.52 * dip)
    y = back - 0.57 + 1.46 * dip
    z = -y / 3
    p.line([(1.23 * facing, back), (x, y)], "#62453d", 0.93, z)
    for side in (-1, 1):
        ear = x + side * 0.69, y - 0.21 + side * 0.12 * wave
        p.oval(*ear, 0.4, 0.19, INK, z)
        p.oval(*ear, 0.27, 0.08, "#edac89", z)
    p.oval(x, y, 0.63, 0.67, "#503a38", z)
    for side in (-1, 1):
        eye = x + side * 0.25 + facing * 0.11
        p.oval(eye, y - 0.1, 0.12, 0.15, LINEN, z)
        p.oval(eye + facing * 0.04, y - 0.07, 0.068, 0.09, INK, z)
        p.oval(x + 0.23 * side, y - 0.57, 0.31, 0.21, FLEECE, z + 0.16)
    mx, my = x + facing * 0.21, y + 0.34 + 0.05 * math.sin(math.tau * 9 * phase)
    p.oval(mx, my, 0.47, 0.28, MUZZLE, z - 0.1)
    for side in (-1, 1):
        p.oval(mx + side * 0.15, my - 0.05, 0.065, 0.05, INK, z - 0.1)
    return mx, my + 0.2


def meadow(p, phase):
    for x, y in (
        (-11, 3),
        (-5, -5),
        (1, -2),
        (10, 2),
        (7, 5),
        (2, 6),
        (-3, 0),
        (-4.75, 4.7),
    ):
        p.ground(y)
        p.line([(x - 0.32, y - 0.38), (x, y), (x + 0.28, y - 0.6)], "#518344", 0.13)
        p.oval(x + 0.28, y - 0.6, 0.18, 0.15, GOLD, 0.21)
    for x, y, facing, offset in ((-8, -2, 1, 0), (7, -3, -1, 0.47), (5, 4, -1, 0.28)):
        t = (phase + offset) % 1
        dip = ease(t, 0.07, 0.23) - ease(t, 0.68, 0.82)
        sheep(p.moved(x, y), facing, dip, t)

    # A lamb springs over the same clump on the way out and back.
    t = phase * 48
    flight = ease(t, 5, 13) - ease(t, 29, 37)
    turn = ease(t, 16, 23) - ease(t, 40, 47)
    lamb = p.moved(-8 + 7 * flight, 4.7).scaled(0.65)
    sheep(lamb, math.cos(math.pi * turn), 0, phase, spring=4 * flight * (1 - flight))


def robot(p, x, surprise):
    p.ground(0)
    p.oval(x, -0.58, 1.38, 0.55, "#324359", 0.18)
    p.oval(x, -0.88, 1.33, 0.6, CHASSIS, 0.27)
    p.oval(x, -1.14, 0.97, 0.25, "#ff9950", 0.29)
    p.oval(x + 0.38, -1.24, 0.38, 0.17, "#bd3833", 0.33)
    # Large rear wheel with a moving spoke, small caster under the bumper.
    for dx, r in ((-0.96, 0.22), (0.78, 0.41)):
        hub = x + dx
        p.oval(hub, -r, r, r, INK, 0.11)
        p.oval(hub, -r, r * 0.58, r * 0.58, "#97a9ac", 0.12)
        p.line(
            [(hub, -r), (hub + r * math.sin(x / r), -r - r * math.cos(x / r))],
            INK,
            0.09,
        )
    p.oval(x - 0.55, -0.76, 0.67, 0.34, "#26384d", 0.19)
    for eye in (x - 0.89, x - 0.44):
        p.oval(
            eye, -0.76, 0.085 + 0.055 * surprise, 0.14 + 0.1 * surprise, "#91ffdf", 0.2
        )
    if surprise:
        # A floating punctuation mark has no ground shadow.
        p.ground()
        q = p.scaled(surprise, x, -1.82)
        hook = [
            (x + dx, y)
            for dx, y in (
                (-0.61, -3.77),
                (-0.49, -4.06),
                (0, -4.23),
                (0.47, -4.03),
                (0.59, -3.6),
                (0, -3.03),
                (0, -2.62),
            )
        ]
        for colour, width in ((INK, 0.59), ("#fff369", 0.32)):
            q.line(hook, colour, width, 1.3)
            q.oval(x, -2.02, width * 0.59, width * 0.59, colour, 0.7)


def mower(p, phase):
    t = phase * 48
    approach = ease(t, 0, 21) - ease(t, 32, 46)
    startled = ease(t, 19, 23) - ease(t, 30, 34)
    recoil = ease(t, 19, 22) - ease(t, 32, 46)
    x = 7.3 - 5.07 * approach + 0.64 * recoil
    robot(p, x, startled)

    dip = ease(t, 10, 17) - ease(t, 18, 24)
    mx, my = sheep(p.moved(-2.28, 0), 1, dip, phase)
    # The flowering tuft leaves the ground with the muzzle, disappears
    # one bite at a time and grows back only after the mower retreats.
    p.ground(0)
    if t < 18 or t >= 36:
        size = 1 if t < 18 else ease(t, 36, 47)
        tuft = p.scaled(size)
        tilt = 0
    else:
        size = 1 - ease(t, 24, 32)
        tuft = p.moved(mx - 2.28, my).scaled(size)
        tilt = 1.77 * ease(t, 18, 24)
    if size:
        # Turn the flower sideways as it comes free of the soil.
        for i in range(-2, 3):
            angle = tilt + 0.39 * i
            tip = 0.8 * math.sin(angle), -0.8 * math.cos(angle)
            tuft.line([(0, 0), tip], CLOVER, 0.16, 0.2)
        flower = 1.18 * math.sin(tilt + 0.28), -1.18 * math.cos(tilt + 0.28)
        tuft.line([(0, 0), flower], CLOVER, 0.15, 0.31)
        tuft.oval(*flower, 0.33, 0.29, BLOOM, 0.37)
        tuft.oval(*flower, 0.13, 0.11, GOLD, 0.37)


SCENES = [
    (
        "schafweide",
        "Ein Lamm macht Freudensprünge",
        "Blumenstraße",
        (-131, 426),
        8,
        meadow,
    ),
    (
        "rasenmaeher",
        "Mäh gegen Maschine",
        "Solarpark am Waldrand",
        (1356, -553),
        8,
        mower,
    ),
]
