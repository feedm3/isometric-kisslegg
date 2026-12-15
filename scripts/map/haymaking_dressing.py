"""Haymaking at Wallmusried around the tabby on the rolling bale.

The tractor, the swaths and the two spectators are as fictional as the
cat's balancing act. They follow the story's clock: see `moor_scenes.tabby`.
"""

import math

from farm_props import dog, pulse, round_baler, tractor, windrow
from moor_scenes import bale
from neighbourhood_art import INK, person
from scene_dressing import Dressing, Part, metres

# The rows follow the bale's own track, which drops 0.12 native pixels per
# pixel to the right. Where each passes the story's column: the row behind
# is half baled, the bale's own is cleared and the near one still waits.
SLOPE = 0.12
BEHIND, OWN, NEAR = -10.5, 0.4, 10.5
RUT = (140, 150, 96)


def row(x, y):
    """A point of the row that passes `y` at the story's column."""
    return x, y + SLOPE * x


RIG = row(21.0, BEHIND)  # the hitch between tractor and baler
FARMER, DOG = (-15.5, 5.0), (1.5, 8.6)
BALES = (row(29, OWN + 0.2), row(49, OWN + 0.2))


def cleared(p, x0, x1, y):
    """A baled row: the tractor's two wheel tracks, 1.7 m apart."""
    for dy, start in ((-2.6, x0), (1.4, x0 - 3.5)):
        p.line([row(start, y + dy), row(x1, y + dy)], (*RUT, 150), 0.4)


def field(p):
    p.ground()
    # The farm's own plot begins a few metres to the north-west: every row
    # starts inside the hay meadow.
    cleared(p, 1.5, RIG[0] - 15, BEHIND)
    cleared(p, -14, 57, OWN)
    windrow(p, RIG[0] + 16, 57, BEHIND - 0.6, slope=SLOPE, seed=1.0)
    windrow(p, -23, 55, NEAR, slope=SLOPE, seed=2.0)
    # Wisps the baler dropped beside the rolling bale.
    for x, y, tilt in (
        (-9, 1.2, 0.3),
        (8.5, -1.4, -0.2),
        (-3, 3.2, 0.25),
        (12, 2.6, 0.1),
    ):
        p.line([(x, y), (x + 1.2, y - tilt)], "#e3c876", 0.14, 0.03)
        p.line([(x + 0.3, y + 0.3), (x + 1.0, y + 0.1 + tilt)], "#c9a956", 0.12, 0.03)
    # Two finished bales wait further along the bale's own row.
    for spot in BALES:
        bale(p, *spot)


def rig(p, _phase):
    round_baler(p, 0, 0)
    tractor(p, 0, 0)


def leap(t):
    """The cat is in the air around the middle of the story's loop."""
    return pulse(t, 0.4, 0.47, 0.56, 0.66)


def farmer(p, t):
    """Leans on his hay fork and throws an arm up when the cat jumps."""
    fun = leap(t)
    shake = 0.12 * math.sin(math.tau * 10 * t) * fun
    at = person(
        p,
        0,
        0,
        1,
        hat=True,
        lean=-0.3 * fun + shake,
        gaze=-0.1 * fun,
        hands=(
            (-1.0 - 0.6 * fun, -3.0 - 3.6 * fun),
            (1.5, -3.6),
        ),
    )
    hx, hy = at(1.5, -3.6)
    # The fork is 1.9 m long: its tines end beside the brim of his hat.
    p.ground(0.3)
    p.line([(hx + 0.4, 0.3), (hx - 0.1, hy - 0.8)], "#a9824f", 0.2, 1.4)
    for dx in (-0.45, 0, 0.45):
        p.line(
            [(hx - 0.1 + dx, hy - 0.7), (hx - 0.25 + dx * 1.2, hy - 1.8)], INK, 0.1, 1.7
        )
    p.line([(hx - 0.6, hy - 0.7), (hx + 0.4, hy - 0.7)], INK, 0.12, 1.6)


def watchdog(p, t):
    """Follows the bale to and fro like a tennis match and barks at the leap."""
    # The bale is leftmost at the start of the loop and rightmost halfway.
    side = -math.cos(math.tau * t)
    fun = leap(t)
    yap = max(0, math.sin(math.tau * 8 * t)) * fun
    dog(
        p.scaled(0.72),
        0,
        0,
        look=max(-1, min(1, 1.6 * side)),
        up=fun,
        bark=yap,
        wag=math.sin(math.tau * (4 + 8 * fun) * t),
    )


DRESSING = {
    "heuballett": Dressing(
        area=(-26, -24, 86, 44),
        ground=field,
        parts=(
            Part("gespann", metres(*RIG), rig, 1),
            Part("bauer", metres(*FARMER), farmer),
            Part("hund", metres(*DOG), watchdog),
        ),
    )
}
