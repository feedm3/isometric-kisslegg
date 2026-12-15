"""Meadow tales in the eastern hamlets. See docs/cosmic-scenes.md."""

import math

from neighbourhood_art import CORAL, GOLD, INK, LEAF, LINEN, WOOD, person
from village_scenes import ease

SPACE = "#254359"
SILVER = "#bacfd1"
GLASS = "#68d7df"
PILOT = "#a9df61"
CHEESE = "#ffcc36"
SHELL = "#dc4733"
TYRE = "#314050"
DROPS = "#32a6cf"
PETAL = "#ffbd22"
CAN = "#257f89"
FLEECE = "#fff8dc"
HOOP = "#d42b48"


def sparkle(p, x, y, radius):
    for sx, sy in ((0.95, 0.18), (0.18, 1.15)):
        a, b = radius * sx, radius * sy
        p.poly([(x - a, y), (x, y - b), (x + a, y), (x, y + b)], "#fff9b7", 3.8)


def emmental(p, x, y, z):
    p.poly(
        [
            (x - 1.83, y),
            (x + 1.48, y - 0.24),
            (x + 1.48, y - 1.63),
            (x - 1.83, y - 1.24),
        ],
        "#df8120",
        z,
    )
    p.poly(
        [
            (x - 1.83, y - 0.13),
            (x + 1.33, y - 0.35),
            (x + 1.33, y - 1.59),
            (x - 1.83, y - 1.24),
        ],
        CHEESE,
        z,
    )
    p.poly(
        [(x - 1.83, y - 1.24), (x + 1.33, y - 1.59), (x + 0.63, y - 2.37)],
        "#fff08c",
        z + 0.2,
    )
    for dx, dy, r in (
        (-0.98, -0.84, 0.23),
        (0.13, -0.54, 0.18),
        (0.86, -1.13, 0.29),
        (0.33, -1.73, 0.14),
    ):
        p.oval(x + dx, y + dy, r, r * 0.79, "#df8a1b", z + 0.3)


def saucer(p, x, y, lift, t):
    z = 1 + lift / 3
    p.ground(y + 2.91 + lift)
    for side in (-1, 1):
        a = x + side * 4.05
        p.line([(x + side * 2.7, y + 0.66), (a, y + 2.86)], SPACE, 0.47, z - 0.47)
        p.line([(x + side * 2.7, y + 0.66), (a, y + 2.86)], SILVER, 0.16, z - 0.47)
        p.oval(a, y + 2.9, 0.95, 0.31, SPACE, z - 0.93)
        p.oval(a, y + 2.76, 0.8, 0.18, "#68818b", z - 0.88)
    # A ribbed aluminium skirt, a polished lip and a travelling row of lights.
    # The disc is level, so its shadow keeps the full ellipse.
    p.ground(0, rise=2.6 + lift)
    for dy, rx, ry, c in (
        (0.93, 4.41, 1.31, SPACE),
        (0.55, 6.12, 1.55, "#496982"),
        (0.27, 6.58, 1.38, SPACE),
        (0.12, 6.6, 1.30, GLASS),
        (-0.29, 6.48, 1.5, SPACE),
        (-0.49, 6.16, 1.44, SILVER),
        (-0.8, 5.22, 1.15, "#f4f4d8"),
        (-1, 4.69, 0.99, "#8ba3ab"),
    ):
        p.oval(x, y + dy, rx, ry, c, z)
    for i in range(-3, 4):
        dx = i * 1.63
        dy = 1.03 - 0.032 * dx**2
        p.oval(x + dx, y + dy, 0.51, 0.36, SPACE, z)
        p.oval(
            x + dx,
            y + dy,
            0.33,
            0.23,
            ("#ff684a" if (i - int(t * 24)) % 3 else "#fff997"),
            z,
        )
    # Transparent-looking bubble with a curious passenger behind the rim.
    # It rides on the disc: its shadow is a bump beyond the disc's ellipse.
    p.ground(0, rise=4.85 + lift)
    p.oval(x, y - 2.25, 3.54, 3.13, SPACE, z + 0.6)
    p.oval(x, y - 2.33, 3.36, 2.88, GLASS, z + 0.72)
    p.oval(x + 0.36, y - 2.06, 2.94, 2.4, "#399aa9", z + 0.7)
    p.line(
        [(x - 2.67, y - 3.1), (x - 2.34, y - 3.78), (x - 1.68, y - 4.25)],
        "#edffff",
        0.37,
        z + 1,
    )
    gaze = ease(t, 0.27, 0.54) - ease(t, 0.66, 0.84)
    a, b = x + 0.41 - 0.32 * gaze, y - 2.33 + 0.36 * gaze
    for side in (-1, 1):
        tip = (a + side * 1.25, b - 1.86)
        p.line([(a + side * 0.57, b - 0.8), tip], SPACE, 0.15, z + 1)
        p.oval(*tip, 0.26, 0.23, PILOT, z + 1.32)
    p.oval(a, b, 1.62, 1.38, "#488b53", z + 0.73)
    p.oval(a, b - 0.12, 1.46, 1.31, PILOT, z + 0.76)
    for side in (-1, 1):
        eye = a + side * 0.66 + 0.22 * (1 - gaze)
        p.oval(eye, b - 0.31, 0.39, 0.56, SPACE, z + 0.84)
        p.oval(
            eye + 0.12 * (1 - gaze),
            b - 0.41 - 0.15 * gaze,
            0.135,
            0.15,
            "white",
            z + 0.88,
        )
    p.oval(a + 0.06, b + 0.45, 0.28, 0.09 + 0.22 * gaze, SPACE, z + 0.73)
    p.oval(x, y - 0.48, 3.86, 0.52, SPACE, z + 0.45)
    p.line(
        [(x - 3.32, y - 0.39), (x, y - 0.14), (x + 3.32, y - 0.39)],
        SILVER,
        0.19,
        z + 0.47,
    )


