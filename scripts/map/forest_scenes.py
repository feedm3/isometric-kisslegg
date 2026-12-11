"""Four fictional surprises north of town. See docs/forest-scenes.md."""

import math

from neighbourhood_art import GOLD, HONEY, INK, LEAF, LINEN, WOOD

DINO = "#2c9b8a"
SCALE = "#1b746b"
HAT = "#db5145"
FROG = "#6bb142"
BRASS = "#ffb823"
FEATHER = "#d05d33"
POST = "#cc3d3c"
PAPER = "#fff2ce"
PINK = "#f48e8e"


def progress(t, a, b):
    return max(0, min(1, (t - a) / (b - a)))


def ease(t, a, b):
    u = progress(t, a, b)
    return u * u * (3 - 2 * u)


def blink(p, x, y, closed, scale=1):
    if closed:
        p.line([(x - 0.26 * scale, y), (x + 0.24 * scale, y)], INK, 0.16, 1.45)
    else:
        p.oval(x, y, 0.24 * scale, 0.32 * scale, INK, 1.47)
        p.oval(
            x - 0.07 * scale, y - 0.12 * scale, 0.085 * scale, 0.1 * scale, PAPER, 1.5
        )


def mushrooms(p, x, y):
    p.shadow(x, y, 1.3, 0.34)
    for dx, dy, size in [(0, 0, 1), (1.12, 0.3, 0.62)]:
        a, b = x + dx, y + dy
        p.line([(a, b), (a, b - 1.1 * size)], LINEN, 0.54 * size, 0.19)
        p.oval(a, b - size, size, 0.68 * size, "#be4831", 0.4)
        for u, v in [(-0.49, -1.15), (0.32, -1.31)]:
            p.oval(a + u * size, b + v * size, 0.16 * size, 0.12 * size, PAPER, 0.5)


def cap_flight(t):
    # A sneeze, a moment to admire the fit, then a flick of the long neck.
    up = progress(t, 0.21, 0.46)
    down = progress(t, 0.65, 0.93)
    x = 3.75 - 6.7 * (up - down)
    y = -4.85 - 4.65 * (up - down) - 13 * up * (1 - up) - 19 * down * (1 - down)
    return x, y


