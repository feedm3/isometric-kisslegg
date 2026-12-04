"""Four original animal miniatures for open places in the illustrated landscape."""

import math

from neighbourhood_art import CORAL, GOLD, INK, LEAF, LINEN, MINT, WOOD, Paint


def countryside_art(style_index, phase, shade, density):
    p = Paint(density)
    angle = math.tau * phase
    swing = math.sin(angle)
    if style_index == 12:
        # Two short bounds, then the hare sits still and its ears turn.
        t = min(phase / 0.62, 1)
        arc = abs(math.sin(math.tau * t))
        x = -1.7 * math.cos(math.tau * t)
        y = 0.9 - 1.65 * arc
        p.shadow(x, 1, 1.45 - 0.3 * arc, 0.40)
        p.oval(x, y - 0.75, 1.34, 0.77, "#997550")
        p.oval(x - 0.42, y - 0.61, 0.76, 0.66, "#ac8660")
        p.oval(x - 1.22, y - 0.92, 0.33, 0.29, LINEN)
        p.line([(x - 0.48, y - 0.40), (x - 1.08 * arc - 0.25, y + 0.10)], WOOD, 0.35)
        p.line([(x + 0.6, y - 0.54), (x + 1.07 + 0.5 * arc, y - 0.17)], WOOD, 0.24)
        p.oval(x + 0.91, y - 1.43, 0.64, 0.63, "#ad865f")
        for dx in (-0.2, 0.28):
            end = (x + 0.76 + dx - arc + 0.22 * swing, y - 3.48 + 0.40 * arc)
            p.line([(x + 0.76 + dx, y - 1.75), end], WOOD, 0.35)
            p.oval(*end, 0.16, 0.24, INK)
        p.oval(x + 1.16, y - 1.60, 0.13, 0.14, INK)
    elif style_index == 13:
        # Two butterflies circle the same three stems in opposite directions.
        for x, y, colour in [
            (-2.2, 0.5, "#ab7aac"),
            (0.25, 0.8, GOLD),
            (2, 0.0, CORAL),
        ]:
            p.line([(x, y + 0.7), (x + 0.20, y - 1.4)], LEAF, 0.19)
            p.oval(x - 0.22, y - 0.35, 0.37, 0.18, MINT)
            for k in range(5):
                b = math.tau * k / 5
                p.oval(
                    x + 0.2 + 0.30 * math.cos(b),
                    y - 1.4 + 0.27 * math.sin(b),
                    0.25,
                    0.25,
                    colour,
                )
            p.oval(x + 0.2, y - 1.4, 0.16, 0.16, LINEN)
        for a, colour in [(angle, "#ed944f"), (2.4 - angle, "#668dbb")]:
            x, y = 2.4 * math.cos(a), -3.2 + 1.5 * math.sin(a)
            wing = 0.3 + 0.50 * abs(math.cos(3 * a))
            for side in (-1, 1):
                p.oval(x + side * wing * 0.55, y - 0.18, wing * 0.6, 0.50, colour)
                p.oval(x + side * wing * 0.72, y - 0.36, 0.12, 0.13, LINEN)
            p.line([(x, y - 0.28), (x + 0.1, y + 0.3)], INK, 0.14)
    elif style_index == 14:
        # A pair of great crested grebes rise and bow towards one another.
        bow = (1 - math.cos(angle)) / 2
        for x, y, facing in [(-2.25, 0.1, 1), (2.05, 0.9, -1)]:
            p.line(
                [(x - 1.6, y + 0.30), (x - 0.2, y + 0.58), (x + 1.3, y + 0.30)],
                "#a1cdca",
                0.19,
            )
            p.oval(x, y - 0.22, 1.18, 0.40, "#756a59")
            p.oval(x + facing * 0.44, y - 0.26, 0.57, 0.31, LINEN)
            hx, hy = x + facing * (0.6 + 0.4 * bow), y - 1.85 + 0.9 * bow
            p.line([(x + facing * 0.45, y - 0.35), (hx, hy)], LINEN, 0.36)
            p.oval(hx, hy, 0.46, 0.43, "#a35f3a")
            p.oval(hx + facing * 0.12, hy - 0.03, 0.28, 0.23, LINEN)
            p.poly(
                [
                    (hx - facing * 0.40, hy - 0.51),
                    (hx + facing * 0.27, hy - 0.29),
                    (hx - facing * 0.18, hy - 0.19),
                ],
                INK,
            )
            p.poly(
                [
                    (hx + facing * 0.20, hy),
                    (hx + facing * 0.92, hy - 0.11),
                    (hx + facing * 0.20, hy + 0.13),
                ],
                "#c99272",
            )
            p.oval(hx + facing * 0.20, hy - 0.12, 0.075, 0.08, INK)
    elif style_index == 15:
        # A fox leans into the grass, then raises its nose and flicks its tail.
        tilt = (1 - math.cos(angle)) / 2
        p.shadow(0, 0.95, 2.15, 0.5)
        p.poly(
            [
                (-0.88, -0.75),
                (-2.25, -0.92 - 0.5 * tilt),
                (-3.64, -1.62 - 0.6 * tilt),
                (-3.09, -0.60),
                (-2.01, -0.13),
                (-0.70, -0.10),
            ],
            "#bd693f",
        )
        p.poly(
            [(-3.64, -1.62 - 0.6 * tilt), (-2.73, -1.18 - 0.5 * tilt), (-2.96, -0.64)],
            LINEN,
        )
        for x in (-0.85, 0.8):
            p.line([(x, -0.65), (x + 0.14, 0.77)], "#674e41", 0.3)
        p.oval(0, -0.85, 1.42, 0.72, "#c77745")
        hx, hy = 1.12, -1.56 - 0.65 * tilt
        p.oval(hx, hy, 0.74, 0.61, "#d5884f")
        p.poly(
            [(hx - 0.54, hy - 0.32), (hx - 0.47, hy - 1.23), (hx + 0.06, hy - 0.45)],
            WOOD,
        )
        p.poly(
            [(hx + 0.02, hy - 0.44), (hx + 0.37, hy - 1.13), (hx + 0.55, hy - 0.31)],
            "#ae603d",
        )
        p.poly(
            [(hx + 0.10, hy + 0.05), (hx + 1.13, hy + 0.14), (hx + 0.51, hy + 0.54)],
            LINEN,
        )
        p.oval(hx + 1.07, hy + 0.13, 0.14, 0.11, INK)
        p.oval(hx + 0.40, hy - 0.12, 0.11, 0.1, INK)
    else:
        raise ValueError(f"Unknown landscape miniature {style_index}")
    return p
