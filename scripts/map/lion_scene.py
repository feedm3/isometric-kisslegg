"""An imaginary mascot catches a runaway mane in the Löwen's attic window."""

import math

import numpy as np
from community_house import window_sill
from farm_scenes import ease
from neighbourhood_art import AX, AY
from PIL import Image
from raster import SCALE, D, project

SITE = window_sill()
FUR, MUZZLE, NOSE = "#ffca48", "#fff1bd", "#492b32"
MANE, TIP, PAW = "#fb8318", "#ffdc58", "#e7a12d"
BORDER, EYE = "#532c2d", "#342931"
FEATHER = "#fffdf2"


def window_slope():
    # The window runs uphill to the right in the atlas projection.
    u, v = project(*SITE)
    x, y = project(*window_sill(1))
    return (y - v) / (x - u)


SLOPE = window_slope()


def mane(p, x, y, lift, roll):
    # A ring of tapered locks, hollow all the way through in flight.
    def at(j, r):
        angle = math.tau * j / 12 + roll
        return x + r * math.cos(angle), y + r * (0.96 - 0.19 * lift) * math.sin(angle)

    for i in range(12):
        radius = 2.27 + 0.11 * (i % 3)
        p.poly(
            [
                at(i - 0.18, 1),
                at(i - 0.09, 1.87),
                at(i + 0.5, radius),
                at(i + 1.09, 1.87),
                at(i + 1.18, 1),
            ],
            BORDER,
        )
        p.poly(
            [
                at(i, 1.13),
                at(i, 1.79),
                at(i + 0.5, radius - 0.19),
                at(i + 1, 1.79),
                at(i + 1, 1.13),
            ],
            MANE,
        )
        p.poly(
            [at(i + 0.23, 1.66), at(i + 0.51, radius - 0.24), at(i + 0.85, 1.55)], TIP
        )


def face(p, catch, windup, sneeze, watch):
    for side in (-1, 1):
        p.oval(side * 0.96, -0.73, 0.42, 0.46, BORDER)
        p.oval(side * 0.96, -0.73, 0.35, 0.37, FUR)
        p.oval(side * 0.96, -0.73, 0.19, 0.21, "#a14b32")
    p.oval(0, 0, 1.17, 1.18, BORDER)
    p.oval(0, 0, 1.07, 1.09, FUR)
    p.poly(
        [(-0.27, -1), (-0.58, -1.34), (-0.05, -1.23), (0.25, -1.47), (0.47, -0.99)], TIP
    )
    for side in (-1, 1):
        x = side * 0.51
        y = -0.18 - 0.13 * watch
        if sneeze > 0.36 or catch > 0.57:
            p.line(
                [
                    (x + 0.23 * side, y - 0.14),
                    (x - 0.18 * side, y),
                    (x + 0.23 * side, y + 0.12),
                ],
                EYE,
                0.115,
            )
        else:
            p.oval(x, y, 0.23, 0.29 + watch * 0.07, FEATHER)
            p.oval(x - 0.07 * (1 - watch), y - 0.09 * watch, 0.13, 0.19, EYE)
            p.oval(x - 0.05, y - 0.11, 0.037, 0.037, FEATHER)
            p.line(
                [
                    (x - 0.14, y - 0.42 - 0.11 * windup),
                    (x + 0.17, y - 0.48 - 0.11 * windup),
                ],
                BORDER,
                0.087,
            )
    mouth = max(sneeze, watch * 0.56, windup * 0.43)
    p.oval(0, 0.66, 0.23 + 0.24 * sneeze, 0.14 + 0.43 * mouth, NOSE)
    if sneeze > 0.3:
        p.oval(0, 0.94, 0.24, 0.14, "#ee7758")
    for side in (-1, 1):
        p.oval(0.28 * side, 0.42, 0.44, 0.28, MUZZLE)
        for i in (-1, 1):
            p.line(
                [(0.58 * side, 0.39 + 0.09 * i), (0.99 * side, 0.41 + 0.22 * i)],
                BORDER,
                0.064,
            )
    p.poly([(-0.32, 0.08), (0.32, 0.08), (0.23, 0.3), (0, 0.43), (-0.24, 0.3)], NOSE)