def dinosaurs(p, t):
    # Teal longneck, with a swept tail, boot-shaped feet and a spotted back.
    p.shadow(-6.42, 0, 4.4, 1.03)
    p.poly(
        [(-7, -4.2), (-10, -3.1), (-12.9, -3.55), (-11, -2.13), (-7.3, -1.38)],
        SCALE,
        0.63,
    )
    for x in (-7.1, -4.3):
        p.oval(x, -1.75, 0.7, 1.48, SCALE, 0.51)
    p.oval(-6.55, -3.22, 3.72, 2.45, SCALE, 0.95)
    p.oval(-6.55, -3.46, 3.62, 2.16, DINO, 1.12)
    p.oval(-5.65, -2.45, 2.16, 0.98, "#b2cb76", 0.87)
    for x in (-8.45, -5.57):
        p.oval(x, -1.66, 0.84, 1.8, DINO, 0.45)
        p.oval(x + 0.19, -0.25, 0.99, 0.46, DINO, 0.1)
        for dx in (0.25, 0.65):
            p.oval(x + dx, -0.08, 0.17, 0.19, LINEN, 0.09)
    for x, y in [(-8.6, -4.18), (-7.23, -4.79), (-6.22, -4.09)]:
        p.oval(x, y, 0.34, 0.31, "#96daaa", 1.48)
    nod = ease(t, 0.55, 0.62) - ease(t, 0.62, 0.67)
    a, b = -3.1 + 0.3 * nod, -8.13 + 0.54 * nod
    p.line([(-4.3, -3.34), (-4.65, -6.25), (a, b)], DINO, 2.4, 1.5)
    p.oval(-4.65, -6.23, 1.16, 1.11, DINO, 1.94)
    p.line([(-3.89, -2.54), (-4.09, -6.04), (a + 0.36, b + 0.6)], "#b2cb76", 0.55, 1.8)
    p.oval(a, b, 1.98, 1.52, DINO, 2.61)
    p.oval(a + 1.06, b + 0.37, 1.57, 0.99, "#76c29a", 2.55)
    p.oval(a + 2.01, b + 0.12, 0.13, 0.16, INK, 2.58)
    blink(p, a + 0.16, b - 0.3, 0.44 < t < 0.5)
    p.line(
        [(a + 0.64, b + 0.57), (a + 1.2, b + 0.88), (a + 2.05, b + 0.81)],
        SCALE,
        0.14,
        2.45,
    )

    # The small stegosaur's nose is level with the pollen from the flower.
    p.shadow(6.76, 0.84, 3.68, 0.81)
    p.poly(
        [(7, -2.62), (10.72, -1.69), (12.52, -2.33), (11.52, -0.99), (8, -0.74)],
        HONEY,
        0.43,
    )
    for i, x in enumerate((5.49, 6.84, 8.29, 9.56, 10.77)):
        y = (-3.5, -3.89, -3.81, -2.88, -1.59)[i]
        p.poly(
            [
                (x - 0.78, y + 0.31),
                (x - 0.53, y - 0.83),
                (x + 0.13, y - 1.36),
                (x + 0.8, y + 0.24),
            ],
            "#c16037",
            1.26,
        )
    p.oval(7.23, -2.24, 3.1, 2.07, "#ba713a", 0.69)
    p.oval(7.18, -2.46, 3.02, 1.82, GOLD, 0.84)
    for x in (5.66, 8.42):
        p.oval(x, -0.26, 0.68, 1.27, HONEY, 0.32)
        p.oval(x - 0.18, 0.73, 0.88, 0.35, GOLD, 0.12)
    sneeze = ease(t, 0.105, 0.20) - ease(t, 0.20, 0.30)
    a, b = 3.81 + 0.5 * sneeze, -3.32 - 0.38 * sneeze
    p.oval(a, b, 2.04, 1.65, GOLD, 1.4)
    p.oval(a - 1.14, b + 0.41, 1.34, 0.94, "#ffd98c", 1.2)
    p.oval(a - 1.94, b + 0.23, 0.12, 0.16, WOOD, 1.24)
    blink(p, a - 0.34, b - 0.35, 0.155 < t < 0.3 or 0.92 < t < 0.97)
    p.oval(a - 1.18, b + 1, 0.31, 0.095 + 0.3 * sneeze, WOOD, 1.04)
    p.line([(-0.5, 0.8), (-0.68, -1.72), (0.18, -2.29)], LEAF, 0.23, 0.36)
    for i in range(6):
        angle = math.tau * i / 6
        p.oval(
            0.18 + 0.57 * math.cos(angle),
            -2.29 + 0.57 * math.sin(angle),
            0.35,
            0.35,
            PAPER,
            0.86,
        )
    p.oval(0.18, -2.29, 0.39, 0.38, GOLD, 0.91)
    if 0.2 < t < 0.33:
        for i in range(3):
            p.oval(1 - (t - 0.2) * 12, -3.8 - i * 0.51, 0.15, 0.12, PAPER, 1.21)
    x, y = cap_flight(t)
    if t <= 0.21:
        x, y = x + 0.5 * sneeze, y - 0.38 * sneeze
    if 0.46 < t < 0.65:
        x, y = x + 0.3 * nod, y + 0.54 * nod
    p.oval(x, y - 0.42, 1.27, 0.98, HAT, 3.3)
    p.oval(x - 0.37, y, 1.81, 0.29, "#993c36", 3.3)
    p.oval(x, y - 1.46, 0.23, 0.19, GOLD, 3.5)
    p.oval(x + 0.59, y - 0.48, 0.31, 0.27, LINEN, 3.35)
    mushrooms(p, -10.86, 1.23)


