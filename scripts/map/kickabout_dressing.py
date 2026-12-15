"""Who else is at the Bolzplatz Am Sonnenbühl while two friends pass the ball.

All of it is fictional. Heads follow the story's ball: it leaves the right
foot at phase 0 and the left one at 0.5 (see `encounters.pass_ball`).
Offsets are native pixels about the story's anchor. Everything stands on the
OSM pitch, left of the crowns that cover its eastern end.
"""

import math

from dressing_props import ease, tuft
from keeper_dressing import ball, bottle, kit_bag
from market_dressing import bike
from neighbourhood_art import CORAL, GOLD, INK, LINEN, PINK, WOOD, person
from scene_dressing import Dressing, Part, metres

# Ground anchors of the companion cells.
CELLS = {"zaungast": (-3.0, -10.5), "pause": (-24.5, 7.0)}
EARTH = (188, 190, 130)
FUR, FUR_DARK = "#c9a36b", "#8a6238"


def ball_x(t):
    """Where the story's ball is between the players, from -7 to 7."""
    u = min(1, ((t * 2) % 1) / 0.68)
    return (1 if t % 1 < 0.5 else -1) * 7 * (1 - 2 * u)


def follow(t, reach=5.0):
    """-1 to 1: how far a head has turned after the ball."""
    return max(-1.0, min(1.0, ball_x(t) / reach))


def sitting_dog(p, x, y, look, wag, lift=0.0):
    """A mongrel on its haunches, 0.7 m to the ears, nose turned by `look`.

    `lift` raises it off the ground, in native pixels, for a hop.
    """
    p.ground(y)
    y -= lift
    p.line([(x - 0.55, y - 0.3), (x - 1.25, y - 0.5 - 0.45 * abs(wag))], FUR_DARK, 0.2)
    p.oval(x - 0.1, y - 0.55, 0.78, 0.58, FUR, 0.2)
    p.line([(x + 0.1, y - 0.6), (x + 0.22, y - 1.45)], FUR, 0.8, 0.4)
    for dx in (0.05, 0.5):
        p.line([(x + dx, y - 1.0), (x + dx, y - 0.08)], FUR_DARK, 0.2, 0.3)
        p.oval(x + dx + 0.05, y - 0.06, 0.2, 0.1, LINEN, 0.05)
    hx, hy = x + 0.25 + 0.3 * look, y - 1.75
    for side in (-1, 1):
        p.poly(
            [
                (hx + side * 0.2, hy - 0.3),
                (hx + side * 0.52, hy - 0.42),
                (hx + side * 0.45, hy + 0.12),
            ],
            FUR_DARK,
            0.62,
        )
    p.oval(hx, hy, 0.46, 0.42, FUR, 0.6)
    p.oval(hx + 0.36 * look, hy + 0.13, 0.3, 0.22, LINEN, 0.62)
    p.oval(hx + 0.6 * look, hy + 0.08, 0.1, 0.09, INK, 0.64)
    for side in (-1, 1):
        p.oval(hx + 0.2 * look + side * 0.17, hy - 0.1, 0.065, 0.07, INK, 0.64)


def onlookers(p, t):
    """A little sister on a spare ball and the dog: both watch every pass."""
    look = follow(t)
    side = 1 if look >= 0 else -1
    # She bounces once on the ball each time a pass is struck.
    kick = max(0.0, 1 - abs((t * 2 + 0.5) % 1 - 0.5) / 0.09)
    ball(p, -2.6, 0.0)
    girl = person(
        p,
        -2.9,
        0.35 - 0.25 * kick,
        4,
        size=0.68,
        seated=True,
        facing=side,
        airborne=0.25 * kick,
        lean=0.18 * look * side,
        hands=((-0.8, -2.6 - 1.4 * kick), (0.95, -2.6 - 1.6 * kick)),
    )
    p.oval(*girl(-0.6, -5.5), 0.3, 0.32, "#766257", 0.9)
    p.oval(*girl(-0.55, -5.9), 0.2, 0.15, PINK, 0.95)
    sitting_dog(p, 1.6, 0.3, look, math.sin(math.tau * 6 * t))
    # Her drink stands in the grass between them.
    bottle(p, -0.5, 0.75, "#c9562f")


