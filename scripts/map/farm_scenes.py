"""Three fictional farmyard encounters on surveyed grass. See docs/farm-scenes.md."""

import math

from neighbourhood_art import GOLD, INK, LEAF, LINEN, MINT, WOOD, person

FRAMES = 48
SORREL = "#bd643a"
STRAW = "#ffda79"
MANE = "#563732"
HALTER = "#1a8582"
RUBBER = "#d03737"
DOWN = "#ffe03d"
FEATHER = "#fff8de"
HIVE = "#168c84"
HONEY = "#fca92b"
BEE = "#39291d"


def ease(t, a, b):
    s = min(1, max(0, (t - a) / (b - a)))
    return s * s * (3 - 2 * s)


def grass(p, x, y):
    p.line([(x - 0.58, y - 0.43), (x, y), (x + 0.16, y - 0.74)], LEAF, 0.15, 0.1)
    p.line([(x - 0.18, y - 0.72), (x, y), (x + 0.58, y - 0.35)], MINT, 0.14, 0.1)


def horse(p, t, nose, tug):
    x, y = nose
    swish = math.sin(math.tau * t / 24)
    dark = "#894127"
    p.shadow(-3.76, -0.26, 4.23, 0.94)
    # A bent hock behind, straighter knee in front. Mark the fetlocks and socks.
    for front in (False, True):
        for near in (False, True):
            hip = (-1.52 if front else -6.07) + (0 if near else 0.91)
            foot = hip + (0.19 if front else -0.22)
            ground = (0.25 if front else -0.08) - (0 if near else 0.71)
            knee = hip + (0.04 if front else -0.62), ground - 1.49
            ankle = foot - 0.15, ground - 0.42
            p.line([(hip, -2.87), knee, ankle], dark if near else MANE, 0.46, 0.48)
            p.line(
                [knee, ankle, (foot, ground - 0.24)],
                LINEN if near else "#b8a186",
                0.36,
                0.29,
            )
            p.oval(foot, ground - 0.15, 0.33, 0.19, INK, 0.06)
    p.poly(
        [
            (-6.19, -4.88),
            (-7.3, -4.8),
            (-7.95, -3.85),
            (-8.1, -2.24),
            (-8.95 + swish, -0.94),
            (-8.1 + swish, -1.13),
            (-7.47, -2.04),
            (-7.39, -3.58),
            (-6.17, -4.19),
        ],
        MANE,
        0.92,
    )
    p.line(
        [(-6.93, -4.63), (-7.52, -3.99), (-7.82, -2.15), (-8.48 + swish, -1.14)],
        "#855043",
        0.18,
        0.87,
    )
    p.oval(-3.82, -3.34, 3.37, 1.31, dark, 1.04)
    p.oval(-3.86, -3.62, 3.35, 1.36, SORREL, 1.19)
    p.oval(-6.01, -3.52, 1.34, 1.61, SORREL, 1.18)
    p.oval(-6.04, -4.33, 0.84, 0.46, "#da8351", 1.34)
    p.oval(-1.73, -3.49, 1.34, 1.71, SORREL, 1.12)
    p.oval(-5.91, -2.76, 0.58, 0.76, "#b35b34", 0.86)
    p.oval(-1.93, -3.73, 0.61, 0.98, "#ce7040", 1.2)
    p.line([(-5.15, -4.71), (-4.24, -4.88), (-3.13, -4.82)], "#dc8955", 0.16, 1.44)
    # The poll rises and the muzzle tucks under it as the horse lifts its prize.
    hx, hy = x - 1.28 + 0.46 * tug, y - 1.4
    p.poly(
        [
            (-2.39, -4.9),
            (hx - 0.91, hy - 0.71),
            (hx + 0.43, hy - 0.37),
            (-0.49, -2.94),
            (-1.57, -2.35),
        ],
        SORREL,
        1.46,
    )
    p.poly(
        [
            (-2.94, -4.83),
            (hx - 1.4, hy - 0.66),
            (hx - 0.24, hy - 0.94),
            (hx - 0.64, hy + 0.06),
            (hx - 1.45, hy + 0.37),
            (hx - 1.28, hy + 0.54),
        ],
        MANE,
        1.86,
    )
    p.line(
        [(hx - 0.72, hy - 0.73), (hx - 1.24, hy - 0.41), (-2.49, -4.87)],
        "#845045",
        0.18,
        1.89,
    )
    for side in (-1, 1):
        flick = 0.23 * side * swish
        p.poly(
            [
                (hx - 0.51 + side * 0.34, hy - 0.49),
                (hx - 0.49 + side * 0.71 + flick, hy - 1.59),
                (hx + 0.09 + side * 0.32, hy - 0.51),
            ],
            dark,
            2.1,
        )
    p.oval(hx, hy, 1.05, 0.94, SORREL, 1.8)
    p.poly(
        [
            (hx + 0.77, hy - 0.59),
            (x + 0.49, y - 0.38),
            (x - 0.28, y + 0.41),
            (hx - 0.72, hy + 0.63),
        ],
        SORREL,
        1.69,
    )
    p.line(
        [(hx + 0.49, hy - 0.54), (hx + 0.64, hy - 0.05), (x + 0.21, y - 0.28)],
        LINEN,
        0.34,
        1.79,
    )
    p.poly(
        [
            (hx - 0.59, hy - 0.7),
            (hx - 0.14, hy - 1.05),
            (hx + 0.9, hy - 0.79),
            (hx + 0.52, hy - 0.44),
        ],
        MANE,
        2.05,
    )
    p.line(
        [
            (hx - 0.64, hy - 0.7),
            (hx - 0.56, hy + 0.41),
            (x - 0.57, y - 0.32),
            (x + 0.31, y - 0.64),
        ],
        HALTER,
        0.21,
        1.75,
    )
    p.oval(hx - 0.57, hy + 0.39, 0.17, 0.17, GOLD, 1.72)
    if 18 <= t <= 20:
        p.line(
            [(hx - 0.12, hy + 0.02), (hx + 0.1, hy + 0.11), (hx + 0.29, hy)],
            INK,
            0.14,
            1.81,
        )
    else:
        p.oval(hx + 0.09, hy, 0.19, 0.22, INK, 1.81)
        p.oval(hx + 0.15, hy - 0.06, 0.055, 0.055, LINEN, 1.84)
    p.oval(x - 0.08, y - 0.03, 0.71, 0.51, "#704640", 1.63)
    p.oval(x + 0.18, y - 0.21, 0.14, 0.1, INK, 1.69)
    p.line([(x - 0.2, y + 0.16), (x + 0.53, y + 0.14)], INK, 0.13, 1.61)


