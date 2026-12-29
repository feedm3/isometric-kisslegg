"""Stengele's administration, panel storage and east production hall."""

from functools import cache

from industry_models import CREAM, FRAME, ZINC, Works

PINE = "2f514e"
OAK = "bd875a"


@cache
def office():
    m = Works((787.08, -1370.18), (815.01, -1390.4), 14.8)
    m.south(0, -0.07, -0.42, 34.48, 7.84, OAK)
    for i in range(1, 45):
        x = i * 0.765
        m.south(x, -0.11, 0, 0.08, 7.31, "a87149")
    m.south(0, -0.15, -0.42, 34.48, 0.9, ZINC)
    m.south(0, -0.15, 7.06, 34.48, 0.4, PINE)
    m.south(0, -0.17, 3.4, 34.48, 0.26, "79593f")
    for x, w, n in ((0.8, 11.6, 7), (20.2, 13.47, 8)):
        m.ribbon(x, -0.18, 0.79, w, 2.26, n)
    m.ribbon(0.8, -0.18, 4.12, 21.76, 2.26, 13)
    m.south(23.41, -0.19, 4.06, 10.36, 2.37, PINE)
    m.sign("STENGELE", 24.05, -0.26, 4.62, 9.02, 1.26, "fff4d8")
    # This wing is rotated far enough to reveal its east return.
    m.west(34.56, 0, -0.42, 12.08, 7.84, "986845")
    m.west(34.61, 0, 7.06, 12.08, 0.4, PINE)
    for z in (0.79, 4.12):
        m.west(34.65, 0.84, z, 10.38, 2.26, "405665")
        for i in range(7):
            m.west(34.72, 0.9 + 1.48 * i, z + 1.22, 1.32, 0.94, "6c8790")
    # Entry vestibule with a timber portal and a zinc canopy.
    m.south(13.18, -0.17, -0.3, 6.24, 3.72, PINE)
    m.ribbon(13.72, -0.24, 0.02, 5.2, 2.85, 4)
    for x in (13.22, 19.03):
        m.block(x, -2.13, -0.42, 0.31, 0.31, 3.6, "855f44", "d2a06c", OAK)
    m.block(12.88, -2.44, 3.09, 6.81, 2.46, 0.34, FRAME, PINE, "a0b7b1")
    return m


@cache
def workshop():
    # South end of the long hall to the right of the lower office.
    m = Works((821.77, -1373.36), (834.08, -1382.23), 14.83)
    m.south(0, -0.07, -0.31, 15.17, 9.21, "bfc9be")
    m.south(0, -0.14, 8.44, 15.17, 0.47, PINE)
    m.shutter(8.13, -0.14, 5.3, 5.17, PINE)
    m.ribbon(0.55, -0.14, 6.03, 14.07, 1.56, 8)
    return m


@cache
def production():
    """Keep the four existing solar strips. Fill around the nine light wells."""
    m = Works((889.52, -1324.19), (937.23, -1358.49), 14.4)
    level = 23.844 - 14.4
    for left, right, hole in ((-8, 16, -3.4), (18.2, 40, 20.86), (41.8, 53.8, 44.1)):
        end = right if left > 40 else right - 1.73
        for low, high, y in ((13.1, 27.1, 17.28), (48, 62.27, 54.41)):
            m.field(left, low, right, y - 0.24, level)
            m.field(left, y + 4.62, right, high, level)
            m.field(left, y, hole - 0.19, y + 4.38, level)
            m.field(hole, y, end, y + 4.38, level, light=True)
            if end < right:
                m.field(end + 0.19, y, right, y + 4.38, level)
        m.field(hole, 36.14, end, 38.94, level, light=True)
    m.field(18.2, 39.4, 40, 46.6, level)
    m.field(41.8, 28.1, 53.8, 35.6, level)
    return m


def panels(m, x, y, z, width, colour):
    """Packs of sheet material. Alternate the loose and wrapped ends."""
    m.block(x, y, z, width, 1.94, 1.04, "9e7954", colour, "ebd6b1")
    for i in (0.23, 0.48, 0.73):
        m.south(x, y - 0.03, z + i, width, 0.06, "a57b58")
    for u in (x + 0.58, x + width - 0.69):
        m.south(u, y - 0.07, z, 0.12, 1.04, PINE)
        m.top(u, y, u + 0.12, y + 1.94, z + 1.08, PINE)


@cache
def loading_shed():
    m = Works((889.52, -1324.19), (937.23, -1358.49), 14.4)
    m.south(0, -0.08, -0.86, 58.76, 8.29, "4c4843")
    # Recessed doors, fascia and uprights along the surveyed canopy.
    for i in range(9):
        x = i * 6.51
        if i in (0, 4, 8):
            m.shutter(x + 0.82, -0.13, 4.91, 4.93, "bda57b")
        else:
            m.south(x + 0.44, -0.14, 0.18, 5.79, 5.12, "655343")
        m.south(x + 0.12, -0.31, -0.4, 0.28, 7.72, "c1bba8")
    m.south(0, -0.35, 6.68, 58.76, 0.83, PINE)
    m.south(0, -0.39, 7.32, 58.76, 0.19, CREAM)
    for i, (x, y, width, count) in enumerate(
        (
            (9, -4.43, 6.44, 2),
            (16, -4.47, 5.3, 3),
            (29, -7.29, 8.1, 2),
            (38.2, -4, 5.7, 1),
        )
    ):
        for j in range(count):
            panels(
                m, x, y, j * 1.04, width, ("e2bd82", "ce9a63", "d7c9a7")[(i + j) % 3]
            )
    return m
