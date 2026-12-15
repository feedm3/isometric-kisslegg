"""Shooting practice around the training goal at the Rötenbacher Straße pitch.

The squad is as fictional as the save. Everyone follows the story's clock:
the shot leaves the foot at pose 9 and the keeper has the ball at pose 17 of
48 (see `town_scenes.keeper`). Offsets are native pixels about the anchor of
`town_scenes.PITCH`. The goal stands in the middle of the surveyed pitch, 16 m
from the nearest touchline, so there are no corner flags to dress.
"""

import math

from dressing_props import ease
from neighbourhood_art import BLUE, CORAL, GOLD, HONEY, INK, LINEN, WOOD, person
from scene_dressing import Dressing, Part, metres

SHOT, SAVE = 9 / 48, 17 / 48
# Ground anchors of the companion cells.
CELLS = {"bank": (-17.0, -9.5), "reihe": (-25.0, 10.5)}
BIB = "#f58b57"  # the practice bib that hangs in the goal
BALL, PATCH = "#fffdf9", "#324961"
EARTH = (184, 176, 122)
SEAT = 1.35  # the bench board, 0.45 m above the grass


def window(t, rise, top, fall, end):
    """0 to 1 between `rise` and `top`, back to 0 between `fall` and `end`."""
    return ease(t, rise, top) - ease(t, fall, end)


def ball(p, x, y, lift=0.0, spin=0.0):
    """The story's football, 0.24 m across, resting on native row y."""
    p.ground(y)
    y -= 0.46 + lift
    z = 0.17 + lift / 3
    p.oval(x, y, 0.5, 0.5, "#354963", z)
    p.oval(x, y, 0.44, 0.44, BALL, z + 0.02)
    for i in range(3):
        a = spin + i * math.tau / 3
        p.oval(
            x + 0.28 * math.sin(a), y + 0.28 * math.cos(a), 0.11, 0.11, PATCH, z + 0.04
        )


def bottle(p, x, y, tone="#1f728e"):
    """The keeper's drinking bottle, 0.3 m tall."""
    p.ground(y)
    p.line([(x, y), (x, y - 0.88)], tone, 0.47, 0.16)
    p.oval(x, y - 0.88, 0.22, 0.11, LINEN, 0.27)
    p.oval(x, y - 1.03, 0.095, 0.1, INK, 0.33)


def kit_bag(p, x, y, tone, stripe=LINEN):
    """A sports bag, 0.65 m long and 0.3 m tall, with its strap on the grass."""
    p.ground(y)
    p.poly(
        [
            (x - 1.25, y),
            (x - 1.1, y - 0.85),
            (x + 1.1, y - 0.95),
            (x + 1.25, y - 0.05),
        ],
        tone,
        0.2,
    )
    p.line([(x - 1.0, y - 0.9), (x + 1.0, y - 1.0)], INK, 0.12, 0.3)
    p.line([(x - 0.2, y - 0.2), (x - 0.15, y - 0.8)], stripe, 0.22, 0.22)
    p.line([(x - 0.7, y - 0.95), (x - 0.2, y - 1.35), (x + 0.5, y - 1.0)], INK, 0.1)


def bib(p, pose, size, tone=BIB):
    """A practice bib over the shirt of a `person`."""
    p.poly(
        [pose(-0.42, -4.6), pose(0.48, -4.45), pose(0.57, -3.05), pose(-0.33, -3.02)],
        tone,
        1.03 * size,
    )
    p.line([pose(-0.1, -4.5), pose(0.2, -4.2), pose(0.44, -4.42)], LINEN, 0.12 * size)


def bench(p, x0, x1, y):
    """A folding bench, 2.2 m long: two trestles under one board."""
    for x in (x0 + 0.9, x1 - 0.9):
        p.ground(y)
        p.line([(x - 0.35, y), (x, y - SEAT), (x + 0.5, y - 0.5)], INK, 0.16, 0.3)
    p.ground(y, rise=SEAT)
    p.poly(
        [
            (x0, y - SEAT),
            (x1, y - SEAT),
            (x1 + 0.55, y - SEAT - 0.55),
            (x0 + 0.55, y - SEAT - 0.55),
        ],
        HONEY,
        0.45,
    )
    p.line([(x0, y - SEAT + 0.1), (x1, y - SEAT + 0.1)], WOOD, 0.2, 0.44)


