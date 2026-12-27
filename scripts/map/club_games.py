"""One improbable rally at the Tennispark and a very local wave at the SGK."""

import math

import sports_club
import tennis_club
from keeper_dressing import window
from neighbourhood_art import GOLD, INK, LINEN, person

COURT = tennis_club.point(-29, -10.9)
TOUCHLINE = sports_club.point(-7.9, 14.3)
GREEN, WHITE = "#187552", "#fff4d8"
FELT = "#e7f84e"
CANOPY = ("#267494", "#58b7c6", "#fff3c9", "#f7ba45", "#d34b42")
PORT, HOPPER = (4.11, -2.05), (5.66, -3.48)
FAN_X, FAN_Y = 5.77, 0.16
REACH, RAISE, LEAN, BUN = 1.91, 4.77, 0.36, 0.54


def ball(p, x, y):
    p.ground(0, rise=-y)
    z = -y / 3
    p.oval(x, y, 0.41, 0.41, "#87902e", z)
    p.oval(x - 0.03, y - 0.04, 0.36, 0.36, FELT, z)
    p.line([(x - 0.26, y - 0.19), (x, y - 0.1), (x + 0.14, y + 0.25)], WHITE, 0.1, z)


def machine(p, frame):
    # A rattle before the second serve. The wheels stay on the clay.
    shake = math.sin(frame * math.pi / 2) * window(frame, 11, 14, 32, 34)
    x = 5.67 + 0.14 * shake
    p.ground(0)
    for u in (4.76, 6.6):
        p.oval(u, -0.44, 0.42, 0.49, INK, 0.15)
        p.oval(u, -0.44, 0.19, 0.22, LINEN, 0.15)
    p.poly(
        [(x - 1.22, -0.65), (x + 1.25, -0.65), (x + 1.12, -2.87), (x - 1.24, -2.87)],
        "#235765",
        0.58,
    )
    p.poly(
        [(x - 0.8, -0.74), (x + 1.15, -0.74), (x + 1.05, -2.87), (x - 0.78, -2.87)],
        "#3c929a",
        0.59,
    )
    for i in range(3):
        y = -1.61 + i * 0.25
        p.line([(x + 0.07, y), (x + 0.77, y)], "#275661", 0.13, 0.47)
    p.oval(x + 0.45, -2.18, 0.23, 0.23, "#ff6d43" if shake > 0 else LINEN, 0.73)
    p.oval(*PORT, 0.56, 0.69, "#abb8b4", 0.67)
    p.oval(*PORT, 0.38, 0.51, INK, 0.68)
    for i in range(4):
        ball(p, x - 1.07 + 0.72 * i, -3.66 - abs(shake) * (0.25 + 0.22 * (i % 2)))
    p.ground(0)
    p.poly(
        [(x - 1.69, -3.67), (x + 1.68, -3.67), (x + 1.12, -2.76), (x - 1.16, -2.76)],
        "#286370",
        1.08,
    )
    p.line([(x - 1.69, -3.65), (x + 1.66, -3.65)], LINEN, 0.16, 1.21)


def racket(p, grip, angle):
    # Turn the wooden handle, strings and rim together about the player's hand.
    c, s = math.cos(angle), math.sin(angle)

    def at(x, y):
        return grip[0] + x * c - y * s, grip[1] + x * s + y * c

    p.line([at(0.06, 0), at(1.09, 0)], INK, 0.25, 1.11)
    for i in (-0.65, -0.32, 0, 0.32, 0.65):
        r = math.sqrt(1 - i**2)
        p.line([at(1.74 + i, -0.74 * r), at(1.74 + i, 0.74 * r)], LINEN, 0.08, 1.2)
        p.line([at(1.74 - r, i * 0.74), at(1.74 + r, i * 0.74)], LINEN, 0.08, 1.2)
    rim = [
        at(1.74 + math.cos(i * math.tau / 24), 0.76 * math.sin(i * math.tau / 24))
        for i in range(25)
    ]
    p.line(rim, "#283d62", 0.2, 1.2)


