"""A fictional visit from a blue tit on the mapped pasture at Oberriedgarten."""

import math

from neighbourhood_art import GOLD, INK, LEAF, LINEN, MINT

CREAM = "#fff4d8"
CHESTNUT = "#ab5130"
SNOUT = "#f39981"
BREAST = "#ffdb42"
FRAMES = 48


def ease(t, start, end):
    a = min(1, max(0, (t - start) / (end - start)))
    return a * a * (3 - 2 * a)


def head(t, calf):
    """Local forehead, muzzle, forward gaze and ear flick."""
    recoil = ease(t, 24, 27) - ease(t, 27, 29)
    sneeze = ease(t, 27, 29) - ease(t, 29, 34)
    look = ease(t, 5, 16) - ease(t, 35, 44)
    if calf:
        # Sniff twice, wind up, sneeze, then tentatively look up again.
        sniff = abs(math.sin((t - 17) * math.pi / 4)) if 17 <= t <= 25 else 0
        lift = 1.06 * look + 0.21 * sniff + 0.67 * recoil - 1.39 * sneeze
        reach = 0.22 * look - 0.41 * recoil + 0.37 * sneeze
    else:
        lift = 0.33 * (ease(t, 27, 30) - ease(t, 35, 43)) + 0.07 * math.sin(
            math.tau * t / 24
        )
        reach = 0.12 * look
    hx, hy = 3.68 + reach, -3.8 - lift * 0.68
    nx, ny = hx + 0.63 + (0.73 if calf else 0.12) * look, hy + 0.76 - 0.32 * lift
    return hx, hy, nx, ny, look, sneeze


def cattle(p, x, y, t, *, calf=False):
    """Keep hooves planted. Return the moving tip of the muzzle for the bird."""
    s = 0.67 if calf else 1
    sign = -1 if calf else 1
    coat = "#cc723c" if calf else CHESTNUT
    shade = "#a04a2d" if calf else "#7c3e2e"
    sway = math.sin(math.tau * (t / 24 + 0.25 * calf))

    def at(a, b):
        return x + a * sign * s, y + b * s

    def oval(a, b, rx, ry, color):
        p.oval(*at(a, b), rx * s, ry * s, color, -b * s / 3.2)

    def poly(pts, color, z):
        p.poly([at(*pt) for pt in pts], color, z * s)

    def line(pts, color, width, z):
        p.line([at(*pt) for pt in pts], color, width * s, z * s)

    def legs(near):
        for front in (False, True):
            hip = (2.05 if front else -2.05) + (0 if near else 0.62)
            foot = hip + (0.12 if front else -0.29)
            h = (0 if near else -0.67) + (0.2 if front else -0.15)
            knee = hip + (0.12 if front else -0.48)
            line(
                [(hip, -2.5), (knee, h - 1), (foot, h - 0.18)],
                CREAM if near else "#baa48c",
                0.43,
                0.34,
            )
            oval(foot + 0.05, h - 0.12, 0.29, 0.18, INK)

    p.shadow(x, y - 0.22 * s, 3.8 * s, 0.81 * s)
    legs(False)
    # Curving switch and a darker tuft at the tip.
    tip = -3.72 + 0.59 * sway
    line(
        [(-2.39, -4.08), (-3.15, -3.69), (-3.39, -2.62), (tip, -1.62)], coat, 0.21, 0.89
    )
    poly(
        [
            (tip, -1.94),
            (tip + 0.21, -1.45),
            (tip - 0.33 + 0.38 * sway, -0.98),
            (tip - 0.21, -1.57),
        ],
        shade,
        0.5,
    )
    oval(0, -2.87, 2.98, 1.43, "#d4b895")
    oval(-0.02, -3.18, 3.04, 1.41, CREAM)
    oval(-1.81, -3.22, 1.31, 1.38, coat)
    oval(-0.89, -3.84, 0.92, 0.67, coat)
    oval(-1.93, -3.91, 0.75, 0.35, "#d9844d")
    oval(1.72, -3.0, 1.34, 1.37, coat)
    oval(0.65, -2.56, 0.57, 0.61, coat)
    legs(True)
    for hip in (-2.05, 2.05):
        oval(hip, -2.48, 0.56, 0.85, coat)
        oval(hip, -2.14, 0.38, 0.45, shade)

    hx, hy, nx, ny, look, sneeze = head(t, calf)
    line([(2, -3.08), (hx, hy)], coat, 1.98, 1.07)
    if not calf:
        line([(2.17, -4.29), (2.56, -2.83), (2.98, -2.51)], "#b42d24", 0.31, 1.03)
        oval(2.94, -1.65, 0.12, 0.13, INK)
        poly(
            [(2.69, -2.47), (3.1, -2.47), (3.34, -1.77), (2.52, -1.77)], "#c6842a", 0.65
        )
        line([(2.82, -2.4), (2.75, -1.96)], "#ffe897", 0.12, 0.68)
        line([(2.58, -1.93), (3.23, -1.93)], GOLD, 0.22, 0.64)
    for side in (-1, 1):
        ear = hx + side * (1.56 - 0.69 * (side > 0) * calf * look)
        tip = hy - 0.95 - side * (0.13 * sway + 0.47 * sneeze)
        poly(
            [
                (hx + side * 0.66, hy - 0.84),
                (ear, tip),
                (ear - side * 0.17, tip + 0.43),
                (hx + side * 0.69, hy - 0.19),
            ],
            shade,
            1.42,
        )
        line(
            [(hx + side * 0.86, hy - 0.55), (ear - side * 0.26, tip + 0.2)],
            "#ed9674",
            0.14,
            1.45,
        )
    oval(hx, hy, 1.03, 1.12, CREAM)
    oval(hx - 0.59, hy - 0.21, 0.49, 0.75, coat)
    oval(hx - 0.14, hy - 1.08, 0.43, 0.22, CREAM)
    poly(
        [(hx - 0.38, hy - 1), (hx - 0.57, hy - 1.42), (hx + 0.19, hy - 1.09)],
        CREAM,
        1.56,
    )
    # The calf squeezes both eyes shut at the sneeze.
    blink = 27 <= t <= 31 if calf else t in (4, 30, 31)
    for side in (-1, 1):
        ex, ey = hx + 0.53 * side + 0.08 + 0.23 * calf * look, hy - 0.22
        if blink:
            line(
                [(ex - 0.2, ey), (ex, ey - 0.09), (ex + 0.18, ey + 0.02)],
                INK,
                0.13,
                1.27,
            )
        else:
            oval(ex, ey, 0.19, 0.23, INK)
            if not calf and side == -1:
                oval(ex + 0.04, ey - 0.09, 0.04, 0.04, CREAM)
    if calf:
        line([(hx, hy + 0.41), (nx, ny)], CREAM, 1.2, 0.92)
    oval(nx - 0.1, ny + 0.21, 0.79, 0.47, "#b35f4f")
    oval(nx, ny, 0.88, 0.54, SNOUT)
    for side in (-1, 1):
        oval(nx + 0.39 * side + 0.06, ny - 0.01, 0.12, 0.14, shade)
    if calf:
        if 29 <= t < 33:
            gust = (t - 29) / 4
            for dx, dy in [(1.37, 0.13), (0.96, 0.59), (1.19, 1.04)]:
                oval(
                    nx + dx + 2.32 * gust,
                    ny + dy * (1 + gust),
                    0.23 - 0.17 * gust,
                    0.12 - 0.09 * gust,
                    "#e4f6e8",
                )
        # Landing and takeoff use the perch at the instant of contact.
        _, _, nx, ny, _, _ = head(min(27, max(17, t)), True)
        return at(nx + 0.41, ny - 0.43)


