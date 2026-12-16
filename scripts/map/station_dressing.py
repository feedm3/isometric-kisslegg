"""Travellers on the station forecourt, looking over as the family reunites."""

import math

from cafe_dressing import window
from kickabout_dressing import sitting_dog
from neighbourhood_art import BLUE, CORAL, GOLD, INK, LINEN, MINT, WOOD, person
from scene_dressing import Dressing, Part, metres

CASE = "#238b91"


def suitcase(p, x, y, colour):
    p.ground(y)
    for dx in (-0.68, 0.68):
        p.oval(x + dx, y, 0.17, 0.15, INK)
        p.line([(x + dx / 2, y - 2), (x + dx / 2, y - 3.2)], "#a1aaad", 0.11)
    p.line([(x - 0.4, y - 3.2), (x + 0.4, y - 3.2)], INK, 0.19)
    p.poly(
        [
            (x - 0.92, y - 2.25),
            (x + 0.9, y - 2.25),
            (x + 0.9, y - 0.16),
            (x - 0.92, y - 0.16),
        ],
        colour,
    )
    p.line(
        [(x - 0.85, y - 0.17), (x + 0.91, y - 0.17), (x + 0.91, y - 2.21)], INK, 0.15
    )
    for dx in (-0.53, 0, 0.53):
        p.line([(x + dx, y - 1.95), (x + dx, y - 0.52)], "#ffffff55", 0.1)
    p.poly(
        [
            (x - 0.6, y - 2.2),
            (x - 0.17, y - 2.1),
            (x - 0.3, y - 1.55),
            (x - 0.71, y - 1.65),
        ],
        LINEN,
    )


def welcome(p, t):
    wave = window(t, 0.12, 0.28, 0.72, 0.88)
    for i, shirt in enumerate((1, 2)):
        x = 3.7 * i
        reach = wave * math.sin(math.tau * (4 * t + 0.3 * i))
        person(
            p,
            x,
            0.6 * i,
            shirt,
            facing=-1,
            lean=-0.16 * wave,
            hands=((-1.83, -3.18), (1.2 + reach * 0.68, -2.8 - 3.98 * wave)),
            gaze=-0.12 * wave,
        )
        suitcase(p, x + 1.83, 0.6 * i, CASE if not i else CORAL)
    sitting_dog(
        p,
        -3.1,
        1,
        -1,
        math.sin(math.tau * 8 * t),
        lift=wave * abs(math.sin(math.tau * 3 * t)),
    )


def directions(p, t):
    """Two backpackers unfold a map and point down the street."""
    look = window(t, 0.23, 0.43, 0.68, 0.88)
    person(
        p,
        2,
        0,
        3,
        facing=-1,
        hands=((-0.9 - 1.2 * look, -2.7 - 1.85 * look), (1.56, -3.34)),
        turn=-1 if look > 0.6 else 1,
    )
    p.oval(2.9, -3.43, 0.59, 1.08, WOOD)
    p.line([(2.56, -4.17), (3.4, -4.17)], MINT, 0.45)
    pose = person(
        p, -2, 0.63, 0, hat=True, hands=((0.39, -3.29), (1.94, -3.16 + 0.42 * look))
    )
    a, b = pose(0.39, -3.29), pose(1.94, -3.16 + 0.42 * look)
    p.poly([a, (a[0], a[1] - 1.07), (b[0] + 0.14, b[1] - 1.15), b], LINEN)
    p.line(
        [(a[0] + 0.09, a[1] - 0.65), (-0.78, -3.03), (b[0] - 0.13, b[1] - 0.42)],
        BLUE,
        0.14,
    )
    p.oval(-0.96, -3.09, 0.16, 0.17, CORAL)


def luggage(p):
    suitcase(p, 18, -10, GOLD)
    suitcase(p, 20.15, -10.65, BLUE)
    p.ground(-10.7)
    p.oval(18.9, -12.97, 0.91, 0.49, WOOD)
    p.line(
        [(18.44, -13.21), (18.57, -13.79), (19.17, -13.79), (19.34, -13.21)], INK, 0.14
    )


DRESSING = {
    "endlich-da": Dressing(
        area=(15, -17, 10, 9),
        ground=luggage,
        parts=(
            Part("empfang", metres(26, -15), welcome),
            Part("wanderer", metres(43, -24), directions),
        ),
    )
}