def substitutes(p, t):
    """Two substitutes on the bench and the coach beside it.

    The left one throws both arms up when the keeper holds the ball, the
    right one claps and the coach lowers his clipboard for a raised fist.
    """
    held = window(t, SAVE, SAVE + 0.07, 0.62, 0.74)
    flight = window(t, SHOT, SAVE, SAVE + 0.02, SAVE + 0.1)
    kit_bag(p, -9.6, -1.4, "#35576d")
    bench(p, -8.0, 0.4, 0)
    bounce = held * abs(math.sin(math.tau * 5 * t)) * 0.3
    left = person(
        p,
        -6.0,
        0.2 - bounce,
        3,
        size=0.84,
        seated=True,
        lean=-0.3 * held,
        gaze=-0.12 * flight,
        airborne=bounce,
        hands=(
            (-0.7 - 0.75 * held, -2.75 - 3.4 * held),
            (0.95 + 0.6 * held, -2.7 - 3.6 * held),
        ),
    )
    bib(p, left, 0.84)
    clap = held * math.sin(math.tau * 6 * t)
    right = person(
        p,
        -2.4,
        0.2,
        4,
        size=0.86,
        seated=True,
        lean=0.35 - 0.3 * held,
        gaze=-0.12 * flight,
        hands=(
            (0.75 + 0.3 * held - 0.28 * clap, -2.6 - 1.25 * held),
            (1.25 + 0.3 * held + 0.28 * clap, -2.7 - 1.25 * held),
        ),
    )
    bib(p, right, 0.86)
    bottle(p, 1.6, 0.3)
    bottle(p, 2.3, 0.7, "#c9562f")
    # The coach: a whistle on a cord, a clipboard and a cap.
    fist = window(t, SAVE + 0.02, SAVE + 0.1, 0.6, 0.72)
    coach = person(
        p,
        6.2,
        0.2,
        5,
        hat=True,
        lean=0.18 * flight - 0.1 * fist,
        gaze=-0.14 * flight,
        hands=((-0.35, -3.05 + 0.7 * fist), (1.25 + 0.2 * fist, -2.6 - 3.1 * fist)),
    )
    x, y = coach(-0.35, -3.05 + 0.7 * fist)
    p.poly(
        [
            (x - 0.5, y - 0.85),
            (x + 0.45, y - 0.7),
            (x + 0.4, y + 0.45),
            (x - 0.55, y + 0.3),
        ],
        WOOD,
        1.0,
    )
    p.poly(
        [
            (x - 0.38, y - 0.62),
            (x + 0.33, y - 0.5),
            (x + 0.3, y + 0.3),
            (x - 0.42, y + 0.18),
        ],
        LINEN,
        1.01,
    )
    p.line([coach(-0.1, -4.4), coach(0.25, -3.75), coach(0.5, -4.4)], INK, 0.09, 1.2)
    p.oval(*coach(0.25, -3.72), 0.14, 0.12, GOLD, 1.21)


def keepy_uppy(t, count=5):
    """Height of a ball that is tapped `count` times in the loop, 0 to 1."""
    u = (t * count) % 1
    return 4 * u * (1 - u)


def queue(p, t):
    """Three team-mates wait for their turn behind the shooter.

    The next in line has a ball under his foot and clutches his head at the
    save. The second lets his shoulders drop. The youngest keeps the ball
    in the air and sees none of it.
    """
    held = window(t, SAVE + 0.01, SAVE + 0.09, 0.6, 0.72)
    flight = window(t, SHOT, SAVE, SAVE + 0.02, SAVE + 0.1)
    # The youngest stands furthest back.
    up = keepy_uppy(t)
    knee = max(0.0, 1 - 4 * min((t * 5) % 1, 1 - (t * 5) % 1))
    small = person(
        p,
        -4.6,
        -1.9,
        1,
        size=0.74,
        step=0.5 * knee,
        lean=-0.12 * knee,
        gaze=0.1 - 0.16 * up,
        hands=((-1.15, -3.3 - 0.3 * up), (1.3, -3.2 - 0.3 * up)),
    )
    x, y = small(0.95, 0)
    ball(p, x, y, lift=1.0 + 2.2 * up, spin=math.tau * 3 * t)
    second = person(
        p,
        -0.6,
        0.4,
        2,
        size=0.86,
        lean=0.2 * flight + 0.38 * held,
        gaze=-0.12 * flight + 0.16 * held,
        hands=((-0.95, -2.6 + 0.3 * held), (0.75, -3.1 + 0.7 * held)),
    )
    bib(p, second, 0.86)
    x, y = second(0.95, -3.0 + 0.7 * held)
    p.oval(x, y, 0.5, 0.5, "#354963", 0.9)
    p.oval(x, y, 0.44, 0.44, BALL, 0.92)
    p.oval(x + 0.1, y - 0.05, 0.13, 0.13, PATCH, 0.94)
    first = person(
        p,
        3.6,
        -0.9,
        3,
        size=0.84,
        step=0.55,
        lean=0.16 * flight - 0.42 * held,
        gaze=-0.16 * flight - 0.1 * held,
        hands=(
            (-1.1 + 0.75 * held, -3.2 - 2.75 * held),
            (1.25 - 0.6 * held, -3.25 - 2.7 * held),
        ),
    )
    x, y = first(0.72, 0)
    ball(p, x, y + 0.25)


