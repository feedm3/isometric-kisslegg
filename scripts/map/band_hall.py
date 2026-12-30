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


def east_steps(m):
    """Single leaf, landing and six risers on the paved, uphill eave side."""
    # The west lawn is almost two metres lower. The club photograph shows
    # the small high window to the right of the door when looking west.
    m.west(11.77, 3.72, 0, 7.27, 6.38, "dedbd1")
    m.west(11.79, 5.43, 2.48, 1.12, 2.21, "ccc9bf")
    m.west(11.81, 5.48, 2.48, 1.02, 2.16, "777c7d")
    m.west(11.79, 7.93, 3.82, 1.87, 0.9, FRAME)
    m.west(11.81, 8.02, 3.92, 1.69, 0.7, GLASS)
    # Anchor every riser below grade to follow the sloping apron.
    for i in range(6):
        x = 11.77 if not i else 12.95 + (i - 1) * 0.32
        run = 1.18 if not i else 0.32
        m.block(x, 4.75, 1.25, run, 2.12, 1.23 - 0.16 * i, "929590", "888a87", "ccc9bf")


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
    # Two boxes beneath the south windows.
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
    east_steps(m)
    # The survey recess is a sheltered return. The entrance on the upper
    # drive does not repeat under this gable or beside the garden.
    for x in (9.1, 11.44):
        m.block(x, 0.21, 0.98, 0.24, 0.24, 5.36, "b7b3a5", "918d82", "b7b3a5")
    m.block(9, 0.18, 6.05, 2.77, 0.28, 0.32, "928a79", "9c9587", "bcb8b0")
    garden(m)
    roof(m)
    return m