def blue_tit(p, x, y, t, flying):
    turn = 1 if t < 30 or t >= 44 else -1
    wing = math.cos(math.pi * t * 0.75) if flying else 0
    peck = max(0, 1 - abs(t - 22) / 2)
    z = -y / 3.2
    # Keep the bright breast legible and both feet on the moving perch.
    p = p.scaled(0.48, x, y, z)
    for dx in (-0.1, 0.13):
        p.line([(x + dx, y - 0.32), (x + dx, y)], INK, 0.1, z)
    p.line(
        [(x, y - 0.4), (x - turn * 0.83, y - 0.64 - 0.23 * peck)], "#285373", 0.16, z
    )
    p.oval(x, y - 0.46, 0.46, 0.33, BREAST, z + 0.1)
    p.oval(x - turn * 0.11, y - 0.55, 0.37, 0.19, "#29619a", z + 0.13)
    if flying:
        p.poly(
            [
                (x + turn * 0.27, y - 0.59),
                (x - turn * 0.63, y - 0.68 - 0.9 * wing),
                (x - turn * 0.52, y - 0.43),
            ],
            "#29619a",
            z + 0.22,
        )
    hx, hy = x + turn * (0.32 + 0.13 * peck), y - 0.73 + 0.41 * peck
    p.oval(hx, hy, 0.29, 0.29, "#29619a", z + 0.22)
    p.oval(hx, hy + 0.06, 0.28, 0.18, LINEN, z + 0.24)
    p.oval(hx + 0.08 * turn, hy, 0.075, 0.075, INK, z + 0.25)
    p.poly(
        [
            (hx + turn * 0.21, hy + 0.01),
            (hx + turn * (0.52 - 0.19 * peck), hy + 0.14 + 0.17 * peck),
            (hx + turn * 0.21, hy + 0.2),
        ],
        INK,
        z + 0.2,
    )


def pasture(p, phase):
    t = phase * FRAMES
    cattle(p, -5.14, 0, t)
    nose = cattle(p, 5.97, 1.42, t, calf=True)
    # Feet follow the living perch until the calf sneezes the bird off.
    back = (-6.22, -4.47)
    going = ease(t, 4, 17)
    returning = ease(t, 27, 43)
    blend = going - returning
    x = back[0] + (nose[0] - back[0]) * blend
    y = back[1] + (nose[1] - back[1]) * blend
    if 4 < t < 17:
        y -= 3.36 * math.sin(math.pi * (t - 4) / 13)
    elif 27 < t < 43:
        arc = math.sin(math.pi * (t - 27) / 16)
        x += 1.93 * arc
        y -= 5.95 * arc
    blue_tit(p, x, y, t, 0 < blend < 1)
    for x, y in [(-8.88, 0.72), (-4.2, 1.03), (0.14, 1.27), (6.1, 2.52)]:
        p.line([(x - 0.32, y - 0.35), (x, y), (x + 0.26, y - 0.62)], LEAF, 0.16, 0.07)
        p.line([(x, y), (x - 0.08, y - 0.7)], MINT, 0.12, 0.1)
        p.oval(x - 0.08, y - 0.7, 0.2, 0.15, GOLD, 0.21)


SCENES = [
    (
        "hatschi",
        "Hatschi, kleines Kälbchen!",
        "Weide bei Oberriedgarten",
        # OSM way 1222562119, meadow=pasture. Open grass in the LGL DOP20
        # crop 563628,5292555,563848,5292715 (EPSG:25832), west of the tree row.
        (-2264, -369),
        6,
        pasture,
    ),
]