def training(p):
    """Worn grass, marker discs, stray balls and the squad's kit."""
    p.ground()
    # Bare earth in the goal mouth, along the line between the posts.
    p.wash(
        [(1.6, -0.8), (13.0, 2.1), (11.6, 4.4), (5.2, 4.0), (0.9, 1.4)],
        (*EARTH, 128),
        0.6,
    )
    p.wash([(4.8, 0.8), (10.8, 2.3), (9.8, 3.5), (5.6, 3.1)], (*EARTH, 191), 0.35)
    # The spot the ball is struck from and the two steps of the run-up.
    p.wash(p.ring(-8.5, 5.5, 1.7, 0.8), (*EARTH, 170), 0.3)
    p.wash([(-14.0, 6.9), (-9.8, 5.6), (-9.3, 6.4), (-13.4, 7.8)], (*EARTH, 100), 0.4)
    # Flat marker discs: the waiting line and a slalom back to it.
    for i, (x, y) in enumerate(
        ((-19.5, 11.6), (-23.4, 12.6), (-27.3, 13.6), (-31.2, 14.6))
    ):
        tone = (GOLD, CORAL)[i % 2]
        p.oval(x, y, 0.46, 0.22, tone, 0.03)
        p.oval(x, y - 0.06, 0.2, 0.09, "#fff3c4", 0.04)
    # Shots that missed lie behind the goal.
    for x, y, spin in ((19.5, -6.2, 0.4), (24.0, -3.4, 2.1), (16.8, 7.6, 1.2)):
        ball(p, x, y, spin=spin)
    # The ball sack, half empty, and the squad's jackets.
    p.ground(13.0)
    x, y = -13.5, 13.0
    p.poly(
        [(x - 1.7, y), (x - 1.2, y - 1.3), (x + 0.9, y - 1.5), (x + 1.8, y - 0.1)],
        "#3f5b4a",
        0.25,
    )
    for dx, dy in ((-0.7, -0.75), (0.35, -0.85), (1.0, -0.35)):
        p.oval(x + dx, y + dy, 0.42, 0.4, BALL, 0.26)
        p.oval(x + dx + 0.08, y + dy, 0.13, 0.13, PATCH, 0.27)
    for i in range(5):
        p.line(
            [(x - 1.5 + 0.7 * i, y - 0.05), (x - 0.9 + 0.5 * i, y - 1.35)],
            "#9db38f",
            0.07,
            0.28,
        )
    p.line([(x + 1.7, y - 0.2), (x + 2.7, y + 0.3), (x + 2.2, y + 0.7)], LINEN, 0.1)
    kit_bag(p, -9.5, 14.2, "#8c3b3b")
    p.ground()
    # Two tracksuit tops dropped on the grass.
    p.oval(-5.6, 13.4, 1.25, 0.6, BLUE, 0.04)
    p.line([(-6.5, 13.2), (-7.4, 12.6)], BLUE, 0.5, 0.04)
    p.line([(-6.1, 13.3), (-5.0, 13.6)], LINEN, 0.12, 0.05)
    p.oval(-3.7, 13.0, 1.0, 0.5, "#a74344", 0.05)
    p.line([(-3.0, 12.9), (-2.2, 13.5)], "#a74344", 0.45, 0.05)


ACTS = {"bank": substitutes, "reihe": queue}
DRESSING = {
    "glanzparade": Dressing(
        area=(-36, -16, 66, 34),
        ground=training,
        parts=tuple(
            Part(name, metres(*CELLS[name]), act) for name, act in ACTS.items()
        ),
    )
}
