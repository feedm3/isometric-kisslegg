"""The rest of the children's flea market around the toy train on its blanket.

Stalls, children and parents are fictional. They follow the story's clock:
the paddle is up from phase 0.49 to 0.62 and the engine rounds the bear once
per loop (see `town_scenes.flea_market`). Offsets are native pixels about the
anchor of `town_scenes.PARK`. Everything stands on the pond lawn on the
Parkfest side, more than 10 m from the nearest mapped path.
"""

import math

from dressing_props import crate, ease, tuft
from keeper_dressing import ball
from market_dressing import bike
from neighbourhood_art import (
    BLUE,
    CORAL,
    GOLD,
    HONEY,
    INK,
    LEAF,
    LINEN,
    MINT,
    PINK,
    WOOD,
    person,
)
from scene_dressing import Dressing, Part, metres
from town_scenes import teddy

# Ground anchors of the companion cells.
CELLS = {
    "kuscheltiere": (0.0, -15.0),
    "kuchen": (24.0, -12.5),
    "buecher": (23.5, 5.0),
    "spielzeug": (-22.0, 13.0),
    "kinderwagen": (2.5, 16.5),
}
CLEAR = (0.40, 0.49, 0.62, 0.79)  # the paddle rises, is up, sinks and rests
CARD = "#e9dcc0"
PLUSH = ((WOOD, HONEY), ("#8d8f9c", "#c9ccd6"), ("#c98aa4", "#f2cfdb"))


def window(t, rise, top, fall, end):
    return ease(t, rise, top) - ease(t, fall, end)


def blanket(p, corners, tone, stripe, edge, count=6):
    """A striped picnic blanket on the lawn, given by its four corners."""
    p.ground()
    a, b, c, d = corners
    p.poly(corners, edge, 0.02)
    mid = [sum(q[i] for q in corners) / 4 for i in (0, 1)]
    a, b, c, d = (
        (mid[0] + 0.95 * (x - mid[0]), mid[1] + 0.95 * (y - mid[1])) for x, y in corners
    )
    p.poly([a, b, c, d], tone, 0.025)

    def between(u, v, f):
        return u[0] + f * (v[0] - u[0]), u[1] + f * (v[1] - u[1])

    for i in range(count):
        f = (i + 0.5) / count
        p.line([between(a, b, f), between(d, c, f)], stripe, 0.32, 0.03)


def price(p, x, y, tone=CORAL):
    """A folded price card, 0.2 m wide, with one bold scribble."""
    p.ground(y)
    p.poly(
        [
            (x - 0.42, y),
            (x - 0.36, y - 0.62),
            (x + 0.4, y - 0.66),
            (x + 0.46, y - 0.04),
        ],
        "#fff6dc",
        0.2,
    )
    p.line([(x - 0.2, y - 0.3), (x + 0.24, y - 0.36)], tone, 0.15, 0.21)


def book(p, x, y, tone, turn=0.0):
    """A picture book lying flat, 0.3 m long."""
    p.ground()
    p.poly(
        [
            (x - 0.6, y - 0.16 + turn),
            (x + 0.25, y - 0.42),
            (x + 0.62, y + 0.12 - turn),
            (x - 0.25, y + 0.4),
        ],
        tone,
        0.05,
    )
    p.line([(x - 0.3, y - 0.04), (x + 0.22, y - 0.2)], LINEN, 0.15, 0.06)


def book_crate(p, x, y, seed=0):
    """A fruit crate of upright books, 0.6 m wide."""
    crate(p, x, y)
    tones = (CORAL, "#337f92", GOLD, "#527448", PINK, LINEN, BLUE)
    for i in range(7):
        dx = x + 0.28 + 0.3 * i
        top = y - 1.55 - 0.16 * ((i * 5 + seed) % 3)
        p.line([(dx, y - 1.0), (dx, top)], tones[(i + seed) % 7], 0.26, 0.4)
    p.line([(x, y - 1.02), (x + 2.4, y - 1.02)], HONEY, 0.2, 0.42)


