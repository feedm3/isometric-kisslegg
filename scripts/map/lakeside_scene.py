"""One fictional summer jump at the Obersee's offshore diving platform."""

import math

from neighbourhood_art import INK, LINEN
from raster import project

# LGL DOP20, EPSG:25832 565692,5294048,565902,5294208 at 1050 x 800.
# The ≈5 m deck at (405,305) projects a board to the WSW. The separate
# square raft lies at (532,134). The municipality's Strandbad guide confirms
# both board heights. Railings, finishes and lane arrangement are illustrative.
DECK = (-227, 1147)
CAMERA = (-227.9, 1145.95)
U, V = project(*CAMERA, 0)
TURN = math.radians(16)
A, B = math.cos(TURN), math.sin(TURN)
STEEL, LIGHT = "#425c67", "#e7ebe1"
RED, CAP, GOLD = "#e44738", "#fc663f", "#ffca31"
SKIN, SUIT = "#f3b582", "#24678d"
LAKE, FOAM = "#74bfc6", "#f4ffff"


def at(x, y, z=0):
    """Metres along and across the board, height above lake level."""
    u, v = project(DECK[0] + A * x - B * y, DECK[1] + B * x + A * y, z)
    return u - U, v - V


def ramp(t, a, b):
    return min(1, max(0, (t - a) / (b - a)))


def smooth(t, a, b):
    u = ramp(t, a, b)
    return u * u * (3 - 2 * u)


def ripple(p, x, y, radius, colour, start=0, end=math.tau):
    p.line(
        [
            (x + radius * math.cos(a), y + radius * 0.55 * math.sin(a))
            for a in (start + (end - start) * i / 22 for i in range(23))
        ],
        colour,
        0.15,
        0.02,
    )


def ladder_rail(p, y):
    profile = [
        at(-2.58, y, 0),
        at(-2.58, y, 1.1),
        at(-2.47, y, 1.22),
        at(-2.1, y, 1.22),
        at(-2, y, 1.1),
        at(-2, y, 0.42),
    ]
    p.line(profile, STEEL, 0.33, 0.7)
    p.line(profile, LIGHT, 0.18, 0.72)