def pad(p, x, y, r):
    p.oval(x, y + 0.24, r, r * 0.43, "#365f57", 0.03)
    p.oval(x, y, r, r * 0.43, "#729848", 0.06)
    for dx, dy in [(0.8, 0.14), (-0.65, 0.24), (0.25, 0.36)]:
        p.line([(x, y), (x + dx * r, y + dy * r)], "#92b759", 0.14, 0.08)


def crown_position(t):
    catch = ease(t, 0.29, 0.45)
    release = progress(t, 0.69, 0.92)
    return (
        5.2 - 9.25 * (catch - release),
        -1.15 - 4.9 * (catch - release) - 3.9 * math.sin(math.pi * release),
    )


def frog_prince(p, t):
    pad(p, -4.1, 0.25, 3.89)
    pad(p, 5.2, -0.97, 2.45)
    pad(p, 0.24, 2.67, 1.76)
    for x, y in ((-8.4, -1.1), (7.7, 0.35)):
        for dx, h in [(-0.49, 3.88), (0.29, 3.2)]:
            p.line([(x, y), (x + dx * 1.7, y - h)], LEAF, 0.17, 0.71)
            p.oval(x + dx * 1.7, y - h, 0.25, 0.81, "#985739", 1.2)
    for dx, dy in [(-0.72, 0.03), (0.72, 0.03), (0, -0.41)]:
        p.oval(0.24 + dx, 2.1 + dy, 0.56, 0.6, "#f7b2c7", 0.24)
    p.oval(0.24, 2.18, 0.62, 0.32, GOLD, 0.32)
    # Rear toes curl over the pad. The long tongue sticks to the crown, then
    # coils back behind the face just as the crown settles between the eyes.
    for s in (-1, 1):
        x = -4.05 + s * 1.92
        p.oval(x, -1.52, 1.16, 1.27, "#4a853c", 0.42)
        p.oval(x, -1.88, 0.99, 0.88, FROG, 0.51)
        p.oval(x + s * 0.42, -0.25, 1.11, 0.35, "#4a853c", 0.12)
    p.oval(-4.05, -2.04, 2.07, 2.31, FROG, 0.75)
    p.oval(-3.72, -1.78, 1.48, 1.76, "#f5e996", 0.6)
    for x in (-5.08, -2.93):
        p.line([(x, -2.67), (x - 0.23, -0.42)], FROG, 0.61, 0.53)
        for dx in (-0.35, 0, 0.35):
            p.oval(x - 0.22 + dx, -0.22, 0.23, 0.26, "#98d154", 0.14)
    reach = ease(t, 0.1, 0.28)
    let_go = ease(t, 0.30, 0.45) - ease(t, 0.71, 0.9)
    x, y = crown_position(t)
    p.oval(-3.96, -4.17, 2.87, 1.77, FROG, 1.29)
    p.line(
        [(-5.71, -3.72), (-4.2, -3.33), (-3.2, -3.39), (-2.03, -3.84)],
        "#315838",
        0.18,
        1.29,
    )
    if 0.1 < t < 0.48:
        p.oval(-2.87, -3.72, 0.86, 0.43, "#612f45", 1.28)
        end = -2.87 + (x + 2.87) * reach, -3.7 + (y + 3.61) * reach
        if t < 0.45:
            p.line([(-2.87, -3.7), (end[0], end[1])], "#ee7284", 0.45, 1.31)
            p.oval(*end, 0.32, 0.29, "#ee7284", 1.33)
    wink = (0.46 < t < 0.53) or (0.68 < t < 0.76)
    for cx in (-5.6, -2.51):
        p.oval(cx, -5.36, 1.06, 1.19, "#4d953f", 1.58)
        p.oval(cx + 0.09, -5.43, 0.83, 0.94, PAPER, 1.63)
        blink(p, cx + 0.35 - 0.24 * let_go, -5.21 - 0.51 * let_go, wink, 1.4)
    p.oval(-5.97, -4.08, 0.41, 0.18, PINK, 1.3)
    p.poly(
        [
            (x - 1.42, y - 1.72),
            (x - 0.65, y - 0.99),
            (x, y - 2.22),
            (x + 0.65, y - 0.99),
            (x + 1.42, y - 1.72),
            (x + 1.08, y),
            (x - 1.08, y),
        ],
        BRASS,
        1.93,
    )
    p.line([(x - 1.11, y - 0.19), (x + 1.11, y - 0.19)], "#b66520", 0.19, 1.98)
    for dx, dy in [(-1.42, -1.72), (0, -2.22), (1.42, -1.72)]:
        p.oval(x + dx, y + dy, 0.22, 0.22, "#ffe174", 2.13)
    p.oval(x, y - 0.75, 0.3, 0.36, "#ba354e", 2.01)
    if 0.45 < t < 0.69:
        twinkle = math.sin(math.pi * (t - 0.45) / 0.24)
        for x, y in [(-6.3, -7.76), (-1.33, -7.21)]:
            p.line([(x - 0.51 * twinkle, y), (x + 0.51 * twinkle, y)], PAPER, 0.18, 2.3)
            p.line([(x, y - 0.75 * twinkle), (x, y + 0.75 * twinkle)], PAPER, 0.18, 2.3)


