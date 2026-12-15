"""Small stories on three stretches of water, surveyed in docs/waterside-scenes.md."""

import math

from lakeside_scene import ripple, smooth
from neighbourhood_art import HONEY, INK, LINEN, WOOD, person

GLINT, WAKE = "#e3f8e9", "#89c1bd"
HULL, FISH = "#ad4135", "#c5e0dc"


def spray(p, x, y, t, size=1):
    """The launch ring expands while droplets fall back in."""
    if not 0 < t < 1:
        return
    ripple(p, x, y, (0.48 + t * 2.7) * size, GLINT if t < 0.51 else WAKE, 0.23, 2.77)
    ripple(p, x, y, (0.46 + t * 2.25) * size, WAKE, 3.8, 5.87)
    if t < 0.69:
        for i in range(-2, 3):
            lift = (1.74 + 0.94 * math.cos(i * 4)) * t * (0.69 - t) * 8
            p.oval(
                x + i * (0.29 + 1.31 * t) * size,
                y + 0.15 * math.sin(3 * i) - lift * size,
                0.14 * size,
                0.23 * size,
                GLINT,
                lift / 3,
            )


def fish(p, t):
    # The unhooked fish arcs past the float, then slips beneath the surface.
    u = (t - 12) / 8
    if not -0.1 <= u <= 1.1:
        return
    angle = math.atan(1.86 * (1 - 2 * u))
    ca, sa = math.cos(angle), math.sin(angle)
    x, y = 11.4 - 8.3 * u, 3.1 + 0.77 * u - 16 * u * (1 - u)

    def pt(a, b):
        return x - a * ca - b * sa, y - a * sa + b * ca

    def shape(points, fill):
        p.poly([pt(a, b) for a, b in points], fill, 0.5)

    water = (0, p.xy(0, 3.1 + 0.77 * u)[1], p.image.width, p.image.height)
    back = p.image.crop(water), p.height.crop(water)
    tail = 0.22 * math.sin(math.tau * 2 * u)
    shape(
        [(-0.9, 0), (-1.75, tail - 0.67), (-1.51, tail), (-1.75, tail + 0.56)],
        "#e5994f",
    )
    shape([(0.43, -0.44), (-0.21, -0.88), (-0.62, -0.43)], "#345e62")
    shape(
        [
            (1.4, 0),
            (0.86, -0.42),
            (0.16, -0.65),
            (-0.49, -0.54),
            (-1.27, 0),
            (-0.37, 0.49),
            (0.55, 0.53),
            (1.21, 0.26),
        ],
        "#355b62",
    )
    shape(
        [
            (1.4, 0),
            (0.44, -0.28),
            (-1.22, 0),
            (-0.37, 0.49),
            (0.55, 0.53),
            (1.21, 0.26),
        ],
        FISH,
    )
    shape([(0.14, 0.08), (-0.39, 0.19), (-0.52, 0.68)], "#d78c47")
    p.oval(*pt(0.83, -0.13), 0.16, 0.16, LINEN, 0.63)
    p.oval(*pt(0.83, -0.13), 0.09, 0.09, INK, 0.65)
    p.image.paste(back[0], water)
    p.height.paste(back[1], water)


