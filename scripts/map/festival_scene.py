"""Dry-land ski jumping on the hard court by the Kißlegg Musikball."""

import math

from neighbourhood_art import GOLD, INK, LINEN, SKINS, WOOD, person
from village_scenes import ease

COURT = (318, 92)
BOARD, MAT = -6.8, 1.53
ORANGE, RED, TEAL, NAVY = "#fa652e", "#c33643", "#169398", "#263951"
PAPER, SCORE = "#fff8de", "#192b40"


def equipment(p, board, mat):
    """The board and landing cushion share their contact heights with the skis."""
    left, right = BOARD - 3, BOARD + 3
    p.ground(0.68)
    p.line([(left, 0.56), (right, 0.56)], WOOD, 0.23, 0.06)
    for i in range(5):
        x = left + 0.41 + 1.26 * i
        p.line(
            [(x, 0.44), (x - 0.18, 0.18), (x + 0.18, -0.05), (x, 0.51 - board)],
            INK,
            0.15,
            0.18,
        )
    p.line([(left, 0.69 - board), (right, 0.69 - board)], "#93512d", 0.31, 0.27)
    p.ground(0, rise=board)
    p.poly(
        [
            (left, 0.65 - board),
            (left + 0.34, -0.65 - board),
            (right + 0.34, -0.65 - board),
            (right, 0.65 - board),
        ],
        "#e6a354",
        0.34,
    )
    for x in (left + 0.48, right - 0.65):
        p.line([(x, 0.56 - board), (x + 0.33, -0.55 - board)], LINEN, 0.15, 0.35)

    left, right = MAT - 4.1, MAT + 4.1
    p.ground(1.11)
    p.poly(
        [(left, 1.08), (left, 1.08 - mat), (right, 1.08 - mat), (right, 1.08)],
        "#37567c",
        0.22,
    )
    p.poly(
        [
            (right, 1.08),
            (right + 0.55, -1.08),
            (right + 0.55, -1.08 - mat),
            (right, 1.08 - mat),
        ],
        "#213f61",
        0.21,
    )
    for x in (left + 0.86, right - 1.82):
        p.line(
            [(x, 0.82), (x, 0.51), (x + 0.96, 0.51), (x + 0.96, 0.82)],
            LINEN,
            0.13,
            0.12,
        )
    p.ground(0, rise=mat)
    p.poly(
        [
            (left, 1.08 - mat),
            (left + 0.55, -1.08 - mat),
            (right + 0.55, -1.08 - mat),
            (right, 1.08 - mat),
        ],
        "#69aac5",
        0.48,
    )
    p.line([(left + 0.08, 1.02 - mat), (right, 1.02 - mat)], "#acdbe4", 0.13, 0.49)