def egg_roll(t):
    return 3.75 * math.sin(t * math.tau)


def circus(p, t):
    # The hen overbalances, winds up a pair of flapping wings and recovers.
    x = egg_roll(t)
    wobble = math.cos(t * math.tau * 2)
    flap = math.sin(t * math.tau * 6)
    for a in (-8.3, 8.3):
        p.shadow(a, 0.2, 0.95, 0.23)
        p.line([(a, 0.12), (a, -6.91)], WOOD, 0.29, 0.85)
        p.oval(a, -6.92, 0.32, 0.32, GOLD, 2.1)
        p.poly([(a, -6.63), (a + 1.91, -6.26), (a, -5.58)], POST, 1.96)
    # Bunting hangs behind the tightrope.
    for i in range(10):
        sx = -8.3 + i * 1.66
        sy = -5.4 + 0.009 * (68.89 - sx**2)
        p.poly(
            [(sx, sy), (sx + 1.66, sy - 0.02 * sx), (sx + 0.82, sy + 0.95)],
            (POST, LINEN, GOLD)[i % 3],
            1.53,
        )
    p.line([(-8.3, -0.45), (8.3, -0.45)], WOOD, 0.24, 0.16)
    p.shadow(x, 0.08, 1.99, 0.46)
    p.oval(x, -2.16, 2.04, 1.73, "#cfa77a", 0.58)
    p.oval(x, -2.31, 1.97, 1.6, PAPER, 0.68)
    for i in range(3):
        a = i * 2.1 + 0.54 * x
        p.oval(
            x + 1.18 * math.cos(a),
            -2.18 + 0.97 * math.sin(a),
            0.19,
            0.15,
            "#d4b992",
            0.77,
        )
    cx = x + 0.81 * wobble
    for s in (-1, 1):
        foot = x + 0.63 * s
        p.line([(cx + s * 0.49, -5.76), (foot, -3.93)], "#c67727", 0.31, 1.4)
        p.line([(foot - 0.26, -3.91), (foot + 0.53, -3.91)], GOLD, 0.27, 1.32)
    for i in range(3):
        p.oval(cx - 1.79 + i * 0.49, -7.48 - i * 0.47, 0.64, 1.18, "#31574e", 2.22)
    p.oval(cx, -6.64, 2.29, 1.86, "#a7432e", 2.02)
    p.oval(cx + 0.22, -6.89, 2.16, 1.76, FEATHER, 2.05)
    head = cx + 1.48 + 0.46 * wobble
    p.oval(head, -8.51, 1.35, 1.42, FEATHER, 2.52)
    for i in range(3):
        p.oval(
            head - 0.78 + 0.52 * i,
            -9.78 + abs(1 - i) * 0.16,
            0.4,
            0.55,
            "#a02d34",
            2.87,
        )
    p.oval(head + 0.95, -7.75, 0.32, 0.56, "#b73335", 2.48)
    p.poly([(head + 1, -8.88), (head + 2.17, -8.47), (head + 0.97, -8.18)], GOLD, 2.64)
    p.oval(head + 0.54, -8.93, 0.44, 0.49, PAPER, 2.7)
    blink(p, head + 0.69, -8.87, 0.49 < t < 0.56)
    tip = cx - 2.68, -6.72 + 1.69 * flap
    p.poly(
        [(cx - 0.39, -5.42), (cx - 1.11, -5.59), tip, (cx - 1.34, -7.28), (cx, -7.56)],
        HONEY,
        2.12,
    )
    p.oval(cx - 0.37, -6.42, 1.19, 0.99, "#e69950", 2.16)
    for dx in (-0.76, -0.25, 0.26):
        p.oval(cx + dx, -6.46, 0.17, 0.24, "#f0bc72", 2.23)
    # Tiny audience, too small to see unless they hop.
    for i, a in enumerate((-5.7, 4.35, 6.45)):
        hop = max(0, math.sin(t * math.tau * 3 + i * 2.15))
        p.shadow(a, 2.69, 1.14, 0.28)
        y = 1.73 - hop * 0.83
        s = 1 if a < 0 else -1
        for dx in (-0.31, 0.31):
            p.oval(a + dx, y + 0.78, 0.22, 0.21, "#bb682d", 0.15)
        p.oval(a, y, 0.94, 0.82, GOLD, 0.3)
        p.oval(a + s * 0.35, y - 0.66, 0.75, 0.77, "#ffdf77", 0.53)
        blink(p, a + s * 0.56, y - 0.81, False, 0.56)
        p.poly(
            [
                (a + s * 0.94, y - 0.71),
                (a + s * 1.52, y - 0.57),
                (a + s * 0.94, y - 0.39),
            ],
            FEATHER,
            0.45,
        )


