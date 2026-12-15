"""The rest of the Saturday market around the apple stall on the Rathausplatz.

Stalls, traders and shoppers are fictional. They stand on the surveyed paving
inside the OSM marketplace, clear of the walkers' path along its southern
edge. Offsets are native pixels about the anchor of `market_scene.SITE`.
"""

import math

from cosmic_scenes import emmental
from dressing_props import crate, ease
from market_scene import RIBBON, STRIPE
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

# Ground anchors of the companion cells.
CELLS = {
    "hutstand": (-18.0, -5.0),
    "baecker": (31.0, -9.0),
    "gemuese": (22.0, -22.5),
    "wurst": (57.0, -12.0),
    "musik": (49.0, -26.0),
}
EAVE, COUNTER = 7.6, 2.6  # 2.5 m and 0.87 m above the paving
STRAW, BRIM = HONEY, "#fbda8d"
PAPER = "#e9d7b0"
BAG = "#eedcb4"


def dark(colour, factor=0.84):
    r, g, b = bytes.fromhex(colour.lstrip("#"))
    return f"#{round(r * factor):02x}{round(g * factor):02x}{round(b * factor):02x}"


def awning(p, x0, x1, eave, colours, z=2.5):
    """A striped pitched roof with a scalloped valance on the near eave."""
    count = max(2, round((x1 - x0) / 0.95))
    w = (x1 - x0) / count
    for i in range(count):
        x = x0 + i * w
        front = colours[i % len(colours)]
        ridge = [(x + 0.8, eave - 2.3), (x + 0.8 + w, eave - 2.3)]
        p.poly(
            [*ridge, (x + w + 1.3, eave - 1.7), (x + 1.3, eave - 1.7)],
            dark(front),
            z + 0.2,
        )
        p.poly([(x, eave), *ridge, (x + w, eave)], front, z)
        p.oval(x + w / 2, eave + 0.03, w / 2, 0.39, front, z - 0.3)
    p.line([(x0, eave), (x1, eave)], dark(colours[0], 0.7), 0.09, z - 0.2)


def counter(p, x0, x1, y, cloth, top=HONEY):
    """Trestle counter: a cloth apron below a board that recedes 0.45 m."""
    p.poly(
        [
            (x0, y - COUNTER),
            (x1, y - COUNTER),
            (x1 + 0.45, y - COUNTER - 1.0),
            (x0 + 0.45, y - COUNTER - 1.0),
        ],
        top,
        0.95,
    )
    p.poly(
        [(x0, y - COUNTER), (x1, y - COUNTER), (x1, y - 0.25), (x0, y - 0.25)],
        cloth,
        0.5,
    )
    for i in range(1, round((x1 - x0) / 2)):
        x = x0 + i * 2
        p.line([(x, y - COUNTER + 0.1), (x, y - 0.3)], dark(cloth, 0.88), 0.12, 0.5)


def frame(p, x0, x1, y, part):
    """Rear and front posts of a stall, 2.5 m to the eave."""
    if part == "rear":
        for x in (x0 + 0.75, x1 + 0.3):
            p.line([(x, y - 1.0), (x, y - EAVE - 0.6)], dark(WOOD), 0.24, 1.3)
    else:
        for x in (x0 + 0.2, x1 - 0.2):
            p.line([(x, y), (x, y - EAVE)], WOOD, 0.3, 1.2)


def basket(p, x, y, tone=HONEY, fill=None):
    """A shopping basket hanging from a hand at (x, y)."""
    p.line([(x - 0.4, y + 0.6), (x, y), (x + 0.4, y + 0.6)], WOOD, 0.13, 0.5)
    p.poly(
        [
            (x - 0.62, y + 0.55),
            (x + 0.62, y + 0.55),
            (x + 0.45, y + 1.35),
            (x - 0.45, y + 1.35),
        ],
        tone,
        0.35,
    )
    p.line([(x - 0.5, y + 0.95), (x + 0.5, y + 0.95)], dark(tone), 0.12, 0.36)
    if fill:
        p.oval(x - 0.15, y + 0.5, 0.32, 0.24, fill, 0.45)
        p.oval(x + 0.25, y + 0.45, 0.26, 0.22, LEAF, 0.46)


def straw_hat(p, x, y, z=1.4, ribbon=RIBBON):
    """The helper's hat from the apple stall: straw crown, ribbon and brim."""
    p.poly(
        [(x - 0.55, y), (x - 0.42, y - 0.55), (x + 0.42, y - 0.55), (x + 0.55, y)],
        STRAW,
        z,
    )
    p.line([(x - 0.52, y - 0.14), (x + 0.52, y - 0.14)], ribbon, 0.2, z + 0.01)
    p.line([(x - 0.85, y), (x + 0.85, y)], BRIM, 0.19, z + 0.03)


def loaf(p, x, y, z=1.1):
    p.oval(x, y, 0.62, 0.36, "#a8672f", z)
    p.oval(x - 0.05, y - 0.08, 0.5, 0.24, "#c98a45", z + 0.01)
    for dx in (-0.25, 0.0, 0.25):
        p.line(
            [(x + dx - 0.08, y - 0.2), (x + dx + 0.08, y + 0.02)],
            "#e9c88a",
            0.08,
            z + 0.02,
        )


def pretzel(p, x, y, z=1.6):
    p.oval(x, y, 0.5, 0.42, "#8f5226", z)
    p.oval(x, y + 0.03, 0.3, 0.22, PAPER, z)
    p.line([(x - 0.3, y + 0.25), (x + 0.18, y - 0.2)], "#8f5226", 0.14, z + 0.01)
    p.line([(x + 0.3, y + 0.25), (x - 0.18, y - 0.2)], "#8f5226", 0.14, z + 0.01)