def hat_thief(p, phase):
    t = phase * FRAMES
    # A grooming pail with a wooden-backed brush.
    p.shadow(7.46, 0.69, 1.36, 0.43)
    p.poly([(6.35, -0.91), (8.44, -0.91), (8.14, 0.62), (6.66, 0.62)], "#2c6466", 0.27)
    p.oval(7.4, 0.55, 0.75, 0.21, "#2c6466", 0.08)
    p.oval(7.4, -0.94, 1.06, 0.37, HALTER, 0.5)
    p.oval(7.4, -0.94, 0.91, 0.25, "#2f4240", 0.5)
    p.line([(6.59, -0.68), (6.83, 0.12), (7.73, 0.07), (8.16, -0.71)], LINEN, 0.1, 0.26)
    p.line([(7.44, -0.93), (7.86, -1.79)], WOOD, 0.48, 0.53)
    p.line([(7.77, -1.08), (8.05, -1.68)], GOLD, 0.32, 0.53)
    grass(p, -8.7, 0.66)
    grass(p, 6.38, 1.11)
    snatch = ease(t, 9, 16)
    give = ease(t, 21, 30)
    retrieve = ease(t, 30, 39)
    away = ease(t, 39, 47)
    tug = snatch - give
    reach = ease(t, 23, 30) - retrieve
    startle = ease(t, 11, 15) - ease(t, 18, 24)
    lean = 0.17 * reach - 0.27 * startle
    groom = 4.93 - 0.55 * (give - away) + 0.25 * startle
    # Share a brim point with the muzzle, then carry it back to the head.
    hat_x = 4.9 - 2.71 * snatch + 0.12 * give + (4.35 - 2.31) * retrieve + 0.55 * away
    hat_y = (
        -5.33
        - 1.32 * tug
        + 0.28 * (give - retrieve)
        - 0.96 * math.sin(math.pi * retrieve)
    )
    bite = ease(t, 1, 9) - ease(t, 30, 36)
    nose = 1.8 + (hat_x - 1.61 - 1.8) * bite, -4.29 + (hat_y - 0.15 + 4.29) * bite
    horse(p, t, nose, tug)
    # The right hand grips the near edge through the whole return arc.
    grip = ease(t, 22, 30) - ease(t, 39, 45)
    finger = hat_x + 0.97 - 1.95 * retrieve
    arm = (
        1.16 + (groom - lean - finger - 1.16) * grip + 0.71 * startle,
        -3.13 + (hat_y - 0.36 + 3.13) * grip - 1.37 * startle,
    )
    at = person(
        p,
        groom,
        0.36,
        3,
        facing=-1,
        lean=lean,
        step=0.46 * math.sin(math.tau * (give + away)),
        hands=(
            (-1.12 - 0.84 * startle, -2.83 - 2.07 * startle),
            None if grip > 0.01 else arm,
        ),
        gaze=-0.12 * tug,
    )
    p.oval(hat_x, hat_y + 0.07, 1.31, 0.26, "#b57830", 1.72)
    p.oval(hat_x, hat_y, 1.31, 0.25, STRAW, 1.75)
    p.oval(hat_x, hat_y - 0.33, 0.74, 0.54, STRAW, 1.87)
    p.line(
        [
            (hat_x - 0.75, hat_y - 0.19),
            (hat_x, hat_y - 0.11),
            (hat_x + 0.75, hat_y - 0.19),
        ],
        "#ce363a",
        0.22,
        1.83,
    )
    if grip > 0.01:
        # Show the fingers over the brim as the groom slides the hat back on.
        elbow = at(0.94 + 0.43 * grip, -3.62 - 0.92 * grip)
        p.line([at(0.56, -4.35), elbow], "#4b5c82", 0.49, 1.34)
        p.line([elbow, at(*arm)], "#ae7757", 0.34, 1.46)
        p.oval(*at(*arm), 0.2, 0.19, "#ae7757", 1.7)