def platform(p):
    def bar(a, b, width=0.18):
        p.line([at(*a), at(*b)], STEEL, width + 0.12, b[2])
        p.line([at(*a), at(*b)], LIGHT, width, b[2])

    def slab(x1, x2, y1, y2, z, depth, top, edge):
        a, b, c, d = [at(i, j, z) for i, j in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]]
        p.poly([d, a, at(x1, y1, z - depth), at(x1, y2, z - depth)], STEEL, z - depth)
        p.poly([a, b, at(x2, y1, z - depth), at(x1, y1, z - depth)], edge, z - depth)
        p.poly([a, b, c, d], top, z)

    p.poly(
        [
            at(i, j)
            for i, j in [(-2.51, -2.5), (2.54, -2.45), (2.54, 2.38), (-2.51, 2.38)]
        ],
        (33, 69, 77, 125),
        0.02,
    )
    slab(-2.4, 2.4, -2.4, 2.4, 0.42, 0.42, "#d4b68f", "#92715a")
    for i in range(-9, 10):
        p.line(
            [at(-2.4, i * 0.24, 0.42), at(2.4, i * 0.24, 0.42)], "#bb976e", 0.075, 0.43
        )
    p.line(
        [at(-2.4, 2.4, 0.42), at(-2.4, -2.4, 0.42), at(2.4, -2.4, 0.42)],
        LINEN,
        0.13,
        0.43,
    )
    # Shadows follow the supports across the planks.
    for y in (1.72, 0.8):
        for x in (-1.68, 0.64):
            p.line(
                [at(x, y, 0.42), at(x + 0.58, y - 1.08, 0.42)], "#ad8f71", 0.35, 0.43
            )
    p.poly(
        [
            at(i, j, 0.42)
            for i, j in [(-2.4, 0.56), (1.38, 0.56), (1.38, -0.2), (-2.4, -0.2)]
        ],
        "#ad8f71",
        0.43,
    )
    # The upper board has its own ladder and guardrails. Leave its tip open.
    for y in (1.72, 0.8):
        for x in (-1.68, 0.64):
            bar((x, y, 0.42), (x, y, 3), 0.25)
        bar((-1.68, y, 0.42), (0.64, y, 2.95), 0.12)
        bar((1.57, y, 0.42), (0.72, y, 3))
    for j in range(1, 9):
        x, z = 1.57 - 0.85 * j / 9, 0.42 + 2.58 * j / 9
        bar((x, 0.8, z), (x, 1.72, z), 0.14)
    slab(-3.52, 0.8, 0.88, 1.64, 3, 0.14, "#7abcb2", STEEL)
    for y in (1.7, 0.82):
        for x in (-1.6, 0.67):
            bar((x, y, 3), (x, y, 3.98))
        bar((-1.6, y, 3.98), (0.67, y, 3.98))
        bar((-1.6, y, 3.51), (0.67, y, 3.51), 0.09)
    # Low steps and the short springboard.
    slab(-1.88, -0.25, -1.13, -0.30, 0.71, 0.29, "#b5ced0", STEEL)
    slab(-1.87, -0.75, -1.13, -0.30, 0.89, 0.18, STEEL, STEEL)
    slab(-3.52, -0.72, -1.08, -0.36, 1, 0.11, "#89cfc4", STEEL)
    for z, y in ((1, -0.72), (3, 1.26)):
        p.line([at(-3.46, y - 0.36, z), at(-3.46, y + 0.36, z)], FOAM, 0.22, z)
    # A separate water ladder on the near corner, clear of the launch lane.
    ladder_rail(p, -1.43)
    bar((-2.58, -1.43, 0.2), (-2.58, -2.1, 0.2))
    for x in (-0.11, 1.15, 2.28):
        bar((x, -2.29, 0.42), (x, -2.29, 1.4))
    for z in (0.87, 1.4):
        bar((-0.11, -2.29, z), (2.28, -2.29, z))
    # A life ring hanging on the near handrail.
    x, y = at(1.15, -2.33, 1.05)
    for i in range(8):
        points = [
            (x + 1.02 * math.cos(a), y + 1.11 * math.sin(a) - 0.52 * math.cos(a))
            for a in ((i + j / 8) * math.pi / 4 for j in range(9))
        ]
        p.line(points, RED if i % 2 else FOAM, 0.52, 1.06)


def friend(p, t):
    # A wave lifts the duck, then the passenger throws both hands in the air.
    angle = math.tau * t / 48
    bounce = math.sin(math.tau * ramp(t, 21, 28)) * (1 - ramp(t, 21, 29))
    cheer = math.sin(math.pi * ramp(t, 21, 30))
    x, y = at(-2.42, -4.25)
    x += 0.34 * math.sin(angle)
    y += 0.16 * math.cos(3 * angle) - 0.71 * bounce
    ripple(p, x, y + 0.16, 2.55, LAKE)
    p.oval(x, y - 0.27, 2.34, 1.34, "#c37e29", 0.1)
    p.oval(x, y - 0.58, 2.31, 1.24, GOLD, 0.2)
    p.oval(x, y - 0.6, 1.34, 0.66, "#9c6524", 0.23)
    p.oval(x, y - 1.42, 0.84, 0.96, "#ab5068", 0.45)
    p.oval(x, y - 2.67, 0.76, 0.76, INK, 0.89)
    p.oval(x - 0.11, y - 2.55, 0.61, 0.64, "#cb855e", 0.85)
    p.oval(x + 0.36, y - 3.35, 0.46, 0.39, INK, 1)
    p.oval(x + 0.37, y - 3.12, 0.33, 0.13, "#ee8193", 1)
    for side in (-1, 1):
        eye = x - 0.2 + side * 0.27
        p.oval(eye, y - 2.62, 0.08, 0.1, INK, 0.89)
        hand = (x + side * (1.68 - 0.24 * cheer), y - 1.03 - 1.97 * cheer)
        p.line(
            [
                (x + 0.53 * side, y - 1.77),
                (x + side * 1.1, y - 1.33 - 0.58 * cheer),
                hand,
            ],
            "#cb855e",
            0.41,
            0.57,
        )
        p.oval(*hand, 0.24, 0.22, "#cb855e", 0.6)
    p.line(
        [(x - 0.46, y - 2.32), (x - 0.27, y - 2.19), (x - 0.07, y - 2.33)],
        LINEN,
        0.11,
        0.8,
    )
    # Inflatable neck, bill, eye and a highlight on the vinyl.
    p.line([(x - 1.94, y - 0.55), (x - 2.25, y - 1.91)], GOLD, 0.81, 0.38)
    p.oval(x - 2.25, y - 1.95, 0.72, 0.68, GOLD, 0.6)
    p.oval(x - 2.92, y - 1.77, 0.45, 0.21, "#ef6c25", 0.48)
    p.oval(x - 2.46, y - 2.07, 0.12, 0.13, INK, 0.6)
    p.line(
        [(x - 0.91, y + 0.34), (x - 0.27, y + 0.46), (x + 0.19, y + 0.45)],
        LINEN,
        0.18,
        0.21,
    )