def bakery(p, x0, y):
    """Bread stall, 2.4 m wide, with a rail of pretzels under the awning."""
    x1 = x0 + 9.0
    p.ground(y)
    frame(p, x0, x1, y, "rear")
    # Shelf of loaves on the back wall.
    p.poly(
        [
            (x0 + 1.0, y - 6.2),
            (x1 + 0.2, y - 6.2),
            (x1 + 0.2, y - 3.5),
            (x0 + 1.0, y - 3.5),
        ],
        "#7a5a43",
        1.0,
    )
    for i in range(4):
        loaf(p, x0 + 2.0 + i * 1.9, y - 5.4, 1.02)
    return x1


def bakery_front(p, x0, y):
    x1 = x0 + 9.0
    counter(p, x0, x1, y, "#b7773f")
    for i in range(4):
        loaf(p, x0 + 1.0 + i * 1.55, y - COUNTER - 0.5 - 0.12 * (i % 2))
    # A basket of rolls at the end of the board.
    p.poly(
        [
            (x1 - 2.3, y - COUNTER - 0.2),
            (x1 - 0.3, y - COUNTER - 0.2),
            (x1 - 0.5, y - COUNTER - 1.0),
            (x1 - 2.1, y - COUNTER - 1.0),
        ],
        WOOD,
        1.1,
    )
    for dx in (-1.9, -1.3, -0.75):
        p.oval(x1 + dx, y - COUNTER - 1.05, 0.33, 0.26, "#dba55c", 1.2)
    frame(p, x0, x1, y, "front")
    p.line([(x0 + 0.2, y - EAVE + 1.0), (x1 - 0.2, y - EAVE + 1.0)], WOOD, 0.14, 2.2)
    for i in range(3):
        pretzel(p, x0 + 1.6 + i * 1.5, y - EAVE + 1.55, 2.1)
    awning(p, x0 - 0.4, x1 + 0.4, y - EAVE, ("#d99a3a", LINEN))


def trailer(p, x0, y):
    """A cheese van's sales trailer, 3 m long, with its hatch propped open."""
    x1 = x0 + 11.4
    p.ground(y)
    for x in (x0 + 2.6, x1 - 2.6):
        p.oval(x, y - 0.75, 0.95, 0.8, INK, 0.2)
        p.oval(x, y - 0.75, 0.42, 0.36, "#9aa3a3", 0.21)
    p.line([(x1, y - 1.5), (x1 + 2.0, y - 1.2), (x1 + 2.0, y - 0.1)], INK, 0.22, 0.4)
    body = "#f1ead8"
    p.poly([(x0, y - 8.6), (x1, y - 8.6), (x1, y - 1.3), (x0, y - 1.3)], body, 1.5)
    p.poly(
        [(x0, y - 8.6), (x1, y - 8.6), (x1 + 0.9, y - 9.5), (x0 + 0.9, y - 9.5)],
        "#fbf6ea",
        2.9,
    )
    p.poly([(x0, y - 2.3), (x1, y - 2.3), (x1, y - 1.3), (x0, y - 1.3)], "#3f7f6c", 0.6)
    # Dark interior behind the hatch.
    p.poly(
        [
            (x0 + 1.0, y - 7.9),
            (x1 - 2.6, y - 7.9),
            (x1 - 2.6, y - 3.9),
            (x0 + 1.0, y - 3.9),
        ],
        "#4d4a44",
        1.55,
    )
    # A painted wedge of cheese beside the hatch.
    p.poly(
        [
            (x1 - 2.1, y - 4.6),
            (x1 - 0.5, y - 4.9),
            (x1 - 0.5, y - 5.8),
            (x1 - 2.1, y - 5.5),
        ],
        "#ffcc36",
        1.6,
    )
    p.oval(x1 - 1.5, y - 5.25, 0.17, 0.15, "#df8a1b", 1.61)
    p.oval(x1 - 0.95, y - 5.3, 0.12, 0.11, "#df8a1b", 1.61)
    return x1


def trailer_front(p, x0, y):
    x1 = x0 + 11.4
    # Display shelf with three wheels, a red-waxed ball and the saucer's wedge.
    p.poly(
        [
            (x0 + 0.6, y - 3.9),
            (x1 - 2.2, y - 3.9),
            (x1 - 2.6, y - 4.6),
            (x0 + 1.0, y - 4.6),
        ],
        "#d9d2bf",
        1.3,
    )
    for i, tone in enumerate(("#f2c84b", "#e9b23a", "#f6dc7a")):
        x = x0 + 2.0 + i * 1.7
        p.oval(x, y - 4.55, 0.72, 0.34, dark(tone), 1.32)
        p.oval(x, y - 4.75, 0.72, 0.34, tone, 1.34)
    p.oval(x0 + 6.9, y - 4.7, 0.42, 0.4, "#b8323a", 1.35)
    emmental(p.scaled(0.6, x0 + 8.1, y - 4.25, 1.3), x0 + 8.1, y - 4.25, 1.36)
    # The flap is level, 2.5 m up, on two stays.
    p.ground(y, rise=7.5)
    p.poly(
        [
            (x0 + 0.9, y - 8.3),
            (x1 - 2.5, y - 8.3),
            (x1 - 1.7, y - 7.3),
            (x0 + 0.1, y - 7.3),
        ],
        "#3f7f6c",
        2.5,
    )
    p.poly(
        [
            (x0 + 0.1, y - 7.3),
            (x1 - 1.7, y - 7.3),
            (x1 - 1.7, y - 6.95),
            (x0 + 0.1, y - 6.95),
        ],
        LINEN,
        2.5,
    )
    p.ground(y)
    for x in (x0 + 0.5, x1 - 2.1):
        p.line([(x, y - 7.1), (x + 0.4, y - 4.5)], "#9aa3a3", 0.1, 1.6)