def cheese_landing(p, t):
    # The tractor beam overshoots. A whole wedge perches on the cockpit.
    airborne = 1 - ease(t, 0, 0.24) + ease(t, 0.78, 1)
    lift = 8.8 * airborne
    x, y = -2.94 - 1.45 * airborne, -2.91 - lift
    pickup = ease(t, 0.29, 0.51)
    drop = ease(t, 0.64, 0.83)
    travel = pickup - drop
    arc = math.sin(math.pi * travel)
    cx = 6.56 + (x - 6.56) * travel + 2.3 * arc
    cy = 0.53 - 8.65 * travel - 3.21 * arc
    if 0.23 < t < 0.45:
        beam = (x + 2.94, y - 1.96)
        p.poly([beam, (cx + 2, cy), (cx - 1.63, cy + 0.42)], (152, 254, 232, 169), 0.84)
        p.line([beam, (cx + 2, cy)], "#b6ffff", 0.15, 0.88)
        for i in range(3):
            f = (i / 3 - 6 * t) % 1
            p.oval(
                beam[0] + f * (cx - beam[0]),
                beam[1] + f * (cy - beam[1]),
                0.13,
                0.13,
                "#f7ffff",
                1.3,
            )
    p.poly([(3.14, 0.2), (6.68, -1.38), (10.36, 0.42), (6.71, 2.13)], "#c74038")
    for direction in (-1, 1):
        for i in (-1, 0, 1):
            p.line(
                [
                    (4.9 + i * 0.83, 0.32 + direction * (0.8 + i * 0.38)),
                    (8.54 + i * 0.83, 0.32 + direction * (-0.8 + i * 0.38)),
                ],
                LINEN,
                0.26,
                0.12,
            )
    saucer(p, x, y, lift, t)
    p.ground(0.53)
    emmental(p, cx, cy, 0.12 + (0.53 - cy) / 3)
    p.ground()
    if 0.44 < t < 0.72:
        for i, (dx, dy) in enumerate(((-2.39, -1.45), (2.47, -1.92), (1.85, 0.04))):
            sparkle(
                p, cx + dx, cy + dy, 0.39 + 0.28 * math.cos(10 * math.pi * t + i * 2)
            )