def hen(p, t):
    # Her head tracks the chick. Two pecks at the grain distract her.
    peck = (ease(t, 2, 7) - ease(t, 8, 11)) + (ease(t, 25, 30) - ease(t, 31, 34))
    surprise = ease(t, 10, 14) - ease(t, 18, 22) + ease(t, 33, 37) - ease(t, 40, 44)
    bob = math.sin(math.tau * t / 16)
    x, y = -2.57, 0.12
    gold = "#8c5026"
    comb = "#c83226"
    p.shadow(x, y, 1.58, 0.39)
    for dx in (-0.44, 0.31):
        foot = x + dx
        h = y + 0.27 * dx
        p.line([(foot, h - 0.91), (foot, h), (foot + 0.34, h + 0.03)], gold, 0.17, 0.11)
    y -= 0.08 * surprise
    for i in range(3):
        tip = x - 1.42 - i * 0.27, y - 2.23 + i * 0.37 + 0.12 * bob
        p.line([(x - 0.64, y - 1.08), tip], "#653b2c", 0.35, 0.54)
        p.oval(*tip, 0.15, 0.16, "#814b2b", 0.56)
    p.oval(x, y - 1.22, 1.36, 0.91, "#bc592d", 0.38)
    p.oval(x + 0.13, y - 1.43, 1.22, 0.81, "#d57436", 0.44)
    hx = x + 1.04 + 0.54 * peck
    hy = y - 2.15 + 1.57 * peck - 0.34 * surprise + 0.09 * bob
    p.line([(x + 0.46, y - 1.31), (hx, hy)], "#da7732", 0.89, 0.49)
    p.oval(hx, hy, 0.62, 0.65, "#f59d43", 0.65)
    for dx in (-0.37, -0.09, 0.19):
        p.oval(hx + dx, hy - 0.61, 0.19, 0.25 - abs(dx) * 0.19, comb, 0.82)
    p.oval(hx + 0.39, hy + 0.43, 0.16, 0.26, comb, 0.56)
    p.poly(
        [
            (hx + 0.4, hy - 0.12),
            (hx + 1.01 - 0.36 * peck, hy + 0.14 + 0.43 * peck),
            (hx + 0.43, hy + 0.25),
        ],
        STRAW,
        0.67,
    )
    p.oval(hx + 0.16, hy - 0.15, 0.15, 0.16, INK, 0.7)
    # Light-tipped wing feathers fan out when the chick springs into view.
    for i in range(3):
        tip = x - 1.24 + 0.14 * i, y - 1.42 + 0.23 * i - 0.89 * surprise
        p.line([(x + 0.18, y - 1.57), tip], "#994729", 0.43, 0.47)
        p.oval(*tip, 0.17, 0.14, LINEN, 0.52)
    p.oval(x - 0.21, y - 1.42 - 0.21 * surprise, 0.72, 0.54, "#e9944c", 0.53)


