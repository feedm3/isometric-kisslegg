"""The herd around the sneezing calf on the pasture at Oberriedgarten.

The cattle and the water tank are as fictional as the blue tit's visit.
The herd follows the story's own clock: see `pasture_scene.pasture`.
"""

import math

from dressing_props import cow, cowpat, tuft
from dressing_models import heading, water_tank
from farm_props import EARTH, Repaint, ease, hoofprints, pulse
from neighbourhood_art import GOLD, LINEN, PINK
from scene_dressing import Dressing, Part, metres

# The calf sneezes from frame 27 to 34 of the story's 48.
SNEEZE = 27 / 48
TANK = (-21.0, -13.0)  # native pixels about the story's anchor
# The way the trailer came, in the baked ground: see `ground_marks.sites`.
TO_FARM = ((-28, -9.6), (-46, -1), (-76, 8), (-115, 13), (-150, 22), (-184, 34))
TOWARDS = heading(TO_FARM[1][0] - TANK[0], TO_FARM[1][1] - TANK[1])
BOWL = (5.6, -2.7)  # about the tank's axle, at its rear end
HERD = {
    "kuh-schreck": (22.0, -8.5),
    "kuh-liegt": (-24.0, 10.0),
    "kalb": (17.5, 9.5),
}
TRODDEN = (158, 170, 104)


def meadow(p):
    p.ground()
    # Mud where the herd drinks and a trodden path from there to the cows.
    bowl = TANK[0] + BOWL[0], TANK[1] + BOWL[1]
    p.wash(p.ring(bowl[0] + 0.5, bowl[1] + 0.6, 5.2, 2.2), (*EARTH, 150), 0.35)
    p.poly(
        [
            (bowl[0] + 1, bowl[1] + 1.2),
            (bowl[0] + 4.5, bowl[1] + 1.6),
            (-6, -0.8),
            (-9.5, -1.6),
        ],
        (*TRODDEN, 110),
    )
    hoofprints(
        p, [(bowl[0] + 2, bowl[1] + 2.4), (-9, -5.5), (-4.5, -1.6)], (*EARTH, 150)
    )
    for x, y in ((-33, 2.5), (9, -15.5), (30, 2.5), (-6, 15.5), (5, 7.5)):
        cowpat(p, x, y)
    for i, (x, y) in enumerate(
        (
            (-37, -6),
            (-31, 16),
            (-12, -19),
            (-14, 8),
            (10, 17),
            (27, 14),
            (36, -3),
            (33, -17),
            (12, -6),
            (-2, -11),
            (-36, 9),
            (20, -20),
        )
    ):
        tuft(p, x, y, (GOLD, LINEN, GOLD, PINK)[i % 4])


def tank(p, _phase):
    water_tank(p, 0, 0, TOWARDS)


def startled(p, t):
    """Grazes with her back to nothing in particular. The sneeze brings
    her head up, and the grass she was pulling hangs from her mouth."""
    up = pulse(t, SNEEZE + 0.01, SNEEZE + 0.06, 0.8, 0.95)
    pull = 0.08 * math.sin(math.tau * 5 * t) * (1 - up)
    muzzle = cow(
        p,
        1.0,
        0,
        facing=-1,
        coat=1,
        graze=(0.92 + pull) * (1 - up),
        raise_head=0.5 * up,
        ears=0.15 + 0.85 * up,
        tail=math.sin(math.tau * 2 * t),
        jaw=0.0,
        blink=0.86 < t < 0.9,
    )
    if up > 0.5:
        x, y = muzzle[0] + 0.5, muzzle[1] - 0.25
        p.line([(x, y), (x - 0.25, y + 0.9)], "#6f9a4f", 0.16, 0.9)
        p.line([(x + 0.2, y), (x + 0.3, y + 0.7)], "#8fb45f", 0.14, 0.9)


def resting(p, t):
    """Lies and chews. The sneeze stops her jaw and pricks her ears."""
    alert = pulse(t, SNEEZE + 0.02, SNEEZE + 0.07, 0.74, 0.86)
    cow(
        p,
        -0.5,
        0,
        coat=2,
        lying=True,
        jaw=max(0, math.sin(math.tau * 8 * t)) * 0.45 * (1 - alert),
        raise_head=0.35 * alert,
        ears=0.1 + 0.9 * alert,
        tail=0.4 * math.sin(math.tau * t),
        blink=0.1 < t < 0.14 or 0.88 < t < 0.92,
    )


def jump(t):
    """Height of the second calf's hop, from 0 to 1."""
    a = (t - SNEEZE - 0.02) / 0.1
    return 4 * a * (1 - a) if 0 < a < 1 else 0.0


def retreat(t):
    """How far the second calf has skipped back from the sneeze."""
    return ease(t, SNEEZE + 0.02, SNEEZE + 0.12) - ease(t, 0.8, 0.97)


def second_calf(p, t):
    """Grazes beside the pair, leaps back from the sneeze and creeps home."""
    back = retreat(t)
    hop = jump(t)
    creeping = 0.8 < t < 0.97
    x = -1.0 + 2.4 * back
    p.ground(-0.15)
    calf = Repaint(p.moved(0, -1.5 * hop), pin=True)
    cow(
        calf,
        x,
        0,
        facing=-1,
        coat=2,
        size=0.67,
        graze=0.9 * (1 - ease(t, SNEEZE, SNEEZE + 0.04) + ease(t, 0.93, 1.0)),
        raise_head=0.4 * back,
        ears=back,
        tail=math.sin(math.tau * (3 * t + 0.3)) * (1 - hop) + hop,
        stride=math.sin(math.tau * 12 * t) if creeping else 0.9 * hop,
    )


ACTS = {"kuh-schreck": startled, "kuh-liegt": resting, "kalb": second_calf}
DRESSING = {
    "hatschi": Dressing(
        area=(-42, -26, 84, 46),
        ground=meadow,
        parts=(
            Part("wasserfass", metres(*TANK), tank, 1),
            *(Part(name, metres(*HERD[name]), act) for name, act in ACTS.items()),
        ),
    )
}