def letter_position(t):
    # Airmail at mole height. The hump carries the letter under the lawn
    # and the mail comes back above ground from the opposite hole.
    send = ease(t, 0.04, 0.19)
    travel = ease(t, 0.19, 0.45)
    pop = ease(t, 0.45, 0.575)
    toss = progress(t, 0.68, 0.935)
    return (
        -3.76 + 7.52 * (travel - toss),
        -1.35 + 2.86 * (send - pop) - 7.72 * math.sin(math.pi * toss),
    )


def mole(p, x, s, lift, waving):
    y = 2.98 - 5.94 * lift
    p.oval(x, y + 1.99, 1.75, 2.22, "#50434c", 0.52)
    p.oval(x + 0.38 * s, y + 1.79, 1.16, 1.69, "#95837c", 0.58)
    p.oval(x, y - 0.3, 1.87, 1.64, "#534456", 1.11)
    p.oval(x + s * 1.13, y, 1.38, 0.89, "#bb907f", 1.16)
    p.oval(x + s * 2.35, y - 0.09, 0.48, 0.36, PINK, 1.17)
    blink(p, x + s * 0.74, y - 0.83, waving > 0.94, 0.87)
    p.line(
        [(x + s * 1.02, y + 0.38), (x + s * 1.48, y + 0.54), (x + s * 1.86, y + 0.41)],
        INK,
        0.12,
        1.08,
    )
    if s > 0:
        # A red postman's cap with a brass badge.
        p.oval(x, y - 1.97, 1.83, 0.72, POST, 1.64)
        p.line([(x - 1.55, y - 1.69), (x + 1.6, y - 1.69)], "#722e39", 0.31, 1.52)
        p.oval(x + 1.05, y - 1.53, 1.08, 0.28, INK, 1.56)
        p.oval(x + 0.35, y - 2.17, 0.31, 0.3, GOLD, 1.68)
    else:
        # A monocle for reading tiny letters.
        p.line(
            [(x - 1.23, y - 0.87), (x + 0.39, y - 1.1), (x + 1.63, y - 0.83)],
            INK,
            0.14,
            1.29,
        )
        p.oval(x - 0.73, y - 0.82, 0.68, 0.64, INK, 1.33)
        p.oval(x - 0.73, y - 0.82, 0.52, 0.48, "#aed4dc", 1.33)
        blink(p, x - 0.87, y - 0.85, False, 0.75)
    for side in (-1, 1):
        ax = x + side * s * 1.74
        ay = y + 1.47 - (1.72 * waving if side < 0 else 0)
        p.oval(ax, ay, 0.63, 0.56, "#c99184", 0.82)
        for dx in (-0.31, 0, 0.31):
            p.oval(ax + dx, ay - 0.46, 0.11, 0.21, LINEN, 0.92)