def chick(p, x, y, side, flap):
    for dx in (-0.17, 0.12):
        p.line(
            [(x + dx, y - 0.29), (x + dx, y), (x + dx + side * 0.12, y)],
            "#d18128",
            0.1,
            0.54,
        )
    p.oval(x, y - 0.5, 0.43, 0.38, DOWN, 0.73)
    p.oval(x + side * 0.21, y - 0.91, 0.39, 0.38, DOWN, 0.86)
    p.poly(
        [
            (x + side * 0.47, y - 0.96),
            (x + side * 0.78, y - 0.83),
            (x + side * 0.5, y - 0.72),
        ],
        "#e48424",
        0.84,
    )
    p.oval(x + side * 0.32, y - 0.97, 0.087, 0.098, INK, 0.87)
    p.line(
        [(x, y - 0.55), (x - side * 0.46, y - 0.56 - 0.41 * flap)],
        "#edac32",
        0.27,
        0.76,
    )


def boot(p, x, y, *, front):
    # The hollow rim behind the chick, then the shaft in front of it.
    top = y - 1.88
    if not front:
        p.shadow(x + 0.27, y, 1.24, 0.42)
        p.oval(x, top, 0.68, 0.27, GOLD, 0.55)
        p.oval(x, top, 0.57, 0.18, INK, 0.56)
        return
    p.poly(
        [
            (x - 0.62, top),
            (x + 0.63, top),
            (x + 0.52, y - 0.69),
            (x + 0.88, y - 0.63),
            (x + 1.27, y - 0.47),
            (x + 1.27, y - 0.02),
            (x - 0.53, y - 0.04),
        ],
        RUBBER,
        0.33,
    )
    p.oval(x + 1.1, y - 0.29, 0.29, 0.22, RUBBER, 0.1)
    p.line(
        [(x - 0.54, y - 0.12), (x + 0.91, y - 0.05), (x + 1.31, y - 0.13)],
        "#482f2d",
        0.23,
        0.05,
    )
    p.line([(x - 0.41, top + 0.21), (x - 0.34, y - 0.28)], "#9a262b", 0.21, 0.28)
    p.line(
        [(x - 0.66, top + 0.04), (x, top + 0.19), (x + 0.64, top + 0.04)],
        GOLD,
        0.21,
        0.55,
    )
    p.line([(x + 0.67, y - 0.55), (x + 0.98, y - 0.49)], "#f8866d", 0.11, 0.14)
    for dx, dy in [(0.01, -1.34), (0.31, -1.06), (-0.02, -0.81)]:
        p.oval(x + dx, y + dy, 0.096, 0.1, FEATHER, 0.29)


