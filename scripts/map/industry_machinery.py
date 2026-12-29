"""The welding works on both sides of Friedrich-List-Straße and the NL shop."""

from functools import cache

from industry_models import CREAM, FRAME, ZINC, Works

ORANGE = "da652a"
GREY = "677982"
BLUE = "35668b"


def assembly_roof(m):
    """Keep the original dark patch on the north part of the eastern run."""
    roof = 28.39 - 17.48
    for left, right in ((0.73, 5.84), (11.32, 19.05), (24.97, 29.8)):
        m.field(left, 1.3, right, 30, roof)
    for left, right in ((0.8, 5.56), (13.7, 17.44), (25.18, 30.02)):
        m.field(left, 46.09, right, 85.88, roof)
    for x in (6.6, 21.25):
        for front, back in ((1.38, 29.9), (31.08, 39.83), (46.54, 60.92)):
            m.field(x, front, x + 2.26, back, roof)
    m.field(6.6, 66.48, 8.86, 85.54, roof)
    for y in (41.98, 44.28):
        m.field(0.66, y, 15.81, y + 1.27, roof)
        m.field(21.54, y, 29.84, y + 1.27, roof)
    # Compact pale roof lights alongside the two rows of dark strips.
    for y in (47.63, 53.26, 58.89, 64.52, 70.15, 75.78, 81.41, 87.04):
        m.field(9.98, y, 11.31, y + 1.49, roof, light=True)
    # Dense bank of smaller modules on the lower east wing.
    m.field(40.91, 31.52, 52.64, 56.31, 26.154 - 17.48)


@cache
def assembly():
    m = Works((987.34, -1934.82), (1018.31, -1935.88), 17.48)
    assembly_roof(m)
    # Separate the tall assembly doors from the shallower side building.
    m.south(0, -0.08, -0.86, 30.98, 11.73, "dce0db")
    m.south(0, -0.14, -0.86, 30.98, 1.69, GREY)
    m.south(0, -0.14, 10.36, 30.98, 0.55, ORANGE)
    m.shutter(10.82, -0.19, 7.18, 6.27, ORANGE)
    m.shutter(20.35, -0.19, 6.72, 6.27, ORANGE)
    m.ribbon(10.82, -0.19, 7.17, 16.25, 1.94, 8)
    m.south(1.37, -0.14, 5.94, 7.55, 3.26, FRAME)
    m.sign("MBK", 2.28, -0.22, 6.59, 5.73, 1.95, CREAM)
    m.ribbon(1.37, -0.19, 1.09, 7.55, 1.95, 4)
    m.south(31.1, 30.68, -0.84, 22.27, 9.48, "c4cdca")
    m.ribbon(32.45, 30.57, 5.65, 19.33, 1.92, 12)
    m.shutter(34.15, 30.54, 5.73, 4.23, FRAME)
    m.shutter(44.12, 30.54, 5.73, 4.23, FRAME)
    # A continuous clerestory sits above the shaded west work bays.
    m.west(-0.09, 0, -0.85, 96.46, 11.73, "c3cccb")
    m.west(-0.15, 0, 10.36, 96.46, 0.55, "b95c32")
    m.west(-0.15, 0, -0.86, 96.46, 1.69, GREY)
    for i in range(12):
        y = 0.95 + i * 7.97
        m.west(-0.18, y, 7.21, 6.84, 1.89, FRAME)
        m.west(-0.24, y + 0.14, 7.35, 6.56, 1.61, "73929b")
        for j in (1, 2, 3):
            m.west(-0.31, y + j * 1.69, 7.21, 0.12, 1.89, FRAME)
        m.west(-0.19, y - 0.61, 0.81, 0.18, 9.55, ZINC)
    return m