def splash(p, t, x, y):
    # A short crown of foam, ballistic droplets, then widening broken rings.
    age = t - 16
    if not 0 <= age < 11:
        return
    radius = 1.32 + 0.34 * min(age, 8)
    ripple(p, x, y, radius, FOAM if age < 6 else LAKE, 0.18, 3.02)
    ripple(p, x, y, radius, LAKE, 3.34, 5.97)
    if age > 6:
        return
    lift = math.sin(math.pi * (age + 1) / 7)
    for i in range(9):
        a = math.tau * i / 9
        side = math.cos(a)
        crest = (3.2 + 1.46 * math.sin(4 * a)) * lift
        x1 = x + side * (1.57 + 0.28 * age)
        y1 = y + 0.87 * math.sin(a)
        p.poly(
            [
                (x + side - 0.92, y),
                (x1 - 0.19, y1 - crest),
                (x1 + 0.31, y1 - 0.67 * crest),
                (x + side + 0.92, y),
            ],
            LAKE,
            0.36,
        )
        p.line([(x + side, y1), (x1, y1 - crest)], FOAM, 0.38, 0.42)
        p.oval(x1 + 0.56 * side, y1 - 1.38 * crest - 0.39, 0.18, 0.25, FOAM, 0.9)
    p.oval(x, y, 1.87, 0.78, FOAM, 0.09)
    p.oval(x, y + 0.13, 1.25, 0.48, LAKE, 0.1)