def angling(p, phase):
    p.afloat()
    t = (round(phase * 48) + 16) % 48
    a = math.tau * t / 48
    # Perspective of a single small rowing boat. Both people, oars and tackle
    # move together. The passenger notices the fish before the angler does.
    x = -6 + 0.34 * math.sin(a)
    y = 0.12 * math.cos(3 * a) + 0.24 * math.sin(4 * a) * smooth(t, 16, 19) * (
        1 - smooth(t, 22, 32)
    )
    point = smooth(t, 11, 15) - smooth(t, 21, 31)
    flinch = smooth(t, 15, 20) - smooth(t, 21, 28)
    ripple(p, x, y + 0.33, 6.14, WAKE, 0.37, 2.91)
    p.oval(x, y + 0.4, 6.79, 1.67, (34, 75, 79, 107))

    def pts(path):
        return [(x + u, y + v) for u, v in path]

    rim = [
        (-6.8, -1.84),
        (-3.2, -2.62),
        (1.8, -2.61),
        (5.18, -1.79),
        (7.22, -0.91),
        (4.34, 0.44),
        (0.36, 0.91),
        (-3.25, 0.78),
        (-6.8, -0.25),
    ]
    p.poly(pts(rim), WOOD, 0.44)
    p.line(pts(rim), LINEN, 0.21, 0.46)
    # Reserve oars lashed to the far gunwale.
    for j in (0, 0.25):
        p.line(
            pts([(-6, -2.01 + j), (-0.4, -2.44 + j), (3.4, -2.13 + j)]),
            HONEY,
            0.17,
            0.56,
        )
        p.line(pts([(2.27, -2.22 + j), (3.7, -2.08 + j)]), LINEN, 0.32, 0.56)
    for seat in (-3.32, 1.09):
        p.poly(
            pts(
                [
                    (seat - 0.82, -2.43),
                    (seat + 0.39, -2.44),
                    (seat + 0.51, 0.7),
                    (seat - 0.74, 0.7),
                ]
            ),
            HONEY,
            0.5,
        )
    for u in (-0.43, -0.17, 0.09, 0.35):
        p.line(pts([(u, -2.15), (u + 0.06, 0.74)]), "#997251", 0.09, 0.24)
    for i in range(3):
        ripple(p, x + 4.41, y - 0.84 + i * 0.16, 0.86, LINEN)
    p.line(pts([(4.3, -0.48), (5.63, -0.69), (6.09, -1.27)]), LINEN, 0.13, 0.55)
    # A handled pail in the stern.
    p.line(
        pts([(-6.11, -1.68), (-5.96, -2.68), (-5.22, -2.84), (-4.89, -1.62)]),
        INK,
        0.12,
        0.46,
    )
    p.poly(
        pts([(-6.19, -1.85), (-4.81, -1.85), (-4.95, -0.65), (-6, -0.65)]),
        "#8faaa9",
        0.36,
    )
    p.oval(x - 5.5, y - 1.85, 0.68, 0.31, LINEN, 0.48)
    p.oval(x - 5.5, y - 1.87, 0.55, 0.21, "#576f72", 0.49)
    person(
        p,
        x - 3.06,
        y + 0.67,
        3,
        seated=True,
        size=0.83,
        gaze=0.09,
        lean=0.43 * point,
        hands=((-1, -2.65), (1.15 + 1.71 * point, -2.83 - 1.62 * point)),
    )
    # Orange flotation vest with a reflective strip.
    vest = x - 3.06 + 0.24 * point
    p.oval(vest, y - 1.65, 0.58, 0.73, "#f38536", 0.87)
    p.line(
        [(vest - 0.39, y - 2.27), (vest, y - 2.1), (vest + 0.4, y - 2.27)],
        "#c85525",
        0.13,
        0.91,
    )
    p.line([(vest - 0.47, y - 1.58), (vest + 0.47, y - 1.58)], LINEN, 0.18, 0.89)
    grip = (1.19, -3.18 + 0.48 * flinch)
    hand = person(
        p,
        x + 1.41,
        y + 0.46,
        2,
        seated=True,
        hat=True,
        gaze=0.11,
        lean=0.12 - 0.8 * flinch,
        hands=((-1.03, -2.67 - 2.27 * flinch), grip),
    )
    hx, hy = hand(*grip)
    p.oval(hx - 0.28, hy + 0.41, 0.29, 0.29, INK, 0.84)
    p.oval(hx - 0.28, hy + 0.41, 0.17, 0.17, LINEN, 0.87)
    # Rising bow and pale rub rail hide the seated feet.
    side = rim[4:]
    p.poly(
        pts(
            side
            + [(-6.32, 0.82), (-3.12, 1.76), (0.2, 1.87), (4.24, 1.38), (6.48, 0.46)]
        ),
        HULL,
        0.3,
    )
    p.line(pts(side), LINEN, 0.23, 0.55)
    p.line(
        pts([(6.7, 0.06), (4.22, 1.17), (0.28, 1.63), (-3.2, 1.55), (-6.33, 0.68)]),
        "#772f2e",
        0.21,
        0.17,
    )
    for u in (-4.65, 3.81):
        p.line(pts([(u, 0.33), (u, 0.78)]), INK, 0.14, 0.37)
        p.oval(x + u, y + 0.95, 0.31, 0.59, LINEN, 0.27)

    # The rod and line follow the seated wrist. The fish never takes the bait.
    angle = 0.41 + 0.095 * flinch + 0.022 * math.sin(2 * a)
    tip = (hx + 9.62 * math.cos(angle), hy - 9.62 * math.sin(angle))
    p.line(
        [
            (hx - 0.71, hy + 0.31),
            (hx + 4.8 * math.cos(angle), hy - 4.8 * math.sin(angle) - 0.28),
            tip,
        ],
        INK,
        0.16,
        1.22,
    )
    fx, fy = 11.39 + 0.34 * math.sin(a), 0.25 + 0.17 * math.sin(4 * a)
    p.line(
        [tip, ((tip[0] + fx) / 2 - 0.23, (tip[1] + fy) / 2 + 0.36), (fx, fy - 0.51)],
        "#d6e8df",
        0.09,
        0.8,
    )
    ripple(p, fx, fy, 0.91, WAKE)
    p.oval(fx, fy - 0.24, 0.29, 0.33, LINEN, 0.08)
    p.oval(fx, fy - 0.55, 0.29, 0.29, "#e64230", 0.11)
    p.line([(fx, fy - 0.76), (fx, fy - 1.17)], INK, 0.11, 0.14)
    spray(p, 11.4, 3.1, (t - 11) / 10)
    fish(p, t)
    spray(p, 3.1, 3.87, (t - 19) / 13)