def pit_stop(p, t):
    # The mechanic pumps the shell up like a tyre. Escaping air gives the
    # snail a short burst of speed, then the elastic hose pulls it back.
    push = math.sin(math.pi * min(3, t * 5)) ** 2
    launch = ease(t, 0.58, 0.72)
    # Exaggerate the uninflated shell to 25 cm to keep the spiral visible
    # at zoom six. It still fits below the mechanic's knee.
    size = 0.30
    x = -2.7 + 8.45 * (launch - ease(t, 0.79, 47 / 48))
    snail = p.scaled(size, x=x)
    r = 1.62 + 0.61 * sum(ease(t, n / 5, n / 5 + 0.1) for n in range(3)) - 1.83 * launch
    p.ground(-0.33)
    p.line([(7.23, -0.29), (7.23, -7.72)], WOOD, 0.23, 1.1)

    def corner(i, j):
        flutter = 0.28 * math.sin(1.09 * i + math.tau * t) * i / 5
        return 7.23 + i * 0.68, -7.57 + 0.66 * j + flutter

    for col in range(5):
        for row in range(3):
            p.poly(
                [
                    corner(col, row),
                    corner(col + 1, row),
                    corner(col + 1, row + 1),
                    corner(col, row + 1),
                ],
                LINEN if (row + col) % 2 else TYRE,
                2.2,
            )
    # The hose stays attached as the snail reaches the flag.
    p.ground()
    p.line(
        [(-6.48, -0.17), (-5.72, 0.69), (-4.3, 0.77), (x, -1.98 * size)],
        TYRE,
        0.15,
        0.08,
    )
    p.ground(0.21)
    p.oval(-6.5, 0.21, 1, 0.25, TYRE, 0.04)
    p.line([(-6.5, -0.05), (-6.5, -3.92 + push * 1.28)], SILVER, 0.27, 0.64)
    p.line([(-6.5, -0.05), (-6.5, -2.26)], CORAL, 0.64, 0.41)
    p.line([(-6.62, -0.28), (-6.62, -2.1)], GOLD, 0.14, 0.56)
    p.line(
        [(-7.3, -3.92 + push * 1.28), (-5.66, -3.92 + push * 1.28)], TYRE, 0.29, 1.04
    )
    person(
        p,
        -8.32,
        0.19,
        2,
        lean=0.53 + 0.67 * push,
        hands=((0.89, -4.11 + push * 1.28), (1.75, -4.11 + push * 1.28)),
    )
    snail.ground(0.37)
    racing_snail(snail, x, r, launch)


def racing_snail(p, x, r, launch):
    # Broad foot and eye stalks stream backwards at speed.
    speed = math.sin(math.pi * launch)
    p.oval(x + 0.63, -0.26, 3.89, 0.59, "#266c65", 0.21)
    p.oval(x + 0.68, -0.46, 3.76, 0.51, "#54b89a", 0.33)
    head = x + 3.85 - 0.42 * speed
    p.line([(x + 3, -0.56), (head, -1.95)], "#54b89a", 1.25, 0.48)
    p.oval(head, -2.22, 1.03, 0.86, "#7dcc9f", 0.67)
    for side in (-1, 1):
        eye = head + 0.65 * side - 0.88 * speed
        p.line([(head + side * 0.36, -2.63), (eye, -3.91)], "#236a58", 0.21, 0.92)
        p.oval(eye, -3.91, 0.46, 0.49, TYRE, 1.2)
        p.oval(eye, -3.91, 0.36, 0.38, LINEN, 1.2)
        p.oval(eye + 0.13, -3.94, 0.18, 0.22, TYRE, 1.2)
    p.line(
        [(head + 0.04, -2.12), (head + 0.27, -1.97), (head + 0.63, -2.17)],
        TYRE,
        0.12,
        0.62,
    )
    y = -0.63 - r
    p.oval(x, y, r, r, "#963231", 0.86)
    p.oval(x, y - 0.13, r - 0.14, r - 0.15, SHELL, 0.87)
    spiral = []
    for i in range(49):
        a = i * math.tau / 28 + launch * math.tau
        radius = r * (0.055 + i * 0.015)
        spiral.append((x + radius * math.cos(a), y + radius * math.sin(a)))
    p.line(spiral, "#ffbf6c", 0.27, 0.91)
    p.oval(x - r * 0.49, y - r * 0.56, 0.23, 0.17, LINEN, 1.11)
    if 0 < launch < 1:
        for i in range(3):
            p.line(
                [
                    (x - r - 0.3, y + i * 0.52),
                    (x - r - 0.4 - speed * (1.9 - i * 0.5), y + i * 0.52),
                ],
                LINEN,
                0.18,
                0.62,
            )