def skier(p, x, y, bend, flight, cheer, *, backwards):
    # Rotating the leg and torso segments independently leaves the boots
    # clipped to the skis from deep crouch through the V and back.
    p.ground(0)

    def joint(a, r, angle):
        return a[0] + r * math.sin(angle), a[1] - r * math.cos(angle)

    def stroke(points, colour, width):
        p.line(
            points,
            colour,
            width,
            max(0.05, -sum(v for _, v in points) / len(points) / 3),
        )

    def patch(at, w, h, colour):
        p.oval(*at, w, h, colour, -at[1] / 3)

    lean = -0.78 * flight if backwards else flight
    knee = joint((x, y - 0.25), 1.09, 0.13 + 0.86 * bend + 0.19 * lean)
    hip = joint(knee, 1.15, -0.19 - 0.95 * bend + 0.45 * lean)
    tilt = 0.09 + 0.83 * bend + 0.79 * lean
    shoulder = joint(hip, 1.75, tilt)
    head = joint(shoulder, 0.92, tilt * 0.52)
    for side in (-1, 1):
        toe = x - 0.31 * side, y + 0.14 * side
        slope = (side * 0.14 - 0.07) * flight
        ski = [
            (toe[0] + a, toe[1] + a * slope + b)
            for a, b in ((-2.8, 0), (2.57, 0), (2.83, -0.08), (3.04, -0.36))
        ]
        stroke(ski, NAVY, 0.32)
        stroke(ski, GOLD if side > 0 else "#93e6c6", 0.15)
        shin = knee[0] - 0.34 * side, knee[1] + 0.12 * side
        ankle = toe[0], toe[1] - 0.26
        stroke([hip, shin, ankle], TEAL if side > 0 else "#165d6b", 0.49)
        patch(shin, 0.24, 0.24, TEAL if side > 0 else "#165d6b")
        patch((ankle[0] + 0.08, ankle[1]), 0.44, 0.23, NAVY)
        stroke([(ankle[0] - 0.08, ankle[1]), (ankle[0] + 0.23, ankle[1])], LINEN, 0.12)

    def arm(side):
        spread = side * (0.36 + 2.08 * cheer)
        swing = spread * (1 - flight) - 1.27 * lean - 0.79 * bend
        start = shoulder[0] + 0.44 * side, shoulder[1] + 0.08
        elbow = joint(start, 0.88, math.pi - swing)
        hand = joint(elbow, 0.89, math.pi - swing - 0.46 * side)
        stroke([start, elbow, hand], RED if side > 0 else ORANGE, 0.39)
        patch(hand, 0.26, 0.26, NAVY)

    arm(1)
    stroke([hip, shoulder], ORANGE, 1.16)
    patch(hip, 0.56, 0.35, RED)
    stroke([joint(hip, 0.59, tilt), joint(hip, 1.47, tilt)], PAPER, 1.02)
    stroke([joint(hip, 0.84, tilt), joint(hip, 1.18, tilt)], TEAL, 0.76)
    arm(-1)
    # A scarf, striped crash helmet and blue goggles.
    a, b = shoulder
    scarf = 2 * flight - 1 if backwards else -1
    stroke(
        [
            (a, b),
            (a + 0.92 * scarf, b + 0.24),
            (a + scarf * (1.24 + 0.73 * flight), b - 0.33 * flight),
        ],
        RED,
        0.26,
    )
    patch(head, 0.68, 0.76, SKINS[3][0])
    a, b = head
    patch((a - 0.07, b - 0.26), 0.77, 0.68, ORANGE)
    stroke([(a - 0.24, b - 0.84), (a - 0.07, b - 0.16)], GOLD, 0.19)
    stroke([(a - 0.73, b - 0.17), (a + 0.64, b - 0.17)], NAVY, 0.23)
    patch((a + 0.44, b - 0.07), 0.44, 0.33, NAVY)
    patch((a + 0.51, b - 0.12), 0.31, 0.21, "#68c4d2")
    patch((a + 0.64, b - 0.19), 0.1, 0.09, PAPER)


def scorecard(p, x, y, lift, angle):
    """Raise the wrong end, spin the card on its pin, fold it away."""
    turn = math.cos(math.pi * lift)
    if turn >= 0:
        angle = 0

    def at(a, b):
        u = a * math.cos(angle) - b * math.sin(angle)
        v = a * math.sin(angle) + b * math.cos(angle)
        return x + abs(turn) * u, y + v

    z = -y / 3
    for w, h, colour in ((1.85, 1.39, NAVY), (1.69, 1.23, PAPER if turn < 0 else TEAL)):
        p.poly([at(-w, -h), at(w, -h), at(w, h), at(-w, h)], colour, z)
    if turn < -0.1:
        for path in (
            [(-1.39, -0.39), (-0.88, -0.85), (-0.88, 0.68)],
            [(-1.39, 0.68), (-0.34, 0.68)],
            [
                (0.23, -0.52),
                (0.5, -0.85),
                (1.07, -0.85),
                (1.36, -0.52),
                (1.36, 0.33),
                (1.07, 0.68),
                (0.5, 0.68),
                (0.23, 0.33),
                (0.23, -0.52),
            ],
        ):
            p.line([at(*s) for s in path], SCORE, 0.27, z)
        p.line([at(-1.37, 0.98), at(1.35, 0.98)], RED, 0.14, z)
    elif turn > 0.1:
        for i in range(6):
            a = i * math.tau / 6
            dx, dy = math.sin(a), math.cos(a)
            p.line([at(0, 0), at(dx, dy)], PAPER, 0.12, z)
            for side in (-1, 1):
                p.line(
                    [
                        at(0.52 * dx, 0.52 * dy),
                        at(0.72 * dx + side * 0.24 * dy, 0.72 * dy - side * 0.24 * dx),
                    ],
                    PAPER,
                    0.11,
                    z,
                )


