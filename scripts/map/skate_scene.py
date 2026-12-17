"""One helmeted terrier, two tricks on the flat of the Gebrazhofer Straße park."""

import math

from dressing_props import ease
from neighbourhood_art import GOLD, INK, LINEN, person
from sun import RISE

RAIL = 0.44 * RISE
STEEL = "#566777"
HELMET = "#ff7629"
DECK = "#157e91"
PAWS = "#fff4d8"
RIM = "#ffcf42"


def rail(p):
    for x in (-3.82, 3.82):
        p.ground(0)
        p.line([(x - 0.39, 0.43), (x + 0.39, -0.43)], STEEL, 0.26)
        p.line([(x, 0), (x, -RAIL)], INK, 0.25)
        p.line([(x - 0.07, 0), (x - 0.07, -RAIL)], "#a9b5b6", 0.10)
    p.ground(0, rise=RAIL)
    p.line([(-4.52, -RAIL), (4.52, -RAIL)], STEEL, 0.3, 0.44)
    p.line([(-4.52, -RAIL - 0.1), (4.52, -RAIL - 0.1)], "#e2e8de", 0.1, 0.45)


def skater(p, facing, cheer):
    # The onlooker nearly drops his board as the dog shows him how it's done.
    wrist = (-1.25, -2.35 - 0.68 * cheer)
    cap = person(
        p,
        0,
        -4.7,
        3,
        size=0.93,
        lean=0.36 * facing,
        turn=facing,
        gaze=0.09,
        step=0.32,
        hands=(wrist, (1.24 + 0.46 * cheer, -2.73 - 3.37 * cheer)),
    )
    x, y = cap(*wrist)
    span = 0.46 * cheer
    for width, colour in ((0.87, "#752d41"), (0.65, "#f34b68")):
        p.line([(x + span, y + 0.94), (x - span, y - 0.94)], colour, width)
        for side in (-1, 1):
            p.oval(x + span * side, y + 0.94 * side, width / 2, width / 2, colour)
    for side in (-1, 1):
        cx = x + span * 0.79 * side
        cy = y + side * 0.71
        p.line([(cx - 0.31, cy), (cx + 0.31, cy)], INK, 0.19)
        for edge in (-1, 1):
            p.oval(cx + edge * 0.36, cy, 0.14, 0.19, LINEN)
    p.oval(x + 0.24, y, 0.19, 0.18, "#ae7757")
    # Backwards cap, bouncing clear of his hair on each trick.
    a, b = cap(0, -5.88)
    b -= 0.84 * cheer
    p.oval(a, b, 0.68, 0.43, "#246f73", 1.82)
    p.line([(a - 0.58, b + 0.25), (a + 1.0, b + 0.16)], "#184953", 0.19, 1.79)
    p.oval(a, b - 0.47, 0.12, 0.09, GOLD, 1.94)


def board(p, facing, flip, ground, lift):
    """Roll around the long axis. On the rail the trucks carry the deck."""
    p.ground(ground)
    y = ground - lift - 0.37
    span = 0.33 + 0.67 * abs(facing)
    angle = math.tau * flip
    upright = math.cos(angle)
    depth = 0.22 * upright + 0.36 * math.sin(angle)
    for side in (-1, 1):
        x = side * 1.06 * span
        p.line([(x, y), (x, y + 0.19 * upright)], INK, 0.17)
        p.oval(x, y + 0.20 * upright, 0.18, 0.18, RIM, 0.07 + lift / RISE)
        p.oval(x, y + 0.20 * upright, 0.075, 0.075, INK)
    for dy, width, colour in (
        (0.07, 0.19, INK),
        (0, 0.1 + abs(depth), DECK if upright > 0 else "#f4495a"),
    ):
        p.line(
            [
                (a * span, y + dy + b * upright)
                for a, b in ((-1.63, -0.17), (-1.26, 0), (1.26, 0), (1.63, -0.17))
            ],
            colour,
            width,
            0.12 + lift / RISE,
        )
    if upright < 0:
        p.line([(-0.49, y), (0.49, y)], LINEN, 0.14)
    return y


