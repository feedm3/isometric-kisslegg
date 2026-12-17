"""Fictional break and sports lessons on the surveyed school grounds."""

import math

from keeper_dressing import ball, bench, bib, bottle, kit_bag, window
from market_dressing import bike
from neighbourhood_art import BLUE, CORAL, GOLD, HONEY, INK, LINEN, WOOD, person
from scene_dressing import Dressing, Part, metres

PAPER = "#fffdf2"
ROPE = "#ab296b"
LEMON = "#ffda27"


def plane(p, t):
    """The teacher wears a plane for a moment, then sends it back."""
    launch = window(t, 0, 0.125, 0.16, 0.28)
    surprise = window(t, 0.37, 0.44, 0.60, 0.74)
    wrist = (1.22 + 0.75 * launch, -3.2 - 1.24 * launch)
    hand = person(
        p,
        -7,
        0,
        0,
        size=0.82,
        hands=((-0.65, -2.63), wrist),
        lean=0.33 * launch,
        gaze=-0.13 * surprise,
    )(*wrist)
    release = 33 / 48

    def throwing_hand(phase):
        reach = window(phase, 0.48, 0.565, 0.59, release)
        response = window(phase, 0.60, release, 0.72, 0.86)
        return 1.12 - 1.07 * reach + response, -3.3 - 2.8 * reach - 1.34 * response

    wrist = throwing_hand(t)
    teacher = person(
        p,
        6,
        0,
        3,
        facing=-1,
        gaze=-0.16 * surprise,
        hands=((-0.95 - 0.46 * surprise, -3.6 - surprise), wrist),
    )
    # Folder under the other arm, red pen poking out.
    p.line([(6.45, -3.13), (7.02, -4.25)], CORAL, 0.13)
    p.poly([(6.18, -3.56), (7.38, -3.96), (7.55, -2.42), (6.36, -2.14)], "#287f73", 1)
    p.line([(6.38, -3.37), (7.20, -3.63)], LINEN, 0.16)
    crown = (6, -6.19)
    if t < 0.125 or t >= 0.94:
        x, y = hand
    elif t < 0.375:
        u = (t - 0.125) / 0.25
        x = -5.15 + 11.15 * u
        y = -3.64 - 2.55 * u - 3.45 * math.sin(math.pi * u)
    elif t < 0.565:
        x, y = crown
    elif t < release:
        x, y = teacher(*wrist)
    else:
        u = (t - release) / (0.94 - release)
        start_x, start_y = teacher(*throwing_hand(release))
        x = start_x + (hand[0] - start_x) * u
        y = start_y + (hand[1] - start_y) * u - 4.7 * math.sin(math.pi * u)
    # Turn the folded wings edge-on as each thrower takes hold.
    direction = 1 - 2 * window(t, 0.56, 0.66, 0.93, 1)
    p.ground(0)
    nose = (x + 1.06 * direction, y - 0.24)
    tail = x - 0.96 * direction
    p.poly([(tail, y - 0.77), nose, (x, y + 0.18)], "#73a9c5", 1.6)
    p.poly([(tail, y + 0.35), nose, (tail, y - 0.36)], PAPER, 1.7)
    p.line([(tail, y - 0.16), nose], "#9cc9dd", 0.09, 1.73)


def chalk(p):
    """A chalk runway beside hopscotch and bikes by the door."""
    p.ground()
    for x in range(-9, 9, 3):
        p.line([(x, 2.4), (x + 1.52, 2.4)], LINEN, 0.15)
    for y in (1.3, 3.5):
        p.line([(-9, y), (9, y)], "#ffe9a8", 0.12)
    p.line([(7.2, 1.6), (8.65, 2.4), (7.2, 3.2)], LINEN, 0.19)
    for x in (-9, 9):
        for i in range(3):
            p.line([(x + i * 0.32, 1.57), (x + i * 0.32, 3.23)], LINEN, 0.13)
    for i, count in enumerate((1, 1, 2, 1, 2, 1, 1)):
        for j in range(count):
            x = -24 + i * 1.83
            y = -8.1 - i * 0.65 + (j - count / 2) * 1.48
            pts = [
                (x, y),
                (x + 1.83, y - 0.65),
                (x + 2.6, y + 0.83),
                (x + 0.77, y + 1.48),
                (x, y),
            ]
            p.line(pts, ("#fff2c3", "#9eddde", "#ffa4a6")[i % 3], 0.17)
    p.line([(-20, -5.3), (-19.4, -5.5)], LINEN, 0.22)
    p.line([(-20.3, -4.7), (-19.7, -4.6)], CORAL, 0.22)
    for i, colour in enumerate((CORAL, BLUE, "#357469")):
        bike(p, 14 + i * 2.7, -13.6 + i * 2.9, colour)