def plush(p, x, y, size, tones=None, lift=0.0):
    """The story's bear as a cuddly toy of another size and coat."""
    toy = p.moved(x, y - lift).scaled(size)
    p.ground(y + 0.35 * size)
    if tones is None:
        teddy(toy)
        return
    fur, pale = tones
    for side in (-1, 1):
        # Long ears make the grey and the pink one rabbits.
        toy.oval(0.36 * side, -3.0, 0.24, 0.85, fur, 0.8)
        toy.oval(0.36 * side, -2.95, 0.11, 0.6, pale, 0.82)
        toy.line([(0.4 * side, -1.16), (0.95 * side, -0.7)], fur, 0.4, 0.3)
    toy.oval(0, -0.8, 0.74, 0.77, fur, 0.28)
    toy.oval(0, -0.76, 0.48, 0.58, pale, 0.3)
    for side in (-1, 1):
        toy.oval(0.6 * side, -0.28, 0.4, 0.36, fur, 0.13)
    toy.oval(0, -1.85, 0.76, 0.68, fur, 0.51)
    toy.oval(0, -1.62, 0.36, 0.26, pale, 0.53)
    for side in (-1, 1):
        toy.oval(0.32 * side, -1.98, 0.09, 0.11, INK, 0.65)
    toy.oval(0, -1.72, 0.12, 0.1, CORAL, 0.55)


def rail(p, x, y, sway):
    """A clothes rail of children's things, 1.8 m long and 1.25 m tall."""
    for dx in (0, 6.8):
        p.ground(y)
        p.line(
            [(x + dx - 0.7, y + 0.2), (x + dx + 0.7, y - 0.25)], "#8a949a", 0.2, 0.08
        )
        p.line([(x + dx, y), (x + dx, y - 3.75)], "#a9b2b6", 0.2, 1.2)
    p.line([(x, y - 3.75), (x + 6.8, y - 3.75)], "#a9b2b6", 0.2, 1.25)
    things = (CORAL, "#337f92", GOLD, PINK, "#527448", BLUE)
    for i, tone in enumerate(things):
        u = x + 0.8 + 1.05 * i
        v = y - 3.6
        s = 0.12 * sway * math.sin(i * 1.7)
        p.line([(u, v - 0.2), (u, v + 0.1)], INK, 0.09, 1.2)
        if i % 3 == 1:  # dungarees
            p.poly(
                [
                    (u - 0.36, v),
                    (u + 0.36, v),
                    (u + 0.4 + s, v + 1.0),
                    (u - 0.4 + s, v + 1.0),
                ],
                tone,
                1.15,
            )
            for side in (-1, 1):
                p.line(
                    [(u + side * 0.2, v + 0.9), (u + side * 0.24 + s, v + 1.85)],
                    tone,
                    0.32,
                    0.8,
                )
        else:  # a dress or a small jacket
            p.poly(
                [
                    (u - 0.24, v),
                    (u + 0.24, v),
                    (u + 0.5 + s, v + 1.55),
                    (u - 0.5 + s, v + 1.55),
                ],
                tone,
                1.15,
            )
            p.line([(u - 0.26, v + 0.15), (u - 0.52, v + 0.75)], tone, 0.26, 1.1)
            p.line([(u + 0.26, v + 0.15), (u + 0.52, v + 0.75)], tone, 0.26, 1.1)
            p.line(
                [(u - 0.42 + s, v + 1.3), (u + 0.42 + s, v + 1.3)], LINEN, 0.13, 1.16
            )