def terrier(p, facing, ground, feet, tuck, phase):
    # Tuck all four paws during the flip. The ears and tongue trail behind.
    wag = math.sin(math.tau * phase * 7)
    body = feet - 0.78 + 0.18 * tuck
    z = (ground - body) / RISE
    for end in (-1, 1):
        for side in (-1, 1):
            x = end * (0.31 + 0.34 * abs(facing)) + side * 0.17
            toe = x - 0.21 * facing * tuck, feet - 0.09 - side * 0.035
            p.line([(x, body), toe], "#87422a", 0.25, z - 0.1)
            p.oval(*toe, 0.19, 0.11, PAWS, z - 0.18)
    tail = -1.32 * facing, body - 0.81 + 0.25 * wag
    p.line(
        [(-0.78 * facing, body), (-1.29 * facing, body - 0.17), tail],
        "#ae5027",
        0.27,
        z,
    )
    p.oval(*tail, 0.14, 0.21, PAWS, z + 0.19)
    p.oval(0, body, 0.56 + 0.48 * abs(facing), 0.51, "#ba5f29", z)
    p.oval(0.61 * facing, body, 0.36, 0.43, PAWS, z)
    x, y = 0.82 * facing, body - 0.56
    p.line(
        [
            (x, body - 0.1),
            (0.18 * facing, body - 0.6),
            (-0.86 * facing, body - 0.56 + 0.21 * wag),
        ],
        "#e33f4a",
        0.22,
        z + 0.13,
    )
    p.oval(x, y, 0.63, 0.61, "#c47237", z + 0.21)
    for side in (-1, 1):
        p.oval(
            x + 0.59 * side - 0.2 * facing,
            y + 0.08 * wag,
            0.23,
            0.38,
            "#71372a",
            z + 0.20,
        )
        p.oval(x + 0.24 * side + 0.17 * facing, y - 0.04, 0.085, 0.12, INK, z + 0.25)
    nose = x + 0.49 * facing
    p.oval(
        nose - 0.13 * facing, y + 0.50, 0.12, 0.25 + 0.055 * wag, "#ff6c7d", z + 0.07
    )
    p.oval(nose - 0.13 * facing, y + 0.23, 0.41, 0.22, PAWS, z + 0.13)
    p.oval(nose, y + 0.13, 0.17, 0.13, INK, z + 0.2)
    p.oval(x, y - 0.54, 0.74, 0.46, HELMET, z + 0.38)
    p.line([(x - 0.74, y - 0.22), (x + 0.74, y - 0.22)], INK, 0.13, z + 0.29)
    p.oval(x - 0.26, y - 0.68, 0.24, 0.09, LINEN, z + 0.40)


def skate(p, phase):
    t = phase * 48
    angle = math.tau * phase
    x = -11.4 * math.cos(angle)
    facing = max(-1, min(1, math.sin(angle) * 2.5))
    # A shallow oval, approaching the rail from behind and returning in front.
    ground = 2.95 * (ease(t, 18, 29) - ease(t, 42, 52) + 1 - ease(t, -6, 4))
    cheer = ease(t, 8, 12) - ease(t, 13, 18) + ease(t, 32, 36) - ease(t, 37, 42)
    skater(p, x / 11.4, cheer)
    rail(p)

    # Ollie up, grind for five poses, then hop off the far end.
    up = min(1, max(0, (t - 4) / 6))
    down = min(1, max(0, (t - 14) / 6))
    grind = up - down
    lift = (RAIL - 0.04) * grind + 4 * (1.13 * up * (1 - up) + 0.91 * down * (1 - down))
    if 10 <= t <= 14:
        # A few warm flecks from the rear axle, not a second shadow.
        p.ground()
        for i in range(3):
            spark = (t / 3 + i / 3) % 1
            a = x - 1.1 - 1.8 * spark
            b = -RAIL - 0.86 * 4 * spark * (1 - spark)
            p.line([(a, b), (a - 0.38, b - 0.17)], GOLD, 0.15)

    # The board turns a full revolution between the launch and the catch.
    flip = min(1, max(0, (t - 32) / 8))
    air = 4 * flip * (1 - flip)
    local = p.moved(x, 0)
    deck = board(local, facing, flip, ground, lift + 1.27 * air)
    terrier(local, facing, ground, deck - 1.34 * air, air, phase)


SCENE = (
    "skatepark",
    "Sitz, Platz, Kickflip!",
    "Skatepark an der Gebrazhofer Straße",
    (798, -100),
    6,
    skate,
)
