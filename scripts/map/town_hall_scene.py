"""One rather literal municipal seal on the south lawn of the Rathaus."""

import math

from farm_scenes import ease
from neighbourhood_art import COATS, GOLD, INK, SKINS, WOOD, person

SITE = (-23.3, 166.7)
COAT, SHADE, MANE = "#fffdf2", "#acbaca", "#424754"
HALTER, HOOF, SEAL = "#d33540", "#393449", "#d71c39"
PAPER, RULE = "#fffef3", "#517489"


def gelding(p, t):
    swish = math.sin(math.tau * t / 24)
    bow = ease(t, 9, 13) - ease(t, 14, 20)
    proud = ease(t, 18, 25) - ease(t, 37, 45)
    p.ground(-0.25)
    for x, y, front in (
        (-5.3, -0.75, False),
        (-2.51, -0.46, True),
        (-6.2, 0.06, False),
    ):
        knee = x + (0.18 if front else -0.53), y - 1.48
        p.line([(x, -2.95), knee], SHADE, 0.57, 0.68)
        p.line([knee, (x - 0.09, y - 0.24)], COAT if y > 0 else "#8494a2", 0.4, 0.29)
        p.oval(x, y - 0.17, 0.35, 0.19, INK, 0.06)
    tip = -8.52 + 0.55 * swish
    p.poly(
        [
            (-6.34, -4.88),
            (-7.23, -4.72),
            (-7.88, -3.95),
            (-8.04, -2.61),
            (tip - 0.39, -1.34),
            (tip + 0.38, -1.16),
            (-7.44, -2.28),
            (-6.97, -3.68),
        ],
        MANE,
        0.93,
    )
    p.line(
        [(-6.9, -4.64), (-7.55, -4), (-7.78, -2.42), (tip, -1.34)],
        "#90969d",
        0.17,
        0.86,
    )
    p.oval(-3.85, -3.38, 3.37, 1.31, SHADE, 1.08)
    p.oval(-3.85, -3.66, 3.32, 1.33, COAT, 1.22)
    p.oval(-6.03, -3.53, 1.28, 1.61, COAT, 1.17)
    p.oval(-1.83, -3.51, 1.32, 1.64, COAT, 1.16)
    p.oval(-6.07, -2.82, 0.52, 0.76, "#dbe1e3", 0.94)
    for x, y, r in (
        (-6.78, -3.81, 0.18),
        (-6.36, -4.18, 0.27),
        (-5.65, -4.02, 0.16),
        (-5.85, -3.49, 0.21),
        (-5.34, -3.21, 0.12),
        (-4.83, -3.51, 0.18),
    ):
        p.oval(x, y, r, r, "#c5cfd4", 1.17)
    # The poll dips on impact. The red noseband stays on the muzzle.
    x = -0.23 + 0.13 * bow - 0.68 * proud
    y = -5.95 + 0.56 * bow - 0.2 * proud + 0.09 * swish
    p.poly(
        [
            (-2.87, -4.85),
            (x - 0.65, y - 0.63),
            (x + 0.34, y - 0.28),
            (-0.49, -3.53),
            (-1.61, -2.87),
        ],
        COAT,
        1.46,
    )
    p.poly(
        [
            (-3.28, -4.83),
            (x - 1.42, y - 0.66),
            (x - 0.5, y - 0.83),
            (x - 0.77, y + 0.13),
            (x - 1.52, y + 0.51),
            (x - 1.34, y + 0.09),
            (-2.24, -4.97),
        ],
        MANE,
        1.71,
    )
    p.line(
        [(-2.78, -4.96), (x - 1.32, y - 0.39), (x - 0.93, y - 0.52)],
        "#7d8590",
        0.16,
        1.83,
    )
    h = p.moved(x, y)
    for u in (-0.7, 0):
        h.poly(
            [(u - 0.17, -0.46), (u - 0.18 + 0.19 * swish, -1.62), (u + 0.48, -0.67)],
            SHADE,
            2.1,
        )
        h.line([(u + 0.09, -0.61), (u + 0.19 * swish, -1.2)], "#a6746d", 0.12, 2.12)
    h.oval(0, 0, 1.04, 0.94, COAT, 1.83)
    h.poly([(0.82, -0.5), (1.72, 1.16), (1.01, 1.82), (-0.69, 0.67)], COAT, 1.66)
    h.oval(1.34, 1.47, 0.65, 0.53, SHADE, 1.47)
    h.oval(1.7, 1.39, 0.14, 0.12, INK, 1.53)
    h.line([(1.21, 1.78), (1.44, 1.82), (1.84, 1.72)], INK, 0.10, 1.42)
    h.line(
        [(-0.59, -0.76), (-0.54, 0.48), (0.61, 1.44), (1.63, 0.88)], HALTER, 0.23, 1.72
    )
    h.oval(-0.52, 0.47, 0.19, 0.19, GOLD, 1.71)
    h.poly([(-0.66, -0.81), (-0.09, -1.04), (0.92, -0.77), (0.47, -0.38)], MANE, 2)
    if 12 <= t <= 14:
        h.line([(-0.19, 0.05), (0.05, 0.13), (0.23, 0.05)], INK, 0.14, 1.82)
    else:
        h.oval(0.04, 0.04, 0.2, 0.24, INK, 1.82)
        h.oval(0.1, -0.03, 0.022, 0.022, COAT, 1.84)


