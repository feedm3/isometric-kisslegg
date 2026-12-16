"""The Dolomiti corner by the tree and the separate bar outside the Linde."""

import math

from dressing_props import ease
from market_dressing import pigeon
from neighbourhood_art import CORAL, GOLD, INK, LEAF, LINEN, MINT, PINK, WOOD, person
from scene_dressing import Dressing, Part, metres
from village_scenes import SILK, STRAWBERRY, bistro_chair

# Ground anchors of the companion cells.
CELLS = {"tisch": (-17, 39), "tauben": (-14, 14)}
DAB = 0.29  # the scoop is on the nose
SPILL = (-14.5, 13.4)  # where an earlier scoop fell
WAFER = "#ca8148"
TERRACOTTA = "#b8694a"
MELT = "#f3a9bd"


def window(t, rise, top, fall, end):
    return ease(t, rise, top) - ease(t, fall, end)


AMBER, FOAM = "#df8923", "#fffbee"


def drink(p, x, y, beer):
    """Beer with a white head or a red spritz with a slice of orange."""
    p.poly(
        [(x - 0.35, y - 0.9), (x + 0.35, y - 0.9), (x + 0.26, y), (x - 0.26, y)],
        AMBER if beer else CORAL,
        1.3,
    )
    p.line([(x - 0.18, y - 0.75), (x - 0.15, y - 0.1)], "#f7ca79", 0.1, 1.34)
    if beer:
        p.line(
            [
                (x + 0.29, y - 0.24),
                (x + 0.53, y - 0.35),
                (x + 0.49, y - 0.68),
                (x + 0.29, y - 0.69),
            ],
            GOLD,
            0.11,
            1.36,
        )
        p.oval(x, y - 0.88, 0.37, 0.15, FOAM, 1.4)
    else:
        p.line([(x, y - 0.68), (x + 0.22, y - 1.42)], LINEN, 0.09, 1.4)
        p.oval(x - 0.31, y - 0.9, 0.24, 0.22, GOLD, 1.4)


def second_table(p, t):
    """Two guests meet their glasses over a dark round table at the Linde."""
    toast = window(t, 0.22, 0.46, 0.56, 0.81)
    for side in (-1, 1):
        bistro_chair(p, side * 2.52, 0, -side)
    p.ground(0)
    p.oval(0, 0, 0.91, 0.32, INK)
    p.line([(0, 0), (0, -2.36)], INK, 0.29)
    p.oval(0, -2.33, 2.1, 0.88, INK, 0.77)
    p.oval(0, -2.53, 2.1, 0.89, "#915232", 0.82)
    p.oval(0, -2.22, 0.55, 0.21, LINEN, 0.84)
    p.oval(0, -2.27, 0.45, 0.15, LEAF, 0.88)
    for side in (-1, 1):
        hand = (1.34 + 0.67 * toast, -3.95 - 1.44 * toast)
        pose = person(
            p,
            side * 2.52,
            0,
            3 if side < 0 else 4,
            seated=True,
            facing=-side,
            lean=-side * 0.16 * toast,
            hands=((-0.41, -3.16), hand),
        )
        x, y = pose(*hand)
        drink(p, x, y + 0.21, side < 0)


def pigeons(p, t):
    """Two pigeons peck at a dropped cone. One flutters back at the squeal."""
    start = window(t, DAB + 0.04, DAB + 0.1, 0.52, 0.66)
    flap = start * abs(math.sin(math.tau * 10 * t))
    peck = max(0.0, math.sin(math.tau * 7 * t)) ** 2
    pigeon(p, -1.6, -0.3, peck * (1 - start), 1)
    x, y = 2.0 + 1.3 * start, 0.4 - 0.7 * start
    lift = 1.1 * math.sin(math.pi * start) if start < 1 else 0
    bird = p.moved(0, -lift)
    p.ground(y)
    if flap > 0.1:
        for side in (-1, 1):
            bird.poly(
                [
                    (x - 0.2, y - 0.55),
                    (x + side * 0.2 - 0.4, y - 1.3 - 0.5 * flap),
                    (x + 0.3, y - 0.6),
                ],
                "#aab3bc",
                0.3,
            )
    lone = max(0.0, math.sin(math.tau * (7 * t + 0.4))) ** 2
    pigeon(bird, x, y, lone * (1 - start), -1)