def jumper(p, t):
    # Walk back from the ladder over the steps. Bend, swing and tuck.
    walk = smooth(t, 0, 8)
    x, y = at(-0.52 - 2.81 * walk, -0.72, 0.71 + 0.29 * smooth(t, 0, 2))
    stride = math.sin(t * math.pi / 2) if t < 8 else 0
    squat = math.sin(math.pi * ramp(t, 7, 11))
    tuck = 0
    face = -1
    swim = 0
    climb = 0
    swing = math.sin(math.pi * ramp(t, 9, 13))
    grip = 0
    water = None
    if 11 <= t < 16:
        u = (t - 11) / 5
        x, y = at(-3.33 - 2.17 * u, -0.72, 1 - u + 4.38 * u * (1 - u))
        tuck = smooth(t, 11, 13)
    elif 16 < t < 21:
        return
    elif 16 <= t < 41:
        u = smooth(t, 21, 33)
        climb = smooth(t, 33, 41)
        wave = math.sin((t - 21) * math.tau / 6)
        x, y = at(-5.5 + 2.64 * u + 0.77 * climb, -0.72 - 1.04 * u)
        swim = 1 - climb
        water = y
        grip = smooth(t, 31, 34) - smooth(t, 38, 41)
        stride = 0.54 * grip * math.sin(math.tau * (t - 33) / 4)
        if t == 16:
            y += 3.65
            face = -1
        else:
            y += (
                swim * (4.06 + 0.18 * wave + 1.43 * (1 - smooth(t, 21, 23)))
                - 1.26 * climb
            )
            face = 1
    elif t >= 41:
        u = smooth(t, 41, 48)
        x, y = at(-2.09 + 1.57 * u, -1.76 + 1.04 * u, 0.42 + 0.29 * smooth(t, 45, 48))
        stride = math.sin((t - 41) * math.pi * 4 / 7)
        face = 1 - 2 * smooth(t, 46, 48)

    if t >= 41 or t < 11:
        p.oval(x, y - 0.04, 0.68, 0.21, "#638d85" if t < 11 else "#aa8a6a", 0.45)
    if water is not None:
        # Submerge gradually instead of popping feet and legs onto the ladder.
        wet = (0, p.xy(0, water)[1], p.image.width, p.image.height)
        below = p.image.crop(wet), p.height.crop(wet)

    hips = y - 2.45 + 1.03 * squat
    head = x + face * (0.21 + 0.53 * squat - 0.18 * tuck)
    if swim < 1:
        for side in (-1, 1):
            hip = x + side * 0.34
            foot = hip + side * 0.58 * stride + face * 0.79 * tuck
            knee = (
                hip + face * (0.84 * squat + 1.17 * tuck),
                hips + 1.24 - 0.66 * squat - 1.77 * tuck,
            )
            sole = (foot, y - 0.21 - 1.91 * tuck - 0.36 * max(0, side * stride))
            p.line([knee, sole], SKIN, 0.45, 0.31)
            p.oval(*sole, 0.35, 0.17, SKIN, 0.24)
            p.line([(hip, hips), knee], "#263e5a", 0.64, 0.52)
    p.oval(x, hips - 0.63, 0.8, 0.98, SUIT, 0.86)
    shoulder = hips - 1.65 + 0.43 * tuck
    p.oval(x, shoulder, 0.86, 0.54, SUIT, 1.12)
    p.line([(x - 0.64, shoulder + 0.15), (x + 0.64, shoulder + 0.15)], LINEN, 0.19, 1.1)
    cy = shoulder - 0.98
    p.oval(head, cy, 0.65, 0.76, SKIN, 1.5)
    p.oval(head, cy - 0.34, 0.73, 0.53, CAP, 1.65)
    p.line([(head - 0.58, cy - 0.08), (head + 0.58, cy - 0.08)], INK, 0.14, 1.55)
    p.oval(head + 0.43 * face, cy - 0.03, 0.29, 0.21, INK, 1.53)
    p.oval(head + 0.46 * face, cy - 0.07, 0.14, 0.10, "#8edce9", 1.56)
    p.oval(head + 0.65 * face, cy + 0.18, 0.13, 0.11, SKIN, 1.47)
    if water is not None:
        p.image.paste(below[0], wet)
        p.height.paste(below[1], wet)
        if swim > 0.7:
            ripple(p, x, water - 0.11, 1.67, FOAM, 0.11, 2.65)
    if t == 16 or 21 <= t < 23:
        return
    for side in (-1, 1):
        hx = (
            x
            + 0.99 * side
            - 0.58 * stride * side
            - face * 1.35 * squat
            + face * 0.78 * tuck
        )
        hy = shoulder + 1.35 - 0.87 * squat - 0.66 * tuck - 2.51 * swing
        if swim:
            spread = math.cos((t - 21) * math.tau / 6)
            hx += swim * (x + 0.72 + 1.24 * spread + side * 0.69 - hx)
            hy += swim * (water + side * 0.34 - hy)
            a, b = at(
                -2.58 + 0.42 * climb,
                -1.43 if side < 0 else -2.1,
                0.42 + 0.78 * smooth(t, 34, 37),
            )
            hx += grip * (a - hx)
            hy += grip * (b - hy)
        elbow = (
            x + 0.87 * side + 0.5 * (hx - x),
            shoulder + 0.54 * (hy - shoulder) + 0.17,
        )
        p.line([(x + 0.54 * side, shoulder), elbow, (hx, hy)], SKIN, 0.39, 1)
        p.oval(hx, hy, 0.22, 0.21, SKIN, 0.97)


def draw(p, phase):
    p.afloat()
    # Start on the airborne silhouette, including in the still version.
    t = (round(phase * 48) + 15) % 48
    x, y = at(-5.5, -0.72)
    if 17 <= t <= 24:
        # Follow the disturbance across open water to the inflatable duck.
        ripple(p, x, y, 2.54 * (t - 16), LAKE, -0.12, 0.32)
    platform(p)
    if t >= 19:
        splash(p, t, x, y)
    jumper(p, t)
    if t < 19:
        splash(p, t, x, y)
    ladder_rail(p, -2.1)
    friend(p, t)


SCENES = [
    (
        "platsch-am-obersee",
        "Platsch! Eine Arschbombe im Obersee",
        "Sprungturm · Strandbad Kißlegg",
        CAMERA,
        10,
        draw,
    )
]