def foreleg(p, t):
    # The bent knee leads on the way up. The hoof straightens to hit the form.
    raised = ease(t, 3, 9) - ease(t, 16, 21)
    reach = ease(t, 8, 12) - ease(t, 14, 19)
    x, y = -1.49 + raised * 0.82 + reach * 1.36, 0.27 - raised * 2.71 + reach * 1.46
    knee = -1.71 + 1.48 * raised - 0.04 * reach, -1.45 - raised * 1.61 + 0.66 * reach
    ankle = x - 0.16 - 0.28 * reach, y - 0.39
    p.ground(0.27)
    p.oval(-1.85, -3.34, 0.62, 0.94, "#e2e5e3", 1.1)
    p.line([(-1.86, -3.62), knee, ankle], SHADE, 0.62, 0.75)
    p.line([(-1.8, -3.62), knee, ankle, (x, y - 0.27)], COAT, 0.43, 0.69)
    p.oval(*knee, 0.34, 0.31, COAT, 0.84)
    p.oval(x, y - 0.22, 0.45, 0.26, HOOF, (0.5 - y) / 3)
    p.line(
        [(x - 0.32, y - 0.27), (x + 0.22, y - 0.33)], "#736b78", 0.11, (0.56 - y) / 3
    )
    if 12 <= t <= 15:
        d = (t - 12) / 4
        for a, b in ((-0.4, -1.1), (0.48, -0.97), (1.04, -0.56)):
            p.line(
                [
                    (x + a * (0.57 + d), y + b * (0.57 + d)),
                    (x + a * (1.12 + 0.6 * d), y + b * (1.12 + 0.6 * d)),
                ],
                "#ffca32",
                0.21,
                0.6,
            )


def desk(p):
    p.ground(0.93)
    for x in (-0.56, 1.86):
        p.line([(x, -0.85), (x, 0.91)], WOOD, 0.32, 0.19)
    p.poly(
        [(-0.91, -0.64), (2.21, -0.64), (2.21, -0.11), (-0.91, -0.11)], "#925439", 0.27
    )
    p.ground(0.27, rise=1.36)
    p.poly(
        [(-0.91, -0.61), (2.21, -0.61), (2.09, -1.99), (-0.74, -1.99)], "#dca352", 0.42
    )
    p.line([(-0.58, -0.54), (1.92, -0.54)], "#b6a48b", 0.28, 0.45)


def form(p, x, y, tilt, marked):
    # The same page turns from the desk plane towards the viewer.
    def at(a, b):
        # Clip the lower edge inside the file as the last corner slides in.
        return x + a, min(0.5, y + b * (0.44 + 0.56 * tilt))

    z = max(0.26, (0.34 - y) / 3)
    if tilt:
        p.ground(0.36)
    else:
        p.ground(0.36, rise=1.56)
    p.poly([at(-1.25, -1.5), at(1.25, -1.5), at(1.25, 1.5), at(-1.25, 1.5)], PAPER, z)
    p.line([at(-1, -1.16), at(0.91, -1.16)], RULE, 0.17, z)
    p.line([at(-1, -0.84), at(0.24, -0.84)], RULE, 0.09, z)
    if marked:
        shoe = [
            at(0.69 * math.cos(a), 0.22 + 0.79 * math.sin(a))
            for a in (i * math.pi / 10 for i in range(-2, 13))
        ]
        p.line(shoe, SEAL, 0.4, z)
        for side in (-1, 1):
            p.line([at(0.4 * side, -0.41), at(0.94 * side, -0.41)], SEAL, 0.29, z)
        if tilt > 0.6:
            for i in (3, 5, 7, 9, 11):
                p.oval(*shoe[i], 0.069, 0.069, PAPER, z)