def tub(p, x, y, bloom):
    """A terracotta tub of summer flowers, 0.5 m across."""
    p.ground(y)
    p.poly(
        [(x - 0.95, y - 1.2), (x + 0.95, y - 1.2), (x + 0.75, y), (x - 0.75, y)],
        TERRACOTTA,
        0.3,
    )
    p.line([(x - 1.0, y - 1.2), (x + 1.0, y - 1.2)], "#cf8463", 0.26, 0.4)
    for i in range(7):
        a = i * 0.9
        bx, by = x - 0.8 + 0.27 * i, y - 1.75 - 0.35 * abs(math.sin(a))
        p.line(
            [(x - 0.5 + 0.17 * i, y - 1.25), (bx, by)],
            LEAF if i % 2 else MINT,
            0.3,
            0.5,
        )
        p.oval(bx, by - 0.1, 0.26, 0.22, bloom[i % len(bloom)], 0.6)


def menu_board(p, x, y):
    """An A-board with a chalked cone, 1 m tall."""
    p.ground(y)
    p.line([(x + 0.95, y - 0.35), (x + 0.6, y - 2.95)], WOOD, 0.2, 0.5)
    p.poly(
        [(x - 1.05, y), (x - 0.75, y - 3.0), (x + 0.7, y - 3.0), (x + 0.95, y)],
        WOOD,
        0.5,
    )
    p.poly(
        [
            (x - 0.82, y - 0.3),
            (x - 0.6, y - 2.8),
            (x + 0.55, y - 2.8),
            (x + 0.72, y - 0.3),
        ],
        "#34423f",
        0.52,
    )
    p.poly([(x - 0.28, y - 1.75), (x + 0.28, y - 1.75), (x, y - 0.95)], WAFER, 0.53)
    p.oval(x, y - 1.95, 0.32, 0.28, STRAWBERRY, 0.54)
    p.oval(x, y - 2.35, 0.25, 0.22, "#f8db8c", 0.55)
    for dy in (-0.75, -0.5):
        p.line([(x - 0.45, y + dy), (x + 0.42, y + dy)], SILK, 0.09, 0.53)


TERRACE = [(-5, 0), (1, -3), (6, -1), (2, 2), (-4, 2)]


def forecourt(p):
    """What stands on the paving, and the scoop that did not make it."""
    p.ground()
    p.poly(TERRACE, "#c8bcaa", 0.01)
    x, y = SPILL
    # A melted puddle with a trickle towards the kerb.
    p.oval(x, y, 1.35, 0.55, MELT, 0.03)
    p.line(
        [(x - 0.9, y + 0.2), (x - 2.2, y + 0.9), (x - 3.1, y + 1.0)], MELT, 0.24, 0.03
    )
    p.oval(x + 0.15, y - 0.1, 0.5, 0.3, STRAWBERRY, 0.04)
    p.oval(x + 0.05, y - 0.2, 0.2, 0.1, "#ffabbf", 0.05)
    p.poly([(x + 0.5, y - 0.1), (x + 1.7, y + 0.25), (x + 0.6, y + 0.35)], WAFER, 0.05)
    for dx, dy in ((2.1, 0.7), (2.6, 0.2), (1.2, 0.9), (3.3, 0.9)):
        p.oval(x + dx, y + dy, 0.1, 0.06, "#e3b77c", 0.03)
    menu_board(p, -9, 6)
    tub(p, -22, 42, (PINK, CORAL, GOLD))
    tub(p, -11, 37, (CORAL, LINEN, PINK))


ACTS = {"tisch": second_table, "tauben": pigeons}
DRESSING = {
    "eisnase": Dressing(
        area=(-25, -6, 34, 52),
        ground=forecourt,
        parts=tuple(
            Part(name, metres(*CELLS[name]), act) for name, act in ACTS.items()
        ),
    )
}
