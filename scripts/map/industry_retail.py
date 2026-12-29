"""Two smaller shops, on Erlenweg and in the old centre."""

import math
from functools import cache

from industry_models import CREAM, FRAME, ZINC, Works

PLUM = "77344b"
RED = "b94d38"


@cache
def outlet():
    m = Works((675.07, -263.36), (691.19, -282.72), 11.39)
    # Ten pale lights on the dark roof. The regular survey already catches
    # the fourth in the rear row, so leave that one and its trim intact.
    for y in (9.55, 16.23):
        for i in range(5):
            if i == 3 and y > 10:
                continue
            x = -0.15 + i * 5.05
            m.block(x - 0.74, y - 1.08, 7, 1.48, 2.16, 0.21, FRAME, ZINC, "87949a")
            m.top(x - 0.63, y - 0.94, x + 0.63, y + 0.94, 7.27, "dce6e4")
    # The short corner bay is set out another 24 cm.
    m.south(-5.18, -0.29, -0.1, 5.2, 7.1, PLUM)
    m.south(0, -0.08, -0.1, 25.2, 7.1, "e8e5de")
    m.south(0, -0.14, 6.54, 25.2, 0.46, PLUM)
    m.south(0, -0.14, -0.12, 25.2, 0.67, ZINC)
    m.west(25.28, 0, -0.17, 24.97, 7.17, "c4c0bf")
    m.west(25.34, 0, 6.54, 24.97, 0.46, "612941")
    m.west(25.34, 0, -0.18, 24.97, 0.73, FRAME)
    for i in range(5):
        y = 0.84 + i * 4.83
        m.west(25.41, y, 3.75, 4.02, 1.67, FRAME)
        m.west(25.47, y + 0.13, 3.86, 3.76, 1.43, "6b808b")
        m.west(25.53, y + 1.96, 3.81, 0.12, 1.57, FRAME)
    m.ribbon(-4.84, -0.38, 0.82, 4.36, 2.96, 3, CREAM)
    m.ribbon(1.11, -0.22, 0.85, 10.77, 2.93, 5)
    for i, tint in enumerate(("d8cab9", "d78979", "a6bcc0", "ecdba8", "d79aab")):
        # A series of fabric swatches behind the broad display window.
        x = 1.57 + 2.15 * i
        m.south(x, -0.33, 1.34, 1.28, 1.87, tint)
        m.south(x, -0.4, 2.88, 1.28, 0.18, CREAM)
        m.south(x + 0.88, -0.4, 1.34, 0.23, 1.54, PLUM)
    m.block(-5.18, -0.94, 3.98, 17.45, 0.96, 0.21, FRAME, PLUM, "c3c6c1")
    m.south(13.45, -0.16, 1.78, 10.56, 3.48, PLUM)
    m.sign("SPEIDEL", 14.08, -0.24, 3.33, 9.3, 1.29, CREAM)
    m.sign("OUTLET", 16.06, -0.24, 2.24, 5.38, 0.69, "eed6b4")
    return m


def bicycle(m):
    """A painted bicycle on the gable above the rear courtyard."""
    for x in (4.11, 5.92):
        rim = [
            (x + 0.55 * math.cos(a), 7.79 + 0.55 * math.sin(a))
            for a in (i * math.tau / 16 for i in range(16))
        ]
        m.line(rim + rim[:1], -0.21, 0.13, FRAME)
    m.line(
        [(4.11, 7.79), (4.68, 8.53), (5.66, 8.53), (4.93, 7.79), (4.11, 7.79)],
        -0.27,
        0.12,
        RED,
    )
    m.line([(4.61, 8.79), (4.93, 7.79)], -0.27, 0.12, RED)
    m.line([(5.92, 7.79), (5.53, 8.97), (5.99, 8.97)], -0.27, 0.11, RED)
    m.south(4.33, -0.33, 8.73, 0.58, 0.15, FRAME)


