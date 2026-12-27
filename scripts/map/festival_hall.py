"""Turn- und Festhalle Kißlegg. Metres from the timber foyer's SW corner."""

import math
from functools import cache

from civic_models import Model
from shapely import LineString, Polygon

SEED = 2404746273  # DEBW_001000dhiti
SHELTER = 3702875433  # DEBW_001000qr92a
ANGLE = math.atan(0.034)
FRAME, GLASS, ZINC = "d5d7cf", "465d66", "8b9396"


def surfaces():
    # Hard pad between the fitness station and the foyer. The southern lot
    # holds cars, while the path north of the foyer leads to the school.
    yield (
        "hall-apron",
        Polygon([(310.1, 77.1), (310, 101.4), (322.8, 101.8), (323.4, 77.5)]),
    )
    yield (
        "hall-apron",
        Polygon(
            [
                (327.7, 104.7),
                (332.7, 109.5),
                (346.5, 110.2),
                (356.5, 106.7),
                (356.9, 99.9),
                (339.35, 90.4),
                (340.08, 69.0),
                (330.6, 68.6),
                (330.1, 85.4),
                (328.2, 85.4),
            ]
        ),
    )
    for endpoints in (
        [(310.2, 77.4), (310.2, 99.1)],
        [(323.2, 77.7), (322.7, 99.4)],
        [(328.4, 85.5), (328.1, 99.5)],
        [(327.9, 104.6), (332.9, 109.3), (346.5, 110.0)],
    ):
        yield "apron-joint", LineString(endpoints).buffer(0.08, cap_style="flat")


def coping(m, x, y, right, back, z, edges):
    """Metal cap along each exposed parapet, with a folded lower edge."""
    if "s" in edges:
        m.south(x, y - 0.04, z - 0.26, right - x, 0.31, "767c7f")
        m.top(x, y - 0.05, right, y + 0.19, z + 0.05, FRAME)
    if "w" in edges:
        m.west(x - 0.03, y, z - 0.26, back - y, 0.31, ZINC)
        m.top(x - 0.04, y, x + 0.19, back, z + 0.05, "d1d6d3")
    if "n" in edges:
        m.top(x, back - 0.22, right, back, z + 0.05, "e2e4dc")
    if "e" in edges:
        m.top(right - 0.22, y, right, back, z + 0.05, "c8cece")


def skylight(m, x, y, z, size=1.28):
    """White raised curbs with a sunlit lip above the felt roof."""
    a = size / 2
    m.block(x - a, y - a, z, size, size, 0.31, "798185", "5b666e", "eaece6")
    m.top(x - a + 0.13, y - a + 0.13, x + a - 0.13, y + a - 0.13, z + 0.34, "afc4ce")
    m.top(x - a + 0.14, y - 0.02, x + a - 0.14, y + a - 0.14, z + 0.36, "e3f0f3")


def windows(m, x, y, z, width, height, count, *, west=False):
    def pane(distance, along, up, w, h, tone):
        if west:
            m.west(x - distance, y + along, z + up, w, h, tone)
        else:
            m.south(x + along, y - distance, z + up, w, h, tone)

    pane(0.04, 0, 0, width, height, "a7aaa6")
    step = (width - 0.1) / count
    for i in range(count):
        left = 0.1 + i * step
        pane(
            0.07,
            left,
            0.09,
            step - 0.1,
            height - 0.18,
            (GLASS, "546f7b", "516570")[i % 3],
        )
        pane(0.09, left, 0.09, step - 0.1, height * 0.36, "7a9296")
    pane(0.13, -0.05, -0.06, width + 0.1, 0.08, FRAME)