SCENES = [
    (
        "knapp-am-haken-vorbei",
        "Knapp am Haken vorbei",
        "Angelboot auf dem Zellersee",
        (-300, -239),
        6,
        angling,
    ),
]


def lily(p, x, y, r, a, flower=False):
    """Grooved floating leaf with a single cleft."""

    def leaf(u, v=1):
        return x + r * v * math.cos(u + a), y + r * 0.6 * v * math.sin(u + a)

    p.oval(x, y + 0.13, r, 0.59 * r, (39, 83, 75, 125))
    p.poly(
        [(x, y)] + [leaf(0.27 + i * (math.tau - 0.54) / 20) for i in range(21)],
        "#638847",
        0.03,
    )
    for i in (1.1, 2.4, 3.8, 5.1):
        p.line([(x, y), leaf(i, 0.84)], "#97b46b", 0.075, 0.05)
    if flower:
        for i in range(8):
            u = i * math.tau / 8
            px, py = x + 0.38 * math.cos(u), y - 0.24 + 0.21 * math.sin(u)
            p.oval(px, py, 0.24, 0.21, LINEN if i % 2 else "#fffdf1", 0.1)
        p.oval(x, y - 0.27, 0.24, 0.21, "#efb737", 0.15)


def frog(p, x, y, leap, face):
    # The rear legs trail on take-off and fold back in at the next leaf.
    for side in (-1, 1):
        p.line(
            [
                (x - 0.14 * face, y),
                (x - 0.31 * face, y - 0.06 + side * 0.11),
                (x - face * (0.28 + 0.55 * leap), y + 0.24 + side * 0.13),
            ],
            "#345d38",
            0.14,
            0.11,
        )
    p.oval(x, y, 0.36, 0.25, "#2e643a", 0.14)
    p.oval(x, y - 0.07, 0.32, 0.18, "#b7d748", 0.17)
    p.oval(x + 0.27 * face, y - 0.12, 0.21, 0.23, "#79b138", 0.18)
    p.oval(x + 0.32 * face, y - 0.21, 0.11, 0.11, INK, 0.18)