def sunflower(p, t):
    # A trickle of water produces a giant flower. The flower reciprocates.
    tip = ease(t, 0.05, 0.18) - ease(t, 0.33, 0.46)
    grow = ease(t, 0.22, 0.47) - ease(t, 0.84, 1)
    bow = ease(t, 0.46, 0.6) - ease(t, 0.75, 0.86)
    splash = ease(t, 0.63, 0.69) - ease(t, 0.78, 0.9)
    person(
        p,
        -4.3,
        0,
        0,
        lean=0.41 * tip - 0.53 * splash,
        gaze=-0.09 * grow,
        hands=((-1.07, -2.78 - 2.76 * splash), (1.27, -3.04 - 1.72 * tip)),
    )
    x, y = -2.03, -2.52 - 1.67 * tip
    p.line(
        [
            (x - 0.7, y - 0.25),
            (x - 0.73, y - 1.12),
            (x + 0.54, y - 1.12),
            (x + 0.62, y - 0.29),
        ],
        CAN,
        0.23,
        1.15,
    )
    p.line([(x + 0.59, y + 0.19), (x + 2.65, y - 1.09 + 1.43 * tip)], CAN, 0.39, 1)
    p.oval(x + 2.61, y - 1.08 + 1.42 * tip, 0.39, 0.29, GOLD, 1.19)
    p.oval(x, y + 0.51, 1.1, 0.39, "#215a66", 0.7)
    p.poly(
        [
            (x - 1.07, y - 0.64),
            (x + 1.08, y - 0.55),
            (x + 1.07, y + 0.56),
            (x - 1.08, y + 0.52),
        ],
        CAN,
        0.87,
    )
    p.oval(x, y - 0.54, 1.08, 0.29, "#6dc6b7", 1.07)
    p.line([(x - 0.72, y - 0.28), (x - 0.72, y + 0.41)], "#8be1cf", 0.16, 0.94)
    if 0.12 < t < 0.35:
        for i in range(5):
            f = (t * 11 + i / 5) % 1
            p.oval(0.66 + 2.9 * f, -3.84 + 3.68 * f**2, 0.12, 0.2, DROPS, 0.59)
    a = 4.18 - 4.9 * bow
    b = -1.52 - 11.35 * grow + 3.41 * bow
    p.ground(0)
    p.line([(3.93, 0), (4.36, b * 0.52), (4.21, b * 0.78), (a, b)], LEAF, 0.4, 1.03)
    for side in (-1, 1):
        l = 1.04 + grow * 1.4
        h = b * (0.38 + 0.10 * side)
        p.poly(
            [
                (4.26, h),
                (4.26 + side * l * 0.43, h - l * 0.61),
                (4.26 + side * l, h - l * 0.7),
                (4.26 + side * l * 0.68, h - l * 0.09),
            ],
            "#54914d",
            0.5 - h / 4,
        )
        p.line(
            [(4.26, h), (4.26 + side * l * 0.8, h - l * 0.47)], LEAF, 0.13, 0.55 - h / 4
        )
    r = 0.47 + grow * 2.76
    for i in range(14):
        angle = i * math.pi / 7 + 0.32 * bow
        c, s = math.cos(angle), math.sin(angle)
        p.poly(
            [
                (a + r * (c * d - s * w), b + r * (s * d + c * w))
                for d, w in (
                    (0.31, 0),
                    (0.62, 0.19),
                    (0.99, 0.1),
                    (1.13, 0),
                    (0.95, -0.1),
                    (0.67, -0.18),
                )
            ],
            PETAL if i % 2 else "#ffde4f",
            0.32 - b / 3,
        )
    p.oval(a, b, 0.55 * r, 0.55 * r, WOOD, 0.33 - b / 3)
    p.oval(a, b, 0.46 * r, 0.46 * r, "#b56428", 0.33 - b / 3)
    if grow > 0.44:
        for side in (-1, 1):
            p.oval(
                a + 0.19 * r * side - 0.2 * bow,
                b - 0.09 * r,
                0.13 * r,
                0.14 * r,
                INK,
                2.31,
            )
        p.oval(
            a - 0.17 * bow, b + 0.18 * r, 0.15 * r, 0.054 * r + 0.19 * bow, INK, 2.21
        )
    for i in range(7):
        f = (t - 0.59 - i * 0.016) / 0.115
        if 0 < f < 1:
            p.oval(
                -1.04 - 3.55 * f,
                -8.87 + 3.15 * f * f - 0.81 * math.sin(math.pi * f),
                0.22,
                0.31,
                DROPS,
                2.5,
            )
    if splash:
        for i in range(-3, 4):
            p.oval(
                -4.75 + 0.48 * i * splash,
                -5.7 - splash * (1.6 - 0.25 * abs(i)),
                0.13,
                0.16,
                DROPS,
                1.76,
            )


def hoop_half(p, front):
    # The far arc is behind the jumper and the near arc crosses the fleece.
    def at(j):
        a = math.pi * j / 12
        return (1 if front else -1) * 1.62 * math.sin(a), -5.69 + 3.22 * math.cos(a)

    for i in range(12):
        p.line([at(i), at(i + 0.5), at(i + 1)], HOOP if i % 2 else LINEN, 0.42, 1.76)


