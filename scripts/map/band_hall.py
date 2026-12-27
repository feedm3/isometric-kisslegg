"""Rehearsal hall in Zaisenhofen. Survey metres from the south-west corner."""

import math
from functools import cache

from civic_models import Model
from shapely import Polygon

SEED = 124716715
FRAME, GLASS, ZINC = "f5f2e5", "415561", "7c8585"


def surfaces():
    # The garden faces the stream. Paving runs round the south gable and
    # joins the higher address side where the existing trio rehearses.
    yield (
        "rehearsal-lawn",
        Polygon(
            [
                (1017.8, -1326.4),
                (1018.6, -1308.4),
                (1030.2, -1310.4),
                (1038, -1314.6),
                (1041.2, -1327.8),
            ]
        ),
    )
    yield (
        "rehearsal-pavers",
        Polygon(
            [
                (1025.5, -1326.4),
                (1025.7, -1322.7),
                (1031.5, -1323.2),
                (1040.3, -1323.5),
                (1040.3, -1314.1),
                (1049.5, -1314.9),
                (1048.7, -1326.6),
                (1044.2, -1327.9),
            ]
        ),
    )


def window(m, x, z, width, height, *, west=False):
    def pane(offset, a, b, w, h, tone):
        if west:
            m.west(-offset, x + a, z + b, w, h, tone)
        else:
            m.south(x + a, -offset, z + b, w, h, tone)

    pane(0.03, -0.07, -0.07, width + 0.14, height + 0.16, "afa99c")
    pane(0.06, 0, 0, width, height, FRAME)
    pane(0.08, 0.08, 0.08, width - 0.16, height - 0.16, GLASS)
    pane(0.10, 0.08, 0.13, width - 0.16, height * 0.41, "62747a")
    if height > 1:
        pane(0.12, width * 0.6 - 0.04, 0, 0.08, height, FRAME)
    pane(0.13, -0.12, -0.12, width + 0.24, 0.10, ZINC)


def sign(m):
    """Illustrated brass notes on a green plaque, distinct from the club crest."""
    m.south(3.65, -0.04, 3.78, 1.94, 1.55, "b5a689")
    m.south(3.68, -0.06, 3.84, 1.88, 1.48, "216050")
    for x, z in ((4.11, 4.19), (4.92, 4.35)):
        m.face(
            [
                (x + 0.24 * math.cos(a), -0.11, z + 0.17 * math.sin(a))
                for a in (i * math.pi / 5 for i in range(10))
            ],
            "ffdc75",
        )
        m.south(x + 0.12, -0.1, z, 0.12, 0.76, "ffdc75")
    m.face(
        [
            (4.23, -0.11, 4.78),
            (5.16, -0.11, 4.94),
            (5.16, -0.11, 5.13),
            (4.23, -0.11, 4.97),
        ],
        "ffdc75",
    )


def roof(m):
    # Dark, horizontally boarded gable with a small louvred vent. The new
    # roof projects well beyond the walls over the recessed south-east bay.
    m.face([(0, 0, 6.18), (11.77, 0, 6.28), (5.99, 0, 8.74)], "605750")
    for i in range(1, 13):
        left, right = 0.5 * i, 11.77 - 0.49 * i
        if left < right:
            m.south(left, -0.02, 6.22 + 0.2 * i, right - left, 0.05, "484342")
    m.south(5.43, -0.04, 6.68, 1.12, 0.67, FRAME)
    m.south(5.52, -0.06, 6.77, 0.94, 0.49, "2f383e")
    for i in range(3):
        m.south(5.54, -0.08, 6.86 + 0.14 * i, 0.9, 0.05, ZINC)
    for x, eave, tint in ((-0.98, 5.88, "4c535e"), (12.74, 5.98, "686f79")):
        front = (x, -1.08, eave)
        peak = (5.99, -1.08, 8.79)
        m.face([front, (x, 12.02, eave), (5.99, 12.02, 8.79), peak], tint, tile=True)
        m.bar(front, peak, 0.12, "909594")
        m.bar((x, -1.06, eave - 0.12), (x, 12.02, eave - 0.12), 0.105, "9c9e97")
    m.bar((5.99, -1.17, 8.8), (5.99, 12.06, 8.8), 0.11, "656970")
    for y in (0.32, 10.63):
        m.bar((-0.15, y, 0.03), (-0.15, y, 5.51), 0.086, ZINC)
        m.bar((-0.15, y, 5.51), (-1.04, y, 5.82), 0.086, ZINC)
    # Flue on the far pitch and a zinc collar above the tiles.
    m.block(9.3, 4.68, 7.21, 0.38, 0.40, 0.34, "51575c", ZINC, "aab3af")
    m.bar((9.49, 4.88, 7.52), (9.49, 4.88, 8.84), 0.116, ZINC)
    m.block(9.34, 4.73, 8.82, 0.30, 0.30, 0.10, "51575c", "676c70", "acb4b1")