def judge(p, t, cheer):
    lift = ease(t, 0.33, 0.46) - ease(t, 0.74, 0.88)
    turn = ease(t, 0.54, 0.67)
    grip = -1.92 + 0.43 * lift, -2.54 - 3.1 * lift
    at = person(
        p,
        8.06,
        0.11,
        4,
        facing=-1,
        hands=(grip, (1.13, -2.61 - 2.85 * cheer)),
        gaze=-0.08 * lift,
    )
    # The Fasnet judge wears a two-pointed fool's cap.
    for side, colour in ((1, TEAL), (-1, RED)):
        p.poly(
            [
                at(-0.06, -5.75),
                at(0.63 * side, -5.65),
                at(1.08 * side, -6.64),
                at(0.21 * side, -6.32),
            ],
            colour,
            1.95,
        )
        p.oval(*at(1.08 * side, -6.64), 0.16, 0.16, GOLD, 2.1)
    p.line([at(-0.69, -5.76), at(0.68, -5.76)], GOLD, 0.18, 1.85)
    x, y = at(*grip)
    cx, cy = x + 1.14, y - 2.06
    p.line([(x - 0.09, y + 0.32), (cx, cy)], WOOD, 0.22, -y / 3)
    p.oval(x, y, 0.23, 0.21, SKINS[4][0], -y / 3)
    scorecard(p, cx, cy, lift, math.pi * (1 - turn))


def confetti(p, t):
    p.ground()
    for i in range(13):
        u = (t - 0.54 - 0.012 * (i % 4)) / 0.37
        if 0 < u < 1:
            x = 6.93 - (3 + 0.73 * i) * u
            y = -5.35 + 5.35 * u - (4.11 + 0.78 * (i % 5)) * 4 * u * (1 - u)
            angle = math.tau * (u * 2 + i / 7)
            r = 0.21 * min(1, (1 - u) * 7)
            p.line(
                [(x, y), (x + r * math.cos(angle), y + r * math.sin(angle))],
                (ORANGE, TEAL, GOLD, RED, PAPER)[i % 5],
                0.17,
                max(0.05, -y / 3),
            )


def jump(p, t):
    # 7 frames in the air (0.875 s) in either direction. A second dip on
    # the springy cushion sends the surprised jumper back to the board.
    out = min(1, max(0, (48 * t - 6) / 7))
    back = min(1, max(0, (48 * t - 36) / 7))
    flight = 4 * (out * (1 - out) + back * (1 - back))
    board_dip = (
        ease(t, 0, 0.09) - ease(t, 0.09, 0.15) + ease(t, 0.88, 0.93) - ease(t, 0.93, 1)
    )
    mat_dip = (
        ease(t, 0.26, 0.31)
        - ease(t, 0.31, 0.4)
        + ease(t, 0.69, 0.74)
        - ease(t, 0.74, 0.8)
    )
    board = 1.09 - 0.43 * board_dip
    mat = 1.46 - 0.54 * mat_dip
    equipment(p, board, mat)
    confetti(p, t)
    x = BOARD + (MAT - BOARD) * (out - back)
    y = -board - (mat - board) * (out - back) - 2.8 * flight
    cheer = ease(t, 0.42, 0.5) - ease(t, 0.64, 0.71)
    skier(p, x, y, board_dip + mat_dip, flight, cheer, backwards=back > 0)
    judge(p, t, cheer)


SCENES = [
    (
        "trockenspringen",
        "Skispringen ohne Schnee",
        "Musikball · Turn- und Festhalle",
        COURT,
        6,
        jump,
    ),
]