def boots(p, phase):
    # A pair of roughly 40 cm boots and a hen about half a metre tall.
    p = p.scaled(0.55)
    t = phase * FRAMES
    grass(p, -4.41, 0.59)
    grass(p, 4.52, 1.16)
    for x, y in [(-0.82, 0.12), (-1.17, 0.34), (-1.52, 0.31), (-0.74, 0.51)]:
        p.oval(x, y, 0.11, 0.064, LINEN, 0.04)
    hen(p, t)
    # Hide below the cuff, spring across and peer back at the baffled mother.
    wells = ((0.73, 0.22), (3.09, 0.92))
    for x, y in wells:
        boot(p, x, y, front=False)
    cross = ease(t, 7, 17) - ease(t, 30, 40)
    x = wells[0][0] + (wells[1][0] - wells[0][0]) * cross
    y = wells[0][1] + (wells[1][1] - wells[0][1]) * cross
    hop = math.sin(math.pi * cross)
    duck = (
        ease(t, 2, 6)
        - ease(t, 6, 9)
        + ease(t, 16, 19)
        - ease(t, 19, 22)
        + ease(t, 25, 29)
        - ease(t, 29, 32)
        + ease(t, 39, 42)
        - ease(t, 42, 45)
    )
    side = 1 if 5 <= t <= 16 else -1
    chick(
        p, x, y - 1.46 - 2.16 * hop + 0.94 * duck, side, hop * math.sin(math.pi * t / 2)
    )
    for x, y in wells:
        boot(p, x, y, front=True)


def hive(p, x, y, *, closed):
    p.shadow(x, y, 1.98, 0.51)
    dark = "#22625a" if closed else "#ae612c"
    paint = HIVE if closed else "#f2ae4d"
    for dx in (-0.92, 0.87):
        p.line([(x + dx, y - 1), (x + dx, y)], WOOD, 0.36, 0.18)
    p.poly(
        [
            (x - 1.23, y - 2.85),
            (x + 1.23, y - 2.85),
            (x + 1.23, y - 0.44),
            (x - 1.23, y - 0.44),
        ],
        paint,
        0.5,
    )
    p.poly(
        [
            (x + 1.23, y - 2.85),
            (x + 1.82, y - 3.42),
            (x + 1.82, y - 1.06),
            (x + 1.23, y - 0.44),
        ],
        dark,
        0.58,
    )
    for dy in (-0.52, -1.43, -2.36):
        p.line(
            [(x - 1.32, y + dy), (x + 1.24, y + dy), (x + 1.87, y + dy - 0.55)],
            dark,
            0.15,
            0.5,
        )
    for dy in (-1.92, -1.11):
        p.line([(x - 0.39, y + dy), (x + 0.38, y + dy)], dark, 0.14, 0.56)
    p.line([(x - 0.81, y - 0.71), (x + 0.84, y - 0.71)], INK, 0.19, 0.25)
    p.poly(
        [
            (x - 1.17, y - 0.62),
            (x + 1.17, y - 0.62),
            (x + 0.87, y - 0.33),
            (x - 1.47, y - 0.33),
        ],
        LINEN,
        0.2,
    )
    if closed:
        p.poly(
            [
                (x - 1.41, y - 2.87),
                (x + 1.27, y - 2.87),
                (x + 2.01, y - 3.52),
                (x - 0.72, y - 3.52),
            ],
            "#b9d1cc",
            1.01,
        )
        p.line(
            [(x - 1.41, y - 2.81), (x + 1.27, y - 2.81), (x + 2.01, y - 3.46)],
            "#426973",
            0.26,
            0.96,
        )


