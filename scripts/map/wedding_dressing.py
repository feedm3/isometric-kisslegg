"""The wedding party on the green at Bärenweiler.

Two stories share the lawn at the same time, 11 m apart: the photograph
(`wedding_scene.photo`) and the petal shower (`village_scenes.petal_shower`).
The site is dressed once. Guests, the car and the ground belong to the
photograph; the petal shower only gains the toddler who chases its petals.
Guests and car are fictional. Offsets are native pixels about each story's
own anchor.
"""

import math
from itertools import pairwise

from dressing_models import heading, road_car
from dressing_props import ease
from farm_props import UP
from neighbourhood_art import GOLD, INK, LINEN, PINK, person
from scene_dressing import Dressing, Part, metres
from village_scenes import PETAL, SILK
from wedding_scene import IVORY, RIBBON, ROSE, flowers

# Ground anchors about `hochzeitsfoto` and about `bluetenregen`.
CELLS = {"gaeste": (-15.0, 11.5), "auto": (33.2, 11.5)}
# The service lane passes the lawn on the line (-30, 53) to (106, -18). The
# car stands on its verge, facing down the lane on the right-hand side.
ALONG_LANE = heading(-136, 71)
TODDLER = (6.0, 7.0)
JUMP = 0.5  # the dog is in mid-air and the shutter clicks
TABLE = 3.3  # a bar table, 1.1 m


def window(t, rise, top, fall, end):
    return ease(t, rise, top) - ease(t, fall, end)


def flute(p, x, y, z=1.1):
    """A glass of sparkling wine in a hand at (x, y)."""
    p.line([(x, y), (x, y - 0.35)], LINEN, 0.08, z)
    p.poly([(x - 0.16, y - 0.85), (x + 0.16, y - 0.85), (x, y - 0.3)], "#f0d98a", z)


def bar_table(p, x, y):
    """A bar table in a white cover with a bow, a bottle and two glasses."""
    p.ground(y)
    p.oval(x, y, 0.8, 0.3, "#e4dcc8", 0.03)
    p.poly(
        [
            (x - 0.75, y),
            (x - 0.5, y - 1.5),
            (x - 1.2, y - TABLE),
            (x + 1.2, y - TABLE),
            (x + 0.5, y - 1.5),
            (x + 0.75, y),
        ],
        IVORY,
        0.6,
    )
    p.line([(x - 0.5, y - 1.5), (x + 0.5, y - 1.5)], ROSE, 0.3, 0.62)
    p.oval(x, y - 1.5, 0.26, 0.22, RIBBON, 0.64)
    p.ground(y, rise=TABLE)
    p.oval(x, y - TABLE, 1.45, 0.58, "#e4dcc8", 1.1)
    p.oval(x, y - TABLE - 0.1, 1.45, 0.58, IVORY, 1.11)
    p.line([(x - 0.5, y - TABLE), (x - 0.5, y - TABLE - 0.95)], "#35553f", 0.3, 1.3)
    p.line([(x - 0.5, y - TABLE - 0.9), (x - 0.5, y - TABLE - 1.25)], GOLD, 0.16, 1.4)
    for dx in (0.2, 0.7):
        flute(p, x + dx, y - TABLE + 0.05, 1.3)


