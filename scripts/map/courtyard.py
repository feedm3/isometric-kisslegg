"""Two kart laps to one bicycle lap in the paved Gartenstraße courtyard."""

import math

from dressing_models import IRON, STEEL, Mesh, heading
from neighbourhood_art import GOLD, LINEN, WOOD
from sun import RISE

RED, TEAL, YELLOW = (231, 53, 38), (37, 157, 145), (245, 180, 39)
BERRY, HAIR = (207, 72, 117), (107, 62, 39)
SHOES, JEANS, SKIN = (55, 55, 59), (54, 80, 110), (247, 185, 138)
DECK = 8.2
LIP = -2.0
RUN = 4.5
HEIGHT = 0.43
FRAMES = 96


def route(rider, phase):
    t = math.tau * phase
    if rider == 1:
        return 8 * math.sin(t + 0.6), 4 * math.cos(t + 0.6)
    if rider == 2:
        return 3.65 * math.sin(t + 2.6), 2.2 * math.cos(t + 2.6)
    # A straight take-off, tight hairpins and a cut across the inner lane.
    c = math.cos(2 * t)
    d = max(-1, min(1, 1.55 * c))
    return 13.7 * math.sin(2 * t), DECK * d * (1.5 - 0.5 * d * d) + 4.8 * min(c, 0) ** 6


def height(x, y):
    if y < DECK - 1:
        return 0
    d = x - LIP
    if d < 0:
        return HEIGHT * max(0, 1 + d / RUN)
    # Ballistic arc leaving the deck at its slope, landing 2 m beyond.
    return max(0, HEIGHT * (1 + d / RUN - (1 + 7.6 / RUN) * (d / 7.6) ** 2))


class Kart(Mesh):
    """Raise and pitch the entire kart including its driver about the axles."""

    def __init__(self, p, x, y, angle):
        super().__init__(p, x, y, angle)
        back, front = height(x - 1.6, y), height(x + 1.6, y)
        self.rise = (front + back) / 2
        self.slope = (front - back) / (0.84)

    def face(self, points, colour, **options):
        raised = [(x, y, z + self.rise + x * self.slope) for x, y, z in points]
        super().face(raised, colour, **options)


def pilot(m, seat, grip, feet, shirt, helmet, small=False, *, ponytail=False):
    x, h = seat
    size = 0.77 if small else 1
    shoulder = (x + 0.055, h + 0.32 * size)
    m.rod((x, 0, h), (shoulder[0], 0, shoulder[1]), 0.13 * size, shirt)
    for side in (-1, 1):
        a, b = feet[side]
        knee = (0.13 * size, side * 0.091, (h + b) / 2 + 0.11 * size)
        m.rod((x, side * 0.075, h), knee, 0.055 * size, JEANS)
        m.rod(knee, (a, side * 0.1, b), 0.047 * size, JEANS)
        m.box(
            a - 0.075,
            a + 0.11,
            side * 0.1 - 0.048,
            side * 0.1 + 0.048,
            b - 0.04,
            b + 0.045,
            SHOES,
        )
        hand = (grip[0], side * 0.145 * size, grip[1])
        elbow = (x + 0.18 * size, side * 0.19 * size, hand[2] - 0.04)
        m.rod(
            (shoulder[0], side * 0.116 * size, shoulder[1]), elbow, 0.046 * size, shirt
        )
        m.rod(elbow, hand, 0.038 * size, SKIN)
    # Rounded helmet with a contrasting band and a short sun visor.
    cx, cz = shoulder[0] + 0.035, shoulder[1] + 0.164 * size
    if ponytail:
        # A short lock tied just under the rear rim of the helmet.
        tie = (cx - 0.17, 0, cz)
        m.rod((cx - 0.08, 0, cz + 0.02), tie, 0.069, HAIR)
        m.rod(tie, (cx - 0.31, 0, cz - 0.135), 0.048, HAIR)
    m.lathe(
        [
            (cx + a * size, r * size)
            for a, r in ((-0.13, 0.06), (0, 0.139), (0.126, 0.085))
        ],
        cz,
        SKIN,
        sides=8,
    )
    m.lathe(
        [
            (cx + a * size, r * size)
            for a, r in ((-0.18, 0.065), (-0.1, 0.15), (0.028, 0.16), (0.134, 0.105))
        ],
        cz + 0.10 * size,
        helmet,
        bands={1: (254, 244, 211)},
        sides=10,
    )
    m.box(
        cx + 0.09 * size,
        cx + 0.203 * size,
        -0.116 * size,
        0.116 * size,
        cz + 0.045 * size,
        cz + 0.083 * size,
        helmet,
    )