def spectators(p, t):
    laugh = window(t, 0.37, 0.45, 0.65, 0.78)
    bench(p, -4, 4.4, 0)
    person(
        p,
        -2.7,
        0.22,
        2,
        seated=True,
        size=0.81,
        hands=((-0.9, -2.5), (1.63, -3.2 - 1.45 * laugh)),
    )
    person(
        p,
        1.6,
        0.2,
        4,
        facing=-1,
        seated=True,
        size=0.79,
        lean=0.35 * laugh,
        hands=((-0.82, -2.4), (0.86, -2.6 - 2.25 * laugh)),
    )
    kit_bag(p, 5.85, 1.1, BLUE)
    bottle(p, -5, 0.6)


def skipping(p, t):
    """Two low skips, then a spectacular leap by the break supervisor."""
    turn = t * 3
    angle = math.tau * turn
    low = math.cos(angle)
    rise = max(0, low) * (2.95 if 0.5 < t < 0.84 else 0.85)
    hands = []
    for side, shade in ((-1, 1), (1, 4)):
        wrist = (1.55, -3.48 + 0.75 * low)
        pose = person(
            p,
            6.7 * side,
            0,
            shade,
            size=0.83,
            facing=-side,
            hands=((-0.95, -2.88), wrist),
            lean=0.12 * math.sin(angle),
        )
        hands.append(pose(*wrist))
    arc = []
    for i in range(25):
        u = i / 24
        x = hands[0][0] * (1 - u) + hands[1][0] * u
        y = hands[0][1] + (3.15 * low - 0.93 + 0.54 * math.sin(angle)) * math.sin(
            math.pi * u
        )
        arc.append((x, y))

    def rope():
        p.ground(0)
        p.line(arc, ROPE, 0.22)
        for x, y in hands:
            p.oval(x, y, 0.2, 0.2, GOLD, 0.95)

    behind = math.sin(angle) < 0
    if behind:
        rope()
    arms = min(1, rise / 2)
    person(
        p,
        0,
        -rise,
        5,
        airborne=rise,
        step=arms,
        hands=((-1.65, -3.36 - 2.65 * arms), (1.73, -3.3 - 2.62 * arms)),
    )
    if not behind:
        rope()


def kiosk(p, t):
    """A pale timber snack hut with a gable, pretzels and a short queue."""
    p.ground(0)
    p.poly([(-5, 0), (5, 0), (5, -6.2), (-5, -6.2)], HONEY, 1.2)
    p.poly([(5, 0), (8, -1.6), (8, -7.8), (5, -6.2)], WOOD, 1.2)
    for i in range(10):
        p.line([(-5 + i, -6), (-5 + i, 0)], "#b7864e", 0.1)
    p.poly([(-5, -6), (0, -7.9), (5, -6)], "#e8c48a", 2)
    p.poly([(0, -7.9), (3, -9.5), (8.6, -7.7), (5.6, -6)], "#977459", 2.3)
    p.line([(-5.6, -6), (0, -7.9), (5.6, -6)], LINEN, 0.38, 2.4)
    p.poly([(-4, -5.8), (3.9, -5.8), (3.9, -2.6), (-4, -2.6)], INK, 1.3)
    person(p, -1, 0.5, 2, size=0.95)
    p.poly([(-4, -2.7), (4, -2.7), (4, 0), (-4, 0)], HONEY, 0.5)
    p.line([(-4.4, -2.68), (4.4, -2.68)], LINEN, 0.3)
    for x in (1, 2, 3):
        for dx in (-0.17, 0.17):
            p.oval(x + dx, -3.14, 0.23, 0.29, "#de8c38", 1)
            p.oval(x + dx, -3.14, 0.10, 0.12, INK, 1)
    for x, shade in ((-3.1, 0), (0.25, 3), (3.5, 1)):
        person(
            p,
            x,
            3 + x * 0.28,
            shade,
            size=0.81,
            facing=-1,
            hands=((-0.64, -2.66), (1.17, -3.7 - 0.54 * math.sin(math.tau * t + x))),
        )


