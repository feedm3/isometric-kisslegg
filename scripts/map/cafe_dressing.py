"""The rest of the ice-cream terrace in the pedestrian zone.

Guest, waitress, dog and pigeons are fictional. They follow the story's
clock: the scoop meets the nose at phase 0.29 (see `village_scenes.ice_cream`).
Offsets are native pixels about the anchor of `village_scenes.ICE`. Everything
stands on the paved forecourt between Dr.-Franz-Reich-Straße and the house.
"""

import math

from dressing_props import ease
from kickabout_dressing import sitting_dog
from market_dressing import pigeon
from neighbourhood_art import CORAL, GOLD, LEAF, LINEN, MINT, PINK, WOOD, person
from scene_dressing import Dressing, Part, metres
from village_scenes import SILK, STRAWBERRY, terrace

# Ground anchors of the companion cells.
CELLS = {"tisch": (1.0, 16.5), "tauben": (-3.0, 5.0)}
DAB = 0.29  # the scoop is on the nose
SPILL = (-3.5, 4.2)  # where an earlier scoop fell
WAFER = "#ca8148"
TERRACOTTA = "#b8694a"
MELT = "#f3a9bd"


def window(t, rise, top, fall, end):
    return ease(t, rise, top) - ease(t, fall, end)


def sundae(p, x, y, z=1.2):
    """A sundae glass with one scoop and a wafer, standing on (x, y)."""
    p.poly([(x - 0.3, y - 0.75), (x + 0.3, y - 0.75), (x + 0.08, y)], SILK, z)
    p.line([(x - 0.22, y), (x + 0.22, y)], SILK, 0.1, z)
    p.oval(x, y - 0.95, 0.34, 0.3, STRAWBERRY, z + 0.02)
    p.line([(x + 0.15, y - 1.0), (x + 0.45, y - 1.5)], WAFER, 0.13, z + 0.03)


def second_table(p, t):
    """A guest with his paper, the waitress with a sundae and a hopeful dog.

    The guest lowers the paper and laughs at the pink nose. The waitress
    looks over her shoulder and her tray dips. The dog sees its chance.
    """
    seen = window(t, DAB + 0.03, DAB + 0.1, 0.66, 0.8)
    dip = window(t, DAB + 0.05, DAB + 0.13, 0.5, 0.6)
    terrace(p.moved(-2.84, 0.85))
    shake = seen * math.sin(math.tau * 6 * t)
    paper = (1.25 - 0.1 * seen, -3.55 + 1.0 * seen)
    guest = person(
        p,
        3.04,
        0.1,
        5,
        seated=True,
        facing=-1,
        lean=0.32 * seen + 0.05 * shake,
        gaze=-0.06 * seen,
        hands=((-0.75, -3.2 + 0.9 * seen), paper),
    )
    x, y = guest(*paper)
    p.poly(
        [
            (x - 0.95, y - 1.0),
            (x + 0.3, y - 0.85),
            (x + 0.4, y + 0.55),
            (x - 0.9, y + 0.4),
        ],
        "#efe9d8",
        1.15,
    )
    for dy in (-0.55, -0.2, 0.15):
        p.line([(x - 0.7, y + dy), (x + 0.15, y + dy + 0.1)], "#a9a595", 0.09, 1.16)
    # The waitress in a long apron carries the next sundae on a tray.
    tray = (1.3, -3.55 + 0.55 * dip)
    waitress = person(
        p,
        -6.3,
        0.7,
        3,
        size=0.97,
        turn=-1 if DAB + 0.04 < t < 0.6 else 1,
        lean=0.08,
        hands=((-0.9, -2.7), tray),
    )
    p.poly(
        [
            waitress(-0.5, -3.5),
            waitress(0.62, -3.45),
            waitress(0.85, -1.0),
            waitress(-0.7, -1.0),
        ],
        "#2f3a3d",
        0.6,
    )
    p.line([waitress(-0.5, -3.5), waitress(0.62, -3.45)], LINEN, 0.14, 0.9)
    x, y = waitress(*tray)
    p.poly(
        [
            (x - 0.7, y - 0.12 - 0.3 * dip),
            (x + 1.15, y + 0.05 + 0.35 * dip),
            (x + 1.0, y + 0.3 + 0.35 * dip),
            (x - 0.8, y + 0.12 - 0.3 * dip),
        ],
        "#9aa3a3",
        1.1,
    )
    sundae(p, x + 0.2 + 0.55 * dip, y - 0.02 + 0.12 * dip)
    # The dog sits before the table and hops for the tray when it dips.
    hop = (
        max(0.0, math.sin(math.pi * (t - DAB - 0.07) / 0.14))
        if 0 < t - DAB - 0.07 < 0.14
        else 0
    )
    lick = window(t, 0.7, 0.76, 0.86, 0.92)
    sitting_dog(
        p, -1.9, 2.5, -1, math.sin(math.tau * (9 + 6 * dip) * t), lift=1.2 * hop
    )
    if lick > 0.5:
        p.oval(-2.42, 2.5 - 1.5, 0.12, 0.16, "#e58a8f", 0.66)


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


def forecourt(p):
    """What stands on the paving, and the scoop that did not make it."""
    p.ground()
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
    # A paper napkin has blown under the second table.
    p.poly([(3.2, 19.4), (4.1, 19.2), (4.3, 19.8), (3.5, 20.0)], SILK, 0.03)
    menu_board(p, -7.6, 20.6)
    tub(p, -7.0, 10.2, (PINK, CORAL, GOLD))
    tub(p, 5.9, 3.7, (CORAL, LINEN, PINK))


ACTS = {"tisch": second_table, "tauben": pigeons}
DRESSING = {
    "eisnase": Dressing(
        area=(-11, 0, 20, 24),
        ground=forecourt,
        parts=tuple(
            Part(name, metres(*CELLS[name]), act) for name, act in ACTS.items()
        ),
    )
}
