"""A handstand lesson on the St. Anna play lawn. Local units are native pixels."""

import math

from neighbourhood_art import INK, LINEN, WOOD

SITE = (-686, 429)
RED = "#da5040"
TEAL = "#227b82"


def ease(t, a, b):
    s = min(1, max(0, (t - a) / (b - a)))
    return s * s * (3 - 2 * s)


def lift(t, start, end, ramp):
    return ease(t, start, start + ramp) - ease(t, end - ramp, end)


def pose(t, child):
    # With hands planted the shoulders stay over the wrists. The child
    # scissors both legs overhead, the adult tries two tentative kicks.
    if child:
        bend = lift(t, 1, 29, 5)
        invert = lift(t, 6, 24, 5)
        legs = lift(t, 5, 23, 5), lift(t, 7, 25, 5)
        cheer = lift(t, 32, 46, 4)
    else:
        bend = lift(t, 18, 43, 6)
        hops = lift(t, 24, 30, 3) + lift(t, 31, 37, 3)
        invert = 0.20 * hops
        legs = 0.36 * hops, 0.09 * hops
        cheer = lift(t, 8, 17, 3)
    angle = math.pi / 2 * (bend + invert)
    if bend < 1:
        hip = -1.87, -2.58 + 0.35 * bend
        shoulder = hip[0] + 1.87 * math.sin(angle), hip[1] - 1.87 * math.cos(angle)
    else:
        shoulder = 0, -2.23
        hip = -1.87 * math.sin(angle), -2.23 + 1.87 * math.cos(angle)
    feet = []
    for side, rise in zip((-1, 1), legs):
        a = rise * math.pi + side * (0.13 + 0.045 * invert)
        feet.append(
            (hip[0] - 2.42 * math.sin(a), min(-0.15, hip[1] + 2.42 * math.cos(a)))
        )
    return angle, shoulder, hip, feet, cheer


def gymnast(p, t, child):
    x, y, facing, size = (-2.25, 0.46, 1, 0.77) if child else (2.12, -0.5, -1, 1)
    shirt, hem = (RED, "#a93a3c") if child else (TEAL, "#1c5964")
    skin, hair = ("#b87750", "#553733") if child else ("#e0ab7c", WOOD)
    angle, shoulder, hip, feet, cheer = pose(t, child)
    sx, sy = shoulder
    sine, cosine = math.sin(angle), math.cos(angle)

    def at(a, b):
        return x + a * size * facing, y + b * size

    def head(a, b):
        return at(sx + cosine * a - sine * b, sy + sine * a + cosine * b)

    def line(points, colour, width):
        p.line(
            [at(*a) for a in points],
            colour,
            width * size,
            max(0.06, -size * sum(b for _, b in points) / len(points) / 3),
        )

    p.shadow(*at((sx + hip[0]) / 2, 0), 1.6 * size, 0.4 * size)
    for side, ankle in zip((-1, 1), feet):
        ax, ay = ankle
        tone = "#384557" if side < 0 else "#536789"
        flex = math.sqrt(max(0, 1.21**2 - (math.dist(hip, ankle) / 2) ** 2))
        knee = ((hip[0] + ax) / 2 + flex, (hip[1] + ay) / 2)
        line([hip, knee, ankle], tone, 0.51)
        line([hip, knee], "#253349" if side < 0 else "#354863", 0.62)
        # Trainers rotate with the shin.
        toe = (ax + (ay - hip[1]) * 0.17, min(-0.15, ay - (ax - hip[0]) * 0.17))
        line([ankle, toe], LINEN, 0.35)
        p.oval(*at(ax, ay), 0.18 * size, 0.17 * size, LINEN, -ay * size / 3)
    line([hip, shoulder], hem, 1.27)
    line([hip, shoulder], shirt, 0.91)
    # A hand on either side of the head, or two raised arms cheering.
    for side in (-1, 1):
        a = math.asin(0.12) + 2.43 * cheer
        hand = (sx + side * (0.43 + 2.03 * math.sin(a)), sy + 2.08 * math.cos(a))
        elbow = (sx + side * (0.67 + 0.99 * math.sin(a)), sy + 1.04 * math.cos(a))
        upper = (sx + side * 0.42, sy)
        line([upper, elbow, hand], skin, 0.35)
        line([upper, elbow], hem if side < 0 else shirt, 0.47)
        p.oval(*at(*hand), 0.21 * size, 0.19 * size, skin, max(0.04, -hand[1] / 3))
    z = -(sy - cosine * 0.8) * size / 3
    if child:
        p.oval(*head(-0.55, -1.17), 0.37 * size, 0.39 * size, hair, z)
    p.oval(*head(0, -0.87), 0.67 * size, 0.73 * size, hair, z)
    p.oval(*head(0.20, -0.77), 0.56 * size, 0.56 * size, skin, z)
    p.oval(*head(0.73, -0.68), 0.12 * size, 0.12 * size, skin, z)
    p.oval(*head(0.46, -0.86), 0.083 * size, 0.096 * size, INK, z)
    p.line([head(0.31, -0.54), head(0.46, -0.47), head(0.57, -0.53)], hair, 0.10, z)
    if not child:
        p.line([head(-0.64, -1.21), head(0.64, -1.21)], "#f1bc53", 0.18, z)


def handstand(p, phase):
    for child in (False, True):
        gymnast(p, phase * 48, child)
    # A rolled towel and water bottle just beyond the adult's kicking range.
    p.shadow(7.86, 0.55, 1.67, 0.4)
    p.line([(7.2, 0.43), (8.88, -0.05)], "#f0ac48", 0.97, 0.17)
    p.line([(7.1, 0.24), (8.82, -0.24)], "#f9d477", 0.5, 0.23)
    p.oval(7.2, 0.44, 0.43, 0.47, "#ce7639", 0.19)
    p.oval(7.2, 0.44, 0.25, 0.27, "#f7cb63", 0.19)
    p.line([(8.62, 0.94), (8.62, -0.53)], "#386698", 0.63, 0.18)
    p.line([(8.62, -0.43), (8.62, -0.78)], LINEN, 0.35, 0.42)
    p.line([(8.35, 0.31), (8.93, 0.31)], LINEN, 0.18, 0.27)


SCENES = [
    ("handstand", "Papa, so geht das!", "Spielwiese St. Anna", SITE, 8, handstand)
]
