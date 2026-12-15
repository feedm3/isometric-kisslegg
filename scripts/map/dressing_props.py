"""Shared props for dressed scenes: cattle, fences, troughs and field marks.

Sizes are native pixels. A metre across the screen spans 3.8, a metre into
the scene 2.34 and a metre of height 2.99 (see docs/rendering.md).
"""

import math

from neighbourhood_art import GOLD, HONEY, INK, LEAF, MINT, WOOD
from pasture_scene import CHESTNUT, CREAM, SNOUT

# Coat, shaded coat and the place of the two flank patches for each animal.
COATS = (
    (CHESTNUT, "#7c3e2e", -1.81, 1.72),
    ("#8f6a4c", "#5f4636", -1.2, 2.0),
    ("#b9673a", "#854630", -2.1, 0.9),
    ("#6f5547", "#4a3a33", -0.6, 1.9),
)
RAIL, RAIL_DARK = "#9a7551", "#6e5038"


def ease(t, start, end):
    a = min(1, max(0, (t - start) / (end - start)))
    return a * a * (3 - 2 * a)


def cow(
    p,
    x,
    y,
    *,
    facing=1,
    coat=0,
    raise_head=0.0,
    graze=0.0,
    jaw=0.0,
    ears=0.0,
    tail=0.0,
    blink=False,
    stride=0.0,
    lying=False,
    size=1.0,
    bell=False,
):
    """A cow in the pasture scene's build, hooves on (x, y).

    `raise_head` lifts the muzzle towards the sky and `graze` lowers it to
    the grass, both from 0 to 1. `jaw` drops the lower lip, `ears` pricks
    them, `tail` swings between -1 and 1 and `stride` shifts the legs of a
    step. Returns the tip of the muzzle.
    """
    tone, shade, rear, fore = COATS[coat % len(COATS)]
    s = size
    drop = 1.55 if lying else 0

    def at(a, b):
        return x + a * facing * s, y + (b + drop * min(1, -b / 2)) * s

    def oval(a, b, rx, ry, color):
        p.oval(*at(a, b), rx * s, ry * s, color, max(0.05, -(b + drop) * s / 3.2))

    def poly(pts, color, z):
        p.poly([at(*pt) for pt in pts], color, z * s)

    def line(pts, color, width, z):
        p.line([at(*pt) for pt in pts], color, width * s, z * s)

    def legs(near):
        for front in (False, True):
            hip = (2.05 if front else -2.05) + (0 if near else 0.62)
            swing = stride * (1 if front == near else -1) * 0.38
            foot = hip + (0.12 if front else -0.29) + swing
            h = (0 if near else -0.67) + (0.2 if front else -0.15)
            knee = hip + (0.12 if front else -0.48) + swing / 2
            line(
                [(hip, -2.5), (knee, h - 1), (foot, h - 0.18)],
                CREAM if near else "#baa48c",
                0.43,
                0.34,
            )
            oval(foot + 0.05, h - 0.12, 0.29, 0.18, INK)

    p.ground(y - 0.22 * s)
    if lying:
        # Folded forelegs peek out under the chest.
        for a in (1.3, 2.3):
            line([(a, -2.0), (a + 0.9, -1.72)], "#baa48c", 0.43, 0.2)
            oval(a + 1.0, -1.7, 0.29, 0.18, INK)
    else:
        legs(False)
    tip = -3.72 + 0.59 * tail
    line(
        [(-2.39, -4.08), (-3.15, -3.69), (-3.39, -2.62), (tip, -1.62)],
        tone,
        0.21,
        0.89,
    )
    poly(
        [
            (tip, -1.94),
            (tip + 0.21, -1.45),
            (tip - 0.33 + 0.38 * tail, -0.98),
            (tip - 0.21, -1.57),
        ],
        shade,
        0.5,
    )
    oval(0, -2.87, 2.98, 1.43, "#d4b895")
    oval(-0.02, -3.18, 3.04, 1.41, CREAM)
    oval(rear, -3.22, 1.31, 1.38, tone)
    oval(rear + 0.92, -3.84, 0.92, 0.67, tone)
    oval(fore, -3.0, 1.34, 1.37, tone)
    oval(fore - 1.07, -2.56, 0.57, 0.61, tone)
    if lying:
        oval(-1.9, -2.25, 1.15, 0.62, tone)
        oval(-1.2, -1.82, 0.55, 0.2, INK)
    else:
        legs(True)
        for hip in (-2.05, 2.05):
            oval(hip, -2.48, 0.56, 0.85, tone)
            oval(hip, -2.14, 0.38, 0.45, shade)

    lift = raise_head - graze
    hx = 3.68 + 0.25 * raise_head + 0.75 * graze
    hy = -3.8 - 0.95 * raise_head + 2.25 * graze
    nx = hx + 0.63 + 0.2 * raise_head - 0.2 * graze
    ny = hy + 0.76 - 1.2 * raise_head + 0.2 * graze
    line([(2, -3.08), (hx, hy)], tone, 1.98, 1.07)
    if bell:
        line([(2.17, -4.29), (2.56, -2.83), (2.98, -2.51)], "#b42d24", 0.31, 1.03)
        poly(
            [(2.69, -2.47), (3.1, -2.47), (3.34, -1.77), (2.52, -1.77)], "#c6842a", 0.65
        )
        line([(2.58, -1.93), (3.23, -1.93)], GOLD, 0.22, 0.64)
    for side in (-1, 1):
        ear = hx + side * (1.56 - 0.25 * ears)
        peak = hy - 0.95 - 0.55 * ears - side * 0.1
        poly(
            [
                (hx + side * 0.66, hy - 0.84),
                (ear, peak),
                (ear - side * 0.17, peak + 0.43),
                (hx + side * 0.69, hy - 0.19),
            ],
            shade,
            1.42,
        )
        line(
            [(hx + side * 0.86, hy - 0.55), (ear - side * 0.26, peak + 0.2)],
            "#ed9674",
            0.14,
            1.45,
        )
    oval(hx, hy, 1.03, 1.12, CREAM)
    oval(hx - 0.59, hy - 0.21, 0.49, 0.75, tone)
    oval(hx - 0.14, hy - 1.08, 0.43, 0.22, CREAM)
    for side in (-1, 1):
        ex = hx + 0.53 * side + 0.08 + 0.12 * raise_head
        ey = hy - 0.22 - 0.3 * lift
        if blink:
            line(
                [(ex - 0.2, ey), (ex, ey - 0.09), (ex + 0.18, ey + 0.02)],
                INK,
                0.13,
                1.27,
            )
        else:
            # Wide eyes show a rim of white when the animal stares upwards.
            if ears > 0.5:
                oval(ex, ey, 0.25, 0.29, "white")
            oval(ex, ey - 0.05 * ears, 0.19, 0.23, INK)
    if jaw > 0.02:
        oval(nx - 0.05, ny + 0.3 + 0.5 * jaw, 0.6, 0.34, "#b35f4f")
        oval(nx - 0.05, ny + 0.2 + 0.36 * jaw, 0.4, 0.2, "#6d2f2c")
    else:
        oval(nx - 0.1, ny + 0.21, 0.79, 0.47, "#b35f4f")
    oval(nx, ny, 0.88, 0.54, SNOUT)
    for side in (-1, 1):
        oval(nx + 0.39 * side + 0.06, ny - 0.01, 0.12, 0.14, shade)
    return at(nx + 0.6, ny + 0.4)


