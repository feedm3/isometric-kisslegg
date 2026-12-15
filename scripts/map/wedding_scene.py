"""A four-legged wedding guest gets into the photograph at Bärenweiler."""

import math

from neighbourhood_art import INK, LEAF, WOOD, person

SITE = (-1001, -1324)
IVORY = "#fffdf1"
ROSE = "#e15c79"
RIBBON = "#c42344"
NAVY = "#2d4357"


def progress(t, a, b):
    u = min(1, max(0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def flowers(p, x, y, s, z):
    for i in range(7):
        a = i * 2.4
        dx, dy = math.cos(a), math.sin(a)
        p.line([(x, y), (x + s * dx, y + s * dy)], LEAF, s * 0.36, z)
    for dx, dy, c in [
        (-0.49, -0.28, ROSE),
        (0.52, 0.12, "#f08c76"),
        (-0.15, 0.41, "#a93260"),
        (0.24, -0.47, IVORY),
        (-0.03, -0.12, "#f8bccc"),
    ]:
        p.oval(x + dx * s, y + dy * s, s * 0.35, s * 0.31, c, z)


def arbor(p):
    # A portable timber arch with an asymmetrical garland.
    for x in (2, 9):
        y = -1 - x * 0.16
        p.ground(y)
        p.line([(x, y), (x, y - 7.9)], "#ac774e", 0.31, 1.4)
        p.line([(x - 0.65, y + 0.09), (x + 0.65, y - 0.09)], WOOD, 0.28, 0.04)
    # The beam and its garland run level across both posts.
    p.ground(0, rise=7.9)
    p.line([(1.58, -9.21), (9.42, -10.46)], WOOD, 0.35, 2.54)
    for i in range(29):
        x = 1.94 + i * 0.25
        y = -8.88 - x * 0.16
        p.line([(x, y), (x + 0.29, y + 0.53 * math.cos(i * 2.7))], LEAF, 0.29, 2.59)
    for x, y, s in [
        (2, -7.85, 0.56),
        (2.28, -9.03, 0.96),
        (3.43, -9.48, 0.65),
        (4.33, -9.68, 0.37),
        (8.22, -10.12, 0.51),
        (9, -10.23, 0.74),
        (9, -9.16, 0.41),
    ]:
        flowers(p, x, y, s, 2.63)


def couple(p, t):
    turn = progress(t, 17, 23) - progress(t, 32, 39)
    # Groom, with lapels, buttonhole and an arm around the bride.
    p.ground(-0.82)
    for x in (6.18, 7.04):
        p.line([(x, -3.39), (x, -1.01)], NAVY, 0.56, 0.52)
        p.oval(x - 0.11, -0.98, 0.46, 0.19, INK, 0.08)
    p.line([(6.23, -5.27), (5.16, -4.43), (4.05, -4.03)], NAVY, 0.47, 1.17)
    p.poly([(5.92, -5.51), (7.18, -5.39), (7.4, -3.05), (5.85, -3.23)], NAVY, 1)
    p.poly([(6.04, -5.42), (6.36, -4.43), (6.75, -5.43)], IVORY, 1.4)
    p.line([(6.14, -5.22), (6.69, -5.29)], RIBBON, 0.18, 1.41)
    p.line([(7.1, -5.24), (7.47, -4.12), (7.27, -3.15)], "#40586d", 0.52, 1.07)
    p.oval(7.25, -3.03, 0.2, 0.24, "#b5714c", 0.83)
    flowers(p, 6.93, -4.98, 0.25, 1.44)

    p.ground(-0.19)
    p.poly(
        [
            (3.55, -4.24),
            (4.6, -4.25),
            (6.21, -0.38),
            (7.03, -0.35),
            (6.8, -0.12),
            (4.36, 0.06),
        ],
        "#eee7dc",
        0.25,
    )
    p.oval(4.24, -0.39, 1.75, 0.48, IVORY, 0.09)
    p.poly(
        [
            (3.43, -4.56),
            (4.79, -4.51),
            (4.62, -3.32),
            (5.98, -0.38),
            (2.51, -0.28),
            (3.57, -3.28),
        ],
        IVORY,
        0.81,
    )
    p.poly([(4.28, -3.36), (4.61, -3.35), (5.77, -0.32), (4.8, -0.17)], "#e3e3da", 0.42)
    p.line([(3.49, -3.38), (4.64, -3.42)], "#dda49d", 0.18, 0.98)
    p.line([(4.82, -4.3), (4.96, -3.58), (3.67, -3.08)], "#e1a275", 0.38, 1.08)
    p.line([(3.47, -4.26), (3.12, -3.27), (3.73, -3.09)], "#edb689", 0.36, 1.08)
    p.line([(3.76, -2.62), (3.44, -3.77)], LEAF, 0.24, 0.89)
    flowers(p, 3.38, -3.65, 0.79, 1.15)
    for bride, x, y, skin, hair in [
        (False, 6.39, -6.02, "#bb7951", "#513839"),
        (True, 4, -5.28, "#edb689", "#784333"),
    ]:
        x -= 0.15 * turn
        y += 0.11 * turn
        if bride:
            p.oval(x + 0.55, y - 0.37, 0.48, 0.49, hair, 1.63)
            p.poly(
                [(x + 0.46, y - 0.33), (x + 1.49, y + 2.67), (x + 0.76, y + 2.52)],
                "#f5ecde",
                1.24,
            )
        p.oval(x, y, 0.71, 0.83, hair, 1.6)
        p.oval(x - 0.19, y + 0.12, 0.56, 0.63, skin, 1.63)
        p.oval(x + 0.14, y - 0.42, 0.56, 0.26, hair, 1.72)
        p.oval(x - 0.69, y + 0.19, 0.14, 0.12, skin, 1.65)
        p.oval(x - 0.47, y + 0.02 + 0.14 * turn, 0.087, 0.09, INK, 1.67)
        p.line(
            [(x - 0.55, y + 0.37), (x - 0.43, y + 0.42), (x - 0.24, y + 0.31)],
            "#83452d",
            0.11,
            1.58,
        )
        if bride:
            flowers(p, x + 0.52, y - 0.34, 0.32, 1.78)


def dog(p, t):
    # A small spaniel races in from beside the arch and leaps into the
    # photograph. Hold the high point for a single shutter release.
    run = progress(t, 7, 28) - progress(t, 29, 45)
    turn = 1 - 2 * (progress(t, 26, 30) - progress(t, 44, 48))
    x = 10.82 - 10.05 * run
    ground = 0.6 + 1.39 * run
    jump = max(0, 1 - ((t - 24) / 3.5) ** 2)
    stride = math.sin(run * math.tau * 3)
    y = ground - 3.35 * jump - 0.16 * abs(stride)
    ginger = "#aa532b"
    p.ground(ground)
    for side in (-1, 1):
        for end in (-1, 1):
            hip = x + end * 0.59 * turn
            paw = hip + side * (0.42 * stride + 0.13) + end * 0.58 * jump
            h = y - 0.13 - jump * (0.31 - 0.23 * end)
            p.line(
                [(hip, y - 0.92), (paw, h)],
                WOOD if side < 0 else ginger,
                0.26,
                0.23 + jump,
            )
            p.oval(paw, h, 0.19, 0.12, IVORY, 0.06 + jump)
    p.line(
        [
            (x + turn * 0.59, y - 1.11),
            (x + turn * 1.52, y - 1.77 + 0.3 * math.sin(math.tau * t / 6)),
        ],
        ginger,
        0.24,
        0.48 + jump,
    )
    p.oval(x, y - 1.08, 0.56 + 0.42 * abs(turn), 0.54, ginger, 0.38 + jump)
    hx = x - 0.74 * turn
    p.oval(hx, y - 1.39, 0.45, 0.61, IVORY, 0.46 + jump)
    p.oval(hx, y - 1.84, 0.62, 0.56, ginger, 0.67 + jump)
    p.oval(hx + 0.31 * turn, y - 1.74 - 0.35 * jump, 0.33, 0.52, "#6b3924", 0.59 + jump)
    p.oval(hx - 0.42 * turn, y - 1.69, 0.34, 0.25, IVORY, 0.58 + jump)
    p.oval(hx - 0.72 * turn, y - 1.77, 0.16, 0.13, INK, 0.6 + jump)
    p.oval(hx - 0.24 * turn, y - 1.98, 0.087, 0.10, INK, 0.67 + jump)
    for side in (-1, 1):
        p.poly(
            [
                (hx, y - 1.22),
                (hx + 0.36 * side, y - 1.44),
                (hx + 0.36 * side, y - 1.02),
            ],
            RIBBON,
            0.45 + jump,
        )


def photo(p, phase):
    t = phase * 48
    arbor(p)
    couple(p, t)
    dog(p, t)
    flash = max(0, 1 - abs(t - 24) / 1.5)
    lean = progress(t, 3, 18) - progress(t, 27, 42)
    person(
        p,
        -8.92,
        1.38,
        1,
        lean=0.49 * lean,
        step=0.39,
        hands=((0.77, -3.37), (1.6, -4.76)),
    )
    # Tripod and lens. A brief glint coincides with the dog in mid-air.
    for foot in [-8.71, -7.08, -5.93]:
        p.line([(foot, 1.62), (-7.23, -3.17)], INK, 0.17, 0.7)
    p.poly(
        [(-7.97, -4.01), (-6.64, -4.01), (-6.64, -3.12), (-7.97, -3.12)],
        "#263541",
        1.38,
    )
    p.line([(-6.75, -3.54), (-6.04, -3.54)], "#42546a", 0.64, 1.4)
    p.oval(-6.09, -3.56, 0.16, 0.35, "#89b2ba", 1.4)
    p.line([(-7.55, -4.19), (-6.94, -4.19)], IVORY, 0.3, 1.53)
    if flash:
        p.ground()
        for i in range(8):
            a = i * math.pi / 4
            r = (1.61 if i % 2 else 2.06) * flash
            p.line(
                [(-6.12, -3.56), (-6.12 + math.cos(a) * r, -3.56 + math.sin(a) * r)],
                "#fff6b8",
                0.17,
                1.6,
            )
        p.oval(-6.12, -3.56, 0.71 * flash, 0.71 * flash, IVORY, 1.6)


SCENES = [
    ("hochzeitsfoto", "Alle mal lächeln!", "Hochzeit in Bärenweiler", SITE, 6, photo)
]