@cache
def cycle_shop():
    # The street door is on the other side. Put the identifying cues above
    # the neighbouring low roof. Keep the narrow lane on the east unobstructed.
    m = Works((107.44, 63.68), (116.98, 64.25), 7.09)
    m.south(0, -0.09, -0.15, 8.39, 5.81, "f0e2c2")
    m.south(8.39, -0.09, 2.67, 1.15, 2.99, "f0e2c2")
    m.face(
        [
            (0, -0.09, 5.66),
            (9.54, -0.09, 5.66),
            (9.54, -0.09, 6.42),
            (5, -0.09, 11.8),
            (0, -0.09, 5.9),
        ],
        "f0e2c2",
    )
    m.line([(0, 5.9), (5, 11.8), (9.54, 6.42)], -0.16, 0.14, "824531")
    m.south(0.65, -0.15, 5.32, 7.81, 1.26, RED)
    m.sign("WENZLER", 1.11, -0.24, 5.57, 6.91, 0.77, CREAM)
    bicycle(m)
    for x in (1.07, 4.96):
        m.ribbon(x, -0.16, 3.19, 2.92, 1.54, 2, "876047")
    m.ribbon(0.83, -0.16, 0.43, 6.96, 2.16, 4)
    return m


@cache
def electrical():
    m = Works((-27.58, -731.89), (-16.26, -733.68), 12.02)
    # A long dark western plane with a single pale opening. Leave a margin
    # around the 3 × 12 m bright rectangle already painted by the survey.
    for left, front, right, back in (
        (-1.88, 19.29, 4.99, 33.6),
        (-1.86, 33.6, -1.07, 46.14),
        (2.18, 33.6, 4.99, 46.14),
        (-1.85, 46.14, 4.99, 55.59),
    ):
        low = 8.97 + left * 0.571
        high = 8.97 + right * 0.571
        m.face(
            [
                (left, front, low),
                (right, front, high),
                (right, back, high),
                (left, back, low),
            ],
            "444f60",
        )
        for i in range(-1, 5):
            x = i + 0.39
            if left < x < right:
                m.top(x, front, x + 0.065, back, 9.04 + x * 0.571, "657080")
    # Use the setback between the gable and lower service bay for the sign.
    m.south(-1.88, 18.02, 3.64, 13.29, 3.88, "e6e5de")
    m.south(-1.29, 17.92, 4.13, 12.1, 2.82, "223f58")
    yellow = "eabe4b"
    m.sign("ELEKTRO", 2.04, 17.84, 5.85, 5.82, 0.64, yellow)
    m.sign("SCHNEIDER", 1.91, 17.84, 4.54, 8.34, 0.91, CREAM)
    m.line(
        [(0.63, 6.55), (-0.25, 5.54), (0.79, 5.54), (-0.16, 4.48)], 17.78, 0.31, yellow
    )
    m.south(0, -0.09, -0.81, 11.46, 4.4, "d7dddb")
    m.south(0, -0.16, 3.08, 11.46, 0.52, yellow)
    m.shutter(5.89, -0.18, 4.6, 2.94, FRAME)
    m.ribbon(0.7, -0.18, 0.69, 4.31, 1.88, 3)
    m.west(-0.11, 0, -0.81, 18.2, 4.4, "b2bfc1")
    m.west(-0.17, 0, 3.08, 18.2, 0.51, "be943a")
    m.west(-2.04, 18.22, -0.81, 37.44, 8.49, "c2cacc")
    m.west(-2.11, 18.22, 7.17, 37.44, 0.51, "be943a")
    for i in range(9):
        y = 18.93 + i * 4.07
        for z in (0.87, 4.15):
            m.west(-2.15, y, z, 3.29, 2.02, FRAME)
            m.west(-2.22, y + 0.16, z + 0.15, 2.97, 1.72, "738e96")
            m.west(-2.27, y + 1.54, z, 0.15, 2.02, FRAME)
    return m