def heron(p, t):
    # A bent neck unfolds into a strike. The bill stops on the old pad.
    strike = smooth(t, 12, 17) - smooth(t, 18, 24)
    watch = smooth(t, 0, 10) - smooth(t, 23, 34)
    puff = math.sin(math.pi * smooth(t, 16, 27))
    shake = math.sin(math.pi * (t - 24) / 2) * (smooth(t, 23, 25) - smooth(t, 27, 29))
    ripple(p, -3.91, 0.73, 1.32, WAKE, 0.14, 2.42)
    for side in (-1, 1):
        foot = (-4.2 + 0.49 * side, 0.0 + 0.16 * side)
        knee = (-4.28 + 0.26 * side, -0.93 + 0.26 * strike)
        p.line(
            [foot, knee, (-4.05 + 0.31 * side, -1.98 + 0.43 * strike)],
            "#b3944a",
            0.15,
            0.29,
        )
        p.line(
            [(foot[0] - 0.12, foot[1]), (foot[0] + 0.31, foot[1] - 0.02)],
            "#d9ac51",
            0.13,
            0.14,
        )
    x, y = -3.95 + 0.38 * strike, -2.31 + 0.46 * strike
    neck = (x + 0.74, y - 0.21)
    bend = (x + 0.04 + 1.61 * strike, y - 0.96 + 1.29 * strike)
    head = (
        -2.34 + 1.87 * strike,
        y - 2.27 + 0.54 * watch + 2.49 * strike + 0.25 * shake,
    )
    p.line([neck, bend, head], "#526775", 0.61, 0.87)
    p.line([neck, bend, head], "#f4f2dc", 0.44, 0.89)
    p.oval(x, y, 1.28, 0.73, "#e4e6d9", 0.62)
    p.poly(
        [(x - 1.06, y - 0.21), (x - 1.89, y + 0.44), (x - 0.64, y + 0.29)],
        "#35454c",
        0.62,
    )
    # Layered slate-grey flight feathers lift when the splash arrives.
    p.oval(x - 0.31, y - 0.19 - 0.21 * puff, 1.05, 0.63, "#8097a3", 0.7)
    for i in range(4):
        p.line(
            [
                (x - 0.45 + i * 0.14, y - 0.12 + i * 0.07),
                (x - 1.6 + i * 0.21, y + 0.21 + i * 0.09 - 1.6 * puff),
            ],
            "#455966",
            0.26,
            0.68,
        )
    p.line(
        [
            (x - 0.8, y - 0.38 - 0.5 * puff),
            (x - 0.36, y - 0.58 - 0.37 * puff),
            (x + 0.12, y - 0.42),
        ],
        "#c2d0ce",
        0.16,
        0.71,
    )
    u, v = head
    tip = (
        u + 1.38 - 0.39 * strike,
        v + 0.16 + 0.16 * watch + 1.18 * strike + 0.23 * shake,
    )
    p.poly([(u + 0.24, v - 0.11), tip, (u + 0.26, v + 0.25)], "#e5ab37", 0.89)
    p.oval(u, v, 0.48, 0.39, "#f8f6e8", 0.92)
    p.line(
        [
            (u + 0.09, v - 0.14),
            (u - 0.32, v - 0.19),
            (u - 0.98, v + 0.09 - 0.21 * shake),
        ],
        "#283944",
        0.17,
        0.96,
    )
    p.oval(u + 0.22, v - 0.05, 0.14, 0.14, "#e9b837", 0.98)
    p.oval(u + 0.22, v - 0.05, 0.081, 0.081, INK, 0.99)
    if 19 <= t <= 25:
        drop = (t - 19) / 6
        p.oval(
            tip[0],
            tip[1] * (1 - drop**2) + 0.32 * drop**2 + 0.14,
            0.12,
            0.17,
            GLINT,
            0.12,
        )