def tickle(p, t, nose):
    # A feather floats down, brushes the nose and blows away on the sneeze.
    if not 1 < t < 21:
        return
    drift = ease(t, 1, 10)
    away = ease(t, 14, 21)
    size = ease(t, 1, 4) - ease(t, 18, 21)
    x = nose[0] - 3.84 * (1 - drift) - 4.5 * away
    y = nose[1] - 3.22 * (1 - drift) - 1.96 * away
    angle = 0.41 + 0.24 * math.sin(math.pi * t / 4) + 2.6 * away

    def at(a, b):
        return x - size * (a * math.cos(angle) - b * math.sin(angle)), y - size * (
            a * math.sin(angle) + b * math.cos(angle)
        )

    p.poly(
        [
            at(0.26, 0),
            at(0.63, -0.26),
            at(1.14, -0.33),
            at(1.72, 0),
            at(0.94, 0.28),
            at(0.5, 0.2),
        ],
        FEATHER,
    )
    p.line([at(0, 0), at(0.59, -0.04), at(1.39, 0.03)], "#9cb8bc", 0.12)


def projection(p):
    # Each sample sits on a plane parallel to the façade, a paw's width in
    # front. This keeps the flying ring clear of the cornice while the
    # foreground test still applies. No ground shadow from the attic.
    left, top, right, bottom = p.image.getbbox()
    u = (np.arange(left, right) + 0.5) / p.d - AX
    v = (np.arange(top, bottom) + 0.5) / p.d - AY
    z = (0.36 + SLOPE * u - v[:, None]) / (SCALE * D)
    p.height.paste(Image.fromarray(np.uint8(np.rint(32 * z).clip(0, 255))), (left, top))


def lion(p, phase):
    p.afloat()
    t = phase * 48
    windup = ease(t, 8, 13) - ease(t, 13, 15)
    sneeze = ease(t, 13, 15) - ease(t, 16, 19)
    watch = ease(t, 16, 20) - ease(t, 24, 27)
    catch = ease(t, 25, 27) - ease(t, 28, 31)
    tilted = ease(t, 24, 27) - ease(t, 34, 38)
    pat = ease(t, 30, 34) - ease(t, 37, 41)
    x = -0.16 + 0.09 * math.sin(math.tau * phase) - 0.26 * sneeze
    y = -2.54 - 0.37 * windup + 0.51 * sneeze - 0.17 * watch + 0.32 * catch
    # A short ballistic hop. Off-centre on landing, it takes one paw
    # behind the ear to set the ring straight again.
    airborne = min(1, max(0, (t - 15) / 12))
    arc = 4 * airborne * (1 - airborne)
    p.oval(-0.06, -1.15, 1.07, 1.04, BORDER)
    p.oval(-0.06, -1.12, 1, 1.01, "#bd712b")
    left_arm = [
        (-0.76, -1.26),
        (-1.22, -1.32 * SLOPE - 0.61),
        (-1.32, -1.32 * SLOPE - 0.08),
    ]
    p.line(left_arm, BORDER, 0.76)
    p.line(left_arm, PAW, 0.58)
    p.oval(-0.11, -0.87, 0.74, 0.78, MUZZLE)
    mane(
        p,
        x + 0.66 * tilted - 0.58 * arc,
        y - 5.5 * arc + 0.23 * tilted,
        arc,
        math.pi / 2 * airborne + 0.31 * tilted,
    )
    face(p.moved(x, y), catch, windup, sneeze, watch)
    for side in (-1, 1):
        u = 1.32 * side
        v = SLOPE * u
        if side > 0:
            u += 0.68 * pat
            v -= 1.46 * pat
            p.line([(1.05, -0.91), (u, v)], BORDER, 0.70)
            p.line([(1.05, -0.91), (u, v)], PAW, 0.54)
        p.oval(u, v, 0.49, 0.39, BORDER)
        p.oval(u, v - 0.03, 0.40, 0.30, PAW)
        for dx in (-0.12, 0.12):
            p.line([(u + dx, v + 0.05), (u + dx, v + 0.2)], BORDER, 0.071)
    if sneeze > 0.5:
        for i in (-1, 0, 1):
            p.line(
                [(x - 1.6, y + 0.94 + i * 0.42), (x - 2.83, y + 1.46 + i * 0.84)],
                FEATHER,
                0.15,
            )
    tickle(p, t, (x - 0.21, y + 0.19))
    projection(p)


SCENES = [
    ("loewenmaehne", "Die Mähne macht den Abflug", "Bürgerhaus Löwen", SITE, 6, lion)
]