def greengrocer(p, x0, y):
    x1 = x0 + 9.5
    p.ground(y)
    frame(p, x0, x1, y, "rear")
    return x1


def greengrocer_front(p, x0, y):
    """Slanted crates of carrots, cabbages and tomatoes, 2.5 m wide."""
    x1 = x0 + 9.5
    counter(p, x0, x1, y, "#4f7d59", top=WOOD)
    for i, (tone, leaf) in enumerate(
        (
            ("#e8862e", LEAF),
            ("#9cc26a", "#6f9a4f"),
            ("#d5412f", LEAF),
            ("#f1d6a2", "#b9914f"),
        )
    ):
        x = x0 + 0.35 + i * 2.3
        p.poly(
            [
                (x, y - COUNTER + 0.1),
                (x + 2.05, y - COUNTER + 0.1),
                (x + 2.4, y - COUNTER - 1.3),
                (x + 0.35, y - COUNTER - 1.3),
            ],
            dark(WOOD, 0.9),
            1.0,
        )
        for j in range(6):
            row, col = divmod(j, 3)
            u = x + 0.55 + 0.62 * col + 0.14 * row
            v = y - COUNTER - 0.2 - 0.55 * row
            p.oval(u, v, 0.3, 0.3, tone, 1.1)
            if i == 0:
                p.line([(u, v - 0.2), (u + 0.1, v - 0.5)], leaf, 0.13, 1.12)
            elif i == 1:
                p.oval(u - 0.05, v - 0.05, 0.16, 0.16, leaf, 1.12)
    frame(p, x0, x1, y, "front")
    # A hanging scale, as at the apple stall.
    p.line([(x0 + 7.9, y - EAVE), (x0 + 7.9, y - EAVE + 1.1)], INK, 0.12, 2.1)
    p.oval(x0 + 7.9, y - EAVE + 1.5, 0.55, 0.58, "#3b6359", 1.9)
    p.oval(x0 + 7.9, y - EAVE + 1.5, 0.4, 0.42, LINEN, 1.9)
    awning(p, x0 - 0.4, x1 + 0.4, y - EAVE, ("#4f8f6a", LINEN))


def parasol(p, x, y, top, colours, radius=3.9):
    """A market parasol on a pole standing on native row y."""
    p.ground(y)
    p.line([(x, y), (x, y - top)], WOOD, 0.22, 1.3)
    rim = [
        (
            x + radius * math.cos(i * math.pi / 4),
            y - top + 1.6 + 1.3 * math.sin(i * math.pi / 4),
        )
        for i in range(9)
    ]
    for i in range(8):
        p.poly([rim[i], rim[i + 1], (x, y - top)], colours[i % len(colours)], 2.4)
    p.oval(x, y - top, 0.18, 0.15, WOOD, 2.8)


def honey_table(p, x0, y):
    """Jars of honey and trays of eggs on a cloth-covered table, 1.8 m wide."""
    x1 = x0 + 7.0
    counter(p, x0, x1, y, "#e0b84a", top=LINEN)
    for row, count in enumerate((4, 3, 2)):
        for i in range(count):
            x = x0 + 0.9 + 0.8 * i + 0.4 * row
            v = y - COUNTER - 0.35 - 0.62 * row
            p.poly(
                [(x - 0.3, v), (x + 0.3, v), (x + 0.3, v - 0.55), (x - 0.3, v - 0.55)],
                "#d98f1d",
                1.1 + row * 0.2,
            )
            p.line(
                [(x - 0.3, v - 0.58), (x + 0.3, v - 0.58)],
                LINEN,
                0.14,
                1.12 + row * 0.2,
            )
    for i in range(2):
        x = x0 + 4.6 + i * 1.15
        p.poly(
            [
                (x - 0.5, y - COUNTER - 0.2),
                (x + 0.5, y - COUNTER - 0.2),
                (x + 0.6, y - COUNTER - 0.75),
                (x - 0.4, y - COUNTER - 0.75),
            ],
            "#b7a98f",
            1.1,
        )
        for dx in (-0.2, 0.2):
            p.oval(x + dx, y - COUNTER - 0.62, 0.17, 0.2, "#f4e6cf", 1.15)


def butcher(p, x0, y):
    x1 = x0 + 9.0
    p.ground(y)
    frame(p, x0, x1, y, "rear")
    p.poly(
        [
            (x0 + 1.0, y - 6.0),
            (x1 + 0.2, y - 6.0),
            (x1 + 0.2, y - 3.5),
            (x0 + 1.0, y - 3.5),
        ],
        "#8d3f3b",
        1.0,
    )
    return x1


def sausages(p, x0, y, sway=0.0):
    """Smoked sausages on a rail under the eave."""
    p.line([(x0 + 0.2, y - EAVE + 0.9), (x0 + 5.6, y - EAVE + 0.9)], WOOD, 0.14, 2.2)
    for i in range(4):
        x = x0 + 1.0 + i * 1.25
        tone = ("#8a3a2c", "#a4553a")[i % 2]
        p.line(
            [(x, y - EAVE + 0.9), (x + 0.12 * sway * (i % 2), y - EAVE + 2.5)],
            tone,
            0.36,
            2.0,
        )
        p.line(
            [
                (x + 0.45, y - EAVE + 0.9),
                (x + 0.45 + 0.12 * sway * (i % 2), y - EAVE + 2.2),
            ],
            tone,
            0.3,
            2.0,
        )