def tunnel(p, t):
    """The second pass goes over the teacher's head while he guards his feet."""
    bend = window(t, 0.25, 0.39, 0.82, 0.96)
    person(
        p,
        0,
        0,
        3,
        step=1.35 - 1.55 * bend,
        seated=0.53 * bend,
        lean=0.51 * bend,
        turn=1 if t < 0.76 and t >= 0.26 else -1,
        hands=((-1.6, -3.83 + 1.5 * bend), (1.6, -3.8 + 1.5 * bend)),
    )
    p.line(
        [
            (-0.3, -4.5 + 0.6 * bend),
            (0.16, -3.43 + 0.6 * bend),
            (0.46, -4.42 + 0.6 * bend),
        ],
        LINEN,
        0.10,
    )
    p.oval(0.16, -3.43 + 0.6 * bend, 0.22, 0.22, GOLD, 1.1)
    for side, shade, start in ((-1, 2, 0), (1, 0, 0.5)):
        kick = window(t, start, start + 0.12, start + 0.15, start + 0.25)
        pose = person(
            p,
            8.6 * side,
            0,
            shade,
            size=0.84,
            facing=-side,
            step=kick,
            lean=-0.4 * kick,
            hands=((-1.5, -3.43 - kick), (1.57, -3.01 - kick)),
        )
        bib(p, pose, 0.84, "#f55631" if side < 0 else "#35afd0")
    u = min(1, max(0, ((t % 0.5) - 0.125) / 0.25))
    x = (2 * u - 1) * 7.28 * (1 if t < 0.5 else -1)
    ball(p, x, 0.03, (0.12 if t < 0.5 else 8.1) * 4 * u * (1 - u), x * 0.92)


def fans(p, t):
    for i, x in enumerate((-4, 0, 4)):
        cheer = window(t % 0.5, 0.24 + i * 0.03, 0.34 + i * 0.03, 0.41, 0.5)
        person(
            p,
            x,
            -cheer,
            i + 2,
            size=0.82,
            airborne=cheer,
            facing=-1,
            hands=((-1.31, -3.51 - 2.55 * cheer), (1.28, -3.57 - 2.48 * cheer)),
        )
    kit_bag(p, 7, 0.5, CORAL)
    bottle(p, 5.5, 1.24)
    ball(p, -7, 1)


def volley(p, t):
    """Two pupils rally off their unsuspecting team-mate's head."""
    hit = abs(math.sin(math.tau * t))
    crouch = max(0, (hit - 0.94) / 0.06)
    person(
        p,
        0,
        0,
        2,
        size=0.8,
        seated=crouch * 0.35,
        hands=((-1.54, -3.53 - hit), (1.53, -3.42 - hit)),
        gaze=-0.13 * hit,
    )
    for side, shade in ((-1, 0), (1, 1)):
        lift = max(0, -side * math.cos(math.tau * t)) ** 6
        person(
            p,
            6.65 * side,
            0,
            shade,
            facing=-side,
            size=0.82,
            hands=((0.73, -3.18 - 2.79 * lift), (1.58, -3.12 - 2.75 * lift)),
        )
    segment = int(t * 4)
    u = t * 4 - segment
    x = (-5.7, 0, 5.7, 0, -5.7)
    x = x[segment] * (1 - u) + x[segment + 1] * u
    y = -5.43 - 4.3 * 4 * u * (1 - u) + 0.32 * crouch
    p.ground(0)
    p.oval(x, y, 0.59, 0.59, "#28598f", 1.8)
    p.oval(x, y, 0.5, 0.5, LEMON, 1.8)
    a = 1.6 * x
    dx, dy = 0.52 * math.cos(a), 0.52 * math.sin(a)
    p.line(
        [(x - dx, y - dy), (x + dy * 0.52, y - dx * 0.52), (x + dx, y + dy)],
        "#28598f",
        0.16,
        1.9,
    )


SCENES = [
    (
        "realschule",
        "Landeplatz Lehrerfrisur",
        "Realschule Kißlegg",
        (809, -28),
        6,
        plane,
    ),
    (
        "pausenaufsicht",
        "Die Pausenaufsicht hebt ab",
        "Vor der Sporthalle",
        (808, -14),
        4,
        skipping,
    ),
    ("beinschuss", "Zweimal ausgetrickst!", "Schulsportplatz", (698, -13), 4, tunnel),
    (
        "sandkoepfe",
        "Kopfball beim Volleyball",
        "Beachfeld am Schulzentrum",
        (765, -62),
        3,
        volley,
    ),
]

DRESSING = {
    "realschule": Dressing(
        area=(-27, -20, 55, 26),
        ground=chalk,
        parts=(Part("bank", metres(-18, 8), spectators),),
    ),
    "pausenaufsicht": Dressing(parts=(Part("pausenverkauf", (8, 13), kiosk, 24),)),
    "beinschuss": Dressing(parts=(Part("jubel", metres(7, -15), fans),)),
}
