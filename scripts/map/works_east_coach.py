"""Gomm at Raiffeisenstraße 10, with a raised shop floor roof and loading apron."""

from functools import cache
from itertools import pairwise

from industry_models import CREAM, FRAME, ZINC, Works

NAVY = "355778"
OCHRE = "e9ad49"
STEEL = "74848b"
SHEET = "c9cfcb"


def high_bay(m):
    """Keep the original centre ridge and its two measured skylights."""
    # LoD2 joins the eaves to the ridge in one slope. nDOM1 resolves two
    # flat shoulders around the spine, rising above the lower side bays.
    for left, right, base in ((9.35, 17.6, 4.75), (22.81, 30.32, 6.58)):
        m.top(left, 0, right, 50.32, 6.78, SHEET, shadow=True)
        m.west(left, 0, base, 50.32, 6.78 - base, "94a4ae")
        for i in range(5):
            x = left + 0.36 + i * 1.53
            m.top(x, 0, x + 0.08, 50.32, 6.81, "b5bfbe")
    for i in range(5):
        y = 0.82 + 6.48 * i
        m.west(9.27, y, 5.39, 5.92, 0.98, FRAME)
        for j in range(3):
            m.west(9.23, y + 0.11 + 1.91 * j, 5.46, 1.82, 0.83, "638393")
    m.top(20.24, 0, 20.60, 50.32, 7.31, "dfdfd8")

    # Short higher block at the northwest corner of the long hall.
    m.block(-0.09, 33.25, -0.51, 11.17, 17.06, 8.24, "c1cbce", "d4dcd9", CREAM)
    m.south(-0.09, 33.19, 7.3, 11.17, 0.42, STEEL)
    m.ribbon(0.61, 33.14, 5.48, 7.85, 1.33, 5)
    m.west(-0.17, 33.25, 7.3, 17.06, 0.42, STEEL)
    for j in range(4):
        y = 34.11 + 4.03 * j
        m.west(-0.17, y, 4.84, 3.19, 1.67, FRAME)
        m.west(-0.23, y + 0.1, 4.95, 2.99, 1.45, "53717f")
        m.west(-0.22, y, 0.48, 3.19, 1.71, FRAME)


def frontage(m):
    m.south(0, -0.08, -0.39, 36.3, 3.66, "dce0db")
    m.face([(0, -0.08, 3.27), (9.35, -0.08, 3.27), (9.35, -0.08, 5.11)], SHEET)
    m.south(9.35, -0.08, 3.27, 20.97, 3.51, "dce0db")
    m.south(9.35, -0.14, 6.48, 20.97, 0.31, NAVY)
    m.south(9.35, -0.17, 6.35, 20.97, 0.13, OCHRE)
    m.sign("GOMM", 12.02, -0.24, 5.19, 9.95, 0.94, NAVY)
    m.ribbon(0.65, -0.16, 0.92, 7.57, 1.59, 5)
    m.block(0.49, -1.72, 2.67, 7.89, 1.72, 0.21, STEEL, FRAME, SHEET)
    m.south(0, -0.18, 2.98, 9.35, 0.29, NAVY)
    # Each pad follows the 10 m regional grade with a 5 cm reveal.
    for x, left, right in ((11.01, -0.02, 0.01), (17.92, 0.01, 0.04)):
        m.shutter(x, -0.22, 5.07, 4.79, NAVY)
        m.face(
            [
                (x - 0.21, -4.13, left),
                (x + 5.28, -4.13, right),
                (x + 5.28, -0.18, 0.06),
                (x - 0.21, -0.18, 0.05),
            ],
            "c1bfb5",
        )
        m.top(x - 0.19, -4.03, x + 5.26, -3.84, right + 0.03, ZINC)
    m.west(-0.11, 0, -0.51, 33.25, 3.78, "c1cbce")
    m.west(-0.17, 0, 2.98, 33.25, 0.29, NAVY)
    for i in range(5):
        y = 0.54 + 6.55 * i
        m.west(-0.18, y, 1.13, 5.84, 1.29, FRAME)
        for j in range(4):
            m.west(-0.24, y + 0.1 + 1.44 * j, 1.22, 1.32, 1.11, "637f8d")

    # DOP20 and nDOM1 show a 12.5 × 8 m flat cover east of the two doors.
    # The ground beneath the canopy climbs a further 22 cm to the east.
    grades = (
        (23.82, 0, 0.06),
        (30.05, 0.07, 0.08),
        (33.15, 0.12, 0.09),
        (36.29, 0.22, 0.12),
    )
    for (x, south, north), (right, front, back) in pairwise(grades):
        m.face(
            [
                (x, -9.35, south),
                (right, -9.35, front),
                (right, -0.08, back),
                (x, -0.08, north),
            ],
            "a49f91",
        )
    m.block(23.81, -9.14, 4.59, 12.48, 9.14, 0.39, STEEL, NAVY, "ecece2")
    for i in range(4):
        x = 26.31 + 2.5 * i
        m.top(x, -9.14, x + 0.07, -0.08, 5.02, "d8d9d4")
    m.south(23.81, -9.2, 4.63, 12.48, 0.11, OCHRE)
    m.south(24.03, -0.18, -0.11, 11.92, 3.17, "646f75")
    for x in (23.99, 29.91, 35.84):
        m.block(x, -8.97, -0.15, 0.26, 0.26, 4.76, FRAME, STEEL, STEEL)
        m.south(x, -9.01, -0.04, 0.26, 0.92, OCHRE)
        for z in (0.25, 0.65):
            m.south(x, -9.06, z, 0.26, 0.13, FRAME)


def box_body(m, x, y, floor, length, stripe):
    """A box body awaiting its chassis, with twin doors and four trestle legs."""
    for u in (x + 0.13, x + 2.21):
        for v in (y + 0.53, y + length - 0.68):
            m.south(u, v, floor, 0.16, 0.74, FRAME)
            m.west(u, v, floor, 0.16, 0.74, STEEL)
    m.block(x, y, floor + 0.69, 2.5, length, 2.53, "c1cbd0", ZINC, "edece5")
    m.west(x - 0.05, y, floor + 0.8, length, 0.21, stripe)
    m.west(x - 0.05, y, floor + 2.98, length, 0.11, CREAM)
    m.west(x - 0.05, y + 0.15, floor + 1.01, 0.12, 1.97, ZINC)
    m.west(x - 0.05, y + length - 0.26, floor + 1.01, 0.12, 1.97, ZINC)
    for i in (0, 1):
        u = x + 0.09 + i * 1.19
        m.south(u, y - 0.06, floor + 0.83, 1.13, 2.29, CREAM)
        m.south(u + 0.64 - i * 0.24, y - 0.11, floor + 0.91, 0.08, 2.13, STEEL)
        m.south(u + 0.09 + i * 0.65, y - 0.11, floor + 0.96, 0.28, 0.11, "b74b36")


@cache
def coachworks():
    m = Works((944.95, -1874.37), (981.24, -1875.44), 16.58)
    high_bay(m)
    frontage(m)
    box_body(m, 13.42, -32.98, -0.12, 7.31, NAVY)
    box_body(m, 18.38, -33.72, -0.04, 5.16, OCHRE)
    return m