def clerk(p, t):
    pick = ease(t, 15, 20)
    lift = ease(t, 20, 28)
    file = ease(t, 36, 45)
    praise = ease(t, 28, 31) - ease(t, 35, 38)
    crouch = pick - lift + 0.57 * (ease(t, 38, 44) - ease(t, 44, 48))
    x, y = (
        0.68 + 1.91 * ease(t, 19, 25) + 0.76 * ease(t, 36, 41),
        -1.21 - 2.95 * lift + 4.78 * file,
    )
    at = person(
        p,
        4.76 - 0.45 * crouch,
        0.24,
        0,
        facing=-1,
        hands=(None, None),
        shirt_colour=3,
        lean=-0.46 * crouch,
        gaze=0.11 * crouch,
        seated=crouch,
    )
    # Jacket, tie and wire-rim spectacles.
    p.poly([at(-0.21, -4.51), at(0.47, -4.48), at(0.24, -3.43)], PAPER, 1.14)
    p.line([at(0.16, -4.35), at(0.19, -3.25)], "#85383a", 0.19, 1.13)
    p.line([at(-0.12, -5.24), at(0.42, -5.26 + 0.11 * crouch)], INK, 0.10, 1.48)
    eye = at(0.43, -5.26 + 0.11 * crouch)
    p.oval(*eye, 0.23, 0.22, INK, 1.48)
    p.oval(*eye, 0.16, 0.15, "#ecd5ac", 1.49)
    p.oval(eye[0] - 0.06, eye[1] + 0.03, 0.079, 0.084, INK, 1.51)
    skin = SKINS[0][0]

    def sleeve(side, hand):
        start = at(side * 0.57, -4.28)
        elbow = (hand[0] + start[0]) / 2 - side * 0.28, (hand[1] + start[1]) / 2 + 0.41
        p.line([start, elbow, hand], COATS[3][1], 0.54, 0.89)
        p.line([elbow, hand], COATS[3][0], 0.39, 0.84)
        p.oval(*hand, 0.24, 0.25, skin, 0.8)

    free = at(-0.99 - 0.89 * praise, -2.61 - 2.43 * praise)
    sleeve(-1, free)
    if praise:
        p.line([free, (free[0] - 0.09, free[1] - 0.61 * praise)], skin, 0.23, 1.29)
        p.oval(free[0] + 0.13, free[1], 0.24, 0.26, skin, 1.26)
    grip = pick - ease(t, 44, 48)
    a, b = at(0.93, -2.54)
    hand = a + (x + 1.15 - a) * grip, b + (y - 0.18 - 1.17 * file - b) * grip
    sleeve(1, hand)
    if 12 <= t < 45:
        form(p, x, y, lift, True)
        if grip:
            p.oval(*hand, 0.23, 0.23, skin, (0.3 - hand[1]) / 3)
    # The file swallows the signed sheet. A fresh one waits on the stool.
    p.ground(1.05)
    p.poly([(1.96, -0.96), (4.75, -0.96), (4.75, 1.04), (1.96, 1.04)], "#335b58", 0.29)
    p.poly([(1.99, -0.75), (4.72, -0.75), (4.72, 0.84), (1.99, 0.84)], "#437f72", 0.3)
    p.line([(2.17, -0.57), (4.53, -0.57)], "#98bc92", 0.14, 0.42)
    p.line([(2.99, 0.04), (3.69, 0.04)], GOLD, 0.28, 0.25)
    p.oval(3.35, 0.03, 0.07, 0.07, WOOD, 0.27)


def stamp(p, phase):
    t = phase * 48
    gelding(p, t)
    desk(p)
    form(p, 0.68, -1.21, 0, False)
    clerk(p, t)
    foreleg(p, t)


SCENES = [
    ("amtsschimmel", "Der Amtsschimmel stempelt ab", "Rathaus Kißlegg", SITE, 6, stamp)
]