def bunting(m):
    """Illustrated decorations for the Musikball on the foyer return."""
    colours = ("e84e40", "fbd968", "62b5b4", "fcf1d9")
    for i in range(8):
        x = 0.16 + 0.74 * i
        top = 3.78 + 0.62 * ((i - 3.5) / 3.5) ** 2
        m.face(
            [(x, -0.12, top), (x + 0.69, -0.12, top), (x + 0.35, -0.15, top - 0.7)],
            colours[i % 4],
        )
    # A skier on a small playbill.
    m.south(2.04, -0.06, 0.93, 1.52, 2.01, "e7dfc9")
    m.south(2.12, -0.08, 1.01, 1.36, 1.85, "236471")
    m.south(2.98, -0.1, 2.33, 0.28, 0.29, "f5cc55")
    m.face(
        [
            (2.26, -0.11, 1.61),
            (2.42, -0.11, 1.42),
            (3.1, -0.11, 2.22),
            (2.88, -0.11, 2.27),
        ],
        "f8774f",
    )
    m.face(
        [
            (2.2, -0.11, 1.26),
            (3.41, -0.11, 1.69),
            (3.41, -0.11, 1.82),
            (2.2, -0.11, 1.39),
        ],
        "fff4db",
    )


def foyer(m):
    # The long glazed entrance looks north into the schoolyard. In this
    # camera the three west panes, their louvres and the timber return show.
    m.block(0, 0, 0, 13.23, 10.59, 5.27, "918577", "796e67", "aaa398")
    m.south(13.23, 5.25, 0, 10.92, 5.27, "796e67")
    m.top(13.23, 5.25, 24.15, 10.59, 5.27, "aaa398", shadow=True)
    coping(m, 0, 0, 13.23, 10.59, 5.27, "swn")
    coping(m, 13.23, 5.25, 24.15, 10.59, 5.27, "sen")
    m.top(13.01, 0, 13.23, 5.25, 5.32, "c8cece")
    for i in range(22):
        z = 0.33 + i * 0.216
        m.west(-0.02, 0, z, 10.59, 0.045, "6f655e")
        m.south(0, -0.02, z, 13.23, 0.045, "5e5650")
    m.west(-0.05, 0, 0, 4.52, 4.22, "414b4c")
    for i in range(3):
        left = 0.12 + i * 1.48
        m.west(-0.08, left, 0.3, 1.31, 3.8, "507e80")
        m.west(-0.1, left, 0.3, 1.31, 1.64, "86a7a0")
        m.west(-0.11, left, 2.52, 1.31, 0.34, "adccc5")
        m.west(-0.13, left - 0.11, 0.24, 0.073, 3.95, FRAME)
    m.west(-0.15, 3.26, 1.26, 0.17, 0.58, "34434a")
    m.top(-1.36, 2.91, 0, 4.52, 0.3, "837f78")
    for i in range(5):
        m.west(-0.23, 0, 3.29 + i * 0.18, 4.65, 0.072, FRAME)
    m.west(-0.05, 10.16, 0, 0.32, 5.01, "484746")
    # A steel hoop on the corner, and the short joint to the school walk.
    for x in (-1.88, -0.46):
        m.bar((x, 9.12, 0), (x, 9.12, 1.21), 0.065, ZINC)
    m.bar((-1.88, 9.12, 1.21), (-0.46, 9.12, 1.21), 0.07, FRAME)
    # South end of schoolyard.CANOPY_EDGES, on the same roof plane.
    m.block(19.45, 10.59, 3.73, 3.99, 0.49, 0.19, "d4d1c0", "abaa9b", "909279")
    bunting(m)
    for y in (4.01, 7.23):
        skylight(m, 4.8, y, 5.27, 1.12)