def break_time(p, t):
    """Two friends wait for their turn beside a bicycle."""
    look = follow(t)
    bike(p, -4.6, -1.2, "#3f8f86")
    # One sits in the grass and drinks while the ball is on its way.
    kit_bag(p, 0.9, 1.1, "#6a4c7d", GOLD)
    sip = ease(t, 0.56, 0.66) - ease(t, 0.8, 0.9)
    hand = (1.0 - 0.35 * sip, -2.7 - 2.1 * sip)
    sitter = person(
        p,
        1.2,
        0.9,
        5,
        size=0.82,
        seated=True,
        lean=-0.2 * sip,
        gaze=-0.08 * sip,
        hands=((-0.9, -2.3), hand),
    )
    x, y = sitter(*hand)
    p.line([(x + 0.05, y - 0.1), (x + 0.3, y - 0.95)], "#2f7fa3", 0.42, 0.9)
    p.oval(x + 0.32, y - 1.0, 0.16, 0.12, LINEN, 0.95)
    # The other stands with a ball under the arm and follows each pass.
    cheer = max(0.0, 1 - abs(t - 0.5) / 0.07)
    stander = person(
        p,
        5.6,
        -0.6,
        2,
        size=0.84,
        turn=1 if look >= -0.2 else -1,
        lean=0.12 * look,
        hands=((-0.95, -3.0), (1.3 + 0.2 * cheer, -3.2 - 2.4 * cheer)),
    )
    x, y = stander(-1.05, -3.2)
    p.oval(x, y, 0.5, 0.5, "#354963", 0.9)
    p.oval(x, y, 0.44, 0.44, "#fffdf9", 0.92)
    p.oval(x - 0.08, y - 0.04, 0.13, 0.13, "#324961", 0.94)


def lying_bike(p, x, y, tone):
    """A child's bicycle dropped flat in the grass, 1.4 m long."""
    p.ground()
    for wx, wy in ((x - 1.6, y + 0.35), (x + 1.75, y - 0.4)):
        p.line(p.ring(wx, wy, 1.0, 0.5, 20) + [(wx + 1.0, wy)], INK, 0.17, 0.03)
        p.line([(wx - 0.9, wy), (wx + 0.9, wy)], "#b3b0a1", 0.06, 0.03)
    p.line(
        [
            (x - 1.6, y + 0.35),
            (x - 0.3, y - 0.55),
            (x + 1.2, y - 0.75),
            (x + 0.1, y + 0.3),
        ],
        tone,
        0.22,
        0.04,
    )
    p.line([(x + 0.1, y + 0.3), (x - 1.6, y + 0.35)], tone, 0.22, 0.04)
    p.line([(x + 1.75, y - 0.4), (x + 1.2, y - 0.75), (x + 1.0, y - 1.5)], INK, 0.16)
    p.line([(x + 0.5, y - 1.55), (x + 1.5, y - 1.4)], INK, 0.2, 0.05)
    p.line([(x - 0.7, y - 0.85), (x - 0.05, y - 0.75)], WOOD, 0.3, 0.05)


def bolzplatz(p):
    """Bare patches where feet plant, dropped bikes and school bags."""
    p.ground()
    for side in (-1, 1):
        p.wash(p.ring(side * 8.3, side * 1.6, 2.6, 1.15), (*EARTH, 170), 0.45)
    p.wash([(-6.5, -1.9), (6.5, 0.7), (6.5, 2.0), (-6.5, -0.6)], (*EARTH, 80), 0.7)
    for i, (x, y) in enumerate(
        ((-30, -8), (-14, -15.5), (9, -14), (-33, 12), (-12, 15), (4, 13), (-20, 1))
    ):
        tuft(p, x, y, (LINEN, GOLD, LINEN)[i % 3])
    lying_bike(p, -19.5, -10.5, CORAL)
    lying_bike(p, -25.0, -8.0, "#4d79b3")
    kit_bag(p, -13.5, -8.8, "#2f6f62")
    p.ground(-7.4)
    # A school satchel with its flap open, 0.4 m tall.
    x, y = -15.6, -7.4
    p.poly(
        [(x - 0.6, y), (x - 0.55, y - 1.2), (x + 0.55, y - 1.25), (x + 0.6, y)],
        "#d1663f",
        0.2,
    )
    p.line([(x - 0.5, y - 0.75), (x + 0.5, y - 0.8)], GOLD, 0.16, 0.22)
    p.oval(x, y - 0.4, 0.14, 0.12, LINEN, 0.23)


ACTS = {"zaungast": onlookers, "pause": break_time}
DRESSING = {
    "doppelpass": Dressing(
        area=(-38, -20, 54, 38),
        ground=bolzplatz,
        parts=tuple(
            Part(name, metres(*CELLS[name]), act) for name, act in ACTS.items()
        ),
    )
}