def butcher_front(p, x0, y):
    x1 = x0 + 9.0
    counter(p, x0, x1, y, LINEN, top="#d9d2bf")
    for i in range(3):
        x = x0 + 1.3 + i * 2.2
        p.oval(x, y - COUNTER - 0.5, 0.8, 0.36, "#c9c2b0", 1.05)
        p.oval(
            x - 0.2,
            y - COUNTER - 0.58,
            0.36,
            0.22,
            ("#b8433d", "#e0a3a0", "#9c5a3c")[i],
            1.1,
        )
        p.oval(
            x + 0.3,
            y - COUNTER - 0.5,
            0.3,
            0.2,
            ("#d9736b", "#b8433d", "#c98a45")[i],
            1.1,
        )
    frame(p, x0, x1, y, "front")
    awning(p, x0 - 0.4, x1 + 0.4, y - EAVE, ("#c23b3b", LINEN))


def herb_stand(p, x0, y):
    """Stepped shelves of potted herbs and seedlings, 1.9 m wide."""
    p.ground(y)
    for step in range(3):
        v = y - 1.0 - step * 1.25
        left = x0 + step * 0.35
        p.poly(
            [(left, v), (x0 + 7.2, v), (x0 + 7.2, v + 1.0), (left, v + 1.0)],
            dark(WOOD, 0.9 + 0.06 * step),
            0.3 + step * 0.4,
        )
        p.line([(left, v), (x0 + 7.2, v)], HONEY, 0.2, 0.32 + step * 0.4)
        for i in range(5 - step):
            x = left + 0.75 + i * 1.35
            p.poly(
                [
                    (x - 0.36, v - 0.6),
                    (x + 0.36, v - 0.6),
                    (x + 0.26, v),
                    (x - 0.26, v),
                ],
                "#b9623f",
                0.5 + step * 0.4,
            )
            tone = (LEAF, MINT, "#6f9a4f")[(i + step) % 3]
            p.oval(x, v - 0.85, 0.44, 0.36, tone, 0.6 + step * 0.4)
            if (i + step) % 4 == 0:
                p.oval(
                    x + 0.1,
                    v - 1.0,
                    0.16,
                    0.14,
                    (PINK, GOLD)[step % 2],
                    0.62 + step * 0.4,
                )


def hat_tree(p, x, y):
    """A stand of straw hats, 1.9 m tall, and a table with a stack of them."""
    p.ground(y)
    p.line([(x - 0.9, y), (x, y - 0.6), (x + 0.9, y)], WOOD, 0.22, 0.2)
    p.line([(x, y - 0.5), (x, y - 5.7)], WOOD, 0.24, 1.0)
    for i, (dx, dy) in enumerate(
        ((-1.25, -4.9), (1.25, -4.3), (-1.2, -3.2), (1.2, -2.6))
    ):
        p.line([(x, y + dy + 0.3), (x + dx * 0.6, y + dy)], WOOD, 0.14, 1.0)
        straw_hat(
            p.scaled(1.3, x + dx, y + dy),
            x + dx,
            y + dy,
            1.2,
            (RIBBON, STRIPE, RIBBON, LEAF)[i],
        )
    straw_hat(p.scaled(1.3, x, y - 5.7), x, y - 5.7, 1.9, STRIPE)


def dog(p, x, y, t, facing=1):
    """A terrier begging upright and jumping for a sausage, at painter size."""
    hop = (
        max(0.0, math.sin(math.pi * ease(t % 0.5, 0.3, 0.46) ** 0.8))
        if t % 0.5 > 0.3
        else 0.0
    )
    wag = math.sin(math.tau * 12 * t)
    coat, shade = "#e6dccb", "#8a5a3c"
    lift = 1.5 * hop

    def at(a, b):
        return x + a * facing, y + b - lift

    p.ground(y)
    # Sitting upright on its haunches, forepaws in the air.
    p.oval(*at(-0.5, -0.55), 0.75, 0.6, coat, 0.2 + lift / 3)
    p.line([at(-0.35, -0.6), at(0.15, -1.75)], coat, 0.85, 0.4 + lift / 3)
    p.line([at(-1.1, -0.7), at(-1.6 - 0.2 * wag, -1.5)], shade, 0.2, 0.3 + lift / 3)
    for dy in (-1.2, -1.45):
        p.line(
            [at(0.2, dy), at(0.75, dy - 0.3 - 0.15 * wag)], coat, 0.2, 0.5 + lift / 3
        )
    p.oval(*at(0.35, -2.2), 0.5, 0.46, coat, 0.7 + lift / 3)
    p.oval(*at(0.05, -2.3), 0.28, 0.4, shade, 0.72 + lift / 3)
    p.line([at(0.6, -2.3), at(1.0, -2.5)], coat, 0.3, 0.7 + lift / 3)
    p.oval(*at(1.05, -2.52), 0.11, 0.1, INK, 0.74 + lift / 3)
    p.oval(*at(0.55, -2.38), 0.07, 0.07, INK, 0.74 + lift / 3)
    for dx in (-0.75, -0.2):
        p.oval(*at(dx, -0.05 + lift * 0.0), 0.26, 0.14, shade, 0.1 + lift / 3)


