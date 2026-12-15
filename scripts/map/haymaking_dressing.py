"""Haymaking at Wallmusried around the tabby on the rolling bale.

The tractor, the swaths and the two spectators are as fictional as the
cat's balancing act. They follow the story's clock: see `moor_scenes.tabby`.
"""

import math

import ground_marks
from dressing_models import haymaking_rig
from farm_props import dog, pulse
from moor_scenes import bale
from neighbourhood_art import INK, person
from scene_dressing import Dressing, Part, flat, metres

# The swaths, the mown strip and the wheel tracks lie in the baked ground:
# see `ground_marks.hayfield`. They bear 17 degrees north of east, along the
# gable of the barn. The story's bale lies on the first row, the rig works
# its way down the second.
RIG_ALONG = 9.0  # metres from the story along the rig's row to its hitch
# The way the bales leave: from the headland to the spur of the farm's yard.
TO_YARD = ((-48, 26.6), (-74, 39), (-100, 36), (-117, 22), (-126, 5))
FARMER, DOG = (-15.5, 5.0), (1.5, 8.6)


def row(along, across):
    """Native offset of a point in metres along and across the hay rows."""
    return flat(*ground_marks.along_rows(along, across))


RIG_ROW = -ground_marks.HAY_ROWS
BALES = (row(6.5, 0), row(26, 0), row(24.5, RIG_ROW))


def field(p):
    p.ground()
    # Wisps the baler dropped beside the rolling bale.
    for x, y, tilt in (
        (-9, 1.2, 0.3),
        (8.5, -1.4, -0.2),
        (-3, 3.2, 0.25),
        (12, 2.6, 0.1),
    ):
        p.line([(x, y), (x + 1.2, y - tilt)], "#e3c876", 0.14, 0.03)
        p.line([(x + 0.3, y + 0.3), (x + 1.0, y + 0.1 + tilt)], "#c9a956", 0.12, 0.03)
    # Finished bales wait on the two rows that are cleared.
    for spot in BALES:
        bale(p, *spot)


def rig(p, _phase):
    """The rig works towards the yard, its front to the afternoon sun."""
    haymaking_rig(p, 0, 0, ground_marks.HAY_BEARING + math.pi)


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
        area=(-14, -54, 104, 66),
        ground=field,
        parts=(
            Part("gespann", metres(*row(RIG_ALONG, RIG_ROW)), rig, 1),
            Part("bauer", metres(*FARMER), farmer),
            Part("hund", metres(*DOG), watchdog),
        ),
    )
}
