"""Krumbach. The diagonal bottle hall, its six tanks and the returnables yard."""

import math
from functools import cache

import numpy as np
from industry_models import CREAM, FRAME, ZINC, Works

WATER = "24738b"
DEEP = "245168"
ICE = "b4d7d4"
GRADE = 0.73
EAVE = 16.264 - GRADE


def east_west_rows(m, x0, y0, x1, y1, level=EAVE):
    """Keep the panels facing south, even on the two wings at right angles."""
    # In the hall frame both coordinates increase towards the east. Shrink
    # each side by the half-width of a strip, then clip its centreline.
    east, north = m.axes[:2, :2].T
    half = north * 0.64
    low = np.array([x0, y0]) + abs(half)
    high = np.array([x1, y1]) - abs(half)
    # DOP20 shows approximately 36 rows in 82 m of northing.
    spacing = 2.31
    first = math.ceil((north @ [x1, y0]) / spacing)
    last = math.floor((north @ [x0, y1]) / spacing)
    for row in range(first, last + 1):
        centre = row * spacing * north
        start = np.max((low - centre) / east)
        stop = np.min((high - centre) / east)
        if stop - start < 1.75:
            continue
        a = centre + start * east
        b = centre + stop * east
        xy = [a - half, b - half, b + half, a + half]
        m.inlay(
            np.column_stack((xy, np.full(4, level))), 1, round((stop - start) / 1.72)
        )


def bottling_roof(m):
    # Preserve the three wide service corridors and the light strips.
    for left, right in ((6.8, 95.1), (98.4, 149.4)):
        east_west_rows(m, left, 2.81, right, 40.06)
    for i in range(4):
        x = 8.31 + 21.53 * i
        east_west_rows(m, x, 47.11, x + 16.65, 76.11)
    for i in range(5):
        x = 104.9 + 10.77 * i
        east_west_rows(m, x, 47.11, min(x + 6.59, 151.2), 76.11)
    for x in (25.68, 47.19, 68.7, 90.21):
        m.field(x, 48.16, x + 2.94, 75.33, EAVE, light=True)
    for left, bottom, right, top in (
        (6.8, 82.4, 35.1, 120.8),
        (6.8, 121.5, 24.7, 135.5),
        (37.5, 84.1, 96.5, 107.3),
        (37.5, 108.1, 55.8, 121.9),
        (79.6, 108.1, 96.5, 121.9),
        (98.51, 84.1, 150.7, 122.8),
    ):
        east_west_rows(m, left, bottom, right, top)
    east_west_rows(m, -16.23, 80.4, -0.75, 110.8)
    # nDOM1 rises from the roof at 16.26 m to about 22 m above datum.
    m.top(55.42, 112.46, 77.72, 136.82, EAVE + 0.06, "899694")
    m.block(62.93, 115.61, EAVE, 14.76, 21.08, 5.84, "b6c1bd", "d2dcd7", "e6e7dd")
    m.south(63.61, 115.55, EAVE + 3.04, 13.41, 1.94, FRAME)
    for i in range(5):
        m.south(63.69, 115.49, EAVE + 3.15 + i * 0.36, 13.25, 0.17, ZINC)
    for x in (64.64, 71.9):
        m.block(x, 130.4, EAVE + 5.83, 2.72, 3.47, 0.39, ZINC, ZINC, CREAM)
    for y in (44.76, 78.17):
        m.south(6.43, y, EAVE, 145.42, 0.32, ZINC)
        m.top(6.43, y, 151.85, y + 0.25, EAVE + 0.32, CREAM)


def storage(m):
    """Six circular tops immediately behind the small LoD2 connections."""
    # The rear strip of land is about 7 m above the loading apron.
    y = 154.28
    colours = (
        "809194",
        "a6b3b0",
        "c0ccca",
        "e2e8de",
        "c6d3ce",
        "99adb0",
        "819099",
        "687a86",
    )
    angles = [math.pi - m.bearing + i * math.tau / 16 for i in range(16)]
    for i in range(6):
        x = 76.31 + i * 10
        rim = [(x + 4.55 * math.cos(a), y + 4.55 * math.sin(a)) for a in angles]
        for j, tint in enumerate(colours):
            a, b = rim[j], rim[j + 1]
            m.face([(*a, 6.81), (*b, 6.81), (*b, 15.18), (*a, 15.18)], tint)
        m.face([(*p, 15.18) for p in rim], ZINC, shadow=True)
        for j, a in enumerate(rim):
            b = rim[(j + 1) % len(rim)]
            m.face(
                [(*a, 15.22), (*b, 15.22), (x, y, 16.72)],
                "d0dcd5" if j < 5 else "edf1e9",
            )
        m.block(x - 0.42, y - 0.42, 16.47, 0.84, 0.84, 0.36, ZINC, FRAME, CREAM)