def cuddly_toys(p, t):
    """A girl sells the bear's relations. They all dance when the train may go."""
    up = window(t, *CLEAR)
    rail(p, -7.4, -2.6, math.sin(math.tau * 2 * t))
    blanket(
        p,
        [(-7.5, 1.3), (3.2, -0.9), (8.4, 2.6), (-2.6, 5.2)],
        "#8fb7bd",
        "#6f9da6",
        "#4f7f8a",
    )
    plush(p, -4.4, 1.9, 0.5)
    plush(p, -2.5, 1.5, 0.44, PLUSH[1])
    plush(p, -0.6, 1.1, 0.5, PLUSH[2])
    plush(p, -2.5, 3.7, 0.36)
    book(p, 5.4, 2.6, GOLD)
    price(p, 2.6, 3.0)
    # She makes one of them dance above the blanket.
    beat = up * math.sin(math.tau * 8 * t)
    hands = (
        (-1.2, -2.9 - 1.5 * up + 0.25 * beat),
        (1.2, -2.9 - 1.5 * up - 0.25 * beat),
    )
    girl = person(
        p,
        4.6,
        0.6,
        4,
        facing=-1,
        size=0.72,
        lean=-0.2 + 0.12 * beat,
        gaze=0.1 - 0.08 * up,
        hands=hands,
    )
    (ax, ay), (bx, by) = girl(*hands[0]), girl(*hands[1])
    p.oval(*girl(-0.62, -5.2), 0.26, 0.4, "#766257", 0.9)
    plush(p, (ax + bx) / 2, (ay + by) / 2 + 0.75, 0.42, PLUSH[2])
    # A small customer hugs the big one and turns round to the bear.
    squeeze = 0.5 + 0.5 * math.sin(math.tau * 2 * t)
    boy = person(
        p,
        -8.6,
        3.7,
        1,
        size=0.66,
        lean=0.1 * up,
        gaze=0.08,
        hands=((0.15, -3.0), (1.0, -2.8 - 0.15 * squeeze)),
    )
    x, y = boy(0.75, -2.0)
    plush(p, x, y, 0.46)
    p.line([boy(0.5, -4.1), boy(1.2, -2.9)], "#78a69b", 0.34, 0.8)