def veil(p, x, y, t):
    # A broad round brim and fine mesh on either side of the face.
    p.oval(x, y + 0.61, 1.14, 0.51, "#c1bba7", 1.38)
    p.poly(
        [
            (x - 1.18, y - 0.71),
            (x + 1.18, y - 0.71),
            (x + 0.96, y + 0.83),
            (x - 0.96, y + 0.83),
        ],
        "#6b7366",
        1.63,
    )
    p.oval(x, y - 0.09, 0.87, 0.89, "#e8ae78", 1.68)
    for side in (-1, 1):
        p.line(
            [(x + 1.19 * side, y - 0.68), (x + 0.95 * side, y + 0.78)],
            LINEN,
            0.11,
            1.59,
        )
        p.line(
            [(x + 0.96 * side, y - 0.8), (x + 0.78 * side, y + 0.64)],
            "#959989",
            0.09,
            1.61,
        )
        ex = x + 0.34 * side
        if t in (21, 27, 28):
            p.line(
                [(ex - 0.17, y - 0.12), (ex, y - 0.21), (ex + 0.17, y - 0.12)],
                INK,
                0.12,
                1.78,
            )
        else:
            p.oval(ex, y - 0.19, 0.105, 0.15, INK, 1.77)
        p.oval(x + 0.52 * side, y + 0.06, 0.13, 0.09, "#db805c", 1.58)
    p.line(
        [(x - 0.22, y + 0.31), (x, y + 0.42), (x + 0.23, y + 0.32)], WOOD, 0.12, 1.59
    )
    p.oval(x, y - 1.03, 0.95, 0.69, FEATHER, 2.1)
    p.line([(x - 0.96, y - 1), (x + 0.95, y - 1)], HALTER, 0.21, 2.02)
    p.oval(x, y - 0.75, 1.43, 0.23, LINEN, 1.95)