def gym(m):
    # nDOM1 and the orthophoto split the single LoD2 gable into a high flat
    # gym and three low wings. The long wall has a band of high windows.
    m.block(23.88, -22.51, 0, 35.59, 19.44, 7.99, "e2ded1", "d1cbbd", "92918d")
    coping(m, 23.88, -22.51, 59.47, -3.07, 7.99, "swne")
    m.south(23.88, -22.53, 7.02, 35.59, 0.7, "697075")
    m.west(23.86, -22.51, 7.02, 19.44, 0.7, "808586")
    for i in range(6):
        left = 25.26 + 5.58 * i
        windows(m, left, -22.51, 5.15, 4.89, 1.57, 3)
    # Four faint, flush patches along the roof centre line in DOP20.
    for i in range(4):
        x = 31.52 + 6.42 * i
        m.top(x, -13.52, x + 1.24, -12.24, 8.02, "a4a6a4")
    for i in range(1, 10):
        y = -22.51 + i * 1.944
        m.top(24.11, y, 59.23, y + 0.055, 8.01, "868783")
    m.south(27.29, -22.54, 0.14, 2.16, 2.64, "606f71")
    windows(m, 27.38, -22.56, 1.2, 1.98, 1.43, 2)
    m.south(28.32, -22.69, 0.23, 0.1, 2.5, FRAME)


def lower_wings(m):
    m.block(6.22, -20.87, 0, 17.66, 20.87, 4.24, "e5e3db", "cbc7bc", "8b8985")
    m.top(13.23, 0, 23.88, 5.25, 4.24, "8b8985", shadow=True)
    m.top(23.88, -3.07, 56.9, 5.25, 4.24, "928f88", shadow=True)
    coping(m, 6.22, -20.87, 23.88, 0, 4.24, "sw")
    coping(m, 24.15, -3.07, 56.9, 5.25, 4.24, "ne")
    for y in (-7.92, -11.08, -14.24, -17.4):
        windows(m, 6.22, y, 1.59, 2.32, 1.47, 2, west=True)
    windows(m, 6.22, -3.43, 2.47, 2.38, 0.86, 2, west=True)
    for i in range(4):
        windows(m, 7.4 + i * 3.94, -20.87, 1.18, 3.2, 1.97, 3)
    for x in (29.59, 32.36, 46.84, 49.66):
        skylight(m, x, -0.43, 4.24)
    for y in (-4.21, -7.42):
        skylight(m, 17.56, y, 4.24)
    # Low southern rooms above the parking area.
    m.block(35.59, -30.15, 0, 23.88, 7.64, 3.46, "dedacf", "d3cfc6", "8d8a84")
    coping(m, 35.59, -30.15, 59.47, -22.51, 3.46, "swe")
    for x in (37.18, 40.86, 44.54, 48.22, 51.9):
        windows(m, x, -30.15, 1.49, 2.84, 1.22, 2)
    for x in (40.68, 44.61):
        for y in (-24.42, -26.63):
            skylight(m, x, y, 3.46, 1.0)
    skylight(m, 44.13, -28.62, 3.46, 0.79)
    m.south(56.13, -30.21, 0.14, 1.96, 2.58, "6c7977")
    windows(m, 56.23, -30.23, 1.36, 1.75, 1.18, 2)
    for x in (35.83, 59.23):
        m.bar((x, -30.32, 0), (x, -30.32, 3.29), 0.088, ZINC)


@cache
def hall():
    m = Model((332.83, 89.67, 9.317), ANGLE)
    lower_wings(m)
    gym(m)
    foyer(m)
    return m


@cache
def shelter():
    # Open steel canopy, with two wings on a row of posts. The survey's
    # rectangular envelope would otherwise leave a solid block on the plaza.
    m = Model((331.12, 69.33, 9.566), ANGLE)
    for y in (0.34, 5.23, 10.12, 15.01):
        m.bar((2.47, y, -0.22), (2.47, y, 2.39), 0.112, "535e64")
        for x in (0.12, 4.83):
            m.bar((2.47, y, 1.95), (x, y, 2.63), 0.092, "6a787f")
    for x, tint in ((0, "b7c3c6"), (4.95, "a1afb4")):
        m.face(
            [(x, 0, 2.78), (x, 15.37, 2.78), (2.47, 15.37, 2.47), (2.47, 0, 2.47)],
            tint,
            shadow=True,
        )
        m.bar((x, 0, 2.75), (2.47, 0, 2.44), 0.081, "626e72")
        m.bar((x, 0, 2.77), (x, 15.37, 2.77), 0.064, FRAME)
    return m