def mole_post(p, t):
    left = 1 - ease(t, 0.04, 0.2) + ease(t, 0.68, 0.8)
    right = ease(t, 0.44, 0.56) - ease(t, 0.83, 0.98)
    x, y = letter_position(t)
    for pos in (-6.22, 6.22):
        p.shadow(pos, 0.79, 3.8, 0.78)
        p.oval(pos, 0.05, 3.43, 1.59, WOOD, 0.23)
        p.oval(pos, 0.04, 2.77, 0.83, "#443336", 0.25)
    # Clip the mail and both characters against the near lip of the tunnel.
    floor = p.xy(0, 0.29)[1]
    rect = (0, floor, p.image.width, p.image.height)
    saved = p.image.crop(rect), p.height.crop(rect)
    for pos, side, lift in ((-6.22, 1, left), (6.22, -1, right)):
        if lift:
            mole(p, pos, side, lift, max(0, math.sin(t * math.tau * 4)))
    if y < 1.35:
        # Sealed envelope, with a heart on the flap.
        p.poly(
            [
                (x - 1.64, y - 1.01),
                (x + 1.64, y - 1.01),
                (x + 1.64, y + 1.01),
                (x - 1.64, y + 1.01),
            ],
            PAPER,
            1.05,
        )
        p.line(
            [(x - 1.64, y - 1.01), (x, y + 0.16), (x + 1.64, y - 1.01)],
            HONEY,
            0.16,
            1.08,
        )
        for dx in (-0.25, 0.25):
            p.oval(x + dx, y - 0.04, 0.29, 0.28, POST, 1.11)
        p.poly([(x - 0.48, y + 0.12), (x + 0.48, y + 0.12), (x, y + 0.64)], POST, 1.11)
    p.image.paste(saved[0], rect)
    p.height.paste(saved[1], rect)
    if 0.17 < t < 0.49:
        p.oval(x, 0.51, 1.76, 0.68, "#87a452", 0.22)
        p.oval(x, 0.24, 1.13, 0.45, "#a6bd6d", 0.29)
        for dx in (-1.6, 1.6):
            p.oval(x + dx, 0.78, 0.29, 0.23, WOOD, 0.08)
    for pos in (-6.22, 6.22):
        p.oval(pos, 0.96, 3.68, 0.79, WOOD, 0.26)
        for i in range(7):
            offset = i - 3
            p.oval(pos + offset, 0.6 + 0.14 * (i % 2), 0.77, 0.45, "#98643f", 0.31)
            p.oval(pos + offset - 0.11, 0.45 + 0.14 * (i % 2), 0.36, 0.14, HONEY, 0.39)
    mushrooms(p, 10.36, 1.37)


SCENES = [
    (
        "wald-dinos",
        "Hatschi, Herr Langhals!",
        "Waldlichtung nördlich von Burg",
        (-1246, 1726),
        6,
        dinosaurs,
    ),
    (
        "froschkoenig",
        "Krone auf Zungenspitze",
        "Weiher bei Rempertshofen",
        (-550, 2202),
        6,
        frog_prince,
    ),
    (
        "huehnerzirkus",
        "Seiltanz auf dem Frühstücksei",
        "Hofwiese bei Stolzensee",
        (268, 2146),
        6,
        circus,
    ),
    (
        "maulwurfspost",
        "Liebesbrief per Maulwurfspost",
        "Wiese bei Reute",
        (-2275, 858),
        6,
        mole_post,
    ),
]