def hat_stand(p, phase):
    """A shopper tries on the hat that the apple stall's helper wears."""
    hat_tree(p, -6.0, 1.0)
    # The trader sits behind her table under one of her own hats.
    person(
        p,
        0.4,
        -1.5,
        4,
        hat=True,
        seated=True,
        hands=((-0.9, -2.6), (1.0, -2.7)),
        gaze=0.06,
    )
    # Trestle table with two stacks.
    p.ground(-0.6)
    for x in (-2.4, 2.9):
        p.line([(x, -0.6), (x, -3.0)], WOOD, 0.26, 0.4)
    p.poly([(-3.2, -3.0), (3.5, -3.0), (4.0, -3.9), (-2.7, -3.9)], "#c9a36b", 0.95)
    p.poly([(-3.2, -3.0), (3.5, -3.0), (3.5, -2.6), (-3.2, -2.6)], dark("#c9a36b"), 0.9)
    for i in range(3):
        straw_hat(p, -1.3, -3.5 - 0.3 * i, 1.0 + 0.1 * i, (LEAF, RIBBON, STRIPE)[i])
    straw_hat(p, 1.5, -3.5, 1.0, RIBBON)
    # On with the hat, a look to either side, and off again.
    on = ease(phase, 0.08, 0.26) - ease(phase, 0.72, 0.9)
    turn = math.sin(math.tau * (phase - 0.26) / 0.23) if 0.26 < phase < 0.72 else 0.0
    x, y = 8.2, 2.2
    rest, head = (1.25, -2.9), (0.35, -5.55)
    hand = (
        rest[0] + (head[0] - rest[0]) * on,
        rest[1] + (head[1] - rest[1]) * on - 0.9 * math.sin(math.pi * on),
    )
    at = person(
        p,
        x,
        y,
        0,
        facing=-1,
        hands=((-0.95, -2.45), hand),
        lean=-0.12 * turn,
        gaze=0.05 * turn,
    )
    hx, hy = at(*hand)
    worn = on > 0.97
    if worn:
        hx, hy = at(0.03, -5.72)
        straw_hat(p, hx, hy + 0.05, 1.75)
    else:
        straw_hat(p, hx + 0.2, hy - 0.2, 1.5)
    basket(p, *at(-0.95, -2.45), fill=CORAL)


def bakery_row(p, phase):
    """Bread stall and cheese trailer. A paper bag changes hands."""
    y = 0.0
    bakery(p, -16.5, y)
    # The bag travels from the baker's shelf to the shopper's basket.
    give = ease(phase, 0.1, 0.3)
    take = ease(phase, 0.34, 0.46)
    stow = ease(phase, 0.52, 0.72)
    back = ease(phase, 0.46, 0.6)
    nod = math.sin(math.pi * ease(phase, 0.74, 0.92))
    meet = (-6.1, -4.6)
    shelf = (-8.6, -3.6)
    baker = (-9.6, -1.2)
    reach = give - back
    palm = (
        shelf[0] + (meet[0] - shelf[0]) * reach,
        shelf[1] + (meet[1] - shelf[1]) * reach - 0.5 * math.sin(math.pi * reach),
    )
    person(
        p,
        *baker,
        2,
        hands=((-0.95, -2.9), (palm[0] - baker[0], palm[1] - baker[1])),
        gaze=0.05 * nod,
    )
    p.poly([(-10.25, -5.85), (-8.95, -5.85), (-8.9, -4.0), (-10.3, -4.0)], LINEN, 1.0)
    bakery_front(p, -16.5, y)
    trailer(p, -2.6, y)
    person(p, 1.6, -1.1, 5, hands=((-0.9, -2.9), (1.1, -3.0)), gaze=0.08)
    trailer_front(p, -2.6, y)
    # Waiting at the hatch with a child who has spotted the cheese.
    person(p, 3.3, 2.9, 3, facing=-1, hands=((-0.9, -2.5), (0.95, -2.5)), gaze=-0.05)
    person(
        p,
        5.5,
        3.3,
        0,
        size=0.7,
        facing=-1,
        hands=((-0.8, -2.6), (1.2, -4.4)),
        gaze=-0.1,
    )
    shopper = (-4.4, 2.6)
    pocket = (-0.95, -2.3)
    raised = (meet[0] - shopper[0]) / -1, meet[1] - shopper[1]
    wait = (1.05, -2.9)
    # Reach for the bag, then lower it into the basket on the other arm.
    hand = (
        wait[0] + (raised[0] - wait[0]) * (ease(phase, 0.2, 0.34) - stow),
        wait[1]
        + (raised[1] - wait[1]) * (ease(phase, 0.2, 0.34) - stow)
        + 0.9 * stow * (1 - ease(phase, 0.72, 0.9)),
    )
    at = person(
        p,
        *shopper,
        1,
        facing=-1,
        hands=(pocket, hand),
        gaze=0.06 * nod,
        lean=-0.1 * (ease(phase, 0.2, 0.34) - stow),
    )
    basket(p, *at(*pocket), fill="#dba55c" if phase > 0.7 or phase < 0.1 else None)
    if give > 0.02 and stow < 0.98:
        bx, by = at(*hand) if take > 0.5 else palm
        p.poly(
            [
                (bx - 0.42, by - 0.95),
                (bx + 0.42, by - 1.0),
                (bx + 0.36, by + 0.1),
                (bx - 0.36, by + 0.1),
            ],
            BAG,
            1.5,
        )
        p.line([(bx - 0.42, by - 0.95), (bx + 0.42, by - 1.0)], dark(BAG), 0.12, 1.52)