def guests(p, t):
    """Four guests beside a bar table watch the photograph being taken.

    When the dog flies through the picture the woman in the hat covers her
    mouth, her neighbour lowers his phone, a third points and the boy jumps.
    """
    laugh = window(t, JUMP - 0.06, JUMP + 0.02, 0.68, 0.8)
    up = window(t, JUMP - 0.1, JUMP - 0.02, JUMP + 0.06, JUMP + 0.16)
    shake = laugh * math.sin(math.tau * 7 * t)
    hat_hand = (0.55 - 0.1 * laugh, -3.1 - 1.75 * laugh)
    lady = person(
        p,
        -6.0,
        -0.6,
        4,
        size=0.95,
        hat=True,
        lean=-0.16 * laugh + 0.05 * shake,
        gaze=-0.1 * up,
        hands=((-0.9, -2.9), hat_hand),
    )
    # A summer dress to the calf.
    p.poly(
        [lady(-0.66, -2.5), lady(0.74, -2.5), lady(1.05, -0.95), lady(-1.0, -0.95)],
        "#b17f9e",
        0.5,
    )
    p.line([lady(-0.5, -5.85), lady(0.72, -5.76)], RIBBON, 0.14, 1.6)
    phone = (1.5 - 0.2 * laugh, -5.0 + 1.7 * laugh)
    man = person(
        p,
        -2.3,
        0.6,
        3,
        lean=-0.22 * laugh + 0.06 * shake,
        gaze=-0.12 * up,
        hands=((-0.85, -2.8), phone),
    )
    p.poly([man(-0.34, -4.56), man(0.48, -4.44), man(0.1, -3.6)], IVORY, 1.07)
    p.line([man(0.05, -4.45), man(0.1, -3.75)], RIBBON, 0.16, 1.1)
    x, y = man(*phone)
    p.poly(
        [
            (x - 0.1, y - 0.75),
            (x + 0.4, y - 0.7),
            (x + 0.4, y + 0.1),
            (x - 0.1, y + 0.05),
        ],
        INK,
        1.3,
    )
    bar_table(p, 5.6, -2.1)
    point = window(t, JUMP - 0.03, JUMP + 0.04, 0.6, 0.7)
    glass = (-0.7, -3.3 - 0.5 * laugh)
    friend = person(
        p,
        1.7,
        -0.9,
        1,
        size=0.96,
        lean=0.2 * point - 0.1 * laugh * (1 - point),
        gaze=-0.12 * up,
        hands=(glass, (1.2 + 0.75 * point, -2.9 - 1.5 * point)),
    )
    p.poly(
        [
            friend(-0.66, -2.5),
            friend(0.72, -2.5),
            friend(0.95, -1.3),
            friend(-0.9, -1.3),
        ],
        "#43776d",
        0.5,
    )
    flute(p, *friend(*glass))
    hop = laugh * abs(math.sin(math.tau * 4 * t))
    boy = person(
        p,
        9.4,
        0.9 - 1.1 * hop,
        2,
        size=0.66,
        airborne=1.1 * hop,
        step=0.3 * hop,
        gaze=-0.12 * up,
        hands=((-1.0, -3.0 - 2.4 * laugh), (1.25, -3.1 - 2.7 * laugh)),
    )
    p.line([boy(-0.05, -4.45), boy(0.3, -4.38)], RIBBON, 0.3 * 0.66, 0.75)


def wedding_car(p, _t):
    """The atlas road car in cream, 4.41 m long, parked on the verge.

    Dressed for the day: a bouquet on the bonnet, ribbons to the windscreen,
    a heart on each front door and three tins on strings behind the bumper.
    """
    car = road_car(p, 0, 0, ALONG_LANE, (248, 240, 219))
    # Ribbons run from the nose over the bonnet to the foot of both pillars.
    for hand in (-1, 1):
        for a, b in pairwise(
            ((2.21, 0.03, 0.7), (1.87, 0.18, 0.77), (1.05, 0.7, 0.91))
        ):
            car.rod(
                (a[0], hand * a[1], a[2]), (b[0], hand * b[1], b[2]), 0.03, (236, 120, 140)
            )
        heart = [(0.0, 0.46), (0.2, 0.68), (0.17, 0.78), (0.09, 0.79), (0.0, 0.72)]
        for side in (-1, 1):
            car.face(
                [(0.42 + side * a, hand * 0.906, z) for a, z in heart],
                (196, 52, 74),
                plain=True,
                cast=False,
            )
    # Three tins of 0.2 m trail on their strings, half off the verge.
    tins = ((-3.0, 0.32), (-3.45, -0.2), (-3.9, 0.22))
    for x, side in tins:
        car.rod((-2.2, 0.3 * side, 0.34), (x + 0.1, side, 0.12), 0.012, (120, 117, 106))
        car.lathe(
            [(x - 0.11, 0.1), (x - 0.02, 0.1), (x + 0.02, 0.1), (x + 0.11, 0.1)],
            0.1,
            (176, 181, 176),
            side=side,
            sides=8,
            bands={1: (196, 72, 60)},
        )
    car.paint()
    for along, side, up, size in (
        (1.5, 0.0, 0.84, 0.85),
        (1.05, 0.7, 0.93, 0.3),
        (1.05, -0.7, 0.93, 0.3),
    ):
        x, y = car.at(along, side, up)
        p.ground(y + up * UP)
        flowers(p, x, y, size, up + 0.2)