def frog_escape(p, phase):
    p.afloat()
    # Fit the heron to the branch while keeping the bill aligned with the pad.
    p = p.scaled(0.73)
    t = (round(phase * 48) + 16) % 48
    a = t * math.tau / 48
    # Open pockets in the photographed band of floating vegetation.
    for i, (x, y, r) in enumerate(
        [
            (-7.3, -1.4, 0.74),
            (-6.51, -2.02, 0.58),
            (-5.41, -1.81, 0.59),
            (3.15, -3.17, 0.54),
            (4.38, -2.79, 0.8),
            (5.09, -1.95, 0.79),
            (6.37, -1.03, 0.86),
            (6.98, 0.14, 0.71),
            (6.09, 1.09, 0.61),
            (5.77, -2.84, 0.71),
            (2.29, 3.47, 0.77),
            (1.72, 2.42, 0.97),
            (0.14, 2.87, 0.71),
            (-1.48, 2.66, 0.94),
            (-1.77, 1.69, 0.67),
            (-3.04, 2.66, 0.56),
            (-2.51, 3.57, 0.79),
        ]
    ):
        lily(p, x, y + 0.056 * math.sin(a + i), r, i * 1.52, i in (4, 10, 13))
    # A waterlogged branch breaks the surface, giving the heron a perch.
    p.line(
        [(-6.91, 0.16), (-5.38, 0.29), (-3.31, 0.27), (-2.51, 0.02)],
        "#564738",
        0.66,
        0.06,
    )
    p.line(
        [(-6.95, -0.01), (-5.3, 0.09), (-3.33, 0.1), (-2.51, -0.1)],
        "#948052",
        0.26,
        0.09,
    )
    p.line([(-5.04, 0.21), (-5.89, -0.79), (-6.71, -0.91)], WOOD, 0.25, 0.08)
    for i in range(3):
        lily(
            p, -6.61 + i * 1.27, 1.09 + 0.29 * math.sin(i * 1.8), 0.64, i + 0.6, i == 0
        )
    bob = (
        math.sin(math.pi * (t - 19) / 2.5) * smooth(t, 18, 20) * (1 - smooth(t, 20, 26))
    )
    target = -0.32 + 0.21 * bob
    lily(p, 0.71, 0.64, 0.77, 1.2)
    lily(p, 3.87, target, 0.91, 4.76)
    heron(p, t)
    if 16 < t < 24:
        spray(p, 0.55, 0.44, (t - 16) / 8, 0.62)
    if t < 34:
        jump = smooth(t, 12, 20)
        dive = smooth(t, 29, 34)
        lift = 4 * jump * (1 - jump)
        turn = 1 - 2 * smooth(t, 25, 29)
        frog(
            p,
            0.72 + 3.15 * jump - 1.48 * dive,
            0.44
            + jump * (target - 0.63)
            - 1.49 * lift
            + 1.69 * dive
            - 3.21 * dive * (1 - dive),
            lift + 4 * dive * (1 - dive),
            turn,
        )
    else:
        if t < 41:
            spray(p, 2.39, 1.13, (t - 33) / 8, 0.45)
        return_swim = smooth(t, 34, 47)
        ripple(
            p,
            2.39 - 1.67 * return_swim,
            1.13 - 0.69 * return_swim,
            0.47 + 0.14 * math.cos(t),
            WAKE,
            0.4,
            3.37,
        )
        if t >= 45:
            frog(p, 0.72, 0.44 + 0.21 * (1 - smooth(t, 45, 48)), 0, 1)


SCENES.append(
    (
        "frosch-mit-vorsprung",
        "Ein Sprung Vorsprung",
        "Lautersee bei Bärenweiler",
        (-1040, -1506),
        6,
        frog_escape,
    )
)