def tuft(p, x, y, flower=None):
    """A grass tuft, optionally with one meadow flower."""
    p.line([(x - 0.32, y - 0.35), (x, y), (x + 0.26, y - 0.62)], LEAF, 0.16, 0.07)
    p.line([(x, y), (x - 0.08, y - 0.7)], MINT, 0.12, 0.1)
    if flower:
        p.oval(x - 0.08, y - 0.7, 0.2, 0.15, flower, 0.21)


def cowpat(p, x, y):
    p.oval(x, y, 0.75, 0.36, "#5d4a33", 0.03)
    p.oval(x - 0.1, y - 0.08, 0.45, 0.2, "#7a6444", 0.04)


def fence(p, a, b, *, posts=None, rails=(1.5, 2.9), height=3.6):
    """A post-and-rail fence between two ground points, 1.2 m tall.

    Posts stand about 2.2 m apart. Each stretch of rail meets the ground at
    its own post line so the shadow follows the fence.
    """
    length = math.dist(a, b)
    count = posts or max(1, round(length / 8.4))
    points = [
        (a[0] + (b[0] - a[0]) * i / count, a[1] + (b[1] - a[1]) * i / count)
        for i in range(count + 1)
    ]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        p.ground((y0 + y1) / 2)
        for rail in rails:
            p.line([(x0, y0 - rail), (x1, y1 - rail)], RAIL_DARK, 0.42, rail / 3)
            p.line([(x0, y0 - rail - 0.1), (x1, y1 - rail - 0.1)], RAIL, 0.22, rail / 3)
    for x, y in points:
        p.ground(y)
        p.line([(x, y), (x, y - height)], RAIL_DARK, 0.62, height / 3)
        p.line([(x - 0.12, y), (x - 0.12, y - height)], RAIL, 0.3, height / 3)
        p.oval(x, y - height, 0.31, 0.16, "#b89268", height / 3)


def trough(p, x, y, *, water="#7fb7c9", length=5.2):
    """A galvanised drinking trough, about 1.4 m long and 0.5 m tall."""
    half = length / 2
    p.ground(y)
    for side in (-1, 1):
        p.line(
            [(x + side * (half - 0.6), y), (x + side * (half - 0.6), y - 0.9)],
            INK,
            0.3,
            0.2,
        )
    p.poly(
        [
            (x - half, y - 1.9),
            (x + half, y - 1.9),
            (x + half - 0.35, y - 0.6),
            (x - half + 0.35, y - 0.6),
        ],
        "#8c999c",
        0.4,
    )
    p.ground(y, rise=1.9)
    p.oval(x, y - 1.9, half, 0.62, "#a9b5b6", 0.55)
    p.oval(x, y - 1.86, half - 0.3, 0.44, water, 0.56)
    p.line([(x - 1.2, y - 1.95), (x + 0.4, y - 1.98)], "#d6eef2", 0.12, 0.57)


def crate(p, x, y, tone=HONEY, fill=None, width=2.4):
    """A slatted crate, 0.6 m wide, with optional produce heaped inside."""
    p.ground(y)
    p.poly([(x, y - 1.1), (x + width, y - 1.1), (x + width, y), (x, y)], WOOD, 0.2)
    for dy in (-0.82, -0.3):
        p.line([(x + 0.05, y + dy), (x + width - 0.05, y + dy)], tone, 0.26, 0.22)
    if fill:
        for i in range(3):
            p.oval(x + 0.5 + i * (width - 1) / 2, y - 1.25, 0.42, 0.36, fill, 0.42)