def garden(m):
    # The hedge follows the slope. Its shadow falls behind the leaves:
    # projecting onto the house's lower datum would detach it at the top.
    def height(i):
        return 0.96 + 0.13 * i + 0.08 * (i % 3)

    m.west(-7.5, -4.54, -0.6, 0.68, height(0) + 0.6, "577642")
    for i in range(10):
        a = -7.5 + 2 * i
        b = a + 2
        l, r = height(i), height(i + 1)
        m.face(
            [(a, -4.54, l), (b, -4.54, r), (b, -4.54, r - 1.6), (a, -4.54, l - 1.6)],
            ("507041", "567643", "4b693f")[i % 3],
        )
        m.face(
            [(a, -4.54, l), (b, -4.54, r), (b, -3.86, r), (a, -3.86, l)],
            ("879848", "8fa453", "84984d")[i % 3],
        )
    # Two boxes of geraniums flank the garden door.
    for x in (0.94, 6.36):
        m.block(x, -0.36, 3.28, 1.82, 0.32, 0.25, "bd7950", "905337", "c27a4d")
        for i in range(5):
            left = x + 0.34 * i
            z = 3.53 + 0.08 * (i % 2)
            m.block(
                left, -0.37, 3.51, 0.36, 0.34, z - 3.34, "49734d", "416644", "739948"
            )
            m.south(
                left + 0.07,
                -0.39,
                z + 0.02,
                0.17,
                0.19,
                ("ff8c56", "c73d3e", "e94b4a")[i % 3],
            )


@cache
def hall():
    # LoD2 DEBW_001000dhiXR. The terrain drops almost two metres from
    # the street to the garden, exposing the meeting room's lower windows.
    m = Model((1031.04, -1323.35, 12.166), -math.atan2(1.11, 8.96))
    m.west(0, 0, -0.5, 10.99, 6.72, "eeeade")
    m.west(-0.03, 0, -0.5, 10.99, 0.96, "9c9e97")
    m.south(0, 0, -0.5, 9.03, 6.74, "ddd8cc")
    m.south(0, -0.02, -0.5, 9.03, 1.51, "a09e95")
    m.south(9.03, 3.72, 0, 2.74, 6.4, "b8b2a7")
    for y in (0.78, 3.28, 5.78, 8.28):
        window(m, y, 1.72, 1.72, 0.66, west=True)
        window(m, y, 3.64, 1.72, 1.52, west=True)
    for x in (0.92, 6.34):
        window(m, x, 1.82, 1.85, 0.72)
        window(m, x, 3.65, 1.85, 1.48)
    sign(m)
    # Garden access and the edge of a sheltered entrance.
    m.south(3.66, -0.04, 0.68, 1.92, 2.33, "786d5a")
    m.south(3.76, -0.07, 0.76, 1.72, 2.16, "49665e")
    for x in (3.86, 4.71):
        m.south(x, -0.09, 1.63, 0.68, 1.18, "65868a")
    m.south(4.59, -0.11, 0.77, 0.07, 2.18, FRAME)
    m.south(4.71, -0.12, 1.49, 0.24, 0.07, FRAME)
    for x in (9.1, 11.44):
        m.block(x, 0.21, 0.98, 0.24, 0.24, 5.36, "b7b3a5", "918d82", "b7b3a5")
    m.block(9, 0.18, 6.05, 2.77, 0.28, 0.32, "928a79", "9c9587", "bcb8b0")
    m.south(9.62, 3.65, 1.58, 1.62, 2.26, "485f5f")
    m.south(9.69, 3.61, 2.42, 1.47, 1.31, "6e8187")
    # Continuous plinth fitted to the sloping apron.
    for front, back, top in ((-0.92, 0, 0.99), (-1.23, -0.92, 0.83)):
        m.south(3.42, front, 0.3, 2.4, top - 0.3, "87857d")
        m.west(3.42, front, 0.3, back - front, top - 0.3, "96958b")
        m.top(3.42, front, 5.82, back, top, "cec8bc")
    garden(m)
    roof(m)
    return m