def canopy(p, grip, spread):
    x, y = grip
    length = 2.98 + 1.53 * spread
    tip = y - length
    p.line([(x, y + 0.32), (x, tip - 0.25)], INK, 0.16, 1.72)
    # The panels slide up the shaft as the ribs spring open.
    for i, tint in enumerate(CANOPY):
        a, b = -1 + 0.4 * i, -0.6 + 0.4 * i

        def rim(w):
            return x + (
                0.46 + 3.27 * spread
            ) * w, tip + 2.44 - 0.56 * spread + 0.17 * w * w

        edge = [
            (x + spread * 3.77 * u, tip + 1.93 * spread * u * u)
            for u in (a, a + 0.1, a + 0.2, a + 0.3, b)
        ]
        u, v = rim(a + 0.2)
        p.poly([*edge, rim(b), (u, v - 0.29 * spread), rim(a)], tint, -tip / 3)


def player(p, frame):
    swing = window(frame, 5, 10, 11, 17)
    umbrella = window(frame, 14, 21, 41, 47)
    shade = window(frame, 17, 22, 41, 46)
    grip = 1.37 + 0.34 * swing, -3.23 - 0.66 * swing + 0.83 * umbrella
    jolt = window(frame, 22, 23, 41, 42) * math.sin((frame - 23) * math.tau / 3)
    handle = -1.16 + 0.27 * umbrella, -2.78 - 1.52 * umbrella + 0.25 * jolt
    at = person(
        p,
        -5.14,
        0.15,
        3,
        step=0.56,
        hands=(handle, grip),
        lean=0.36 * swing - 0.14 * umbrella,
        gaze=-0.12 * umbrella,
        seated=0.15 * (1 - swing),
    )
    p.line([at(-0.65, -5.7), at(0.9, -5.64)], WHITE, 0.24, 1.78)
    p.oval(*at(0.98, -5.65), 0.38, 0.11, WHITE, 1.79)
    racket(p, at(*grip), 0.47 - 1.34 * swing + 0.16 * umbrella)
    canopy(p, at(*handle), shade)


def arc(start, end, u, lift):
    return (
        start[0] + (end[0] - start[0]) * u,
        start[1] + (end[1] - start[1]) * u - 4 * lift * u * (1 - u),
    )


def ball_rain(p, t):
    frame = t * 48
    player(p, frame)
    machine(p, frame)
    # One normal return. The high lobs bounce off different parts of the
    # umbrella and drop straight back into the malfunctioning hopper.
    for i, launch in enumerate((0, 14, 17, 20, 23, 26, 29, 32)):
        elapsed = frame - launch
        if not 0 <= elapsed < 16:
            continue
        if i == 0:
            target, flight, lift = (-1.84, -4.13), 8, 1.54
        else:
            offset = (1.43, -1.18, 2.45, 0.24, -2.22, 1.66, -0.32)[i - 1]
            target, flight, lift = (
                (-6.22 + offset, -8.88 + 0.14 * offset**2),
                9,
                5.23 + 0.45 * (i % 2),
            )
        if elapsed < flight:
            pos = arc(PORT, target, elapsed / flight, lift)
        else:
            pos = arc(
                target, HOPPER, (elapsed - flight) / (16 - flight), 3.9 if i else 2.43
            )
        ball(p, *pos)


def supporter(p, side, frame):
    # Mirror the wave, not the clock. The two rolls meet each end of the arc
    # at shoulder height. Each fan takes a moment to inspect their catch.
    local = frame if side < 0 else (frame + 24) % 48
    wave = window(local, 2, 6, 6, 12) + window(local, 36, 42, 42, 46)
    lean = LEAN - 0.22 * (1 - wave)
    grip = (REACH - 0.18 * (1 - wave), -RAISE + 1.63 * (1 - wave))
    at = person(
        p,
        side * FAN_X,
        FAN_Y,
        0 if side < 0 else 1,
        facing=-side,
        step=0.28,
        hands=((-1.15, -2.84 - 3.67 * wave), grip),
        lean=-side * lean,
        seated=0.28 * (1 - wave),
        gaze=0.12 - 0.27 * wave,
        shirt_colour=5,
    )
    p.poly(
        [at(-0.49, -4.52), at(0.42, -4.45), at(0.63, -2.62), at(-0.43, -2.49)],
        GREEN,
        1.03,
    )
    for i in (-0.32, 0.13):
        p.line([at(i, -4.48), at(i + 0.12, -2.56)], WHITE, 0.19, 1.07)
    p.oval(*at(0, -5.95), 0.73, 0.44, GREEN, 1.77)
    p.oval(*at(0, -6.41), 0.26, 0.25, WHITE, 1.9)
    p.line([at(-0.66, -5.82), at(0.75, -5.74)], WHITE, 0.2, 1.77)
    x, y = at(*grip)
    p.oval(x, y - 0.21, 0.96, 0.41, "#ac6034", 1.32)
    p.oval(x, y - 0.32, 0.97, 0.37, GOLD, 1.37)
    p.oval(x, y - 0.45, 0.81, 0.19, "#ffde8c", 1.4)
    return x, y - BUN