def produce_row(p, phase):
    """Greengrocer and the honey table. A child's balloon bobs in the queue."""
    y = 0.0
    greengrocer(p, -15.5, y)
    person(p, -9.8, -1.2, 5, facing=-1, hands=((-1.2, -3.1), (0.9, -2.9)), gaze=0.07)
    greengrocer_front(p, -15.5, y)
    crate(p, -16.9, 0.9, fill="#9cc26a")
    # Honey under a yellow parasol.
    parasol(p, 5.4, -1.3, 9.6, ("#e9b93a", LINEN, "#f2cf63", LINEN))
    person(p, 5.6, -1.4, 2, hat=True, hands=((-0.9, -2.9), (1.0, -3.0)), gaze=0.05)
    honey_table(p, 1.0, y)
    # Two neighbours compare their shopping, and a third has time.
    person(p, -11.0, 2.7, 4, hands=((-0.9, -2.5), (1.3, -3.3)), gaze=0.05)
    at = person(
        p, -7.8, 3.0, 1, facing=-1, hands=((-0.95, -2.4), (1.0, -3.1)), gaze=0.04
    )
    basket(p, *at(-0.95, -2.4), fill="#e8862e")
    at = person(p, 4.0, 2.9, 3, facing=1, hands=((-0.95, -2.4), (1.2, -3.2)), gaze=0.06)
    basket(p, *at(-0.95, -2.4), tone="#b9914f", fill=GOLD)
    # The balloon tugs at its string in the breeze.
    sway = math.sin(math.tau * 2 * phase)
    bob = math.sin(math.tau * 4 * phase + 1)
    hand = (1.05, -3.6)
    at = person(p, 8.3, 3.3, 0, size=0.7, hands=((-0.85, -2.5), hand), gaze=-0.12)
    hx, hy = at(*hand)
    bx, by = hx + 0.5 + 0.45 * sway, hy - 4.2 + 0.18 * bob
    p.line(
        [(hx, hy), ((hx + bx) / 2 + 0.2 * sway, (hy + by) / 2), (bx, by + 0.95)],
        LINEN,
        0.08,
        1.6,
    )
    p.oval(bx, by, 0.85, 1.0, "#d8343a", 2.6)
    p.oval(bx - 0.28, by - 0.35, 0.22, 0.28, "#f08a86", 2.62)
    p.poly(
        [(bx - 0.15, by + 0.95), (bx + 0.15, by + 0.95), (bx, by + 1.2)], "#b02a30", 2.6
    )


def sausage_row(p, phase):
    """Butcher and herb stand. A terrier has plans for the sausages."""
    y = 0.0
    butcher(p, -15.0, y)
    person(p, -8.2, -1.2, 3, hands=((-0.9, -2.9), (1.2, -3.2)), gaze=0.05)
    p.poly([(-8.85, -5.85), (-7.55, -5.85), (-7.5, -4.0), (-8.9, -4.0)], LINEN, 1.0)
    butcher_front(p, -15.0, y)
    sausages(p, -15.0, y)
    parasol(p, 4.4, -2.6, 9.4, ("#4f86b0", LINEN, "#6c9cc0", LINEN), 3.6)
    herb_stand(p, 0.5, 0.4)
    person(
        p,
        10.2,
        0.9,
        5,
        facing=-1,
        hat=True,
        hands=((-0.9, -2.5), (1.1, -3.0)),
        gaze=0.05,
    )
    # The owner chats on. The lead is slack, the dog is not.
    owner = person(
        p, -4.2, 3.0, 4, facing=-1, hands=((-1.0, -2.4), (1.1, -3.0)), gaze=0.04
    )
    at = person(
        p, -1.2, 3.3, 2, facing=-1, hands=((-0.95, -2.45), (0.95, -2.5)), gaze=0.03
    )
    basket(p, *at(-0.95, -2.45), fill=MINT)
    # 0.85 of the painter's size: 0.8 m to the ears when begging upright.
    dog(p.scaled(0.85, -8.6, 3.2), -8.6, 3.2, phase, facing=-1)
    hx, hy = owner(-1.0, -2.4)
    hop = (
        max(0.0, math.sin(math.pi * ease(phase % 0.5, 0.3, 0.46) ** 0.8))
        if phase % 0.5 > 0.3
        else 0.0
    )
    p.line(
        [(hx, hy), ((hx - 8.4) / 2, hy + 1.3), (-8.43, 3.2 - 0.85 * (1.9 + 1.5 * hop))],
        "#b8323a",
        0.09,
        0.5,
    )


def pigeon(p, x, y, peck, facing=1):
    """A town pigeon with its head at the crumbs or up, at painter size."""
    p.ground(y)
    p.oval(x, y - 0.42, 0.55, 0.34, "#8e98a3", 0.15)
    p.poly(
        [
            (x - 0.4 * facing, y - 0.5),
            (x - 1.0 * facing, y - 0.3),
            (x - 0.45 * facing, y - 0.22),
        ],
        "#6d7783",
        0.14,
    )
    hx, hy = x + 0.5 * facing, y - 0.95 + 0.62 * peck
    p.line([(x + 0.3 * facing, y - 0.5), (hx, hy)], "#6f8f8a", 0.3, 0.2)
    p.oval(hx, hy, 0.22, 0.2, "#77828e", 0.25)
    p.line(
        [(hx + 0.18 * facing, hy + 0.03), (hx + 0.42 * facing, hy + 0.12)],
        GOLD,
        0.1,
        0.25,
    )
    for dx in (-0.12, 0.15):
        p.line([(x + dx, y - 0.15), (x + dx, y)], CORAL, 0.08, 0.05)


def note(p, x, y, size):
    p.oval(x, y, 0.3 * size, 0.23 * size, INK, 3.0)
    p.line(
        [(x + 0.26 * size, y), (x + 0.26 * size, y - 1.0 * size)], INK, 0.12 * size, 3.0
    )
    p.line(
        [(x + 0.26 * size, y - 1.0 * size), (x + 0.7 * size, y - 0.75 * size)],
        INK,
        0.14 * size,
        3.0,
    )