def apiary(p, phase):
    t = phase * FRAMES
    for x, y in [(-5.4, 0.16), (-4.4, 1.1), (-3.7, 0.66), (-5.13, 0.83)]:
        grass(p, x, y)
        p.line([(x, y), (x - 0.25, y - 1.21)], LEAF, 0.14, 0.22)
        p.oval(x - 0.26, y - 1.22, 0.28, 0.24, "#b65281", 0.39)
        p.oval(x - 0.3, y - 1.31, 0.19, 0.14, "#eea1b5", 0.43)
    hive(p, 5.47, -0.48, closed=True)
    # The rear lip of the open box is behind the hanging frame.
    p.poly(
        [(0.86, -2.81), (1.46, -3.39), (3.91, -3.39), (3.32, -2.81)], "#72472b", 0.94
    )
    p.line([(1.46, -3.39), (3.91, -3.39)], GOLD, 0.19, 1.02)
    lift = ease(t, 1, 8) - ease(t, 39, 47)
    inspect = ease(t, 8, 15) - ease(t, 32, 39)
    surprised = ease(t, 17, 22) - ease(t, 26, 32)
    x = -0.68
    lean = 0.73 - 0.78 * inspect - 0.28 * surprised
    face = x + lean, -4.94 - 0.25 * surprised
    fx, fy = (
        2.13 + (x - 2.13) * inspect,
        -3.2 - 1.53 * lift + 0.76 * inspect + 0.44 * surprised,
    )
    p.shadow(x, 0.4, 1.57, 0.52)
    for side in (-1, 1):
        p.line([(x + 0.39 * side, -2.36), (x + 0.61 * side, 0.17)], LINEN, 0.72, 0.4)
        p.line(
            [(x + 0.55 * side, -0.6), (x + 0.61 * side, 0.17)], "#526c5c", 0.67, 0.11
        )
        p.oval(x + 0.76 * side, 0.29, 0.51, 0.25, "#395446", 0.08)
    p.poly(
        [
            (face[0] - 0.92, -4.46),
            (face[0] + 0.9, -4.46),
            (x + 0.89, -1.9),
            (x - 0.89, -1.9),
        ],
        FEATHER,
        1.02,
    )
    p.line([(face[0], -4.36), (x, -1.89)], "#c1bba7", 0.15, 0.93)
    for side in (-1, 1):
        arm = [
            (face[0] + side * 0.68, -4.09),
            (0.5 * (face[0] + fx) + 1.19 * side, 0.5 * (fy - 4.09) + 0.73),
            (fx + side * 1.03, fy),
        ]
        p.line(arm, "#d4d1b8", 0.67, 1.15)
        p.line(arm, FEATHER, 0.45, 1.19)
    veil(p, *face, t)
    p.poly(
        [
            (fx - 0.99, fy),
            (fx + 0.99, fy),
            (fx + 0.99, fy + 1.39),
            (fx - 0.99, fy + 1.39),
        ],
        WOOD,
        0.99,
    )
    p.poly(
        [
            (fx - 0.83, fy),
            (fx + 0.83, fy),
            (fx + 0.83, fy + 1.21),
            (fx - 0.83, fy + 1.21),
        ],
        HONEY,
        1.02,
    )
    for i in range(3):
        for j in range(4):
            p.oval(
                fx - 0.62 + j * 0.37 + (i % 2) * 0.16,
                fy + 0.32 + 0.36 * i,
                0.13,
                0.14,
                "#cd6820",
                1.08,
            )
    p.line([(fx - 1.16, fy), (fx + 1.16, fy)], STRAW, 0.23, 1.27)
    for dx in (-1.06, 1.06):
        p.oval(fx + dx, fy + 0.04, 0.32, 0.34, "#538d9e", 1.29)
    hive(p, 2.09, 0.04, closed=False)
    # A very short-lived handlebar moustache on the outside of the mesh.
    for side in (-1, 1):
        for i in range(5):
            a = math.tau * (phase + (i + 1) * 0.2 + side * 0.11)
            land = ease(t, 9 + i, 17 + i) - ease(t, 28 + i, 38 + i)
            bx = (-4.2 if side < 0 else 4.12) + 1.47 * math.cos(a)
            by = -3.42 + 1.18 * math.sin(2 * a) + 0.29 * i
            bx += (face[0] + side * (0.12 + 0.24 * i) - bx) * land
            by += (face[1] + 0.12 + 0.21 * math.sin(i * 1.03) - by) * land
            if land < 1:
                p.oval(
                    bx,
                    by - 0.18,
                    0.16,
                    0.1 + 0.08 * math.sin(a + math.pi * t / 2),
                    FEATHER,
                    1.58,
                )
            p.oval(bx, by, 0.22 - 0.04 * land, 0.15, BEE, 1.56)
            if land < 1:
                p.line([(bx, by - 0.11), (bx, by + 0.12)], GOLD, 0.11, 1.57)
            elif i in (1, 3):
                p.oval(bx, by - 0.05, 0.05, 0.06, "#d6922f", 1.58)


SCENES = [
    (
        "strohhutdieb",
        "Wer hat meinen Strohhut?",
        "Pferdekoppel bei Unterhorgen",
        (590, -2826),
        6,
        hat_thief,
    ),
    ("gummistiefel", "Kuckuck, Mama!", "Wiese bei Hafners", (-2428, -2219), 6, boots),
    (
        "bienenbart",
        "Ein Bart aus Bienen",
        "Streuobstwiese bei Niederholz",
        (2272, -1086),
        6,
        apiary,
    ),
]
