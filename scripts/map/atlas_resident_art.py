"""Bake shared household and wildlife poses for every atlas cell."""

import math

from countryside_art import countryside_art
from lossless_webp import save_lossless_webp
from neighbourhood_art import (
    AX,
    AY,
    BLUE,
    CORAL,
    GOLD,
    HONEY,
    INK,
    LEAF,
    LINEN,
    MINT,
    WOOD,
    Paint,
    artwork,
    person,
    table,
)
from PIL import Image
from public_venue_art import public_venue_art
from sources import ROOT

ART = ROOT / "public/map/atlas-residents/art"
FRAMES = 8
# Every surveyed garden clears this whole native-pixel rectangle at ground height.
LEFT, TOP, RIGHT, BOTTOM = -5, -8, 7, 4
HIGH = 12
STYLE_COUNT = 20


def gesture(style, phase):
    if style >= 16:
        return public_venue_art(style, phase, HIGH)
    if style >= 12:
        return countryside_art(style, phase, 0, HIGH)
    if style < 3:
        kind = ("lesestunde", "blumenpflege", "hofkehren")[style]
        return artwork(kind, phase, (3, 5, 2)[style], HIGH)
    p = Paint(HIGH)
    a = phase * math.tau
    wave, lift = math.sin(a), (1 - math.cos(a)) / 2
    if style == 3:  # Neighbour waving over the gate
        person(
            p,
            0,
            0,
            0,
            facing=-1,
            hat=True,
            hands=((-0.65, -2.7), (1.45 + 0.4 * wave, -5.3 - 0.55 * lift)),
        )
        for x in (1.2, 2.2, 3.2):
            p.poly(
                [(x, -2), (x + 0.22, -2.3), (x + 0.47, -2), (x + 0.47, 0.3), (x, 0.3)],
                HONEY,
                0.44,
            )
        p.line([(1.1, -1.05), (3.8, -1.16)], WOOD, 0.24, 0.38)
    elif style == 4:  # Scarf gets another stitch
        p.line([(-1.15, -0.5), (-1.35, 0.9)], WOOD, 0.28)
        p.line([(1.15, -0.6), (1.35, 0.7)], WOOD, 0.28)
        p.line([(-1.38, -0.75), (1.45, -0.86)], HONEY, 0.55)
        person(
            p, 0, 0.1, 4, seated=True, hands=((0.42, -3.48), (1.3, -3.42 - 0.3 * lift))
        )
        p.line([(0.25, -2.55), (1.31, -1.7), (1.08, -0.4), (1.6, 0.05)], CORAL, 0.60)
        for x, y in ((1.24, -1.73), (1.1, -0.83), (1.4, -0.05)):
            p.line([(x - 0.23, y + 0.09), (x + 0.23, y - 0.08)], GOLD, 0.15)
        p.line([(0.05, -2.14), (1.3 + 0.16 * wave, -3.00)], "#aba99a", 0.12)
        p.line([(1.48, -2.13), (0.59 - 0.21 * wave, -3.03)], "#647579", 0.14)
        p.oval(2, 0.5, 0.61, 0.48, CORAL)
        p.line([(1.55, 0.50), (1.88, 0.18), (2.38, 0.33)], GOLD, 0.1)
    elif style == 5:  # Teapot, milk jug and a cup with its saucer
        person(p, -1.1, 0.3, 1, hands=((-1.0, -2.8), (1.68, -3.4 - 0.42 * lift)))
        table(p, 2.3, 1.8, "#c77e74")
        p.oval(2.66, -0.03, 0.57, 0.21, LINEN, 0.7)
        p.oval(2.66, -0.30, 0.38, 0.36, "#909f9b", 0.80)
        p.oval(2.66, -0.49, 0.35, 0.13, LINEN, 0.89)
        p.oval(2.67, -0.50, 0.26, 0.07, WOOD, 0.90)
        y = -2.8 - 0.28 * lift
        p.line(
            [(0.66, y), (0.12, y - 0.17), (0.03, y + 0.20), (0.72, y + 0.24)],
            BLUE,
            0.22,
        )
        p.oval(1.05, y + 0.03, 0.66, 0.53, BLUE, 0.95)
        p.oval(1.05, y - 0.42, 0.37, 0.1, LINEN, 1.1)
        p.line([(1.53, y + 0.06), (2.12, y - 0.10 - 0.27 * (1 - lift))], BLUE, 0.28)
        if lift > 0.45:
            p.line([(2.17, y - 0.14), (2.41, y + 0.48), (2.62, -0.57)], "#ba9869", 0.12)
    elif style == 6:  # Peg a striped tea towel to a short line
        for x, y in ((-3.6, -0.2), (3.85, 0.5)):
            p.line([(x, y), (x, y - 5.85)], WOOD, 0.27, 1)
        p.line([(-3.6, -6.03), (0, -5.53), (3.85, -5.35)], INK, 0.13, 1.65)
        for x, tone in ((-2.85, LINEN), (-0.8, BLUE)):
            edge = 0.22 * wave
            p.poly(
                [(x, -5.88), (x + 1.2, -5.73), (x + 1.3 + edge, -3.9), (x + edge, -4)],
                tone,
                1.3,
            )
            p.line([(x + edge, -4.42), (x + 1.22 + edge, -4.26)], CORAL, 0.17, 1.25)
            p.line([(x + 0.18, -6), (x + 0.12, -5.56)], HONEY, 0.16)
        person(
            p, 1.4, 0.75, 5, facing=-1, hands=((0.04, -3.1), (1.5, -4.7 - 1.05 * lift))
        )
    elif style == 7:  # Refill a roofed feeder as a robin hops closer
        p.line([(2.48, 0.55), (2.48, -3.55)], WOOD, 0.35)
        p.line([(1.62, -3.25), (3.42, -3.35)], HONEY, 0.26)
        for x in (1.84, 3.17):
            p.line([(x, -3.39), (x, -4.31)], WOOD, 0.16)
        p.poly([(1.35, -4.3), (2.23, -5.22), (3.67, -4.58), (3.12, -4.02)], LEAF, 1.45)
        person(
            p, -0.9, 0.8, 2, hat=True, hands=((-0.4, -2.9), (1.7, -3.45 - 0.57 * lift))
        )
        x, y = 3.65 - 0.53 * lift, 0.55 - 0.54 * lift
        p.oval(x, y, 0.42, 0.27, WOOD)
        p.oval(x - 0.18, y + 0.03, 0.23, 0.18, CORAL)
        p.oval(x - 0.20, y - 0.22, 0.21, 0.22, WOOD)
        p.poly([(x - 0.38, y - 0.25), (x - 0.66, y - 0.21), (x - 0.37, y - 0.12)], GOLD)
        p.line([(x + 0.24, y - 0.05), (x + 0.67, y - 0.25)], INK, 0.15)
    elif style == 8:  # Lift the camera towards a fluttering butterfly
        height = -3.45 - 1.22 * lift
        person(p, -0.8, 0.35, 3, hands=((0.55, height + 0.09), (1.32, height)))
        p.poly(
            [
                (-0.33, height + 0.03),
                (0.70, height - 0.08),
                (0.82, height + 0.61),
                (-0.25, height + 0.69),
            ],
            "#4e595c",
            1.25,
        )
        p.oval(0.48, height + 0.24, 0.26, 0.23, "#a9bebc", 1.3)
        x, y = 3.5 + 0.90 * wave, -4.5 + 0.47 * math.sin(2 * a)
        p.oval(x - 0.31, y - 0.16, 0.20 + 0.19 * lift, 0.34, CORAL)
        p.oval(x + 0.23, y - 0.18, 0.16 + 0.18 * lift, 0.31, GOLD)
        p.line([(x - 0.04, y - 0.13), (x + 0.07, y + 0.25)], INK, 0.10)
    elif style == 9:  # Strum a little ukulele
        person(
            p,
            -0.15,
            0.55,
            1,
            hands=((-0.22, -3.15 + 0.4 * wave), (1.6, -4.05)),
            step=0.35 * wave,
        )
        p.oval(0.20, -2.42, 0.70, 0.83, "#b47f4e", 0.95)
        p.oval(0.61, -2.79, 0.52, 0.55, HONEY, 1.0)
        p.line([(0.64, -2.81), (1.96, -4.06)], WOOD, 0.29, 1.05)
        p.oval(1.98, -4.09, 0.24, 0.31, HONEY)
        p.oval(0.45, -2.66, 0.25, 0.24, INK)
        p.line([(0.01, -2.36), (0.57, -2.77 + 0.30 * wave)], "#b67d5b", 0.23, 1.13)
    elif style == 10:  # Stroke a lap cat with a curled tail
        p.line([(-1.43, -0.83), (-1.35, 0.61)], WOOD, 0.29)
        p.line([(1.12, -0.87), (1.28, 0.55)], WOOD, 0.29)
        p.line([(-1.53, -1.03), (1.42, -0.98)], HONEY, 0.55)
        person(
            p,
            -0.28,
            0.25,
            0,
            seated=True,
            hands=((0.34, -3.05), (1.38, -3.2 + 0.49 * lift)),
        )
        p.oval(0.64, -1.53, 0.91, 0.48, "#767575", 0.63)
        p.oval(1.26, -1.98, 0.44, 0.47, "#8a8886", 0.72)
        for x in (0.98, 1.44):
            p.poly(
                [(x - 0.15, -2.25), (x - 0.08, -2.70), (x + 0.19, -2.25)],
                "#777473",
                0.78,
            )
        p.oval(1.47, -2.07, 0.075, 0.075, INK)
        p.line(
            [
                (-0.12, -1.52),
                (-0.58, -1.90),
                (-0.55, -2.3 + 0.3 * wave),
                (-0.39, -2.46 + 0.33 * wave),
            ],
            "#747372",
            0.25,
            0.65,
        )
    else:  # Set a young seedling into a terracotta pot
        person(
            p,
            -1.25,
            0.4,
            4,
            hat=True,
            lean=0.4 * lift,
            hands=((0.7, -2.73), (1.58, -2.95 - 0.4 * lift)),
        )
        table(p, 2.3, 1.85, HONEY)
        for x, y in ((1.25, -0.54), (3.75, 0.02)):
            p.poly(
                [
                    (x - 0.58, y - 0.6),
                    (x + 0.58, y - 0.6),
                    (x + 0.42, y + 0.16),
                    (x - 0.4, y + 0.16),
                ],
                "#b8684b",
                0.66,
            )
            p.oval(x, y - 0.60, 0.6, 0.21, "#dc9470", 0.78)
            p.oval(x, y - 0.61, 0.43, 0.12, WOOD, 0.79)
        y = -2.13 + 0.66 * lift
        p.line([(1.21, y + 0.79), (1.23, y - 0.35)], LEAF, 0.14, 0.95)
        p.oval(0.94, y - 0.19, 0.34, 0.15, MINT, 1.0)
        p.oval(1.52, y - 0.40, 0.35, 0.17, LEAF, 1.04)
    return p


