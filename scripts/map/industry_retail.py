"""Speidel, Zweirad Wenzler and Elektro Schneider."""

from functools import cache

from industry_models import FRAME, ZINC, Works

CLADDING = "393e4a"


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
    # Erlenweg and the small forecourt are behind this wall.
    # The short corner bay is set out another 24 cm.
    m.south(-5.18, -0.29, -0.1, 5.2, 7.1, "d1d2cb")
    m.south(0, -0.08, -0.1, 25.2, 7.1, "e8e5de")
    m.south(0, -0.14, 6.54, 25.2, 0.46, ZINC)
    m.south(0, -0.14, -0.12, 25.2, 0.67, ZINC)
    m.west(25.28, 0, -0.17, 24.97, 7.17, "c4c0bf")
    m.west(25.34, 0, 6.54, 24.97, 0.46, FRAME)
    m.west(25.34, 0, -0.18, 24.97, 0.73, FRAME)
    for i in range(5):
        y = 0.84 + i * 4.83
        m.west(25.41, y, 3.75, 4.02, 1.67, FRAME)
        m.west(25.47, y + 0.13, 3.86, 3.76, 1.43, "6b808b")
        m.west(25.53, y + 1.96, 3.81, 0.12, 1.57, FRAME)
    m.ribbon(-4.84, -0.38, 3.75, 4.36, 1.67, 3)
    for i in range(5):
        m.ribbon(0.65 + 4.95 * i, -0.2, 3.75, 4.02, 1.67, 3)
    return m


@cache
def cycle_shop():
    # Herrenstraße is on the far side of the house. The visible gable
    # faces a low courtyard roof, not the shopping street.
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
    for x in (1.07, 4.96):
        for z in (0.97, 3.19):
            m.ribbon(x, -0.16, z, 2.92, 1.54, 2, "876047")
    return m


@cache
def electrical():
    m = Works((-27.58, -731.89), (-16.26, -733.68), 12.02)
    # The large pale rectangle on the western slope is a flat dormer.
    # nDOM1 gives a level of 10.6 m above the driveway. The operator's
    # northwest view also shows its recessed red surround and glazing.
    for left, front, right, back in (
        (-1.88, 19.29, 4.99, 33.6),
        (-1.88, 33.6, -1.42, 46.14),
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
    m.block(-1.45, 33.6, 7.97, 4.26, 12.54, 2.72, CLADDING, CLADDING, "c4c6bf")
    m.west(-1.51, 33.98, 8.11, 11.78, 2.23, "a03e37")
    m.west(-1.57, 35.36, 8.12, 9.54, 1.27, FRAME)
    for i in range(6):
        m.west(-1.63, 35.47 + i * 1.57, 8.17, 1.43, 1.12, "728c96")

    # The low southern extension is behind the shop. Only the west wall
    # of the tall wing faces the photographed drive. Its northern end is
    # glazed up to the corner with Franz-Erler-Straße.
    m.face(
        [
            (-1.98, 18.05, 3.6),
            (11.49, 18, 3.6),
            (11.49, 18, 8.03),
            (5.03, 18.02, 11.81),
            (-1.98, 18.05, 7.73),
        ],
        CLADDING,
    )
    m.south(0, -0.09, -0.81, 11.46, 4.4, "d7dddb")
    m.south(0, -0.16, 3.31, 11.46, 0.29, ZINC)
    m.west(-0.11, 0, -0.81, 18.2, 4.4, "c2cacc")
    m.west(-0.17, 0, 3.31, 18.2, 0.28, FRAME)
    m.west(-2.04, 18.22, -0.81, 37.44, 4.3, "d2d2c9")
    m.west(-2.11, 18.22, 3.46, 37.44, 4.22, CLADDING)
    for i in range(8):
        y = 18.93 + i * 4.55
        m.west(-2.16, y, 4.82, 3.72, 1.64, "27343d")
        for j in range(3):
            m.west(-2.23, y + 0.1 + 1.22 * j, 4.92, 1.09, 1.44, "708995")
    for y in (38.46, 43.38):
        m.west(-2.13, y, 0.94, 3.41, 1.69, FRAME)
        for i in range(3):
            m.west(-2.18, y + 0.11 + 1.1 * i, 1.05, 0.98, 1.47, "7c939c")
    for y in (36.27, 47.8):
        m.west(-2.14, y, 0, 1.24, 2.61, FRAME)
        m.west(-2.2, y + 0.12, 0.02, 1, 2.46, "63737a")
        m.west(-2.25, y + 0.73, 1.12, 0.31, 0.11, "d8ded8")
    m.west(-2.12, 49.62, 0, 5.96, 3.45, FRAME)
    for j in range(4):
        m.west(-2.19, 49.74 + j * 1.46, 0.13, 1.34, 3.18, "718f99")
    return m
