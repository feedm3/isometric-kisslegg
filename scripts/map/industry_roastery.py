"""Cafésito's two-tone roof and the shallow south bay of the roastery."""

import math
from functools import cache

from industry_models import CREAM, ZINC, Works

BEAN = "613d32"
OCHRE = "c57d48"
PORCH = "ad5743"


def sheet(m, x, end, y, back, low, high, tint):
    """Red cladding on one plane of the asymmetric gable."""
    m.face([(x, y, low), (end, y, high), (end, back, high), (x, back, low)], tint)
    for i in range(1, round(end - x)):
        u = x + i
        h = low + (high - low) * i / (end - x) + 0.048
        m.top(u, y, u + 0.06, back, h, "da9076")


@cache
def roastery():
    m = Works((888.53, -2021.65), (918.45, -2023.66), 16.4)
    # DOP20 shows red metal over the south end and the lower west slope.
    sheet(m, 0, 19.75, 0, 11.32, 2.89, 7.39, PORCH)
    sheet(m, 19.75, 29.96, 0, 11.32, 7.39, 5.24, "cd7355")
    sheet(m, 0, 10.01, 11.32, 30.72, 2.89, 5.17, PORCH)
    # Refit the four observed 1.8 m roof lights on top of that cladding.
    for x, y in ((5.24, 7.13), (5.24, 12.22), (5.24, 17.32), (15.25, 7.14)):
        h = 2.89 + x * 0.228
        m.face(
            [
                (x, y, h),
                (x + 1.8, y, h + 0.41),
                (x + 1.8, y, h + 0.62),
                (x, y, h + 0.21),
            ],
            ZINC,
        )
        m.west(x, y, h, 1.8, 0.21, ZINC)
        m.face(
            [
                (x, y, h + 0.21),
                (x + 1.8, y, h + 0.62),
                (x + 1.8, y + 1.8, h + 0.62),
                (x, y + 1.8, h + 0.21),
            ],
            "71808a",
        )
        m.face(
            [
                (x + 0.11, y + 0.11, h + 0.28),
                (x + 1.69, y + 0.11, h + 0.64),
                (x + 1.69, y + 1.69, h + 0.64),
                (x + 0.11, y + 1.69, h + 0.28),
            ],
            "c9dada",
        )
    m.west(-0.15, 0, -0.36, 40.64, 3.18, "d2be99")
    m.west(-0.2, 0, 2.57, 40.64, 0.28, BEAN)
    for y in (1, 8.53, 16.06, 23.59, 31.12):
        m.west(-0.23, y, 0.78, 6.62, 1.42, BEAN)
        for i in range(4):
            m.west(-0.31, y + 0.1 + i * 1.63, 0.89, 1.52, 1.2, "557179")
    return m


@cache
def south_bay():
    m = Works((888.27, -2025.64), (918.19, -2027.65), 16.4)
    sheet(m, 0, 19.96, 0, 4, 2.93, 7.18, PORCH)
    sheet(m, 19.96, 29.98, 0, 4, 7.18, 5.08, "cd7355")
    m.west(-0.09, 0, -0.27, 4, 3.12, OCHRE)
    m.south(0, -0.06, -0.27, 29.98, 3.12, "eedcb7")
    for left, right, low, high in ((0, 19.96, 2.85, 7.09), (19.96, 29.98, 7.09, 5.0)):
        m.face(
            [
                (left, -0.06, 2.84),
                (right, -0.06, 2.84),
                (right, -0.06, high),
                (left, -0.06, low),
            ],
            "eedcb7",
        )
        m.bar((left, -0.16, low), (right, -0.16, high), 0.12, BEAN)
    m.south(0, -0.13, -0.27, 29.98, 0.64, ZINC)
    m.south(0, -0.13, 2.64, 29.98, 0.21, BEAN)
    for x in (0.18, 7.68, 11.56, 19.85, 23.58, 29.61):
        m.south(x, -0.19, -0.24, 0.23, 3.06, OCHRE)
    for x, width in ((0.75, 6.45), (12.27, 7.05)):
        m.ribbon(x, -0.16, 0.56, width, 1.73, 4, BEAN)
    for x in (8.54, 20.48):
        m.ribbon(x, -0.16, 0.02, 2.43, 2.39, 2, BEAN)
    m.shutter(24.53, -0.22, 4.27, 3.96, BEAN)
    m.south(11.62, -0.18, 3.04, 11.65, 1.99, BEAN)
    m.sign("CAFESITO", 13.95, -0.26, 3.43, 8.77, 1.02, CREAM)
    m.face(
        [
            (17.8, -0.26, 4.55),
            (18.09, -0.26, 4.55),
            (18.29, -0.26, 4.83),
            (17.95, -0.26, 4.83),
        ],
        CREAM,
    )
    # A hand-drawn bean on the sign, split by a short curved crease.
    bean = []
    for i in range(16):
        a = i * math.tau / 16
        bean.append(
            (
                12.8 + 0.58 * math.cos(a) + 0.28 * math.sin(a),
                -0.26,
                4.01 + 0.71 * math.sin(a),
            )
        )
    m.face(bean, OCHRE)
    m.line(
        [(12.49, 3.35), (12.9, 3.86), (12.74, 4.24), (13.11, 4.69)], -0.33, 0.11, BEAN
    )
    return m
