"""The band's garden solo turns into a chase after a soap bubble."""

import math

from neighbourhood_art import GOLD, INK, LINEN, SKINS, person
from village_scenes import BRASS, band_costume, ease

GARDEN = (1026.5, -1322.1)
CATCH, POP = 26 / 48, 36 / 48
FOAM = ("#66e6f4", "#fc8fbd", "#fff4a8", "#9684f0")


def solo(p, t):
    # Keep the leadpipe at the musician's mouth as the bell tips up.
    breath = ease(t, 0, 0.18) - ease(t, 0.5, 0.63)
    press = 0.11 * math.sin(5 * math.tau * t)
    grip = (2.18, -3.27)
    at = person(p, -4.4, 0.14, 0, hands=(None, grip), step=0.22, lean=-0.16 * breath)
    band_costume(p, at)
    skin = SKINS[0][0]
    p.oval(*at(0.38, -4.95), 0.21 + 0.11 * breath, 0.19, skin, 1.52)
    p.line([at(0.6, -4.83), at(1.11, -4.85), at(1.26, -3.27)], GOLD, 0.21, 1.35)
    # The long outer bow, the smaller return and the three piston valves.
    bow = [
        (2.08, -4.67),
        (2.32, -3.34),
        (2.28, -2.04),
        (1.92, -1.65),
        (1.58, -1.54),
        (0.75, -1.54),
        (0.28, -1.83),
        (0.13, -2.2),
        (0.18, -2.98),
        (0.51, -3.33),
        (1.64, -3.33),
        (1.8, -3.06),
        (1.76, -2.43),
        (1.56, -2.23),
        (0.96, -2.23),
        (0.73, -2.45),
    ]
    for shade, width in (("#9c602a", 0.52), (BRASS, 0.44), ("#ffe27b", 0.18)):
        p.line([at(*point) for point in bow], shade, width, 0.99)
    for i in range(3):
        x = 0.71 + i * 0.38
        top = -3.82 + (press if i == 1 else -press)
        p.line([at(x, top), at(x, -2.5)], GOLD, 0.19, 1.13)
        p.line([at(x - 0.13, top), at(x + 0.13, top)], LINEN, 0.12, 1.21)
    bell = 2.45, -5.59 - 0.34 * breath
    x, y = at(*bell)
    p.poly(
        [at(1.84, -4.24), at(2.35, -4.24), (x + 1.01, y), (x - 1.01, y)], BRASS, 1.68
    )
    p.poly(
        [at(1.94, -4.29), at(2.08, -4.3), (x - 0.21, y), (x - 0.81, y)], "#ffe27b", 1.71
    )
    p.oval(x, y, 1.05, 0.44, "#ffdf84", 1.82)
    p.oval(x, y, 0.84, 0.29, "#834626", 1.83)
    p.oval(x - 0.04, y + 0.08, 0.55, 0.14, "#522f23", 1.84)
    p.line([at(-0.57, -4.23), at(-0.66, -3.3)], LINEN, 0.47, 1.13)
    p.line([at(-0.66, -3.3), at(0.78, -3.72 - press)], skin, 0.32, 1.07)
    p.oval(*at(0.78, -3.72 - press), 0.23, 0.19, skin, 1.14)
    p.oval(*at(*grip), 0.21, 0.21, skin, 1)
    return x, y