def kart(m):
    m.box(-0.55, 0.59, -0.25, 0.25, 0.115, 0.22, RED)
    m.box(-0.41, -0.29, -0.19, 0.19, 0.21, 0.56, IRON)
    m.prism([(0.28, 0.2), (0.62, 0.2), (0.62, 0.29), (0.34, 0.38)], -0.23, 0.23, RED)
    m.box(0.41, 0.5, -0.233, 0.233, 0.31, 0.36, (252, 231, 173))
    for side in (-1, 1):
        for axle in (-0.42, 0.42):
            m.wheel(axle, side * 0.37, 0.156, 0.13, hub=YELLOW, sides=10)
    m.rod((0.27, 0, 0.24), (0.16, 0, 0.54), 0.025, STEEL)
    m.rod((0.16, -0.17, 0.54), (0.16, 0.17, 0.54), 0.031, IRON)
    pilot(
        m, (-0.16, 0.29), (0.16, 0.54), {s: (0.29, 0.27) for s in (-1, 1)}, YELLOW, RED
    )


def bicycle(m, phase, small):
    r, axle, seat, bar = (
        (0.155, 0.285, 0.37, 0.57) if small else (0.23, 0.4, 0.63, 0.85)
    )
    colour = YELLOW if small else TEAL
    for end in (-axle, axle):
        # Open rims reveal the frame, legs and road between the spokes.
        ring = [
            (
                end + r * math.cos(i * math.tau / 14),
                0,
                r + r * math.sin(i * math.tau / 14),
            )
            for i in range(14)
        ]
        for i, a in enumerate(ring):
            m.rod(a, ring[(i + 1) % 14], 0.022, IRON)
            if i % 4 == 0:
                m.rod(a, (end, 0, r), 0.008, STEEL)
    low = (-0.01, 0, r)
    neck = (axle * 0.78, 0, bar)
    for a, b in [
        ((-axle, 0, r), low),
        (low, neck),
        ((axle, 0, r), neck),
        (low, (-0.11, 0, seat)),
        ((-axle, 0, r), (-0.11, 0, seat)),
    ]:
        m.rod(a, b, 0.027, colour)
    m.rod((neck[0], -0.15, bar), (neck[0], 0.15, bar), 0.022, IRON)
    # Local x points forward and z up. The leading pedal descends,
    # and the balance rider pushes back while the shoe is on the ground.
    pedal = -math.tau * 6 * phase
    feet = {}
    for s in (-1, 1):
        if small:
            feet[s] = (
                -0.07 + 0.18 * s * math.cos(pedal),
                0.052 + 0.11 * max(0, s * math.sin(pedal)),
            )
        else:
            feet[s] = (
                low[0] + 0.102 * s * math.cos(pedal),
                low[2] + 0.102 * s * math.sin(pedal),
            )
            m.rod(low, (feet[s][0], s * 0.095, feet[s][1]), 0.018, IRON)
    pilot(
        m,
        (-0.11, seat),
        (neck[0], bar),
        feet,
        RED if small else BERRY,
        YELLOW if small else BERRY,
        small,
        ponytail=not small,
    )


def course(p, phase):
    p.ground(DECK)
    x = LIP - RUN
    y = DECK + 1.13
    p.poly([(x, y), (LIP, y - HEIGHT * RISE), (LIP, y)], WOOD)
    p.poly(
        [
            (x, y),
            (LIP, y - HEIGHT * RISE),
            (LIP, y - HEIGHT * RISE - 2.26),
            (x, y - 2.26),
        ],
        "#ba7c47",
    )
    for i in range(6):
        u = x + RUN * i / 6
        v = y - height(u, DECK) * RISE
        p.line([(u, v), (u, v - 2.26)], LINEN if i % 2 else GOLD, 0.23)
    positions = [route(i, phase) for i in range(3)]
    for i, (x, y) in sorted(enumerate(positions), key=lambda entry: entry[1][1]):
        u, v = route(i, phase + 0.0001)
        a, b = route(i, phase - 0.0001)
        angle = heading(u - a, v - b)
        if i == 0:
            m = Kart(p, x, y, angle)
            kart(m)
        else:
            m = Mesh(p, x, y, angle)
            bicycle(m, phase, i == 2)
        m.paint()
