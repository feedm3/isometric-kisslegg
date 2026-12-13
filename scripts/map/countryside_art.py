"""Four original animal miniatures for open places in the illustrated landscape."""

import math

from neighbourhood_art import CORAL, GOLD, INK, LEAF, LINEN, MINT, WOOD, Paint


def butterfly(p, x, y, opening, left, right):
    # An 8 cm wingspan allows only four samples across at 12×. Keep one
    # patch of colour per side and let the body taper towards the flower.
    wing = 0.055 + 0.10 * opening
    for side, colour in ((-1, left), (1, right)):
        p.oval(x + side * wing / 2, y - 0.04, wing / 2, 0.10, colour)
    p.line([(x, y - 0.08), (x, y + 0.12)], INK, 0.06)


def countryside_art(style_index, phase, shade, density):
    p = Paint(density)
    angle = math.tau * phase
    swing = math.sin(angle)
    if style_index == 12:
        # A landing and a turn between the two bounds. Fold the legs under
        # the body on landing, lay the ears back during the leap.
        facing = 1 if phase < 0.5 else -1
        travel = min(1, (phase % 0.5) * 4)
        arc = 4 * travel * (1 - travel)
        x = 0.6 + 2.45 * (2 * travel - 1) * facing
        y = 0.88 - 0.92 * arc

        def at(dx, dy):
            return x + dx * facing, y + dy

        p.shadow(x - 0.24, 0.88, 1.06 - 0.26 * arc, 0.26)
        p.oval(*at(-0.88, -0.54), 0.20, 0.17, LINEN)
        p.oval(x, y - 0.52, 0.88 + 0.2 * arc, 0.39, "#997550")
        p.oval(*at(-0.37, -0.48), 0.54, 0.42, "#ac8660")
        p.line(
            [at(-0.36, -0.36), at(-0.63 - 0.65 * arc, -0.12), at(-1.01 * arc, 0)],
            WOOD,
            0.21,
        )
        p.line([at(0.45, -0.51), at(0.62 + 0.79 * arc, -0.21 * arc)], WOOD, 0.19)
        hx = 0.74 + 0.27 * arc
        hy = -0.90 + 0.24 * arc
        for dx in (-0.18, 0.14):
            # About 13 cm of ear above the head, folded back in flight.
            end = at(
                hx + dx * 1.4 - 0.14 - 0.5 * arc + 0.1 * swing, hy - 0.67 + 0.34 * arc
            )
            p.line([at(hx + dx, hy), end], WOOD, 0.16)
            p.oval(*end, 0.08, 0.08, INK)
        p.oval(*at(hx, hy), 0.39, 0.36, "#ad865f")
        p.oval(*at(hx + 0.37, hy + 0.07), 0.08, 0.07, WOOD)
        p.oval(*at(hx + 0.12, hy - 0.09), 0.075, 0.08, INK)
    elif style_index == 13:
        # Two butterflies circle the same three stems in opposite directions.
        for x, y, colour in [
            (-2.2, 0.5, "#ab7aac"),
            (0.25, 0.8, GOLD),
            (2, 0.0, CORAL),
        ]:
            p.shadow(x - 0.25, y + 0.69, 0.55, 0.17)
            p.line([(x, y + 0.7), (x + 0.20, y - 1.4)], LEAF, 0.16)
            p.oval(x - 0.22, y - 0.35, 0.37, 0.18, MINT)
            bloom = p.scaled(0.48, x + 0.2, y - 1.4)
            for k in range(5):
                b = math.tau * k / 5
                bloom.oval(
                    x + 0.2 + 0.30 * math.cos(b),
                    y - 1.4 + 0.27 * math.sin(b),
                    0.25,
                    0.25,
                    colour,
                )
            bloom.oval(x + 0.2, y - 1.4, 0.16, 0.16, LINEN)
        for a, colour in [(angle, "#ed944f"), (2.4 - angle, "#668dbb")]:
            x, y = 2.4 * math.cos(a), -2.94 + 1.5 * math.sin(a)
            butterfly(p, x, y, abs(math.cos(3 * a)), colour, colour)
    elif style_index == 14:
        # A pair of great crested grebes rise and bow towards one another.
        # Scale the waterline and both wakes with the 0.49 m birds.
        p = p.scaled(0.60, y=0.34)
        for x, y, facing in [(-2.12, 0.1, 1), (2.05, 0.58, -1)]:
            bow = (1 - math.cos(angle + facing * 0.30)) / 2
            x += facing * 0.16 * bow
            y += 0.10 * swing
            wake = 1.4 + 0.26 * bow
            p.line(
                [(x - wake, y + 0.21), (x - 0.2, y + 0.50), (x + wake, y + 0.21)],
                "#a1cdca",
                0.14,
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
        # About 1.16 m from nose to tail. Keep the paws on the same grass.
        p = p.scaled(0.72, y=0.81)
        tilt = (1 - math.cos(angle)) / 2
        p.shadow(-0.38, 0.81, 1.90, 0.42)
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
        for side in (-1, 1):
            for hip, ankle in ((-0.8, -0.2), (0.78, 0.04)):
                x, y = hip + 0.20 * side, 0.70 + 0.13 * side
                p.line([(x, -0.64), (x + ankle, 0.23)], "#9c5434", 0.29)
                p.line(
                    [(x + ankle, 0.19), (x + ankle, y), (x + ankle + 0.15, y)],
                    "#513e36",
                    0.22,
                )
        p.oval(0, -0.66, 1.32, 0.59, "#c77745")
        hx, hy = 1.58 - 0.24 * tilt, -0.43 - 0.96 * tilt
        p.line([(0.68, -0.86), (hx, hy)], "#c77745", 0.84)
        p.line([(0.92, -0.65), (hx, hy + 0.16)], "#f0d7b4", 0.36)
        p.oval(hx, hy, 0.65, 0.55, "#d5884f")
        p.poly(
            [
                (hx - 0.54, hy - 0.24),
                (hx - 0.91 + 0.55 * tilt, hy - 0.55 - 0.36 * tilt),
                (hx, hy - 0.40),
            ],
            WOOD,
        )
        p.poly(
            [
                (hx, hy - 0.44),
                (hx - 0.22 + 0.55 * tilt, hy - 0.71 - 0.20 * tilt),
                (hx + 0.52, hy - 0.28),
            ],
            "#ae603d",
        )
        nose = hx + 0.83, hy + 0.64 - 0.57 * tilt
        p.poly([(hx + 0.51, hy - 0.12), nose, (hx + 0.29, hy + 0.44)], "#d5884f")
        p.poly(
            [(hx + 0.10, hy + 0.05), nose, (hx + 0.29, hy + 0.50)],
            LINEN,
        )
        p.oval(*nose, 0.11, 0.10, INK)
        p.oval(hx + 0.40, hy - 0.12, 0.11, 0.1, INK)
    else:
        raise ValueError(f"Unknown landscape miniature {style_index}")
    return p