def bunting(p, a, b, sag, flutter, tones):
    points = [
        (
            a[0] + (b[0] - a[0]) * i / 20,
            a[1] + (b[1] - a[1]) * i / 20 + sag * math.sin(math.pi * i / 20),
        )
        for i in range(21)
    ]
    p.line(points, INK, 0.12, 2.6)
    for i in range(1, 19, 3):
        x, y = points[i]
        swing = 0.16 * math.sin(flutter + i)
        p.poly(
            [points[i], points[i + 2], (x + 0.7 + swing, y + 1.35)],
            tones[i // 3 % len(tones)],
            2.4,
        )


def cake(p, x, y, tone, top, z=0.95):
    p.oval(x, y, 0.85, 0.36, "#d9e3e0", z)
    p.poly(
        [
            (x - 0.62, y - 0.62),
            (x + 0.62, y - 0.62),
            (x + 0.62, y - 0.05),
            (x - 0.62, y - 0.05),
        ],
        tone,
        z + 0.05,
    )
    p.oval(x, y - 0.06, 0.62, 0.22, tone, z + 0.05)
    p.oval(x, y - 0.62, 0.62, 0.24, top, z + 0.2)


def cake_table(p, t):
    """Waffles for the fund of the kindergarten, under a string of pennants."""
    flutter = math.tau * t
    poles = (-8.6, -0.6), (7.6, -2.4)
    for x, y in poles:
        p.ground(y)
        p.line([(x, y), (x, y - 8.6)], WOOD, 0.26, 1.5)
        p.oval(x, y - 8.6, 0.22, 0.22, GOLD, 2.9)
    bunting(
        p,
        (poles[0][0], poles[0][1] - 8.5),
        (poles[1][0], poles[1][1] - 8.5),
        1.3,
        flutter,
        (CORAL, GOLD, BLUE, LINEN, PINK, MINT),
    )
    # A father pours juice behind the table. He looks up at the all clear.
    up = window(t, *CLEAR)
    pour = window(t, 0.82, 0.88, 0.96, 1.0) + window(t, 0.0, 0.06, 0.22, 0.3)
    jug = (1.55, -3.35 - 0.75 * pour)
    father = person(
        p,
        -1.7,
        -1.7,
        5,
        hat=True,
        turn=1,
        lean=0.15 * pour,
        gaze=0.12 - 0.12 * up,
        hands=((-1.0 - 0.4 * up, -2.9 - 2.4 * up), jug),
    )
    jx, jy = father(*jug)
    # The trestle table, 2.2 m long, with a checked cloth to the knees.
    for x in (-4.6, 4.3):
        p.ground(2.1 - 0.05 * x)
        p.line([(x, 2.0), (x, -0.2)], WOOD, 0.3, 0.3)
    p.ground(2.2)
    front = [(-5.2, -0.2), (4.2, -1.1), (4.2, 0.5), (-5.2, 1.4)]
    p.poly(front, "#f3ead2", 0.55)
    for i in range(1, 10, 2):
        x = -5.2 + 0.94 * i
        p.line([(x, -0.2 - 0.09 * i), (x, 1.4 - 0.09 * i)], "#d98a7c", 0.42, 0.56)
    p.line([(-5.2, 0.65), (4.2, -0.25)], "#d98a7c", 0.3, 0.57)
    p.ground(2.2, rise=2.4)
    p.poly([(-5.2, -0.2), (-4.2, -1.75), (5.1, -2.6), (4.2, -1.1)], "#fff6e0", 0.8)
    p.ground(2.2, rise=2.4)
    cake(p, -3.5, -0.75, "#a8663f", "#6d4330")
    cake(p, -1.5, -0.95, "#f5dfae", CORAL)
    for dx in (-0.3, 0.05, 0.3):
        p.oval(-1.5 + dx, -1.63 + 0.1 * abs(dx), 0.12, 0.12, "#b7303c", 1.2)
    # Waffles on a board, cups and the cash tin.
    p.poly([(0.0, -1.0), (0.4, -1.6), (2.1, -1.75), (1.8, -1.1)], HONEY, 0.84)
    for dx in (0.45, 0.95, 1.45):
        p.oval(dx, -1.42 - 0.07 * dx, 0.34, 0.2, "#d79a48", 0.9)
        p.oval(dx, -1.5 - 0.07 * dx, 0.2, 0.09, "#fff8e8", 0.93)
    for dx in (2.7, 3.15):
        p.poly(
            [
                (dx - 0.17, -2.2),
                (dx + 0.17, -2.2),
                (dx + 0.13, -1.62),
                (dx - 0.13, -1.62),
            ],
            CORAL if dx < 3 else BLUE,
            0.95,
        )
    p.poly([(3.6, -1.9), (4.4, -1.98), (4.3, -1.45), (3.5, -1.36)], "#5b7d8c", 0.95)
    # The jug in the father's hand, over the first cup while he pours.
    p.ground(-1.7)
    p.line([(jx + 0.2, jy - 0.5), (jx + 0.3, jy + 0.5)], "#f0a53c", 0.75, 1.2)
    p.line([(jx - 0.2, jy - 0.35), (jx - 0.15, jy + 0.35)], "#fff6dc", 0.16, 1.22)
    # A boy on tiptoe holds his coin up and points at the waffles.
    wish = window(t, 0.3, 0.36, 0.62, 0.7)
    tiptoe = 0.35 * wish
    reach = (1.35, -3.3 - 1.9 * wish)
    boy = person(
        p,
        -8.2,
        4.6 - tiptoe,
        2,
        size=0.7,
        airborne=tiptoe,
        lean=0.2 * wish,
        hands=((-0.8, -2.6), reach),
        step=0.25,
    )
    x, y = boy(*reach)
    p.oval(x + 0.12, y - 0.22, 0.24, 0.24, GOLD, 1.0)
    # His sister already chews, with a waffle in both hands.
    bite = 0.5 + 0.5 * math.sin(math.tau * 3 * t)
    hold = (0.85, -3.3 - 1.0 * bite)
    sister = person(
        p,
        7.2,
        3.1,
        0,
        facing=-1,
        size=0.76,
        lean=-0.05,
        hands=((0.2, -3.2 - 0.95 * bite), hold),
    )
    x, y = sister(*hold)
    p.oval(x + 0.1, y - 0.1, 0.42, 0.26, "#d79a48", 1.3)


def haggle(t):
    """Offer, shake of the head, better offer, handshake."""
    return (
        window(t, 0.05, 0.12, 0.22, 0.28),
        window(t, 0.22, 0.27, 0.40, 0.46),
        window(t, 0.46, 0.53, 0.62, 0.67),
        window(t, 0.66, 0.74, 0.86, 0.95),
    )


def books(p, t):
    """Two fingers, a shake of the head, three fingers and a deal."""
    offer, refuse, better, deal = haggle(t)
    blanket(
        p,
        [(-9.2, -0.6), (1.4, -3.7), (9.0, 0.2), (-1.4, 3.6)],
        "#d9c7e0",
        "#b69cc4",
        "#7d6391",
    )
    book_crate(p, -5.6, -0.2, 0)
    book_crate(p, -2.4, -1.5, 3)
    for x, y, tone, turn in (
        (-3.3, 1.2, CORAL, 0.1),
        (-1.4, 0.9, "#337f92", -0.05),
        (-1.6, 2.2, GOLD, 0.0),
        (0.5, 1.9, "#527448", 0.1),
        (1.2, 0.6, PINK, 0.0),
        (3.1, 1.1, BLUE, 0.05),
    ):
        book(p, x, y, tone, turn)
    price(p, -4.2, 2.1)
    bike(p.scaled(0.8, 12.6, -0.6), 12.6, -0.6, "#4d79b3")
    # A pile of board games at the far corner.
    p.ground(-1.0)
    for i, tone in enumerate(("#337f92", CORAL, GOLD)):
        y = -1.0 - 0.36 * i
        p.poly(
            [(2.4, y - 0.36), (4.6, y - 0.62), (4.6, y - 0.2), (2.4, y)],
            tone,
            0.15 + 0.1 * i,
        )
    p.poly([(2.4, -2.08), (3.1, -2.6), (5.2, -2.78), (4.6, -2.34)], "#f0cf7d", 0.5)
    # The bookseller sits on the blanket, arms folded until the price is right.
    shake = refuse * math.sin(math.tau * 14 * t)
    seller = person(
        p,
        7.2,
        2.2,
        3,
        facing=-1,
        seated=True,
        size=0.76,
        lean=-0.2 * deal + 0.16 * shake,
        turn=-1 if refuse > 0.5 and shake > 0.4 else 1,
        hands=((-0.5 + 0.2 * deal, -2.9), (0.8 + 1.3 * deal, -2.9 - 0.6 * deal)),
    )
    p.oval(*seller(0.05, -5.85), 0.62, 0.28, "#c8503f", 1.1)
    p.line([seller(0.1, -5.72), seller(1.05, -5.6)], "#a53c30", 0.2, 1.12)
    # The customer stands in front with an atlas under the arm.
    show = max(offer, better)
    arm = (1.25 + 0.95 * deal, -3.0 - 2.1 * show - 1.6 * deal)
    buyer = person(
        p,
        2.4,
        4.3,
        1,
        size=0.74,
        lean=0.16 + 0.22 * deal,
        hands=((-0.75, -2.8), arm),
        gaze=-0.05 * show,
    )
    x, y = buyer(*arm)
    for i in range(2 + (better > offer)):  # fingers
        if show > 0.5:
            p.line(
                [(x - 0.12 + 0.17 * i, y - 0.1), (x - 0.2 + 0.26 * i, y - 0.62)],
                "#bc815d",
                0.13,
                1.3,
            )
    x, y = buyer(-0.85, -2.7)
    p.poly(
        [
            (x - 0.5, y - 0.6),
            (x + 0.4, y - 0.75),
            (x + 0.5, y + 0.45),
            (x - 0.4, y + 0.6),
        ],
        "#337f92",
        0.9,
    )
    p.oval(x, y - 0.05, 0.22, 0.24, "#8fc49a", 0.92)


def robot(p, x, y, lift=0.0, arms=0.0):
    """A tin robot. The toy stall draws it 0.5 m tall."""
    p.ground(y)
    y -= lift
    for dx in (-0.2, 0.2):
        p.line([(x + dx, y), (x + dx, y - 0.4)], "#5d6a70", 0.2, 0.1)
    p.poly(
        [
            (x - 0.42, y - 1.0),
            (x + 0.42, y - 1.0),
            (x + 0.38, y - 0.35),
            (x - 0.38, y - 0.35),
        ],
        "#9db4bd",
        0.3,
    )
    p.oval(x, y - 0.68, 0.16, 0.14, CORAL, 0.32)
    for side in (-1, 1):
        p.line(
            [(x + side * 0.42, y - 0.9), (x + side * 0.72, y - 0.6 - 0.6 * arms)],
            "#5d6a70",
            0.17,
            0.3,
        )
    p.poly(
        [
            (x - 0.3, y - 1.5),
            (x + 0.3, y - 1.5),
            (x + 0.3, y - 1.05),
            (x - 0.3, y - 1.05),
        ],
        "#c3d2d6",
        0.42,
    )
    for side in (-1, 1):
        p.oval(x + side * 0.13, y - 1.3, 0.08, 0.08, "#f3c443", 0.44)
    p.line([(x, y - 1.5), (x, y - 1.8)], "#5d6a70", 0.1, 0.5)
    p.oval(x, y - 1.82, 0.1, 0.1, CORAL, 0.52)


def toy_car(p, x, y, tone):
    p.ground(y)
    for dx in (-0.4, 0.4):
        p.oval(x + dx, y - 0.12, 0.17, 0.17, INK, 0.05)
    p.line([(x - 0.6, y - 0.32), (x + 0.6, y - 0.32)], tone, 0.34, 0.12)
    p.line([(x - 0.25, y - 0.58), (x + 0.2, y - 0.58)], LINEN, 0.28, 0.2)


def toys(p, t):
    """Two brothers sell the contents of their room. The robot marches for a buyer."""
    blanket(
        p,
        [(-9.6, 0.4), (0.8, -2.6), (9.4, 0.6), (-1.0, 4.0)],
        "#f0b98f",
        "#e09a70",
        "#a5573e",
    )
    # Building bricks, a truck, a doll's house and a ball at the far side.
    p.ground(-0.9)
    home = p.scaled(0.62, 0, -0.9)
    home.poly([(-1.6, -3.1), (1.4, -3.4), (1.4, -1.2), (-1.6, -0.9)], "#f1d9a8", 0.35)
    home.poly([(-2.0, -3.0), (-0.1, -4.6), (1.8, -3.4)], CORAL, 0.8)
    for x, y in ((-1.0, -2.4), (0.5, -2.55), (0.5, -1.6)):
        home.poly(
            [
                (x - 0.3, y - 0.3),
                (x + 0.3, y - 0.33),
                (x + 0.3, y + 0.22),
                (x - 0.3, y + 0.25),
            ],
            "#4d7f98",
            0.4,
        )
    home.poly([(-1.25, -1.9), (-0.65, -1.96), (-0.65, -1.0), (-1.25, -0.93)], WOOD, 0.4)
    toy_car(p, -4.9, 0.7, "#c82f29")
    toy_car(p, -3.2, 1.5, "#186fa0")
    for i, (x, y, tone) in enumerate(
        ((-6.4, 0.4, GOLD), (-5.9, 0.1, BLUE), (-6.15, -0.35, CORAL))
    ):
        p.ground(0.5)
        p.poly(
            [
                (x - 0.28, y - 0.34),
                (x + 0.28, y - 0.38),
                (x + 0.28, y + 0.12),
                (x - 0.28, y + 0.16),
            ],
            tone,
            0.15 + 0.15 * (i == 2),
        )
    ball(p, 4.9, -0.4)
    price(p, 0.4, 3.0, BLUE)
    # The robot marches two steps forward and is carried back by its owner.
    march = ease(t, 0.08, 0.40) - ease(t, 0.74, 0.92)
    held = window(t, 0.70, 0.76, 0.90, 0.96)
    step = abs(math.sin(math.tau * 9 * t)) * 0.16 * (0.08 < t < 0.40)
    rx = 3.1 - 1.5 * march
    robot(
        p.scaled(0.8, rx, 1.6),
        rx,
        1.6,
        step + 0.75 * held,
        abs(math.sin(math.tau * 4.5 * t)) * (t < 0.4),
    )
    # The older brother kneels beside it and lifts it home again.
    lean = -0.25 - 0.95 * held
    # His hand closes on the robot's arm wherever it has walked to.
    far = (5.2 + 0.48 * lean - rx - 0.3) / 0.76
    grip = (1.1 + (far - 1.1) * held, -2.5 + 0.1 * held)
    older = person(
        p,
        5.2,
        2.2,
        5,
        facing=-1,
        seated=True,
        size=0.76,
        lean=lean,
        gaze=0.1,
        hands=((-0.6, -2.4), grip),
    )
    p.oval(*older(-0.05, -5.8), 0.5, 0.26, "#574237", 1.1)
    # The younger one is proud of it: both arms up when it has arrived.
    cheer = window(t, 0.40, 0.46, 0.60, 0.70)
    bob = cheer * abs(math.sin(math.tau * 6 * t)) * 0.5
    person(
        p,
        3.9,
        -2.6 - bob,
        0,
        facing=-1,
        size=0.66,
        airborne=bob,
        hands=((-1.0, -2.8 - 2.6 * cheer), (1.0, -2.8 - 2.6 * cheer)),
    )
    # The buyer has squatted down with her purse and claps for it.
    clap = cheer * math.sin(math.tau * 10 * t)
    buyer = person(
        p,
        -7.6,
        4.3,
        4,
        seated=True,
        size=0.72,
        lean=0.2 + 0.15 * march,
        hands=(
            (0.7 - 0.35 * clap, -3.2 - 0.5 * cheer),
            (1.3 + 0.25 * clap, -3.2 - 0.5 * cheer),
        ),
    )
    for dx in (-0.62, 0.05):
        x, y = buyer(dx, -5.35)
        p.oval(x, y, 0.22, 0.36, "#766257", 0.95 if dx < 0 else 0.7)


def pram(p, x, y, rock=0.0):
    """A pram with its hood up, 1.05 m to the handle and 1 m long."""
    p.ground(y)
    for dx, dy in ((-1.1, -0.45), (1.5, -0.6)):
        p.oval(x + dx, y + dy, 0.42, 0.44, "#6a6662", 0.2)
    p.line([(x - 1.4, y - 0.5), (x + 0.9, y - 1.6)], "#8a949a", 0.17, 0.4)
    p.line([(x + 1.2, y - 0.5), (x - 0.9, y - 1.6)], "#8a949a", 0.17, 0.4)
    for dx in (-1.4, 1.2):
        p.oval(x + dx, y - 0.45, 0.46, 0.46, INK, 0.2)
        p.oval(x + dx, y - 0.45, 0.2, 0.2, "#c9d0d2", 0.22)
    s = 0.12 * rock
    p.poly(
        [
            (x - 1.75 + s, y - 2.15),
            (x + 1.6 + s, y - 2.15),
            (x + 1.15, y - 1.25),
            (x - 1.3, y - 1.25),
        ],
        "#3f7f86",
        0.6,
    )
    p.oval(x + 0.75 + s, y - 2.2, 1.0, 1.05, "#3f7f86", 0.85)
    p.poly(
        [(x - 0.4 + s, y - 2.15), (x + 0.75 + s, y - 2.2), (x + 0.1 + s, y - 3.05)],
        "#2f656c",
        0.86,
    )
    p.line([(x - 1.7 + s, y - 2.15), (x - 0.35 + s, y - 2.2)], "#f5ecd8", 0.36, 0.75)
    p.line(
        [(x - 1.55, y - 1.7), (x - 2.35, y - 3.1), (x - 2.7, y - 3.05)],
        "#5a6266",
        0.2,
        0.9,
    )


def family(p, t):
    """A toddler has seen the train. Mother parks the pram and grandpa pays."""
    up = window(t, *CLEAR)
    hop = up * abs(math.sin(math.tau * 5 * t)) * 0.75
    rock = math.sin(math.tau * 2 * t)
    pram(p, -2.6, 1.8, rock)
    mother = person(
        p,
        -6.9,
        1.7,
        1,
        lean=0.1 + 0.04 * rock,
        turn=1,
        gaze=0.06,
        hands=((-0.6 + 1.7 * up, -3.0 - 0.9 * up), (1.4, -3.05)),
    )
    p.oval(*mother(-0.62, -5.0), 0.3, 0.62, "#483932", 1.1)
    # The toddler bounces and points at the engine, the balloon follows.
    point = (1.25, -2.9 - 2.2 * up)
    child = person(
        p,
        3.0,
        0.9 - hop,
        0,
        facing=-1,
        size=0.58,
        airborne=hop,
        lean=-0.16 * up,
        hands=((-0.75, -2.8), point),
    )
    x, y = child(-0.75, -2.8)
    sway = math.sin(math.tau * t)
    bx, by = x + 1.1 + 0.5 * sway, y - 6.2 + 0.8 * hop
    p.line([(x, y), (x + 0.3, y - 2.0), (bx, by + 1.0)], "#775355", 0.1, 1.6)
    p.oval(bx, by, 0.92, 1.08, "#e2a52f", 2.3)
    p.oval(bx - 0.3, by - 0.4, 0.2, 0.28, "#fbe3a6", 2.35)
    # Grandfather counts coins into his palm and looks up over them.
    count = math.sin(math.tau * 4 * t) * (1 - up)
    grandpa = person(
        p,
        8.2,
        2.6,
        3,
        facing=-1,
        hat=True,
        lean=-0.12,
        gaze=0.14 * (1 - up),
        hands=((-0.2, -3.2), (1.05, -3.35 + 0.25 * count)),
    )
    x, y = grandpa(1.0, -3.15)
    p.oval(x, y, 0.36, 0.2, GOLD, 1.0)


def carton(p, x, y, w=2.2):
    """An emptied removal box with two open flaps, 0.55 m wide."""
    p.ground(y)
    p.poly([(x, y - 1.35), (x + w, y - 1.6), (x + w, y - 0.2), (x, y)], "#c79a63", 0.3)
    p.poly(
        [(x, y - 1.35), (x + 0.7, y - 2.0), (x + w + 0.6, y - 2.2), (x + w, y - 1.6)],
        "#8f6b42",
        0.35,
    )
    p.poly(
        [(x, y - 1.35), (x - 0.8, y - 1.15), (x - 0.75, y - 0.85), (x, y - 1.1)],
        "#d8b07b",
        0.36,
    )
    p.line([(x + 0.5, y - 0.7), (x + 1.5, y - 0.82)], "#7d5c38", 0.16, 0.32)


def scooter(p, x, y, tone):
    """A child's scooter lying in the grass, 0.8 m long."""
    p.ground()
    p.line([(x - 1.3, y + 0.2), (x + 1.2, y - 0.35)], tone, 0.36, 0.04)
    p.line([(x + 1.2, y - 0.35), (x + 2.3, y - 1.5)], "#8a949a", 0.2, 0.05)
    p.line([(x + 1.8, y - 1.75), (x + 2.8, y - 1.3)], INK, 0.22, 0.06)
    for dx, dy in ((-1.4, 0.22), (1.5, -0.4)):
        p.oval(x + dx, y + dy, 0.36, 0.2, INK, 0.05)


def lawn(p):
    """What the stallholders left in the grass between their blankets."""
    p.ground()
    # The lawn rises to the east. Beyond column 13 the survey would cut flat
    # marks, so the far stalls keep theirs in their own cells.
    for i, (x, y) in enumerate(
        ((-15, 21), (-11, -9.5), (6, 20.5), (-33, 14), (-27, 20))
    ):
        tuft(p, x, y, (LINEN, GOLD, LINEN)[i % 3])
    scooter(p, -10.8, 19.5, CORAL)
    carton(p, 11.3, -13.6)
    carton(p, -35.0, 15.0, 1.9)
    # A satchel, a lost marble and leaflets in the grass.
    for x, y in ((-9.5, -4.6), (12.0, 0.6)):
        p.poly(
            [(x - 0.5, y), (x + 0.2, y - 0.3), (x + 0.6, y), (x - 0.1, y + 0.32)],
            LINEN,
            0.03,
        )
    for x, y, tone in (
        (-10.8, 10.6, "#2f7fa3"),
        (-10.1, 11.1, GOLD),
        (-9.6, 10.5, LEAF),
    ):
        p.oval(x, y, 0.16, 0.13, tone, 0.04)


ACTS = {
    "kuscheltiere": cuddly_toys,
    "kuchen": cake_table,
    "buecher": books,
    "spielzeug": toys,
    "kinderwagen": family,
}
DRESSING = {
    "baerenexpress": Dressing(
        area=(-38, -17, 59, 40),
        ground=lawn,
        parts=tuple(
            Part(name, metres(*CELLS[name]), act) for name, act in ACTS.items()
        ),
    )
}