def music(p, phase):
    """An accordion on the square: four bars to the loop, and one small dancer."""
    beat = math.sin(math.tau * 4 * phase)
    spread = 0.95 + 0.42 * beat
    # Open case with the morning's coins, flat on the paving.
    p.ground()
    p.poly([(-5.6, 2.2), (-2.2, 1.7), (-1.3, 2.9), (-4.7, 3.4)], "#4a3a35")
    p.poly([(-5.2, 2.35), (-2.45, 1.95), (-1.85, 2.8), (-4.6, 3.2)], "#8d3f3b")
    for dx, dy in ((-4.2, 2.7), (-3.4, 2.45), (-2.9, 2.75), (-3.8, 2.95)):
        p.oval(dx, dy, 0.16, 0.1, GOLD)
    # The player sits on a folding stool.
    p.ground(0.2)
    for dx in (-0.7, 0.7):
        p.line([(-4.0 + dx, 0.2), (-4.0 - dx, -1.5)], INK, 0.16, 0.25)
    cx, cy = 0.55, -3.35
    seat = (-4.0, -0.2)
    person(
        p,
        *seat,
        5,
        hat=True,
        seated=True,
        hands=((cx - spread - 0.35, cy + 0.1), (cx + spread + 0.35, cy - 0.1)),
        lean=0.12 * beat,
        gaze=0.05,
    )
    ax, ay = seat[0] + cx, seat[1] + cy + 0.75
    folds = 6
    for i in range(folds):
        x = ax - spread + 2 * spread * i / folds
        p.poly(
            [
                (x, ay - 1.0),
                (x + 2 * spread / folds, ay - 1.0),
                (x + 2 * spread / folds, ay + 0.9),
                (x, ay + 0.9),
            ],
            (LINEN, "#b9b3a2")[i % 2],
            1.2,
        )
    p.poly(
        [
            (ax - spread - 0.55, ay - 1.15),
            (ax - spread, ay - 1.15),
            (ax - spread, ay + 1.05),
            (ax - spread - 0.55, ay + 1.05),
        ],
        "#a5323a",
        1.22,
    )
    p.poly(
        [
            (ax + spread, ay - 1.15),
            (ax + spread + 0.6, ay - 1.15),
            (ax + spread + 0.6, ay + 1.05),
            (ax + spread, ay + 1.05),
        ],
        "#a5323a",
        1.22,
    )
    for i in range(4):
        p.line(
            [
                (ax + spread + 0.12, ay - 0.85 + i * 0.5),
                (ax + spread + 0.5, ay - 0.85 + i * 0.5),
            ],
            LINEN,
            0.14,
            1.23,
        )
    # Notes drift off and shrink. They cast nothing.
    p.ground()
    for k in range(2):
        f = (2 * phase + k / 2) % 1
        note(
            p,
            ax + 1.6 + 1.1 * k + 0.5 * math.sin(math.tau * (f + k / 3)),
            ay - 3.2 - 3.6 * f,
            1 - 0.55 * f,
        )
    # A child dances, turning with every second bar.
    hop = abs(math.sin(math.tau * 4 * phase)) * 0.75
    side = 1 if math.sin(math.tau * 2 * phase) >= 0 else -1
    swing = math.sin(math.tau * 4 * phase)
    person(
        p,
        3.4,
        1.9 - hop,
        0,
        size=0.72,
        facing=side,
        step=0.3 * swing,
        lean=0.2 * swing,
        hands=((-1.3, -4.3 + 0.5 * swing), (1.3, -4.3 - 0.5 * swing)),
        airborne=hop,
    )
    # A listener keeps time. Two pigeons mind the crumbs.
    clap = max(0.0, beat)
    person(
        p,
        8.2,
        0.6,
        3,
        facing=-1,
        hands=((0.55 - 0.3 * clap, -3.3), (0.95 + 0.35 * clap, -3.35)),
        gaze=0.04,
    )
    pigeon(
        p.scaled(0.75, -9.6, 3.2), -9.6, 3.2, max(0.0, math.sin(math.tau * 6 * phase))
    )
    pigeon(
        p.scaled(0.75, -7.6, 4.1),
        -7.6,
        4.1,
        max(0.0, math.sin(math.tau * 6 * phase + 2)),
        facing=-1,
    )


def paving(p):
    """What a market morning leaves on the square, and the traders' gear."""
    p.ground()
    # Wet paving around the flower buckets and a trickle towards the drain.
    for x, y, rx, ry in (
        (6.8, -5.2, 3.4, 1.1),
        (1.2, -5.6, 1.6, 0.55),
        (12.5, -2.5, 1.3, 0.45),
    ):
        p.poly(p.ring(x, y, rx, ry, 24), (104, 110, 112, 120))
    p.line([(9.0, -4.6), (14.0, -2.2), (18.5, -1.2)], (104, 110, 112, 120), 0.4)
    p.poly(p.ring(19.6, -0.9, 1.3, 0.7, 4), (88, 90, 88, 255))
    for i in range(3):
        p.line(
            [(18.8 + i * 0.55, -1.2), (19.4 + i * 0.55, -0.55)], (58, 60, 60, 255), 0.1
        )
    # Cable ramp from the trailer to the square's power pillar.
    p.line([(38.6, -10.6), (37.4, -19.6)], "#3d3d3a", 0.62)
    for i in range(6):
        t = i / 5
        p.line(
            [(38.35 - 1.2 * t, -10.6 - 9.0 * t), (38.85 - 1.2 * t, -10.6 - 9.0 * t)],
            "#e7c33a",
            0.3,
        )
    # Leaves, a split tomato and paper scraps.
    for x, y, tone in (
        (8.5, -17.0, "#7fae5a"),
        (12.0, -16.2, "#9cc26a"),
        (19.5, -18.8, "#7fae5a"),
        (-13.5, 2.9, "#9cc26a"),
        (27.0, -4.9, PAPER),
        (16.0, -6.2, PAPER),
        (49.0, -8.0, "#7fae5a"),
        (36.0, -19.0, PAPER),
        (14.3, -19.4, "#d5412f"),
        (60.5, -8.6, "#9cc26a"),
        (-9.5, -9.0, PAPER),
    ):
        p.poly(
            [(x - 0.42, y), (x, y - 0.22), (x + 0.45, y + 0.05), (x + 0.05, y + 0.25)],
            tone,
        )
    # Stacks of empty crates behind and beside the stalls.
    for x, y, n, tone in (
        (-12.6, -5.4, 2, HONEY),
        (4.6, -24.9, 3, "#b9914f"),
        (41.6, -14.0, 2, HONEY),
        (66.8, -12.4, 2, "#b9914f"),
        (32.6, -22.6, 1, HONEY),
    ):
        for i in range(n):
            crate(p.scaled(1.0, 0, -1.1 * i), x, y, tone)
    handcart(p, -29.6, -0.6)
    bike(p, -22.5, 2.3, BLUE)
    bike(p, -18.6, 3.5, CORAL)
    signboard(p, 13.6, 3.2)
    power_pillar(p, 37.2, -20.2)