def loading(m):
    m.south(0, -0.09, -0.22, 97.98, 15.87, "dce4df")
    m.south(98, 0.29, -0.22, 53.94, 15.72, "dce4df")
    for x, y, width in ((0, -0.14, 98), (98, 0.24, 53.94)):
        m.south(x, y, 14.31, width, 1.21, WATER)
        m.south(x, y, 13.89, width, 0.36, ICE)
        m.south(x, y, -0.2, width, 1.37, ZINC)
    # Leave the east end closed where the ground rises by six metres.
    for i in range(14):
        x = 45.54 + 7.57 * i
        y = -0.21 if x < 97 else 0.2
        m.ribbon(x, y, 10.27, 6.63, 2.05, 4)
        m.south(x - 0.59, y, 1.12, 0.19, 12.77, ZINC)
    m.west(152.08, 0.53, -0.16, 137.33, 15.67, "b5c5c6")
    m.west(152.14, 0.53, 14.31, 137.33, 1.21, DEEP)
    for i in range(16):
        y = 1.29 + 8.53 * i
        m.west(152.19, y, 10.27, 7.17, 2.05, FRAME)
        m.west(152.27, y + 0.16, 10.42, 6.85, 1.75, "628290")
    # Dark dock seals and short horizontal windows on the lower level.
    for i in range(6):
        x = 46.49 + 7.57 * i
        m.south(x, -0.25, 0, 4.87, 5.41, FRAME)
        m.south(x + 0.6, -0.33, 0.65, 3.67, 4.02, "93a5ac")
        m.south(x + 0.71, -0.4, 2.32, 3.42, 0.47, DEEP)
        m.south(x + 0.46, -0.49, 0.54, 3.95, 0.25, "dfb95d")
        m.south(x - 0.11, -0.39, 5.21, 5.1, 0.41, WATER)
    for x in (3.3, 12.16):
        m.shutter(x, -0.32, 5.82, 5.18, DEEP)
    m.block(0.18, -8.13, 5.81, 21.86, 8.21, 0.44, DEEP, WATER, "cbdbdb")
    for x in (0.62, 10.94, 21.38):
        m.block(x, -7.76, -0.23, 0.36, 0.36, 6.05, FRAME, ZINC, CREAM)
    m.ribbon(2.07, -0.19, 10.27, 18.53, 2.05, 10)
    m.ribbon(24, -0.19, 2.28, 19.3, 2.27, 10)
    m.south(23.54, -0.18, 8.16, 20.25, 4.61, DEEP)
    m.sign("KRUMBACH", 24.61, -0.26, 9.18, 18.15, 2.63, CREAM)


def crates(m):
    """Packed lanes of returnables south of the access road."""
    blues = ("3c5664", "536e77", "70909a")
    amber = ("704e3d", "97694a", "bd9675")
    # Keep a generous break at the service road, and taper with the hedge.
    for i, back in enumerate((46, 42, 43, 41, 39, 40, 37, 36, 35, 33, 31, 29)):
        x = 0.5 + 6.91 * i
        y = -back
        h = (4.11, 4.51, 3.84, 4.36)[i % 4]
        side, front, lid = amber if i in (2, 6, 7, 11) else blues
        length = back - 18.94
        m.block(x, y, -0.33, 5.24, length, h + 0.33, side, front, lid)
        for seam in range(1, 4):
            m.south(x, y - 0.06, h * seam / 4, 5.24, 0.095, side)
            m.west(x + 5.3, y, h * seam / 4, length, 0.095, front)
            u = x + seam * 1.31
            m.top(u, y, u + 0.09, y + length, h + 0.04, front)
        for j in range(1, round(length / 3.5)):
            v = y + j * 3.5
            m.top(x, v, x + 5.24, v + 0.13, h + 0.04, front)


@cache
def mineral_water():
    m = Works((-2828.31, 576.27), (-2758.14, 507.88), GRADE)
    bottling_roof(m)
    storage(m)
    loading(m)
    crates(m)
    return m
