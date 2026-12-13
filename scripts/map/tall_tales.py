"""Five original, fictional interludes on open water and surveyed grass."""

import math

from neighbourhood_art import BLUE, CORAL, GOLD, HONEY, INK, LEAF, LINEN, WOOD, person
from raster import SCALE, D

MINT = "#57c4a4"
TEAL = "#227977"
PEARL = "#fff9de"
RED = "#d63c43"
NAVY = "#323650"
SKY = "#abebef"


def smooth(t, start, end):
    u = min(1, max(0, (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


def arch(t, start, end):
    return max(0, 1 - ((2 * t - start - end) / (end - start)) ** 2)


def wave(t):
    return math.sin(math.tau * t)


def sparkle(p, x, y, size, z):
    p.poly(
        [
            (x - size, y),
            (x - 0.18 * size, y - 0.18 * size),
            (x, y - size * 1.35),
            (x + 0.18 * size, y - 0.18 * size),
            (x + size, y),
            (x + 0.18 * size, y + 0.18 * size),
            (x, y + size * 1.35),
            (x - 0.18 * size, y + 0.18 * size),
        ],
        PEARL,
        z,
    )


def lautersee(p, t):
    # Three humps move in succession. A folded paper boat rides up on
    # the last one, which turns out to have a remarkably long neck.
    lift = smooth(t, 0.12, 0.43) - smooth(t, 0.63, 0.94)
    x = round((3.8 + 0.95 * wave(t)) * 6) / 6
    surface = round(1.3 * wave(2 * t)) / 6
    for i in range(2):
        q = (t + i / 2) % 1
        radius = 4 + q * 7
        for sign in (-1, 1):
            p.line(
                [
                    (
                        x - 4 + radius * math.cos(a),
                        surface + sign * radius * 0.21 * math.sin(a),
                    )
                    for a in [j * 0.14 + 0.35 for j in range(18)]
                ],
                "#b5deda" if q < 0.65 else "#87c6c8",
                0.17 * (1 - q) + 0.05,
                0.02,
            )
    for i in (0, 1):
        a, b = x - 11 + i * 4.65, surface - 0.15
        h = 0.32 + 1.65 * (0.5 + 0.5 * wave(t - 0.22 * i)) + 0.55 * lift
        p.oval(a, b + 0.09, 2.52, 0.47, "#428c9a")
        for j in (-1, 0, 1):
            tip = b - h * math.sqrt(1 - (j * 0.51) ** 2)
            p.poly(
                [
                    (a + j * 1.18 - 0.6, tip + 0.36),
                    (a + j * 1.18 - 0.44, tip - 0.7),
                    (a + j * 1.18 + 0.45, tip + 0.26),
                ],
                GOLD,
                0.62,
            )
        p.poly(
            [
                (a + 2.35 * math.cos(v), b - h * math.sin(v))
                for v in [j * math.pi / 20 for j in range(21)]
            ],
            TEAL,
            0.39,
        )
        p.oval(a - 0.28, b - h * 0.59, 1.12, h * 0.31, MINT, 0.44)
        p.line([(a - 2.7, b), (a - 0.7, b + 0.2), (a + 2.55, b)], SKY, 0.13, 0.06)
    top = surface + 2.07 - lift * 10.67
    if lift:
        for i in range(24):
            s = i / 23
            cx = x - 1.6 * wave(0.5 * s) * lift
            cy = surface - max(0, 10.67 * lift - 2.07) * s
            if i % 5 == 1 and i > 1:
                p.poly(
                    [(cx - 0.86, cy), (cx - 2, cy - 0.28), (cx - 0.98, cy + 1)],
                    GOLD,
                    s * 2.7,
                )
            p.oval(cx, cy, 1.38 - 0.42 * s, 0.60, TEAL, s * 2.7)
            p.oval(cx + 0.15, cy - 0.03, 1.02 - 0.36 * s, 0.47, MINT, s * 2.7)
            p.oval(cx + 0.73, cy, 0.41 - 0.14 * s, 0.47, "#ffe5a0", s * 2.7)
        z = lift * 2.9
        p.oval(x, top + 0.07, 2.2, 1.9, TEAL, z)
        p.oval(x + 0.14, top, 1.96, 1.65, MINT, z)
        blink = 1 - 0.9 * arch(t, 0.50, 0.55)
        p.oval(x + 0.29, top - 0.2, 0.65, 0.83 * blink, PEARL, z)
        p.oval(x + 0.51, top - 0.25, 0.29, 0.48 * blink, NAVY, z)
        p.oval(x + 0.55, top - 0.44, 0.1, 0.11 * blink, PEARL, z)
        p.oval(x + 1.93, top + 0.77, 1.91, 0.97, "#85d5a5", z)
        p.oval(x + 3.06, top + 0.15, 0.20, 0.14, TEAL, z)
        p.line(
            [(x + 1, top + 0.7), (x + 1.53, top + 1.17), (x + 2.9, top + 1.21)],
            TEAL,
            0.15,
            z,
        )
        p.oval(x - 0.73, top + 0.6, 0.41, 0.22, "#ffa583", z)
        # Clip the rising face at the plane of the water.
        if top + 2.2 > surface:
            p.poly(
                [
                    (x - 2.32, surface),
                    (x + 4, surface),
                    (x + 4, surface + 4.36),
                    (x - 2.32, surface + 4.36),
                ],
                (0, 0, 0, 0),
                0.02,
            )
    p.line(
        [(x - 2.2, surface), (x - 0.62, surface + 0.22), (x + 2.52, surface)],
        SKY,
        0.22,
        0.03,
    )
    b = min(surface - 0.12, top - 1.74)
    z = 0.21 + lift * 3.1
    p.poly(
        [(x - 2.55, b - 1.35), (x - 1.52, b), (x + 1.36, b), (x + 2.59, b - 1.35)],
        RED,
        z,
    )
    p.poly(
        [(x - 2.55, b - 1.35), (x, b - 0.31), (x + 2.59, b - 1.35), (x, b - 0.92)],
        CORAL,
        z,
    )
    p.poly(
        [(x - 1.32, b - 0.81), (x, b - 2.5), (x + 1.21, b - 0.81), (x, b - 0.31)],
        PEARL,
        z,
    )
    p.poly([(x, b - 2.5), (x + 1.21, b - 0.81), (x, b - 0.31)], LINEN, z)
    for i in range(5):
        phase = (t * 2 + i * 0.18) % 1
        p.oval(
            x + 4 + i * 0.71,
            1.7 - phase * 3,
            0.12 + 0.28 * phase,
            0.10 + 0.19 * phase,
            SKY,
            0.07,
        )
    if 0.36 < t < 0.52:
        sparkle(p, x - 3.1, top - 3, arch(t, 0.36, 0.52), z)


def aviator(p, t):
    # A running start, a moment of disbelief, then four quick wing beats.
    flight = smooth(t, 0.13, 0.41) - smooth(t, 0.59, 0.9)
    x = -1.9 - 2.6 * math.cos(math.tau * t)
    y = -2.32 - 7.9 * flight + 0.29 * wave(4 * t)
    flap = wave(6 * t)
    z = -y / 3.5
    # Preserve the flight path and full-size windsock. The pig is 1.7 m long.
    scene = p
    p.shadow(x, 0, 2.45 - 0.9 * flight, 0.67 - 0.2 * flight)
    p = p.scaled(0.64, x, y + 2.32, z - 0.66)
    for i in (-1, 1):
        for j in (-1, 1):
            a = x + i * 1.95 + j * 0.38
            b = y + 2.09 + i * j * 0.32 * wave(t * 4)
            p.line(
                [(a, y + 0.8), (a + i * flight * 0.57, b)],
                "#c96469" if j < 0 else "#f79a99",
                0.54,
                z - 0.24,
            )
            p.oval(a + i * flight * 0.57, b, 0.37, 0.27, WOOD, z - 0.33)
    p.line(
        [
            (x - 2.87, y),
            (x - 4.1, y - 0.28),
            (x - 4.67, y - 1.17),
            (x - 4.22, y - 1.88),
            (x - 3.72, y - 1.51),
            (x - 4.55, y - 0.95),
            (x - 5.31, y - 1.41 + 0.36 * flap),
        ],
        "#d06066",
        0.27,
        z,
    )
    p.oval(x, y, 3.48, 1.82, "#d66e76", z)
    p.oval(x - 0.13, y - 0.18, 3.31, 1.6, "#fa9899", z)
    for j in (0, 1, 2):
        a = x - 1.48 - j * 0.51
        b = y - 2.81 - 1.85 * flap + j * 0.74
        p.line([(x - 0.22, y - 0.3), (a, b)], "#b0c9d8", 1.17, z + 0.24)
        p.line([(x - 0.23, y - 0.51), (a, b - 0.18)], PEARL, 0.99, z + 0.29)
        p.oval(a, b - 0.17, 0.48, 0.54, PEARL, z + 0.29)
    p.line(
        [
            (x + 1.4, y - 0.36),
            (x + 0.57, y - 1.62),
            (x - 1.54, y - 1.65 + 0.46 * flap),
            (x - 4.1, y - 2.74 + 0.79 * flap),
        ],
        RED,
        0.5,
        z + 0.18,
    )
    p.oval(x + 2.28, y - 0.62, 1.92, 1.78, "#ffafa3", z + 0.2)
    p.oval(x + 3.93, y - 0.22, 1.03, 0.82, "#e77380", z + 0.2)
    for j in (0, 0.67):
        p.oval(x + 3.76 + j, y - 0.27, 0.17, 0.27, "#9d455c", z + 0.2)
    p.oval(x + 2.02, y - 1.83, 1.75, 1.12, WOOD, z + 0.65)
    p.poly(
        [(x + 0.66, y - 2.08), (x + 0.45, y - 3.53), (x + 1.82, y - 2.67)],
        "#fa9899",
        z + 0.77,
    )
    p.line([(x + 0.5, y - 1.44), (x + 3.93, y - 1.5)], NAVY, 0.38, z + 0.33)
    p.oval(x + 2.68, y - 1.46, 0.86, 0.92, NAVY, z + 0.39)
    p.oval(x + 2.68, y - 1.46, 0.65, 0.70, "#48adbb", z + 0.4)
    p.line([(x + 2.29, y - 1.31), (x + 2.86, y - 1.93)], PEARL, 0.21, z + 0.44)
    p = scene
    # A windsock gives the viewer a fixed reference for the takeoff.
    p.line([(7.2, 1), (7.2, -6.65)], WOOD, 0.24, 1)
    for i in range(5):
        h = 0.72 - 0.11 * i
        a = 7.6 + i * 0.79
        b = -6.63 + 0.34 * wave(3 * t - 0.09 * i) + i * 0.22
        p.line(
            [(a - 0.44, b), (a + 0.44, b)], RED if i % 2 == 0 else PEARL, 2 * h, 1.88
        )


def fountain(p, t):
    # A leaky garden hose turns a painted garden gnome into a tiny astronaut.
    lift = smooth(t, 0.16, 0.32) - smooth(t, 0.58, 0.82)
    height = lift * (8.7 + 0.61 * wave(t * 5))
    # A 75 cm ornament including the pointed hat. Its feet follow the jet.
    size = 0.30
    p.line(
        [(-11, 1), (-7, 1), (-6, 2.1), (-3.2, 2.3), (-1, 0.43), (0, 0)],
        TEAL,
        0.23,
        0.06,
    )
    p.line(
        [(-10.8, 0.87), (-7, 0.87), (-6, 1.97), (-3.2, 2.17), (-1, 0.3), (0, -0.13)],
        MINT,
        0.09,
        0.08,
    )
    p.oval(0, 0, 1.16 * size, 0.5 * size, WOOD)
    p.oval(0.12 * size, -0.14 * size, 0.79 * size, 0.27 * size, GOLD)
    x = 0.27 * lift * wave(3 * t)
    if height > 0.01:
        p.poly(
            [
                (-0.15, 0),
                (x - 1.3 * size, -height),
                (x + 1.3 * size, -height),
                (0.15, 0),
            ],
            "#449bbc",
            0.4,
        )
        for i in range(-1, 2):
            a = 0.21 * size * i
            p.line(
                [
                    (a, 0),
                    (x * 0.71 + a * 2 + 0.05 * wave(6 * t), -height * 0.71),
                    (x + a * 5, -height),
                ],
                SKY,
                0.09,
                0.66,
            )
        for i in range(12):
            u = (3 * t + i / 12) % 1
            q = -1 if i % 2 else 1
            px = x + q * (0.55 * size + u * (2.5 + i % 3))
            py = -height * (1 - u * u) - 2.4 * u * (1 - u)
            p.oval(px, py, 0.16, 0.31, PEARL if i % 3 == 0 else SKY, 0.3)
    z = height / (SCALE * D)
    garden_gnome(p.scaled(size, x=x, y=-height, z=z), x, -height, z, lift)
    # The gardener manages to push the lever back down.
    press = smooth(t, 0.48, 0.59) - smooth(t, 0.83, 0.97)
    angle = -0.90 + 1.35 * press
    hinge = (-6.86, -2.13)
    grip = hinge[0] + 0.94 * math.cos(angle), hinge[1] + 0.94 * math.sin(angle)
    p.line([(-6.86, 0.76), hinge], WOOD, 0.34, 0.41)
    p.line([hinge, grip], RED, 0.21, 0.58)
    p.oval(*grip, 0.26, 0.26, RED, 0.56)
    lean = 0.43 * press
    hand_y = grip[1] - 0.1
    person(
        p,
        -8,
        0.1,
        2,
        lean=lean,
        gaze=-0.16 * lift,
        hands=((-1, -2.62), (grip[0] + 8 + lean * hand_y / 5, hand_y)),
    )
    for dx, h in [(4.91, 2.6), (6.1, 1.7), (7.2, 3.8)]:
        p.line([(dx, 0.6), (dx - 0.27, -h)], LEAF, 0.22, 0.33)
        for k in range(6):
            a = k * math.pi / 3
            p.oval(
                dx - 0.27 + 0.51 * math.cos(a),
                -h + 0.51 * math.sin(a),
                0.31,
                0.31,
                LINEN,
                0.61,
            )
        p.oval(dx - 0.27, -h, 0.29, 0.29, GOLD, 0.65)


def garden_gnome(p, x, b, z, lift):
    for side in (-1, 1):
        p.oval(x + side * 0.64, b - 0.23, 0.59, 0.31, NAVY, z)
        p.line(
            [(x + side * 0.62, b - 2.27), (x + side * 1.68, b - 1.42 - 2.1 * lift)],
            BLUE,
            0.67,
            z + 0.52,
        )
        p.oval(x + side * 1.7, b - 1.42 - 2.1 * lift, 0.36, 0.36, HONEY, z + 0.52)
    p.poly(
        [
            (x - 1.38, b - 0.47),
            (x - 0.82, b - 2.77),
            (x + 0.82, b - 2.77),
            (x + 1.38, b - 0.47),
        ],
        "#166491",
        z + 0.51,
    )
    p.oval(x, b - 3.26, 1.23, 1.04, "#eda578", z + 1)
    p.poly(
        [
            (x - 1.17, b - 3.3),
            (x - 0.21, b - 2.85),
            (x + 1.17, b - 3.31),
            (x + 0.98, b - 2.11),
            (x - 0.13, b - 1),
            (x - 1.2, b - 2.39),
        ],
        PEARL,
        z + 0.7,
    )
    for dx in (-0.43, 0.43):
        p.oval(x + dx, b - 3.49, 0.14, 0.18, INK, z + 1)
    p.oval(x, b - 3.1, 0.37, 0.31, "#db6853", z + 0.98)
    p.poly(
        [
            (x - 1.48, b - 3.84),
            (x - 0.97, b - 5.77),
            (x + 0.8, b - 7.45),
            (x + 0.64, b - 6.46),
            (x + 1.38, b - 3.84),
        ],
        RED,
        z + 1.53,
    )
    p.poly(
        [
            (x - 1.18, b - 4.12),
            (x - 0.82, b - 5.67),
            (x + 0.5, b - 7.08),
            (x - 0.34, b - 5.25),
        ],
        "#ff7856",
        z + 1.53,
    )
    p.oval(x, b - 3.94, 1.46, 0.22, "#ae3544", z + 1.11)


def magic(p, t):
    # A wide stage hat with a 58 cm brim, including the rabbit and carrot.
    p = p.scaled(0.24)
    # The rabbit is the magician. It produces a carrot almost its own size.
    up = smooth(t, 0.12, 0.32) - smooth(t, 0.81, 0.94)
    carrot = smooth(t, 0.44, 0.60) - smooth(t, 0.72, 0.81)
    p.shadow(0, 0, 4.7, 1.3)
    p.oval(0, -0.24, 2.85, 0.89, NAVY)
    p.poly([(-2.87, -0.25), (-3.29, -4.08), (3.29, -4.08), (2.87, -0.25)], NAVY, 0.72)
    p.line([(-1.93, -0.33), (-2.16, -3.9)], "#535077", 0.86, 0.8)
    p.poly(
        [
            (-3.15, -3.67),
            (0, -3.14),
            (3.15, -3.67),
            (3.12, -2.55),
            (0, -2.04),
            (-3.12, -2.55),
        ],
        RED,
        0.92,
    )
    p.oval(0, -4, 4.59, 1.12, "#413e5b", 1.14)
    p.oval(0, -4.17, 3.05, 0.82, "#221f3a", 1.2)
    x = 0.35 * wave(t * 2)
    b = -4.15
    for side in (-1, 1):
        tip = x + side * (1.55 + wave(t * 3) * 0.65)
        h = b - 1.9 - 6.44 * up + side * 0.46 * wave(4 * t)
        p.line([(x + side * 0.62, b - 2.94 * up), (tip, h)], PEARL, 1.09, 1.56)
        p.oval(tip, h, 0.55, 0.57, PEARL, 1.93)
        p.line(
            [(x + side * 0.76, b - 3.47 * up), (tip, h + 0.24)], "#e7999d", 0.45, 1.76
        )
    if up > 0.01:
        y = b - 2.52 * up
        p.oval(x, y, 1.94, 1.98 * up, PEARL, 1.74)
        for side in (-1, 1):
            p.oval(x + side * 0.74, y - 0.21 * up, 0.24, 0.34 * up, NAVY, 1.76)
            p.oval(x + side * 0.74 + 0.06, y - 0.32 * up, 0.08, 0.08 * up, PEARL, 1.76)
            p.oval(x + side * 1.23, y + 0.47 * up, 0.34, 0.19 * up, "#efb4ac", 1.63)
            p.oval(side * 1.83, b + 0.25, 0.58, 0.55 * up, LINEN, 1.37)
            p.poly(
                [
                    (x, b),
                    (x + side * 0.79, b - 0.41 * up),
                    (x + side * 0.79, b + 0.54 * up),
                ],
                RED,
                1.47,
            )
        p.oval(x, y + 0.27 * up, 0.28, 0.18 * up, "#b96870", 1.76)
        p.line(
            [(x, y + 0.44 * up), (x, y + 0.69 * up), (x + 0.39, y + 0.71 * up)],
            INK,
            0.10,
            1.59,
        )
    angle = -0.23 - 1.02 * carrot
    a, b = 1.86 + 4.62 * math.cos(angle), -4.12 + 4.62 * math.sin(angle)
    p.line([(1.86, -4.12), (a, b)], INK, 0.31, 1.61)
    p.line(
        [(a - 0.91 * math.cos(angle), b - 0.91 * math.sin(angle)), (a, b)],
        PEARL,
        0.32,
        1.63,
    )
    if carrot:
        for i in range(5):
            sparkle(
                p,
                a + (i - 2) * 1.58,
                b - 1.38 + wave(0.21 * i + 2 * t),
                0.55 * carrot,
                2.18,
            )
        cx, cy = a + 2.17 * carrot, b - 1.2 * carrot

        def at(dx, dy):
            return cx + dx * carrot, cy + dy * carrot

        p.poly([at(-2.4, 3.24), at(0.16, -2.33), at(2.42, -0.8)], "#ef7024", 2.57)
        p.poly([at(-2.4, 3.24), at(0.16, -2.33), at(0.89, -1.77)], "#ffa82b", 2.6)
        for i in (0, 1, 2):
            p.line(
                [at(1.23, -1.4), at(1.31 + i * 1.04, -4.61 + i * 0.72)],
                MINT if i == 1 else LEAF,
                0.57 * carrot,
                2.9,
            )


def dachshund(p, t):
    # The kite goes up. The paws keep running long after take-off.
    wind = wave(t)
    lift = smooth(t, 0.2, 0.4) - smooth(t, 0.58, 0.81)
    a = round((4.4 + 3.46 * wind) * 6) / 6
    b = round((-12.63 - lift * 4 + 1.14 * wave(t * 2)) * 6) / 6
    x = -4 + lift * 2 + 1.6 * wind
    y = -1.42 - lift * 4.68 + 0.17 * wave(t * 8)
    # Keep the kite aloft while shortening the dog to 82 cm nose to tail.
    size = 0.29
    paws = y + 1.42
    p.line(
        [
            (x + 1.95 * size, paws - 1.42 * size),
            ((x + a) / 2 - 0.72, (y + b) / 2 + 1.6 - lift),
            (a, b),
        ],
        LINEN,
        0.12,
        1.71,
    )
    scene = p
    p = p.scaled(0.65, a, b, 4.6)
    pts = [(a, b + 3.68)]
    for i in range(1, 6):
        u = a + i * 0.79 + 0.76 * wave(t * 3 - 0.11 * i)
        v = b + 3.68 + 0.81 * i + 0.41 * wave(t * 3 - 0.1 * i)
        pts.append((u, v))
        if i % 2:
            for side in (-1, 1):
                p.poly(
                    [
                        (u, v),
                        (u + side * 0.68, v - side * 0.26),
                        (u + side * 0.47, v - side * 0.82),
                    ],
                    RED if i % 4 == 1 else GOLD,
                    3.41,
                )
    p.line(pts, WOOD, 0.14, 3.52)
    kite = [(a - 3, b - 0.4), (a - 0.19, b - 3.44), (a + 3, b - 0.67), (a, b + 3.68)]
    for i, colour in enumerate([RED, GOLD, "#ef723f", TEAL]):
        p.poly([(a, b), kite[i], kite[(i + 1) % 4]], colour, 4.6)
    for i in (0, 1):
        p.line([kite[i], kite[i + 2]], LINEN, 0.14, 4.7)
    scene.shadow(x, 0, (3.72 - lift) * size, (0.86 - lift * 0.27) * size)
    z = -y / 3.4
    p = scene.scaled(size, x, paws, z - 1.42 / 3.4)
    for sign in (-1, 1):
        for j in (-1, 1):
            foot = x + sign * 2.03 + j * 0.31
            step = wave(8 * t) * j * sign
            p.line(
                [(foot, y + 0.21), (foot + 0.43 * step, y + 1.23)],
                INK if j < 0 else WOOD,
                0.42,
                z - 0.16,
            )
            p.oval(foot + 0.43 * step + 0.13, y + 1.23, 0.41, 0.19, HONEY, z - 0.3)
    p.line(
        [
            (x - 2.64, y),
            (x - 4.27, y - 0.47),
            (x - 5.13, y - 1.37 + wave(6 * t) * 0.72),
        ],
        WOOD,
        0.39,
        z,
    )
    p.oval(x, y, 3.31, 1.01, "#813e2e", z)
    p.oval(x - 0.11, y - 0.23, 3.12, 0.71, "#b15732", z + 0.15)
    p.line([(x + 1.58, y - 0.52), (x + 2.32, y + 0.59)], RED, 0.42, z + 0.23)
    p.oval(x + 2.92, y - 0.89, 1.29, 1.24, "#b15732", z + 0.31)
    p.oval(x + 3.98, y - 0.94, 1.17, 0.54, HONEY, z + 0.3)
    p.oval(x + 4.99, y - 1.17, 0.38, 0.31, INK, z + 0.35)
    p.oval(x + 3.28, y - 1.46, 0.17, 0.19, INK, z + 0.44)
    p.oval(
        x + 2.03 - lift * 0.69, y - 0.63 - lift * 0.82, 1.03, 0.63, "#5b332b", z + 0.35
    )
    p.oval(x + 4.26, y - 0.29, 0.17, 0.31, "#fc8581", z + 0.19)


SCENES = [
    (
        "seegespenst",
        "Wer trägt da das Papierschiff?",
        "Auf dem Lautersee",
        (-1050, -1538),
        6,
        lautersee,
    ),
    ("flugschwein", "Schwein im Anflug", "Waffenried", (-47, -3159), 6, aviator),
    ("zwergenstart", "Wasser marsch!", "Unterhaid", (86, -1638), 6, fountain),
    ("zauberhase", "Und jetzt die Möhre!", "Galgenbühl", (-351, -506), 6, magic),
    (
        "dackelflug",
        "Vier Pfoten über dem Boden",
        "Straßburg",
        (-198, -1263),
        6,
        dachshund,
    ),
]