def handcart(p, x, y):
    """A sack truck with two crates of apples, 1.2 m tall."""
    p.ground(y)
    p.line([(x - 0.3, y), (x + 0.9, y - 3.6)], INK, 0.2, 0.9)
    p.line([(x + 1.3, y), (x + 2.5, y - 3.6)], INK, 0.2, 0.9)
    p.line([(x + 0.8, y - 3.5), (x + 2.6, y - 3.5)], INK, 0.26, 1.1)
    p.line([(x - 0.5, y - 0.1), (x + 2.0, y - 0.1)], INK, 0.3, 0.1)
    p.oval(x + 0.3, y - 0.2, 0.55, 0.5, INK, 0.2)
    p.oval(x + 0.3, y - 0.2, 0.22, 0.2, "#9aa3a3", 0.21)
    for i in range(2):
        crate(
            p.scaled(0.9, x, y),
            x - 0.9,
            y - 0.35 - 1.2 * i,
            HONEY,
            "#dc332a" if i else None,
        )


def bike(p, x, y, tone):
    """A parked bicycle, 1.7 m long on 0.66 m wheels, seen from the side."""
    p.ground(y)
    for wx in (x - 1.9, x + 1.9):
        rim = [
            (
                wx + 1.15 * math.cos(i * math.pi / 10),
                y - 0.94 + 0.94 * math.sin(i * math.pi / 10),
            )
            for i in range(21)
        ]
        p.line(rim, INK, 0.19, 0.36)
        for i in range(0, 10, 2):
            p.line([rim[i], rim[i + 10]], "#b3b0a1", 0.07, 0.38)
    p.line(
        [
            (x - 1.9, y - 0.94),
            (x - 0.6, y - 2.3),
            (x + 1.2, y - 2.5),
            (x - 0.1, y - 0.96),
            (x - 1.9, y - 0.94),
        ],
        tone,
        0.24,
        0.52,
    )
    p.line([(x - 0.1, y - 0.96), (x - 0.8, y - 2.7)], tone, 0.22, 0.56)
    p.line([(x - 1.3, y - 2.7), (x - 0.35, y - 2.7)], INK, 0.26, 0.88)
    p.line(
        [(x + 1.9, y - 0.94), (x + 1.05, y - 3.1), (x + 1.7, y - 3.2)], INK, 0.18, 0.8
    )
    p.poly(
        [
            (x - 2.6, y - 2.1),
            (x - 1.5, y - 2.1),
            (x - 1.6, y - 1.5),
            (x - 2.5, y - 1.5),
        ],
        HONEY,
        0.7,
    )


def signboard(p, x, y):
    """An A-board with a painted apple, 0.9 m tall."""
    p.ground(y)
    p.poly(
        [(x - 1.0, y), (x - 0.7, y - 2.7), (x + 1.0, y - 2.7), (x + 1.25, y)],
        "#3d5850",
        0.5,
    )
    p.poly(
        [
            (x - 0.75, y - 0.35),
            (x - 0.55, y - 2.45),
            (x + 0.85, y - 2.45),
            (x + 1.0, y - 0.35),
        ],
        "#2f463f",
        0.5,
    )
    p.oval(x + 0.12, y - 1.35, 0.5, 0.52, "#dc332a", 0.52)
    p.line([(x + 0.12, y - 1.8), (x + 0.3, y - 2.15)], LEAF, 0.14, 0.53)
    p.line([(x - 0.4, y - 0.65), (x + 0.6, y - 0.65)], LINEN, 0.1, 0.52)


def power_pillar(p, x, y):
    """A grey supply pillar, 1.1 m tall."""
    p.ground(y)
    p.poly(
        [(x - 0.7, y), (x - 0.7, y - 3.3), (x + 0.7, y - 3.3), (x + 0.7, y)],
        "#8d9492",
        0.5,
    )
    p.poly(
        [
            (x - 0.7, y - 3.3),
            (x + 0.7, y - 3.3),
            (x + 0.95, y - 3.65),
            (x - 0.45, y - 3.65),
        ],
        "#a9b0ad",
        1.1,
    )
    p.line([(x - 0.3, y - 2.4), (x + 0.3, y - 2.4)], "#e7c33a", 0.3, 0.52)


ACTS = {
    "hutstand": hat_stand,
    "baecker": bakery_row,
    "gemuese": produce_row,
    "wurst": sausage_row,
    "musik": music,
}
DRESSING = {
    "apfel-im-hut": Dressing(
        area=(-36, -30, 108, 36),
        ground=paving,
        parts=tuple(
            Part(name, metres(*CELLS[name]), act) for name, act in ACTS.items()
        ),
    )
}
