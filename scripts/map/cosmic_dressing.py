"""What the saucer leaves in the meadow at Hagwies, and who watches it.

The crop circle and the cattle are as fictional as the landing. The herd
follows the saucer's own clock: see `cosmic_scenes.cheese_landing`.
"""

import math

from dressing_props import cow, cowpat, ease, tuft
from neighbourhood_art import GOLD, LINEN, PINK
from scene_dressing import Dressing, Part, flat, metres

# Where the landed saucer's hull stands over the ground, about the anchor.
LANDING = (-2.94, 0.0)
FLATTENED = (214, 219, 146)
STALK = (164, 181, 104)
SCORCH = (92, 84, 58)
# Ground anchors of the herd, in native pixels about the scene's anchor.
HERD = {
    "kuh-links": (-18.5, 5.5),
    "kuh-liegt": (-16.5, -14.5),
    "kuh-rechts": (17.0, -8.5),
    "kuh-vorn": (14.5, 11.0),
}


def altitude(t):
    """The saucer's height over the meadow, from 0 (landed) to 1."""
    return 1 - ease(t, 0, 0.24) + ease(t, 0.78, 1)


def formation(p):
    """A flattened disc under the hull, a ring and three small satellites."""
    x, y = LANDING
    p.ground()
    disc = flat(3.5, 0)[0], -flat(0, 3.5)[1] / math.cos(math.radians(25))

    def ellipse(metres_radius, steps=64):
        rx = 3.8 * metres_radius
        return p.ring(x, y, rx, rx * math.sin(math.radians(38)), steps)

    # Outer ring: pressed stalks between two darker edges.
    p.band(ellipse(5.9), ellipse(4.9), (*STALK, 150))
    p.band(ellipse(5.75), ellipse(5.05), (*FLATTENED, 235))
    for i in range(3):
        angle = math.tau * (i / 3 + 0.2)
        cx = x + 3.8 * 5.4 * math.cos(angle)
        cy = y + 3.8 * 5.4 * math.sin(math.radians(38)) * math.sin(angle)
        p.poly(p.ring(cx, cy, 3.9, 2.4), (*STALK, 170))
        p.poly(p.ring(cx, cy, 3.3, 2.03), (*FLATTENED, 240))
    p.poly(ellipse(3.75), (*STALK, 170))
    p.poly(ellipse(3.5), (*FLATTENED, 245))
    # The stalks lie in a swirl about the centre.
    rx, ry = disc[0], 3.8 * 3.5 * math.sin(math.radians(38))
    for arm in range(7):
        start = math.tau * arm / 7
        p.line(
            [
                (
                    x + rx * r * math.cos(start + 2.4 * r),
                    y + ry * r * math.sin(start + 2.4 * r),
                )
                for r in (i / 12 for i in range(2, 12))
            ],
            (*STALK, 185),
            0.26,
        )
    # Heat from the drive and the dents of the two landing feet.
    p.wash(p.ring(x, y - 0.2, 4.6, 2.5), (*SCORCH, 120), 0.9)
    p.wash(p.ring(x, y - 0.2, 2.2, 1.2), (*SCORCH, 150), 0.5)
    for side in (-1, 1):
        p.wash(p.ring(x + side * 4.05, y, 1.5, 0.62), (*SCORCH, 210), 0.22)


def meadow(p):
    formation(p)
    p.ground()
    # Trodden grass and what cattle leave behind, by each animal.
    for x, y in HERD.values():
        p.wash(p.ring(x, y - 0.3, 6.2, 2.3), (150, 163, 96, 120), 0.8)
    for x, y in ((-27, 8.5), (27, -2.5), (6, 14.5), (-27, -10.5)):
        cowpat(p, x, y)
    for i, (x, y) in enumerate(
        (
            (-33, 9),
            (-30, -3),
            (-20, -17),
            (-8, 16),
            (3, -16),
            (22, 15),
            (31, 5),
            (34, -12),
            (12, -19),
            (-36, -9),
        )
    ):
        tuft(p, x, y, (GOLD, LINEN, PINK)[i % 3])


def chewing(t, rate=6):
    return max(0, math.sin(math.tau * rate * t)) * 0.45


def watcher(p, t):
    """Chews until the beam comes on. Then the cud is forgotten."""
    up = altitude((t - 0.03) % 1)
    beam = ease(t, 0.25, 0.31) - ease(t, 0.62, 0.72)
    muzzle = cow(
        p,
        0,
        0,
        raise_head=0.25 + 0.75 * up,
        jaw=chewing(t) * (1 - beam) + 0.95 * beam,
        ears=0.3 + 0.7 * beam,
        tail=math.sin(math.tau * 2 * t),
        bell=True,
    )
    # A few stalks drop from the open mouth.
    fall = (t - 0.31) / 0.2
    if 0 < fall < 1:
        x, y = muzzle[0] - 0.5, muzzle[1] + 0.2 + 3.6 * fall * fall
        if y < -0.1:
            p.line([(x - 0.4, y - 0.3), (x + 0.3, y + 0.25)], "#6f9a4f", 0.16, 0.3)
            p.line([(x + 0.35, y - 0.35), (x - 0.1, y + 0.3)], "#8fb45f", 0.14, 0.3)


def unimpressed(p, t):
    """Lying down with her back to the fuss, she only flicks an ear."""
    flick = max(0, math.sin(math.tau * (3 * t + 0.2))) ** 6
    cow(
        p,
        0.5,
        0,
        coat=1,
        lying=True,
        jaw=chewing(t, 8),
        ears=0.35 * flick,
        tail=0.4 * math.sin(math.tau * t),
        blink=0.52 < t < 0.6,
    )


def retreat(t):
    """Steps back from the descending saucer and creeps closer again."""
    return (
        ease(t, 0.04, 0.2)
        - ease(t, 0.42, 0.7)
        + 0.55 * (ease(t, 0.8, 0.88) - ease(t, 0.9, 1))
    )


def shy(p, t):
    back = retreat(t)
    moving = abs(retreat(t + 0.01) - retreat(t - 0.01)) > 0.004
    cow(
        p,
        1.0 + 3.1 * back,
        0,
        facing=-1,
        coat=2,
        raise_head=0.15 + 0.85 * altitude(t),
        ears=1.0,
        tail=math.sin(math.tau * 4 * t),
        stride=math.sin(math.tau * 9 * t) if moving else 0,
    )


def curious(p, t):
    """Close to the hull, she follows it down and sniffs at the cheese."""
    up = altitude((t - 0.05) % 1)
    sniff = ease(t, 0.3, 0.4) - ease(t, 0.52, 0.62)
    cow(
        p,
        0,
        0,
        facing=-1,
        coat=3,
        raise_head=0.1 + 0.9 * up - 0.1 * sniff,
        graze=0.22 * sniff * (1 + 0.3 * math.sin(math.tau * 14 * t)),
        ears=0.6,
        tail=math.sin(math.tau * 3 * t + 1),
        blink=0.7 < t < 0.74,
    )


ACTS = {
    "kuh-links": watcher,
    "kuh-liegt": unimpressed,
    "kuh-rechts": shy,
    "kuh-vorn": curious,
}
DRESSING = {
    "ufo-landung": Dressing(
        area=(-40, -24, 80, 44),
        ground=meadow,
        parts=tuple(Part(name, metres(*HERD[name]), act) for name, act in ACTS.items()),
    )
}