def confetti(p):
    """Petals in the grass before the arch and the photographer's kit."""
    p.ground()
    tones = (PETAL, SILK, ROSE, PINK, GOLD, IVORY)
    for i in range(46):
        # A loose drift from the arch towards the guests.
        a, b = (i * 37 % 46) / 46, (i * 17 % 23) / 23
        x = -3.5 + 15.5 * a + 2.0 * math.sin(i * 1.7)
        y = 1.6 + 3.4 * b + 0.5 * math.cos(i * 2.3) - 0.12 * x
        p.oval(x, y, 0.21, 0.1, tones[i % len(tones)], 0.03)
    # The camera bag stands open behind the tripod, a lens beside it.
    x, y = -12.6, 4.4
    p.ground(y)
    p.poly(
        [(x - 1.2, y), (x - 1.15, y - 1.05), (x + 1.15, y - 1.1), (x + 1.2, y)],
        "#2f3d46",
        0.3,
    )
    p.poly(
        [
            (x - 1.15, y - 1.05),
            (x + 1.15, y - 1.1),
            (x + 1.55, y - 1.75),
            (x - 0.75, y - 1.7),
        ],
        "#46586a",
        0.35,
    )
    p.line([(x - 0.4, y - 0.2), (x - 0.4, y - 0.95)], "#d3a23c", 0.2, 0.32)
    p.line([(x - 0.9, y - 1.1), (x, y - 1.75), (x + 0.9, y - 1.15)], INK, 0.1, 0.36)
    p.ground(y + 0.9)
    p.line([(x + 2.1, y + 0.85), (x + 2.1, y + 0.2)], "#263541", 0.6, 0.2)
    p.oval(x + 2.1, y + 0.2, 0.3, 0.14, "#89b2ba", 0.24)


def toddler(p, t):
    """A toddler runs after the petals, hops for them twice and trots back."""

    def travel(u):
        return ease(u, 0.26, 0.47) - ease(u, 0.74, 0.95)

    out = travel(t)
    moving = abs(travel(t + 0.01) - travel(t - 0.01))
    stride = math.sin(math.tau * 9 * out) if moving > 0.004 else 0
    hop = max(0.0, math.sin(math.pi * (t - 0.48) / 0.09)) if 0.48 < t < 0.57 else 0
    hop += max(0.0, math.sin(math.pi * (t - 0.61) / 0.1)) if 0.61 < t < 0.71 else 0
    reach = window(t, 0.4, 0.48, 0.71, 0.78)
    heading_back = t > 0.72 and out > 0.02
    child = person(
        p,
        -6.0 * out,
        0.4 * out - hop,
        0,
        size=0.58,
        facing=1 if heading_back else -1,
        step=0.6 * stride,
        airborne=hop,
        lean=(0.3 if heading_back else -0.3) * min(1, 40 * moving),
        gaze=-0.14 * reach,
        hands=(
            (-1.0 - 0.2 * reach, -3.1 - 2.6 * reach),
            (1.2 + 0.2 * reach, -3.0 - 2.9 * reach),
        ),
    )
    # A sun hat with a ribbon.
    p.oval(*child(0.03, -5.8), 0.75 * 0.58, 0.3 * 0.58, IVORY, 0.7)
    p.line([child(-0.75, -5.62), child(0.85, -5.56)], IVORY, 0.14, 0.7)
    p.line([child(-0.5, -5.72), child(0.55, -5.68)], ROSE, 0.1, 0.71)
    # Three petals tumble ahead of the child on the breeze from the shower.
    drift = window(t, 0.3, 0.5, 0.78, 0.9)
    p.ground()
    for i, tone in enumerate((PETAL, SILK, ROSE)):
        x = -8.6 - 1.1 * i + 0.5 * math.sin(math.tau * (2 * t + i / 3))
        y = (
            0.3
            + 0.5 * i
            - (2.6 + 0.5 * i)
            * drift
            * (0.6 + 0.4 * math.sin(math.tau * (3 * t + i / 3)))
        )
        p.oval(x, y, 0.2, 0.12, tone, max(0.03, -y / 3))


ACTS = {"gaeste": guests, "auto": wedding_car}
DRESSING = {
    "hochzeitsfoto": Dressing(
        area=(-20, -1, 56, 16),
        ground=confetti,
        parts=(
            Part("gaeste", metres(*CELLS["gaeste"]), guests),
            Part("auto", metres(*CELLS["auto"]), wedding_car, frames=1),
        ),
    ),
    "bluetenregen": Dressing(parts=(Part("petalkind", metres(*TODDLER), toddler),)),
}