def twig(p, x, y, angle):
    # The stem rotates about the parent's incisors. The kit grips the other end.
    def stem(u, v):
        return x + u * math.cos(angle) - v * math.sin(angle), y + u * math.sin(
            angle
        ) + v * math.cos(angle)

    tip = stem(5.41, 0.03)
    shaft = [stem(-0.18, 0), stem(1.45, 0.14), stem(3.41, -0.09), tip, stem(5.72, 0.05)]
    p.line(shaft, "#634231", 0.34, 0.14)
    p.line(shaft, "#be8e51", 0.17, 0.17)
    p.oval(*stem(5.72, 0.05), 0.13, 0.14, LINEN, 0.18)
    p.line([stem(1.58, 0.11), stem(2.44, 1), stem(3.34, 1.24)], WOOD, 0.19, 0.15)
    p.line([stem(2.86, -0.05), stem(3.74, -1.34), stem(4.76, -1.98)], WOOD, 0.22, 0.21)
    p.line([stem(3.44, -0.92), stem(2.61, -1.61), stem(2.15, -1.75)], WOOD, 0.17, 0.22)
    for u, v, side in [
        (2.66, -1.59, -1),
        (3.55, -1.19, 1),
        (4.05, -1.61, -1),
        (4.31, -1.72, 1),
        (3.16, 1.2, 1),
    ]:
        p.poly(
            [
                stem(u, v),
                stem(u + 0.56 * side, v - 0.02),
                stem(u + 0.87 * side, v - 0.51),
                stem(u + 0.33 * side, v - 0.41),
            ],
            "#567b37",
            0.24,
        )
        p.line([stem(u, v), stem(u + 0.67 * side, v - 0.36)], "#acc351", 0.16, 0.25)
    return tip


def beaver(p, x, y, face, size, pulse, young=False, depth=0):
    """Anchor a swimming body by the mouth. The tail breaks the surface."""

    def pt(i, j):
        return x + face * size * i, y + size * (j + depth)

    def fur(i, j, rx, ry, c):
        p.oval(*pt(i, j), rx * size, ry * size, c, 0.15)

    def stroke(points, c, width):
        p.line([pt(i, j) for i, j in points], c, width * size, 0.16)

    brown, light = ("#9a512c", "#ca7d43") if young else ("#75472f", "#aa6440")
    # Keep the wake at the surface as the head goes under.
    ripple(p, x - 2.13 * size * face, y + 0.37, 2.1 * size, WAKE, 0.17, 2.72)
    sway = 0.48 * math.sin(pulse)
    for side in (-1, 1):
        p.line(
            [
                (x - 2.63 * face * size, y + 0.26 + side * 0.51 * size),
                (x - 4.1 * face * size, y + 0.17 + (side * 1.12 + 0.32 * sway) * size),
                (x - 5.22 * face * size, y + 0.24 + side * 1.26 * size),
            ],
            WAKE,
            0.11,
            0.02,
        )
    line = (0, p.xy(0, y + 0.61 * size)[1], p.image.width, p.image.height)
    back = p.image.crop(line), p.height.crop(line)
    # Pivot the broad paddle from the rump as the kit ducks under.
    tilt = 0.69 * depth - 0.31 * sway

    def paddle(u, v):
        return -3.48 - u * math.cos(tilt) - v * math.sin(tilt), 0.03 - u * math.sin(
            tilt
        ) + v * math.cos(tilt)

    stroke([paddle(0, 0), paddle(1.47, 0)], "#493932", 0.52)
    p.poly(
        [
            pt(
                *paddle(
                    1.07 + 0.78 * math.cos(i * math.tau / 16),
                    0.42 * math.sin(i * math.tau / 16),
                )
            )
            for i in range(16)
        ],
        "#4d3832",
        0.18,
    )
    for j in range(3):
        stroke(
            [paddle(1.52 - j * 0.31, -0.23), paddle(1.33 - j * 0.31, 0.26)],
            "#755644",
            0.08,
        )
    fur(-2.33, 0.16, 1.57, 0.79, "#52352a")
    fur(-2.42, 0.09, 1.32, 0.68, brown)
    fur(-2.53, -0.19, 0.88, 0.29, light)
    for i in range(4):
        stroke([(-3.11 + i * 0.32, -0.19), (-3.28 + i * 0.32, -0.06)], "#d29c68", 0.08)
    fur(-0.91, -0.22, 0.91, 0.77, brown)
    fur(-0.84, -0.43, 0.67, 0.47, light)
    fur(-1.48, -0.89, 0.24, 0.28, "#573629")
    fur(-1.48, -0.9, 0.14, 0.15, "#ca8359")
    fur(-0.31, -0.02, 0.47, 0.29, "#d79e6c")
    fur(-0.62, -0.51, 0.16, 0.17, "#282521")
    fur(-0.58, -0.58, 0.055, 0.06, "#fff4d8")
    fur(0.01, -0.19, 0.21, 0.17, "#352c2a")
    for d in (-0.12, 0.1):
        stroke([(-0.35, 0.04), (-0.91, 0.16 + d)], LINEN, 0.069)
    fur(-0.14, 0.2, 0.11, 0.14, LINEN)
    p.image.paste(back[0], line)
    p.height.paste(back[1], line)
    ripple(p, x - 1.86 * size * face, y + 0.39 * size, 1.12 * size, GLINT, 0.71, 2.43)


