"""Stengele's administration, panel storage and east production hall."""

from functools import cache

from industry_models import CREAM, FRAME, ZINC, Works

CONCRETE = "dedcd1"
TRIM = "667674"


@cache
def office():
    m = Works((787.08, -1370.18), (815.01, -1390.4), 14.8)
    # Stengele's 2018 photograph shows pale concrete, narrow windows
    # either side of the recessed entrance and a projecting flat slab.
    # nDOM1 resolves the slab between 13 and 21 m, roughly 3.6 m high.
    m.south(0, -0.07, -0.42, 34.48, 7.84, CONCRETE)
    m.south(0, -0.14, 7.29, 34.48, 0.17, ZINC)
    m.south(0, -0.14, 3.49, 34.48, 0.08, "b8b7ae")
    m.south(0, -0.14, -0.42, 34.48, 0.65, "b3b0a7")
    for x in (4.72, 9.11, 13.5, 20.98, 25.37, 29.76):
        m.south(x, -0.14, 0.24, 0.06, 7.04, "b8b7ae")
    for start in (1.14, 21.48):
        for i in range(6):
            x = start + i * 2.15
            m.south(x, -0.17, 0.4, 1.15, 2.26, FRAME)
            m.south(x + 0.09, -0.23, 0.47, 0.97, 2.08, "61757e")
            m.south(x, -0.17, 4.23, 1.15, 1.95, FRAME)
            m.south(x + 0.09, -0.23, 4.34, 0.97, 1.74, "647881")
            for z in (5.01, 5.29, 5.57, 5.85):
                m.south(x + 0.04, -0.29, z, 1.07, 0.14, ZINC)
    # This wing is rotated far enough to reveal its east return.
    m.west(34.56, 0, -0.42, 12.08, 7.84, "b8b9b2")
    m.west(34.61, 0, 7.29, 12.08, 0.17, ZINC)
    m.west(34.61, 0, 3.49, 12.08, 0.08, ZINC)
    m.south(13.45, -0.17, -0.02, 7.55, 3.44, "acaea8")
    m.south(15.91, -0.22, -0.02, 2.48, 2.75, FRAME)
    for x in (16.04, 17.21):
        m.south(x, -0.28, 0, 1.06, 2.58, "5c6e73")
        m.south(x, -0.32, 0.21, 1.06, 1, "798989")
    m.block(13.26, -2.72, 3.39, 7.77, 2.74, 0.27, TRIM, "b9bbb3", "bcc7c3")
    return m


@cache
def workshop():
    # South end of the long hall to the right of the lower office.
    m = Works((821.77, -1373.36), (834.08, -1382.23), 14.83)
    m.south(0, -0.07, -0.31, 15.17, 9.21, "bfc9be")
    m.south(0, -0.14, 8.44, 15.17, 0.47, TRIM)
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
        m.south(u, y - 0.07, z, 0.12, 1.04, TRIM)
        m.top(u, y, u + 0.12, y + 1.94, z + 1.08, TRIM)


@cache
def loading_shed():
    m = Works((889.52, -1324.19), (937.23, -1358.49), 14.4)
    m.south(0, -0.08, -0.86, 58.76, 8.29, "484b4d")
    m.south(0, -0.14, 5.18, 58.76, 1.53, "353b41")
    m.south(0, -0.18, 6.24, 58.76, 0.47, "272e34")
    # The aerial shows a long, shaded eave and open space for material.
    # These uprights are separate from the two mapped gates on the drive.
    for i in range(10):
        x = i * (58.76 - 0.28) / 9
        m.south(x, -0.31, -0.4, 0.28, 7.72, "c1bfb5")
        m.west(x + 0.28, -0.31, -0.4, 0.23, 7.08, "848681")
    m.south(0, -0.35, 6.68, 58.76, 0.83, TRIM)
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
