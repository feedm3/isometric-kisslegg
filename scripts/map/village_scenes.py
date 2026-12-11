"""Small fictional mishaps on surveyed ground. See docs/village-scenes.md."""

import math

from neighbourhood_art import (
    BLUE,
    CORAL,
    GOLD,
    HONEY,
    INK,
    LEAF,
    LINEN,
    PINK,
    SKINS,
    WOOD,
    person,
)

MUSIC = (1045.4, -1326.3)
WEDDING = (-990, -1322)
ICE = (15.5, 150.78)
CANOPY = "#208d92"
STRAWBERRY = "#ec4f7e"
BRASS = "#e19a30"
PAGE = "#fff6dc"
SILK = "#fffaf1"
PETAL = "#d03e67"
SUIT = "#294257"


def ease(t, start, end):
    u = min(1.0, max(0.0, (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


def band_costume(p, pose):
    p.poly(
        [pose(-0.49, -4.54), pose(0.42, -4.45), pose(0.58, -2.62), pose(-0.46, -2.56)],
        "#27584b",
        1.01,
    )
    p.poly([pose(-0.25, -4.54), pose(0.37, -4.48), pose(0.11, -3.96)], LINEN, 1.04)
    p.line([pose(-0.12, -4.37), pose(0.26, -4.25)], CORAL, 0.19, 1.08)
    for y in (-3.63, -3.24, -2.85):
        p.oval(*pose(0.07, y), 0.065, 0.08, GOLD, 1.06)


def snare(p, beat):
    # A marching snare hangs from a cream cross strap.
    pose = person(p, -2.1, -3.83, 5, size=0.93, hands=((-1.03, -3.21), (1.15, -3.13)))
    band_costume(p, pose)
    p.line([pose(-0.44, -4.54), pose(0.61, -2.37)], LINEN, 0.18, 1.04)
    x, y = -1.87, -6.12
    p.poly(
        [(x - 1.11, y), (x + 1.11, y), (x + 1.06, y + 0.97), (x - 1.06, y + 0.97)],
        "#a6463b",
        0.63,
    )
    for i in range(-2, 3):
        p.line([(x + i * 0.4, y), (x + i * 0.4, y + 0.96)], HONEY, 0.10, 0.67)
    p.line([(x - 1.08, y + 0.96), (x + 1.08, y + 0.96)], INK, 0.16, 0.46)
    p.oval(x, y, 1.12, 0.35, LINEN, 0.8)
    for side, hand in ((-1, (-1.03, -3.21)), (1, (1.15, -3.13))):
        p.line(
            [pose(*hand), (x + 0.21 * side, y - 0.65 * (1 + side * beat))],
            WOOD,
            0.14,
            0.88,
        )


def trombone(p, stroke):
    x, y = -5.87, 0.77
    grip = 1.48 + 0.78 * stroke, -4.51 + 0.12 * stroke
    pose = person(p, x, y, 0, hands=((0.94, -4.51), grip), step=0.27)
    band_costume(p, pose)
    # The mouthpiece stays put, the lower double slide extends with the hand.
    p.line([(x + 0.55, y - 4.88), (x + 2.42, y - 4.88)], BRASS, 0.21, 1.46)
    p.line([(x + 1.03, y - 4.84), (x + 1.03, y - 4.24)], HONEY, 0.15, 1.37)
    a, b = pose(*grip)
    p.line(
        [(a, b - 0.14), (a + 1.43, b - 0.14), (a + 1.52, b + 0.24), (a, b + 0.24)],
        BRASS,
        0.15,
        1.4,
    )
    for dy in (-0.14, 0.24):
        p.line([(x + 0.84, y - 4.51 + dy), (a, b + dy)], "#f6d884", 0.13, 1.38)
    p.line([(a, b - 0.17), (a, b + 0.27)], WOOD, 0.12, 1.4)
    p.poly(
        [
            (x + 1.66, y - 4.99),
            (x + 2.53, y - 5.52),
            (x + 2.53, y - 4.51),
            (x + 1.66, y - 4.78),
        ],
        BRASS,
        1.46,
    )
    p.oval(x + 2.55, y - 5.01, 0.23, 0.59, "#fbd476", 1.52)
    p.oval(x + 2.59, y - 5.01, 0.16, 0.44, "#8d4a25", 1.53)
    p.oval(a, b, 0.15, 0.15, SKINS[0][0], 1.38)


def tuba(p, t, beat):
    # As the page sticks, the free hand comes up and puts it back on the stand.
    peel = ease(t, 0.46, 0.55)
    replace = ease(t, 0.56, 0.79)
    recover = ease(t, 0.79, 0.94)
    hand = (
        1.03 - 1.28 * peel + 2.77 * replace - 1.49 * recover,
        -3.09 - 1.13 * peel + 0.99 * replace + 0.14 * recover,
    )
    pose = person(p, 3.54, 0.14, 3, facing=-1, hands=((-0.58, -3.17), hand), step=0.33)
    band_costume(p, pose)
    bow = 0.08 * beat
    # Bell, coiled tubing, valves and leadpipe.
    p.poly(
        [(4.51, -4.84), (4.91, -4.89), (6.31, -6.81 + bow), (4.16, -7.12 + bow)],
        BRASS,
        1.88,
    )
    p.oval(5.22, -6.99 + bow, 1.10, 0.43, "#ffdf84", 2.18)
    p.oval(5.22, -6.99 + bow, 0.90, 0.31, "#90502d", 2.21)
    tube = [
        (4.72, -5.27),
        (5.27, -3.54),
        (5.10, -2.20),
        (4.54, -1.86),
        (3.16, -1.88),
        (2.76, -2.29),
        (2.77, -3.25),
        (3.29, -3.62),
        (4.18, -3.57),
        (4.31, -2.76),
        (3.50, -2.72),
    ]
    p.line(tube, BRASS, 0.44, 1.07)
    p.line(tube, "#f9d874", 0.15, 1.09)
    p.line([(2.95, -4.72), (3.52, -4.62), (3.74, -3.64)], BRASS, 0.19, 1.4)
    for x in (3.3, 3.66, 4.02):
        p.line([(x, -4.01), (x, -2.75)], HONEY, 0.17, 1.1)
        p.line([(x - 0.11, -4.03), (x + 0.11, -4.03)], LINEN, 0.12, 1.31)
    p.oval(*pose(-0.58, -3.17), 0.2, 0.2, SKINS[3][0], 1.04)
    return pose(*hand)


def score(p, x, y, angle):
    c, s = math.cos(angle), math.sin(angle)

    def point(dx, dy):
        return x + c * dx - s * dy, y + s * dx + c * dy

    height = (0.2 - y) / 3
    p.poly(
        [
            point(-0.68, -0.83),
            point(0.66, -0.89),
            point(0.75, 0.78),
            point(-0.65, 0.81),
        ],
        PAGE,
        height,
    )
    for v in (-0.56, 0.05, 0.27):
        p.line([point(-0.47, v), point(0.46, v - 0.04)], "#756553", 0.085, height)
    for u, v in ((-0.33, -0.14), (0.14, -0.24), (0.27, 0.55)):
        p.oval(*point(u, v), 0.12, 0.09, INK, height)
        p.line([point(u + 0.09, v), point(u + 0.09, v - 0.29)], INK, 0.075, height)


def sheet_music(p, t):
    beat = math.sin(6 * math.tau * t)
    snare(p, beat)
    trombone(p, 0.5 + 0.5 * math.sin(3 * math.tau * t))
    # One page remains on the stand, the other sails towards the tuba.
    p.line([(-0.96, 0.79), (0.03, 0.1), (1.05, 0.65)], INK, 0.18, 0.12)
    p.line([(0.03, 0.56), (0.03, -3.57)], INK, 0.19, 0.60)
    p.poly([(-1.14, -4.65), (1.13, -4.99), (1.34, -3.11), (-0.88, -2.83)], INK, 1.2)
    p.poly([(-1.02, -4.59), (-0.22, -4.71), (-0.08, -3.14), (-0.83, -3.02)], LINEN, 1.3)
    for y in (-4.2, -3.91, -3.62):
        p.line([(-0.81, y), (-0.35, y - 0.08)], INK, 0.075, 1.32)
    hx, hy = tuba(p, t, beat)
    wind = ease(t, 0.12, 0.41)
    if t < 0.55:
        gust = math.sin(math.pi * wind)
        x = 0.55 + 2.77 * wind + 0.44 * math.sin(math.tau * wind)
        y = -3.91 - 1.02 * wind - 3.68 * gust
        angle = 0.83 * math.sin(math.tau * wind)
    elif t < 0.79:
        angle = 0.42 * math.sin(math.pi * ease(t, 0.55, 0.79))
        x = hx - 0.47 * math.cos(angle) + 0.82 * math.sin(angle)
        y = hy - 0.47 * math.sin(angle) - 0.82 * math.cos(angle)
    else:
        x, y, angle = 0.55, -3.91, 0
    score(p, x, y, angle)


def silver_hair(p, pose):
    p.oval(*pose(-0.41, -5.39), 0.27, 0.49, "#bfbab0", 1.57)
    p.oval(*pose(0.06, -5.75), 0.64, 0.39, "#ded8cd", 1.63)
    p.oval(*pose(-0.04, -5.91), 0.46, 0.18, "#f5eddf", 1.68)
    p.line([pose(-0.53, -5.34), pose(0.29, -5.29)], INK, 0.08, 1.51)
    p.oval(*pose(0.42, -5.29), 0.21, 0.19, INK, 1.54)
    p.oval(*pose(0.42, -5.29), 0.15, 0.13, LINEN, 1.55)
    p.oval(*pose(0.46, -5.29), 0.074, 0.078, INK, 1.56)


def duck_and_shake(t):
    # Duck, then shake the accidental crown off.
    duck = ease(t, 0.38, 0.48) - ease(t, 0.69, 0.83)
    shake = (ease(t, 0.51, 0.56) - ease(t, 0.69, 0.75)) * math.sin(
        math.tau * (t - 0.51) * 9
    )
    return duck, 0.37 * duck + 0.51 * shake


def grandfather(p, t):
    duck, lean = duck_and_shake(t)
    pose = person(
        p,
        0,
        0,
        3,
        facing=-1,
        step=0.16,
        hands=(None, None),
        lean=lean,
        gaze=0.09 * duck,
    )
    silver_hair(p, pose)
    p.line(
        [pose(0.16, -4.85), pose(0.45, -5.0), pose(0.72, -4.90)], "#ded8cd", 0.15, 1.47
    )
    for side in (-1, 1):
        wrist = pose(side * (0.96 + 0.48 * duck), -2.37 - 0.56 * duck)
        p.line(
            [pose(side * 0.58, -4.28), pose(side * 0.98, -3.27), wrist], SUIT, 0.52, 1
        )
        p.oval(*wrist, 0.2, 0.23, SKINS[3][0], 0.82)
    p.poly(
        [pose(-0.74, -4.66), pose(0.52, -4.53), pose(0.75, -2.21), pose(-0.69, -2.18)],
        SUIT,
        1.02,
    )
    p.poly([pose(-0.34, -4.53), pose(0.49, -4.46), pose(0.22, -3.21)], SILK, 1.07)
    for dx in (-0.17, 0.41):
        p.poly([pose(dx, -4.44), pose(dx, -4.07), pose(0.11, -4.24)], "#902b48", 1.34)
    p.oval(*pose(-0.44, -3.95), 0.16, 0.18, PINK, 1.21)


def grandmother(p, t):
    # Bring the bouquet to her cheek as the shower arrives.
    lift = ease(t, 0.38, 0.55) - ease(t, 0.70, 0.90)
    hand = 1.20, -3.0 - 0.76 * lift
    pose = person(
        p,
        3.49,
        0.32,
        0,
        size=0.93,
        facing=-1,
        hands=(None, None),
        lean=-0.26 * lift,
    )
    p.oval(*pose(-0.64, -5.61), 0.39, 0.48, "#bfbab0", 1.52)
    silver_hair(p, pose)
    p.oval(*pose(-0.54, -5.81), 0.21, 0.2, PINK, 1.64)
    p.oval(*pose(-0.43, -5.02), 0.09, 0.11, SILK, 1.55)
    for dx, wrist in ((-1, (-0.96, -2.72)), (1, hand)):
        elbow = pose(dx * 0.93, -3.44 + 0.16 * dx)
        p.line([elbow, pose(*wrist)], SKINS[0][0], 0.33, 1.04)
        p.line([pose(dx * 0.58, -4.25), elbow], "#58836c", 0.54, 1.12)
        p.oval(*pose(*wrist), 0.18, 0.18, SKINS[0][0], 0.95)
    p.poly(
        [
            pose(-0.74, -4.67),
            pose(0.56, -4.56),
            pose(0.58, -2.93),
            pose(1.11, -0.78),
            pose(0.12, -0.61),
            pose(-1.30, -0.84),
            pose(-0.61, -2.94),
        ],
        "#89b89a",
        0.84,
    )
    for dx in (-0.68, 0.12, 0.84):
        p.poly(
            [pose(dx * 0.39, -2.71), pose(dx, -0.87), pose(dx - 0.24, -0.9)],
            "#73a68a",
            0.44,
        )
    p.line([pose(-0.65, -2.88), pose(0.58, -2.92)], "#58836c", 0.17, 1.1)
    for i in range(-2, 3):
        p.oval(*pose(0.07 + 0.17 * i, -4.03 - 0.075 * i**2), 0.08, 0.09, SILK, 1.28)
    x, y = pose(-0.96, -2.72)
    p.line([(x - 0.44, y + 0.43), (x, y), (x + 0.43, y + 0.47)], WOOD, 0.12, 0.75)
    p.poly(
        [
            (x - 0.49, y + 0.43),
            (x + 0.49, y + 0.47),
            (x + 0.58, y + 1.12),
            (x - 0.56, y + 1.16),
        ],
        "#945838",
        0.48,
    )
    p.oval(x, y + 0.62, 0.11, 0.09, GOLD, 0.58)
    x, y = pose(*hand)
    for i, tone in enumerate((PINK, CORAL, SILK, GOLD, CORAL)):
        u, v = x + (i - 2) * 0.26, y - 0.59 - 0.31 * (i % 2)
        p.line([(x + 0.1, y + 0.42), (u, v)], LEAF, 0.19, 1.03)
        p.oval(u, v, 0.27, 0.23, tone, 1.25)
    p.oval(x, y, 0.22, 0.23, SKINS[0][0], 1.05)


def flower_child(p, t):
    reach = ease(t, 0.07, 0.15)
    toss = ease(t, 0.15, 0.237)
    rest = ease(t, 0.32, 0.51)
    hand = (
        1.21 - 1.23 * reach + 1.96 * toss - 0.73 * rest,
        -2.34 - 0.72 * reach - 2.26 * toss + 2.98 * rest,
    )
    pose = person(
        p,
        -5.07,
        1.17,
        4,
        size=0.73,
        step=0.21,
        hands=((-0.46, -3.06), hand),
        lean=0.43 * (toss - rest),
        gaze=-0.08 * (toss - rest),
    )
    p.poly(
        [pose(-0.61, -3.14), pose(0.62, -3.08), pose(1.16, -1.34), pose(-1.26, -1.34)],
        PINK,
        0.48,
    )
    p.oval(*pose(-0.65, -5.43), 0.32, 0.34, SKINS[4][1], 1.2)
    p.oval(*pose(-0.57, -5.84), 0.21, 0.16, CORAL, 1.26)
    x, y = pose(-0.46, -3.06)
    p.line([(x - 0.74, y + 0.53), (x, y), (x + 0.75, y + 0.54)], WOOD, 0.14, 0.66)
    p.poly(
        [
            (x - 0.79, y + 0.52),
            (x + 0.79, y + 0.52),
            (x + 0.62, y + 1.22),
            (x - 0.61, y + 1.22),
        ],
        HONEY,
        0.46,
    )
    p.oval(x, y + 0.49, 0.79, 0.19, WOOD, 0.54)
    for i, tone in enumerate((CORAL, PINK, SILK, PINK, CORAL)):
        p.oval(x - 0.49 + 0.24 * i, y + 0.42 - 0.09 * (i % 2), 0.18, 0.14, tone, 0.59)
    return pose(*hand)


def petal_shower(p, t):
    grandfather(p, t)
    grandmother(p, t)
    hand = flower_child(p, t)
    for i in range(17):
        colour = (PETAL, SILK, CORAL, PINK, GOLD)[i % 5]
        # The ground petals stay put. Falling petals end on this same scatter.
        dx = ((i * 13) % 17 - 8) * 0.36
        dy = 0.63 + (i * 7 % 17) / 11
        p.oval(dx, dy, 0.21, 0.1, colour, 0.03)
        if not 0.15 < t < 0.93:
            continue
        release = 0.237 + (i * 3 % 7) * 0.005
        land = 0.424 + i * 0.005
        u = max(0, min(1, (t - release) / (land - release)))
        # The hand stays extended through the last release.
        # Half miss the head. Those landing on it travel with the hair
        # until they shake loose, then keep the release position.
        drop = land if i % 2 else 0.568 + i * 0.005
        target_x = dx if i % 2 else duck_and_shake(min(t, drop))[1] + (i % 7 - 3) * 0.21
        target_y = -6.03 + 0.09 * (i % 3)
        ox, oy = hand if u == 0 else (-3.34, -2.71)
        x = ox + u * (target_x - ox) + (0.73 + dx * 0.23) * math.sin(u * math.pi)
        y = oy + u * (target_y - oy) - (2.91 + 0.21 * (i % 6)) * 4 * u * (1 - u)
        if u == 1:
            v = max(0, min(1, (t - drop) / 0.27))
            x += (dx - x) * v + 0.39 * math.sin(v * math.tau + i) * math.sin(
                math.pi * v
            )
            y += (dy - y) * v**1.37
        p.oval(
            x,
            y,
            0.15 + 0.06 * math.sin(t * math.tau * 4 + i),
            0.15,
            colour,
            max(0.03, (dy - y) / 3.3),
        )


def bistro_chair(p, x, y, facing):
    p.shadow(x, y, 1.53, 0.41)
    for side in (-1, 1):
        foot = x + side * 0.65
        p.line([(foot, y), (x + side * 0.46, y - 1.61)], INK, 0.15, 0.32)
    p.oval(x, y - 1.4, 1.07, 0.29, WOOD, 0.44)
    p.oval(x, y - 1.53, 1.09, 0.28, HONEY, 0.49)
    back = x - facing * 0.84
    for dx in (-0.31, 0.31):
        p.line(
            [(back + dx, y - 1.45), (back + dx - facing * 0.22, y - 3.32)],
            INK,
            0.14,
            0.8,
        )
    for dy in (-3.29, -2.91):
        p.line([(back - 0.67, y + dy), (back + 0.37, y + dy + 0.2)], WOOD, 0.27, 0.93)


def terrace(p):
    bistro_chair(p, 5.85, -0.75, -1)
    p.shadow(2.84, -0.85, 2.73, 0.77)
    p.oval(2.84, -0.88, 1.03, 0.39, INK, 0.04)
    p.line([(2.84, -0.89), (2.84, -3.09)], INK, 0.29, 0.47)
    p.oval(2.84, -2.93, 2.36, 0.91, WOOD, 0.74)
    p.oval(2.84, -3.16, 2.36, 0.91, LINEN, 0.78)
    p.line([(2.84, -3.19), (2.84, -10.58)], WOOD, 0.2, 1.84)
    # Scallops recede around the umbrella. The shade covers the round table.
    for i, colour in enumerate((CANOPY, SILK) * 4):
        start = math.pi * i / 8
        end = start + math.pi / 8
        x1, y1 = 2.84 - 4.42 * math.cos(start), -8.97 + 1.42 * math.sin(start)
        x2, y2 = 2.84 - 4.42 * math.cos(end), -8.97 + 1.42 * math.sin(end)
        p.poly([(x1, y1), (2.84, -10.92), (x2, y2)], colour, 2.48)
        p.oval((x1 + x2) / 2, (y1 + y2) / 2, (x2 - x1) / 2, 0.44, colour, 2.32)
    p.oval(2.84, -10.93, 0.21, 0.21, WOOD, 2.76)
    # An espresso and an iced drink with a slice of lemon.
    p.oval(1.71, -2.99, 0.68, 0.29, HONEY, 0.82)
    p.oval(1.71, -3.05, 0.66, 0.25, SILK, 0.85)
    p.oval(2.11, -3.35, 0.19, 0.16, BLUE, 0.93)
    p.poly([(1.31, -3.64), (2.05, -3.64), (1.95, -3.11), (1.43, -3.11)], BLUE, 0.94)
    p.oval(1.68, -3.64, 0.38, 0.15, SILK, 1)
    p.oval(1.68, -3.63, 0.29, 0.1, WOOD, 1.03)
    p.poly([(3.55, -4.13), (4.38, -4.13), (4.26, -3.12), (3.68, -3.12)], GOLD, 0.92)
    p.line([(3.56, -4.13), (4.38, -4.13), (4.27, -3.08)], SILK, 0.11, 0.95)
    p.line([(4.0, -3.95), (4.24, -4.87), (4.58, -4.93)], CORAL, 0.12, 1.07)
    p.oval(3.63, -4.15, 0.31, 0.28, "#f7e278", 1.08)
    bistro_chair(p, -0.03, 0.30, -1)


def ice_cream(p, t):
    terrace(p)
    offer = ease(t, 0.05, 0.29) - ease(t, 0.37, 0.49)
    taste = ease(t, 0.16, 0.29) - ease(t, 0.34, 0.46)
    recoil = ease(t, 0.34, 0.46) - ease(t, 0.49, 0.62)
    wipe = ease(t, 0.58, 0.71) - ease(t, 0.77, 0.91)
    napkin = (1.26 - 0.45 * wipe, -2.79 - 2.12 * wipe)
    mum = person(
        p,
        0,
        0.3,
        1,
        seated=True,
        facing=-1,
        lean=-0.76 * taste + 0.31 * recoil,
        hands=((-0.92, -2.48), napkin),
        gaze=0.1 * (recoil + wipe),
    )
    p.oval(*mum(-0.61, -5.56), 0.39, 0.43, SKINS[1][1], 1.28)
    p.line([mum(-0.68, -5.26), mum(-0.38, -5.94), mum(0.06, -6.03)], CORAL, 0.16, 1.34)
    p.oval(*mum(-0.29, -5.09), 0.09, 0.12, GOLD, 1.18)
    # The dab stays on the moving nose until the folded napkin reaches it.
    if 0.29 <= t < 0.73:
        p.oval(*mum(0.78, -5.07), 0.24, 0.2, STRAWBERRY, 1.24)
    x, y = mum(*napkin)
    p.poly(
        [
            (x - 0.18, y - 0.51),
            (x + 0.38, y - 0.31),
            (x + 0.25, y + 0.49),
            (x - 0.46, y + 0.32),
        ],
        SILK,
        1.22,
    )
    p.line([(x - 0.18, y - 0.42), (x + 0.21, y + 0.33)], "#dac8b2", 0.1, 1.23)
    p.oval(x + 0.24, y + 0.18, 0.18, 0.15, SKINS[1][0], 1.24)

    giggle = ease(t, 0.44, 0.56) - ease(t, 0.75, 0.88)
    hand = (1.39 + 0.45 * offer, -3.18 - 0.88 * offer)
    child = person(
        p,
        -3.48,
        0.52,
        2,
        size=0.78,
        step=0.23,
        hat=True,
        lean=0.36 * offer - 0.14 * giggle,
        hands=(None, hand),
    )
    elbow = child(-0.92 + 0.57 * giggle, -3.39 - 0.46 * giggle)
    palm = child(-0.84 + 1.16 * giggle, -2.5 - 2.26 * giggle)
    p.line([child(-0.55, -4.29), elbow], "#ae7037", 0.38, 0.86)
    p.line([elbow, palm], SKINS[2][0], 0.28, 1.08)
    p.oval(*palm, 0.17, 0.17, SKINS[2][0], 1.13)
    x, y = child(*hand)
    p.poly([(x - 0.37, y - 0.46), (x + 0.38, y - 0.46), (x, y + 0.49)], "#ca8148", 0.89)
    p.line([(x - 0.24, y - 0.29), (x + 0.18, y + 0.01)], HONEY, 0.11, 0.92)
    p.oval(x, y - 0.51, 0.45, 0.36, "#f8db8c", 0.96)
    p.oval(x + 0.06, y - 1.0, 0.42, 0.41, STRAWBERRY, 1.08)
    p.oval(x - 0.05, y - 1.16, 0.17, 0.09, "#ffabbf", 1.14)
    p.oval(x - 0.17, y + 0.06, 0.14, 0.16, SKINS[2][0], 0.94)


SCENES = [
    (
        "notenflug",
        "Die fliegenden Noten",
        "Musikheim · Zaisenhofen",
        MUSIC,
        6,
        sheet_music,
    ),
    (
        "bluetenregen",
        "Opa blüht auf",
        "An der Spitalkirche · Bärenweiler",
        WEDDING,
        6,
        petal_shower,
    ),
    (
        "eisnase",
        "Eine Nase voll Erdbeereis",
        "Fußgängerzone · Dr.-Franz-Reich-Straße",
        ICE,
        6,
        ice_cream,
    ),
]