@cache
def administration():
    m = Works((1102.71, -1956.81), (1115.4, -1955.69), 18.1)
    m.south(0, -0.08, -0.16, 12.74, 10.63, FRAME)
    m.west(-0.08, 0, -0.16, 10.43, 10.63, GREY)
    for z in (0.72, 4.05, 7.38):
        m.ribbon(0.56, -0.14, z, 7.71, 2.12, 4, "c9d4ce")
        m.west(-0.16, 0.83, z, 8.74, 2.12, "45606d")
        for i in range(4):
            m.west(-0.24, 0.93 + i * 2.16, z + 1.16, 2, 0.85, "799aa7")
    m.south(8.82, -0.14, 0, 3.57, 10.47, "d7ddd6")
    m.south(8.82, -0.2, 0, 0.33, 10.47, ORANGE)
    m.sign("MBK", 9.41, -0.22, 8.04, 2.76, 1.06, FRAME)
    m.ribbon(9.38, -0.2, 0, 2.54, 2.87, 2)
    m.block(8.8, -1.78, 3.05, 3.66, 1.83, 0.25, GREY, ORANGE, "c5cdc4")
    for x in (9.17, 12.09):
        m.bar((x, -1.68, 3.28), (x, -0.16, 4.42), 0.07, FRAME)
    return m


@cache
def fabrication():
    m = Works((1115.47, -1956.54), (1200.35, -1949.44), 18.11)
    m.south(0, -0.08, 0, 85.18, 10.47, "d6dcd8")
    m.south(0, -0.13, 9.88, 85.19, 0.66, ORANGE)
    m.south(0, -0.13, 0, 85.19, 1.04, ZINC)
    for i in range(10):
        x = i * 8.49
        m.south(x + 0.15, -0.17, 0, 0.18, 9.87, ZINC)
        m.ribbon(x + 0.84, -0.19, 6.98, 6.84, 1.92, 4)
    # Keep doors away from the rising bank at the east end.
    for x in (1.34, 9.83, 35.3):
        m.shutter(x, -0.22, 5.86, 5.36, FRAME)
    return m


@cache
def toolmaking():
    m = Works((963.66, -1458.83), (992.63, -1468.2), 13.05)
    # nDOM1 confirms the tapered west extension. Its roadside edge is
    # about 16 m from the original corner in the south, 7 m in the north.
    m.face(
        [(-16.1, 0, 6.67), (0, 0, 6.67), (0, 35.54, 6.67), (-7.27, 35.54, 6.67)],
        "aaafa7",
        shadow=True,
    )
    m.face(
        [
            (-16.1, 0, -0.71),
            (-7.27, 35.54, -0.71),
            (-7.27, 35.54, 6.67),
            (-16.1, 0, 6.67),
        ],
        GREY,
    )
    m.west(0, 0, 5.98, 35.54, 0.69, ZINC)
    m.south(-16.1, 0, -0.7, 16.1, 7.37, "8496a0")
    m.shutter(-13.68, -0.13, 4.92, 4.02, FRAME)
    m.shutter(-7.3, -0.13, 4.92, 4.02, FRAME)
    for a, b in ((0.8, 6.38), (10.13, 16.74), (17.53, 23.08), (27.08, 34.8)):
        m.field(-15.53 + 0.25 * b, a, -0.69, b, 6.67)
    for y in (6.92, 23.73):
        m.field(-12.9 + 0.25 * y, y, -1.46, y + 2.62, 6.67, light=True)
    # Narrow arrays around the original roof leave a broad pale centre.
    roof = 19.068 - 13.05
    m.field(0.61, 0.72, 29.87, 2.39, roof)
    m.field(0.61, 33.25, 29.87, 34.94, roof)
    for i in range(4):
        y = 2.97 + 7.58 * i
        for x in (0.62, 27.01):
            m.field(x, y, x + 2.83, y + 6.73, roof)
    m.south(0, -0.08, -0.31, 30.44, 6.29, "dee1d8")
    m.south(0, -0.14, -0.31, 30.44, 0.89, ZINC)
    m.south(0, -0.14, 5.58, 30.44, 0.43, BLUE)
    m.south(1.16, -0.15, 1.12, 5.12, 3.18, BLUE)
    m.sign("NL", 2.13, -0.22, 1.76, 3.18, 1.92, CREAM)
    m.ribbon(7.84, -0.15, 1.48, 13.42, 2.54, 7)
    m.shutter(23.62, -0.16, 4.79, 4.21, BLUE)
    return m