def scarf(p, frame):
    # Keep both hands on the same pair of stripes throughout the jump.
    wave = window(frame % 24, 6, 11, 13, 19)
    hands = [(side * 1.61, -3.24 - 3.15 * wave) for side in (-1, 1)]
    lift = 0.83 * max(0, 1 - ((frame % 24 - 12) / 3) ** 2)
    at = person(
        p,
        0,
        -0.26 - lift,
        2,
        step=0.57 * wave,
        seated=0.52 * (1 - wave),
        airborne=lift,
        hands=hands,
        gaze=-0.14 * wave,
        shirt_colour=1,
        turn=1 if 12 <= frame < 36 else -1,
    )

    def edge(u, h):
        sag = 0.42 * (1 - u * u) * (1 - 0.78 * wave)
        return at(1.61 * u, hands[0][1] + sag + h)

    for i in range(8):
        a = i * 0.25 - 1
        p.poly(
            [
                edge(a, -0.36),
                edge(a + 0.25, -0.36),
                edge(a + 0.25, 0.28),
                edge(a, 0.28),
            ],
            WHITE if i % 2 else GREEN,
            1 + wave,
        )
    for side in (-1, 1):
        x, y = edge(side, -0.09)
        p.line(
            [
                (x, y),
                (x + side * 0.39, y + 0.25),
                (x + side * 0.51, y + 1.28 - wave * 0.43),
            ],
            GREEN,
            0.42,
            1 + wave,
        )
        p.line(
            [
                (x + side * 0.48, y + 1.01 - wave * 0.43),
                (x + side * 0.52, y + 1.29 - wave * 0.43),
            ],
            WHITE,
            0.43,
            1 + wave,
        )


def sausage(p, pos, angle):
    x, y = pos
    p.ground(FAN_Y, rise=FAN_Y - y)
    z = (FAN_Y - y) / 3

    def at(a, b):
        return x + a * math.cos(angle) - b * math.sin(angle), y + a * math.sin(
            angle
        ) + b * math.cos(angle)

    links = [at(i / 4, -0.014 * i * i) for i in range(-5, 6)]
    for tint, thickness in [("#682f20", 0.51), ("#be4d2d", 0.38)]:
        p.line(links, tint, thickness, z)
        for tip in (links[0], links[-1]):
            p.oval(*tip, thickness / 2, thickness / 2, tint, z)
    p.line(
        [at(i / 4, -0.014 * i * i + 0.18 * (i % 2) - 0.11) for i in range(-4, 5)],
        "#ffda50",
        0.13,
        z,
    )


def wave(p, t):
    frame = t * 48
    scarf(p, frame)
    left = supporter(p, -1, frame)
    right = supporter(p, 1, frame)
    # The throw and the catch have the same raised pose. Anchor the parabola
    # to the release position so the sausage doesn't follow the lowering hands.
    if 6 <= frame <= 18 or 30 <= frame <= 42:
        u = (frame % 24 - 6) / 12
        if frame > 24:
            u = 1 - u
        x = FAN_X - REACH - LEAN * RAISE / 5
        y = FAN_Y - RAISE - BUN
        sausage(p, arc((-x, y), (x, y), u, 6.1), u * math.tau)
    else:
        sausage(p, right if 18 < frame < 30 else left, 0)


SCENES = [
    ("la-ola", "La-Ola mit Bratwurst", "Sportheim der SG Kißlegg", TOUCHLINE, 6, wave),
    (
        "ballregen",
        "Spiel, Satz und Regenschirm",
        "Tennisclub Kißlegg",
        COURT,
        6,
        ball_rain,
    ),
]