def main():
    ART.mkdir(parents=True, exist_ok=True)
    size = RIGHT - LEFT
    base = Image.new("RGBA", (size * 2 * FRAMES, size * 2 * STYLE_COUNT))
    crop = tuple(v * HIGH for v in (AX + LEFT, AY + TOP, AX + RIGHT, AY + BOTTOM))
    for style in range(STYLE_COUNT):
        poses = []
        for i in range(FRAMES):
            full = gesture(style, i / FRAMES).image
            bounds = full.getbbox()
            if (
                not bounds
                or bounds[0] < crop[0]
                or bounds[1] < crop[1]
                or bounds[2] > crop[2]
                or bounds[3] > crop[3]
            ):
                raise ValueError(
                    f"Style {style}, frame {i} leaves its surveyed garden footprint: {bounds}"
                )
            poses.append(full.crop(crop))
        for density in (2, 6, HIGH):
            n = size * density
            strip = Image.new("RGBA", (n * FRAMES, n))
            for i, frame in enumerate(poses):
                strip.paste(frame.resize((n, n), Image.Resampling.LANCZOS), (i * n, 0))
            if density == 2:
                base.paste(strip, (0, style * n))
            else:
                save_lossless_webp(strip, ART / f"{style}-{density}.rgba.webp")
    save_lossless_webp(base, ART / "base.rgba.webp")


if __name__ == "__main__":
    main()
