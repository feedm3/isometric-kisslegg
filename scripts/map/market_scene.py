"""One fictional Saturday game on the paved Rathausplatz in Kißlegg."""

import math
from itertools import pairwise

from neighbourhood_art import GOLD, HONEY, INK, LEAF, LINEN, MINT, WOOD, person
from raster import SCALE, D

# Within both the OSM marketplace and the surveyed Rathausplatz paving.
# DOP20 RGB (EPSG:25832 565970,5293150,566040,5293210 at 350 x 300)
# shows open paving between the parasols and a vehicle, north of the path.
SITE = (-1.5, 180.7)
STRIPE = "#be4251"
APPLE = "#dc332a"
RIBBON = "#28678c"
FRAMES, SECONDS = 48, 6
SELLER = (-1.32, -0.10)
CHILD = (6.6, 1.43)
CHILD_SCALE = 0.76
# The hand gripping the brim, in the resting, worn position.
BRIM = (5.97, -2.92)


def between(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def ease(frame, start, end):
    t = min(1, max(0, (frame - start) / (end - start)))
    return t * t * (3 - 2 * t)


def gesture(frame, *keys):
    for (a, start), (b, end) in pairwise(keys):
        if frame <= b:
            return between(start, end, ease(frame, a, b))
    return keys[-1][1]


def seller_hand(frame):
    rest = (0.12, -3.48)
    return gesture(
        frame,
        (0, rest),
        (6, (0.04, -4.31)),
        (10, (0.29, -2.94)),
        (13, (0.49, -4.02)),
        (17, (0.26, -3.22)),
        (28, (0.54, -3.93)),
        (34, (0.54, -3.93)),
        (36, (0.35, -3.06)),
        (40, rest),
    )


def hat_hand(frame):
    return gesture(
        frame,
        (4, BRIM),
        (7, (5.49, -3.59)),
        (12, (5.17, -1.11)),
        (20, (5.10, -1.11)),
        (22, (5.26, -0.64)),
        (24, (5.21, -0.76)),
        (27, (5.05, -2.21)),
        (31, (5.18, -1.33)),
        (36, (5.39, -3.55)),
        (39, BRIM),
    )


def fruit(frame):
    # Both arcs meet their moving support at release and impact. World
    # gravity projected onto the camera's vertical axis sets the curvature.
    def palm(f):
        x, y = seller_hand(f)
        return x, y - 0.31

    def brim(f):
        x, y = hat_hand(f)
        return x - 0.63, y - 0.15

    if frame < 13 or frame >= 34:
        return palm(frame)
    if 20 <= frame < 27:
        return brim(frame)
    if frame < 20:
        a, b, start = palm(13), brim(20), 13
    else:
        a, b, start = brim(27), palm(34), 27
    t = (frame - start) / 7
    x, y = between(a, b, t)
    duration = 7 * SECONDS / FRAMES
    return x, y - 0.5 * 9.81 * D * SCALE * duration**2 * t * (1 - t)


def awning(p):
    # A scalloped valance on the near eave. Stripes on both roof planes
    # follow the same slightly receding ridge as the trestle counter.
    for i in range(10):
        x = -8.67 + 0.94 * i
        y = -7.29 + 0.035 * i
        front, back = (STRIPE, "#a53d43") if i % 2 == 0 else (LINEN, "#e5d0ae")
        ridge = [(x + 0.78, y - 2.45), (x + 1.72, y - 2.415)]
        p.poly([*ridge, (x + 2.23, y - 1.81), (x + 1.29, y - 1.84)], back, 2.74)
        p.poly([(x, y), *ridge, (x + 0.94, y + 0.035)], front, 2.56)
        p.oval(x + 0.47, y + 0.03, 0.47, 0.39, front, 2.26)
    p.line([(-8.67, -7.29), (0.73, -6.94)], "#9f5143", 0.09, 2.36)


def produce(p):
    # A hanging market scale with a small brass pan above the produce.
    p.line([(-5.44, -7.51), (-5.44, -6.31)], INK, 0.13, 2.19)
    p.oval(-5.44, -5.93, 0.63, 0.67, "#3b6359", 1.94)
    p.oval(-5.44, -5.93, 0.47, 0.48, LINEN, 1.94)
    p.line([(-5.44, -5.93), (-5.18, -6.18)], STRIPE, 0.10, 1.94)
    p.line([(-6.34, -3.94), (-5.44, -5.32), (-4.54, -3.94)], INK, 0.11, 1.55)
    p.oval(-5.44, -3.93, 0.94, 0.29, "#b28344", 1.3)
    p.oval(-5.44, -4.05, 0.93, 0.16, GOLD, 1.31)
    for x in (-7.35, -0.55):
        p.line([(x, 1.84), (x, -1.2)], WOOD, 0.33, 0.47)
    p.poly([(-7.93, -1.39), (0.06, -1.04), (0.53, -2.07), (-7.46, -2.42)], HONEY, 0.96)
    p.poly(
        [(-7.93, -1.39), (0.06, -1.04), (0.06, 1.32), (-7.93, 0.97)], "#497565", 0.53
    )
    for x in (-7.48, -5.46, -3.44, -1.42):
        y = -1.25 + 0.044 * (x + 7.48)
        p.line([(x, y), (x, y + 2.0)], "#3c665a", 0.12, 0.53)
    # Slatted boxes of red apples, pale pears and leafy greens.
    for i, tone in enumerate(("#a92e35", "#e2b746", MINT)):
        x, y = -7.8 + 2.54 * i, -1.51 + 0.11 * i
        p.poly(
            [(x, y), (x + 2.37, y + 0.11), (x + 2.74, y - 0.92), (x + 0.37, y - 1.03)],
            WOOD,
            1.05,
        )
        for j in range(6):
            row, col = divmod(j, 3)
            u = x + 0.58 + 0.71 * col - 0.22 * row
            v = y - 0.93 + 0.54 * row + 0.04 * col
            p.oval(u, v, 0.32, 0.34, tone, 1.16)
            if i == 2:
                p.line([(u + 0.08, v), (u - 0.13, v - 0.49)], LEAF, 0.17, 1.18)
            else:
                p.oval(u - 0.12, v - 0.14, 0.09, 0.08, LINEN, 1.18)
        p.line([(x, y), (x + 2.37, y + 0.11)], HONEY, 0.28, 1.03)
    # A painted fruit emblem on the stall apron, readable at ordinary zoom.
    p.oval(-3.99, -0.12, 0.94, 0.91, LINEN, 0.65)
    for u in (-4.2, -3.82):
        p.oval(u, -0.02, 0.38, 0.45, STRIPE, 0.66)
    p.line([(-4.00, -0.36), (-4.1, -0.73)], WOOD, 0.12, 0.67)
    p.oval(-3.82, -0.63, 0.24, 0.12, LEAF, 0.68)


def helper(p, frame):
    # Rotate around the grip, so the straw hat never jumps between the
    # child's head and hand. The crown becomes the catching bowl.
    flip = ease(frame, 4, 12) - ease(frame, 31, 39)
    angle = -math.pi * flip
    c, s = math.cos(angle), math.sin(angle)
    x, y = hat_hand(frame)
    hand = gesture(
        frame, (0, (5.91, -0.61)), (4, BRIM), (39, BRIM), (44, (5.91, -0.61))
    )
    if 4 <= frame <= 39:
        hand = x, y
    grip = (CHILD[0] - hand[0]) / CHILD_SCALE, (hand[1] - CHILD[1]) / CHILD_SCALE
    cheer = math.sin(math.pi * ease(frame, 33, 45))
    gaze = 0.12 if 18 <= frame <= 25 else -0.08
    person(
        p,
        *CHILD,
        2,
        size=CHILD_SCALE,
        facing=-1,
        step=0.28,
        gaze=gaze,
        hands=((-0.92 - 0.44 * cheer, -2.84 - 2.51 * cheer), grip),
    )

    def local(u, v):
        return x + c * u - s * v, y + s * u + c * v

    p.poly(
        [
            local(0.06, 0),
            local(0.17, -0.54),
            local(0.42, -0.68),
            local(0.89, -0.66),
            local(1.11, -0.51),
            local(1.19, 0),
        ],
        HONEY,
        1.37,
    )
    p.line([local(0.12, -0.15), local(1.16, -0.15)], RIBBON, 0.21, 1.38)
    p.line([local(-0.15, 0), local(1.52, 0)], "#fbda8d", 0.19, 1.42)


def bouquet(p, x, y, colour, centre, height):
    """Five stems fan out from a shared grip or the rim of a bucket."""
    for dx, dy in (
        (-0.64, -0.79),
        (0.06, -1.23),
        (0.56, -0.83),
        (-0.3, -0.55),
        (0.27, -0.41),
    ):
        u, v = x + dx, y + dy
        p.line([(x, y + 0.32), (u, v)], LEAF, 0.13, height)
        p.oval(u - 0.12, v + 0.33, 0.26, 0.13, MINT, height)
        for i in range(5):
            angle = math.tau * i / 5
            p.oval(
                u + 0.19 * math.cos(angle),
                v + 0.19 * math.sin(angle),
                0.15,
                0.14,
                colour,
                height,
            )
        p.oval(u, v, 0.14, 0.14, centre, height)


def flower_stall(p):
    # A second pitch set back from the child's hat and the apple's arcs.
    # It stays still so the plaza only needs a single copy at each density.
    p.shadow(5.2, -7.77, 3.8, 1.66)
    p.line([(3.57, -8.12), (3.57, -16.72)], WOOD, 0.22, 1.24)
    rim = [
        (
            3.57 + 4.0 * math.cos(i * math.pi / 4),
            -15.52 + 1.36 * math.sin(i * math.pi / 4),
        )
        for i in range(9)
    ]
    for i, (a, b) in enumerate(pairwise(rim)):
        p.poly(
            [a, b, (3.57, -17.10)],
            ["#508b75", "#73a88c", LINEN, "#669780"][i % 4],
            2.41,
        )
    p.oval(3.57, -17.10, 0.18, 0.15, WOOD, 2.84)
    person(
        p, 5.74, -8.12, 3, size=0.96, hands=((-0.88, -3.07), (1.6, -3.31)), gaze=0.10
    )
    p.poly(
        [(5.04, -11.97), (6.12, -11.89), (6.50, -10.07), (5.05, -10.24)],
        "#375d54",
        1.01,
    )
    p.line([(5.19, -11.23), (6.21, -11.15)], LINEN, 0.12, 1.04)
    # Buckets on a low slatted crate.
    p.poly([(2.61, -7.85), (7.94, -7.33), (7.94, -6.18), (2.61, -6.70)], WOOD, 0.21)
    for y in (-7.68, -7.31, -6.94):
        p.line([(2.64, y), (7.88, y + 0.53)], HONEY, 0.23, 0.25)
    for i, (petal, heart) in enumerate(
        ((GOLD, WOOD), (LINEN, GOLD), ("#cd7097", LINEN))
    ):
        x, y = 3.46 + 1.81 * i, -7.74 + 0.18 * i
        p.poly(
            [(x - 0.77, y - 1.42), (x + 0.77, y - 1.42), (x + 0.53, y), (x - 0.53, y)],
            "#64808a",
            0.58,
        )
        p.line([(x - 0.45, y - 1.26), (x - 0.27, y - 0.14)], "#acc4be", 0.23, 0.60)
        p.oval(x, y - 1.41, 0.77, 0.19, "#485e5e", 0.76)
        bouquet(p, x, y - 1.62, petal, heart, 1.10)
    hand = (1.50, -3.21)
    pose = person(
        p, 10.75, -4.21, 4, facing=-1, hands=((-0.85, -2.36), hand), gaze=0.09
    )
    x, y = pose(*hand)
    p.poly(
        [
            (x - 0.63, y - 0.77),
            (x + 0.63, y - 0.93),
            (x + 0.25, y + 0.55),
            (x - 0.10, y + 0.59),
        ],
        "#e5cc95",
        1.07,
    )
    bouquet(p, x - 0.13, y - 0.87, GOLD, WOOD, 1.33)
    p.line([(x - 0.23, y), (x + 0.32, y - 0.09)], "#a54f52", 0.15, 1.10)
    p.oval(x + 0.19, y - 0.04, 0.18, 0.15, "#e9bd9e", 1.14)
    # A loaf peeks out of the shopper's basket on the far side.
    x, y = pose(-0.85, -2.36)
    p.line([(x + 0.32, y + 0.66), (x + 1.00, y - 0.46)], HONEY, 0.38, 0.72)
    for i in range(3):
        p.line(
            [
                (x + 0.53 + i * 0.13, y + 0.06 - i * 0.22),
                (x + 0.76 + i * 0.13, y + 0.2 - i * 0.22),
            ],
            LINEN,
            0.09,
            0.78,
        )
    p.line(
        [(x - 0.33, y + 0.74), (x, y), (x + 0.37, y), (x + 0.8, y + 0.74)],
        WOOD,
        0.15,
        0.55,
    )
    p.poly(
        [
            (x - 0.51, y + 0.62),
            (x + 1.05, y + 0.62),
            (x + 0.84, y + 1.49),
            (x - 0.35, y + 1.49),
        ],
        WOOD,
        0.37,
    )
    for i in range(3):
        p.line(
            [(x - 0.35, y + 0.72 + i * 0.27), (x + 0.89, y + 0.72 + i * 0.27)],
            HONEY,
            0.14,
            0.37,
        )


def market(p, phase):
    frame = phase * FRAMES
    flower_stall(p)
    p.poly(
        [(-7.88, 1.85), (0.63, 2.35), (1.66, -1.01), (-6.85, -1.51)],
        (56, 49, 41, 58),
        0.02,
    )
    for x in (-7.18, -0.88):
        p.line([(x, -1.13), (x, -8.61)], WOOD, 0.24, 1.33)
    p.line([(-0.88, -6.69), (0.06, -7.41)], WOOD, 0.19, 2.28)
    hand = seller_hand(frame)
    grip = hand[0] - SELLER[0], hand[1] - SELLER[1]
    wave = math.sin(math.pi * ease(frame, 17, 27))
    person(
        p,
        *SELLER,
        1,
        gaze=0.12 * wave,
        hands=((-0.83 - 0.55 * wave, -3.18 - 2.21 * wave), grip),
    )
    p.poly([(-1.85, -4.69), (-1.1, -4.39), (-1.64, -3.85)], STRIPE, 1.34)
    produce(p)
    p.line([(-7.93, 1.58), (-7.93, -7.5)], WOOD, 0.29, 1.18)
    awning(p)
    helper(p, frame)
    x, y = fruit(frame)
    if 13 < frame < 20 or 27 < frame < 34:
        p.shadow(x, 0.7, 0.43, 0.12)
    z = (0.78 - y) / (D * SCALE)
    p.line([(x, y - 0.26), (x - 0.1, y - 0.54)], WOOD, 0.13, z)
    p.oval(x + 0.12, y - 0.46, 0.20, 0.095, LEAF, z)
    p.oval(x, y, 0.31, 0.32, APPLE, z)
    p.oval(x - 0.12, y - 0.15, 0.095, 0.08, "#ffd89e", z)
    if 20 <= frame <= 27:
        # The lower part of the fruit is hidden inside the upturned crown.
        p.line([(x - 0.42, y + 0.16), (x + 0.42, y + 0.16)], "#fbda8d", 0.16, z)
        p.line([(x - 0.42, y + 0.31), (x + 0.42, y + 0.31)], RIBBON, 0.18, z)


SCENES = [
    (
        "apfel-im-hut",
        "Ein Apfel im Hut",
        "Wochenmarkt auf dem Rathausplatz",
        SITE,
        SECONDS,
        market,
    ),
]