def woolly_jump(p, t):
    # Keep the fleece, ring and jumper together at sheep scale.
    p = p.scaled(0.7)
    # A ballistic leap in either direction, with the apex at the ring.
    there = min(1, max(0, (t - 0.08) / 0.34))
    back = min(1, max(0, (t - 0.57) / 0.34))
    travel = there - back
    x = -6.93 + 13.86 * travel
    spring = 4 * travel * (1 - travel)
    lift = 3.53 * spring
    y = -2.05 - lift
    facing = math.cos(math.pi * (ease(t, 0.43, 0.55) - ease(t, 0.92, 1)))
    wool_x = min(0, x)
    wool_y = y if x < 0 else -5.58
    p.ground(0)
    p.line([(0, 0), (0, -2.54)], "#425972", 0.42, 0.51)
    p.oval(0, 0, 1.02, 0.23, "#425972", 0.09)
    hoop_half(p, False)
    p.ground(0)
    # The sheep's coat catches on the rim. It jumps back into it on the return.
    for side in (-1, 1):
        for leg in (-1, 1):
            foot = x + side * 1.13 + leg * 0.26 + side * 0.52 * spring
            h = y + 1.87 - 0.35 * spring + leg * 0.1
            p.line([(x + side, h - 1.17), (foot, h)], "#82604d", 0.36, 0.26 + lift / 3)
            p.oval(foot, h, 0.34, 0.22, INK, 0.09 + lift / 3)
    p.oval(x, y, 2.09, 1.08, "#eab294", 0.58 + lift / 3)
    p.oval(x, y - 0.34, 1.62, 0.56, "#f5c5a5", 0.65 + lift / 3)
    p.oval(
        x - 2.06 * facing,
        y - 0.34 + 0.25 * math.sin(math.tau * 5 * t),
        0.53,
        0.39,
        FLEECE,
        0.77 + lift / 3,
    )
    puff = 1 + 0.09 * math.sin(8 * math.pi * t) if x > 0 else 1
    for i in range(13):
        angle = i * math.tau / 13
        dx = 1.7 * math.cos(angle)
        dy = 0.87 * math.sin(angle)
        p.oval(
            wool_x + dx,
            wool_y + dy,
            0.81 * puff,
            0.83 * puff,
            "#decab1" if dy > 0.44 else FLEECE,
            0.63 + (-2.05 - wool_y) / 3,
        )
    p.oval(wool_x, wool_y, 1.86, 1.2, FLEECE, 0.63 + (-2.05 - wool_y) / 3)
    # Offset the ears and fold the forelock over the face.
    a, b = x + 2.26 * facing, y - 0.66 + 0.16 * math.cos(8 * math.pi * t)
    p.line(
        [(a - 0.64, b + 0.57), (a, b + 1.46), (a + 0.64, b + 0.57)],
        CORAL,
        0.18,
        0.61 + lift / 3,
    )
    p.oval(a, b + 1.49, 0.33, 0.31, GOLD, 0.54 + lift / 3)
    for side in (-1, 1):
        p.oval(a + side * 0.86, b - 0.47, 0.62, 0.26, "#835145", 0.97 + lift / 3)
        p.oval(a + side * 0.86, b - 0.49, 0.4, 0.14, "#eeae9c", 0.97 + lift / 3)
    p.oval(a, b, 0.91, 1.12, "#593e3c", 1.02 + lift / 3)
    p.oval(a + 0.12 * facing, b + 0.56, 0.69, 0.49, "#a87360", 0.97 + lift / 3)
    for side in (-1, 1):
        eye = a + 0.34 * side + 0.09 * facing
        p.oval(eye, b - 0.12, 0.23, 0.26, LINEN, 1.1 + lift / 3)
        p.oval(eye + 0.033 * facing, b - 0.08, 0.13, 0.16, INK, 1.11 + lift / 3)
        p.oval(
            a + 0.14 * facing + side * 0.22,
            b + 0.56,
            0.094,
            0.108,
            INK,
            0.91 + lift / 3,
        )
        p.oval(a + 0.31 * side, b - 0.98, 0.53, 0.42, FLEECE, 1.24 + lift / 3)
    hoop_half(p, True)


SCENES = [
    (
        "ufo-landung",
        "Einmal Allgäuer, bitte!",
        "Wiese bei Hagwies",
        (1740, 1634),
        6,
        cheese_landing,
    ),
    (
        "schneckenrennen",
        "Boxenstopp im Schneckentempo",
        "Wiese bei Wuhrmühle",
        (2267, -2315),
        5,
        pit_stop,
    ),
    (
        "sonnenblumenwunder",
        "Ein Tropfen zu viel",
        "Wiese bei Liebenried",
        (1547, -2365),
        6,
        sunflower,
    ),
    (
        "zirkusschaf",
        "Wolle fliegt durch den Reifen",
        "Wiese bei Wolfgelts",
        (1106, -3696),
        5,
        woolly_jump,
    ),
]