def puppy(p, t):
    # A short spring off all four paws. The shadow stays on the grass.
    jump = max(0, 1 - ((t - CATCH) * 18) ** 2)
    back = ease(t, 0.84, 0.98)
    bound = ease(t, 0.47, 0.61) - back
    shake = math.sin(12 * math.tau * t) * (ease(t, POP, 0.8) - ease(t, 0.86, 0.95))
    x, y = 4.65 - 1.07 * bound, 0.16 - 1.56 * jump
    step = math.sin(math.tau * back)
    wag = math.sin(8 * math.tau * t)
    p.ground(0.16)
    fur, ear = "#c17a3d", "#603e2b"
    tip = x + 1.93 + 0.34 * wag, y - 1.89 + 0.29 * wag
    p.line(
        [(x + 0.84, y - 1.03), (x + 1.47, y - 1.34), tip], fur, 0.29, 0.46 + jump * 0.49
    )
    p.oval(*tip, 0.18, 0.18, LINEN, 0.56 + jump * 0.49)
    for leg in range(4):
        side = -1 if leg < 2 else 1
        hip = x + 0.74 * side
        stride = step * (1 if leg in (0, 3) else -1)
        paw = hip + (leg % 2 - 0.5) * 0.46 + 0.35 * jump * side + 0.23 * stride
        foot = y - 0.1 - (0.42 if side == -1 else 0.12) * jump - 0.23 * max(0, stride)
        p.line(
            [(hip, y - 1.03), (paw, foot)],
            ear if leg % 2 else fur,
            0.27,
            0.23 + jump * 0.49,
        )
        p.oval(paw - 0.07, foot, 0.19, 0.12, LINEN, 0.08 + jump * 0.49)
    p.oval(x, y - 1.09, 1.12, 0.58, fur, 0.34 + jump * 0.49)
    p.oval(x - 0.63, y - 1.18, 0.54, 0.62, LINEN, 0.38 + jump * 0.49)
    p.line(
        [(x - 1.15, y - 1.37), (x - 0.53, y - 1.78)],
        "#da4439",
        0.26,
        0.47 + jump * 0.49,
    )
    hx = x - 1.16 + 0.21 * shake
    hy = y - 2.06 - 0.18 * jump + 0.13 * shake
    z = 0.66 + 0.55 * jump
    p.oval(hx, hy, 0.74, 0.67, fur, z)
    p.oval(hx - 0.58, hy + 0.09, 0.55, 0.31, LINEN, z)
    p.oval(hx - 1.05, hy - 0.07, 0.21, 0.17, INK, z)
    p.oval(hx - 0.37, hy - 0.21, 0.13, 0.14, INK, z)
    p.oval(hx - 0.41, hy - 0.25, 0.045, 0.045, LINEN, z)
    flap = 0.52 * jump + 0.18 * shake
    p.oval(
        hx + 0.55 + flap,
        hy + 0.08 - flap,
        0.33 + flap * 0.56,
        0.52 - flap * 0.43,
        ear,
        z,
    )
    return hx - 0.18, hy


def bubble(p, x, y, r, tint, *, clear=False):
    # Leave the centre transparent over the dog's face. No soap casts a shadow.
    p.ground()
    z = max(0.1, -y / 3)
    if not clear:
        p.oval(x, y, r, r, (139, 219, 251, 68), z)
    for i in range(4):
        arc = []
        for j in range(7):
            angle = (6 * i + j) * math.tau / 24
            arc.append((x + r * math.cos(angle), y + r * math.sin(angle)))
        p.line(arc, FOAM[(i + tint) % 4], 0.16, z)
    p.oval(x - 0.43 * r, y - 0.51 * r, 0.23 * r, 0.16 * r, "#ffffff", z)


def bubbles(p, t):
    x, y = solo(p, t)
    hx, hy = puppy(p, t)
    for i, start in enumerate((0.95, 0.05, 0.13, 0.35, 0.42, 0.5)):
        u = ((t - start) % 1) / 0.36
        if u < 1:
            dx = (3.3 + i % 3 * 1.72) * u
            dy = (3.92 - 0.46 * (i % 3)) * u + 0.78 * math.sin(math.pi * u)
            radius = (0.56 + 0.14 * (i % 3)) * min(1, u * 7, (1 - u) * 7)
            bubble(p, x + dx, y - dy, radius, i)
    # The biggest one slips over the puppy's head, follows it down, then pops.
    if 0.2 < t < POP:
        u = min(1, (t - 0.2) / (CATCH - 0.2))
        bx = x + (hx - x) * u
        by = y + (hy - y) * u - 4.1 * math.sin(math.pi * u)
        r = 1.33 * ease(t, 0.2, 0.4) + 0.19 * ease(t, 0.68, POP)
        bubble(p, bx, by, r, 0, clear=t > 0.42)
    elif POP <= t < 0.86:
        p.ground()
        u = (t - POP) / 0.11
        for i in range(9):
            a = i * math.tau / 9
            radius = 1.53 + (0.72 + 0.44 * (i % 2)) * u
            dot = 0.23 * (1 - u)
            p.oval(
                hx + radius * math.cos(a),
                hy + radius * math.sin(a) - u,
                dot,
                dot,
                FOAM[i % 4],
                0.8,
            )


SCENES = [
    (
        "tubablasen",
        "Die Tuba blubbert!",
        "Musikverein Kißlegg · Zaisenhofen",
        GARDEN,
        6,
        bubbles,
    ),
]