def stick_tug(p, phase):
    p.afloat()
    t = (round(phase * 48) + 14) % 48
    a = math.tau * t / 48
    # Fallen leaves give a stationary reference for the little tug-of-war.
    for i, (u, v) in enumerate(
        [(-7.3, -1.9), (-5.3, -2.61), (2.15, 3.8), (2.92, 4.24), (8.64, -2.96)]
    ):
        u += 0.22 * math.sin(a + i)
        v += 0.16 * math.cos(2 * a + i)
        d = 1 if i % 2 else -1
        p.poly(
            [
                (u - 0.58, v - 0.16 * d),
                (u, v - 0.22),
                (u + 0.53, v + 0.23 * d),
                (u - 0.11, v + 0.21),
            ],
            "#dfb656" if i % 2 else "#94af53",
            0.04,
        )
        p.line([(u - 0.55, v - 0.16 * d), (u + 0.35, v + 0.11 * d)], WOOD, 0.08, 0.05)

    pull = smooth(t, 8, 11) - smooth(t, 20, 23)
    approach = smooth(t, 0, 10)
    rebound = smooth(t, 21, 25)
    recover = smooth(t, 26, 38) - smooth(t, 39, 48)
    tug = pull * math.sin((t - 11) * math.tau / 8)
    x = -3.65 + 0.78 * tug + 2.18 * recover + 0.24 * math.sin(a)
    y = 0.45 + 0.21 * math.cos(2 * a) + 0.17 * tug
    angle = -0.24 + 0.17 * math.sin(a) + 0.11 * tug + 0.31 * recover
    tip = twig(p, x, y, angle)
    beaver(p, x, y, 1, 1, 6 * a)
    # Once the wet bark slips away, the youngster splashes backwards,
    # resurfaces and noses up to the twig again.
    lost = rebound - smooth(t, 30, 39) + smooth(t, 40, 48)
    drift = 1 - approach + lost
    u = tip[0] + 4.44 * drift
    v = tip[1] + 2.46 * drift
    dip = smooth(t, 23, 26) - smooth(t, 28, 32)
    if 23 < t < 34:
        spray(p, u, v + 0.21, (t - 23) / 11, 0.75)
    beaver(p, u, v, -1, 0.79, 7 * a, True, dip * 1.82)


SCENES.append(
    (
        "zwei-biber-ein-ast",
        "Zwei Biber, ein Ast",
        "Waldweiher westlich von Burg",
        (-1643, 1153),
        8,
        stick_tug,
    )
)
