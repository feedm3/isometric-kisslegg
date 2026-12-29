"""Stolzenseeweg. Precast stock north of the railway and solar rows to the south."""

import math
from functools import cache

import numpy as np
from industry_models import CREAM, FRAME, ZINC, Works
from roof_inlays import quads

HALL = 60134474
SOLAR = 83382355
RED = "b94a38"
WALL = "d7dad1"
SHADE = "acb8b8"
SLATE = "62737a"


def main_hall(m):
    """The L-shaped hall faces the railway and the internal loading yard."""
    m.south(0, -0.07, -0.54, 25.96, 12.91, WALL)
    m.south(0, -0.12, 11.74, 25.96, 0.64, SLATE)
    m.south(0, -0.15, 11.58, 25.96, 0.16, RED)
    m.south(0, -0.11, 0.08, 25.96, 0.94, ZINC)
    m.sign("RINNINGER", 2.92, -0.19, 8.53, 20.12, 2.09, "3d4c50")
    for x in (4.39, 15.18):
        m.shutter(x, -0.17, 6.43, 6.12, RED, sill=0.11)
        # The drive falls away by about 0.7 m below the south doors.
        m.face(
            [
                (x - 0.21, -6.68, -0.56),
                (x + 6.64, -6.68, -0.56),
                (x + 6.64, -0.15, 0.12),
                (x - 0.21, -0.15, 0.12),
            ],
            "bcbeb6",
        )
        m.block(x - 0.38, -1.32, 6.59, 7.19, 1.28, 0.21, SLATE, FRAME, SHADE)
    for y, length, top in ((0, 49.73, 12.38), (49.73, 43.68, 12.02)):
        m.west(-0.15, y, 0.04, length, top - 0.04, SHADE)
        m.west(-0.2, y, top - 0.61, length, 0.61, SLATE)
        m.west(-0.23, y, top - 0.78, length, 0.17, RED)
        m.west(-0.22, y, 0.1, length, 1.16, ZINC)
    for i in range(12):
        y = 0.42 + i * 7.77
        m.west(-0.22, y, 7.2, 6.99, 2.64, FRAME)
        for j in range(4):
            m.west(-0.29, y + 0.14 + 1.69 * j, 7.34, 1.61, 2.36, "547180")
        m.west(-0.36, y - 0.42, 0.45, 0.23, 10.77, ZINC)

    for left, length, height, bays in (
        (26.04, 20.66, 12.02, 3),
        (46.70, 62.16, 10.66, 8),
        (128.77, 62.89, 10.73, 8),
    ):
        m.south(left, 49.66, -0.19, length, height + 0.19, WALL)
        m.south(left, 49.59, 0.04, length, 1.37, ZINC)
        m.south(left, 49.58, height - 0.56, length, 0.56, SLATE)
        width = length / bays
        for i in range(bays):
            x = left + i * width
            m.south(x, 49.53, 0.23, 0.26, height - 0.86, SHADE)
            m.ribbon(x + 0.39, 49.56, 7.32, width - 0.53, 2.09, 4)
    for x in (33.64, 56, 79.32, 95, 149.87, 181.36):
        m.shutter(x, 49.46, 5.86, 5.82, SLATE, sill=0.64)


def casting_bay(m):
    # nDOM1 and DOP20 show a second half to the front bay. Its rear span
    # stands about 2.8 m above the LoD2 roof, between two straight seams.
    m.block(108.76, 35.51, 0.08, 39.05, 14.3, 8.06, SHADE, WALL, "d3d5ca")
    m.block(128.66, 49.68, 10.67, 19.15, 37.17, 2.88, SHADE, WALL, "c4c6bf")
    m.ribbon(129.41, 49.56, 11.11, 17.68, 1.67, 10)
    # Keep the four observed 1.9 × 1.5 m lights on the raised span.
    for field in quads(HALL, 5, np.array([0, 0, 23.05]), np.array([0, 0, 1])):
        x = (field[0] - m.origin) @ m.axes[0]
        if x.min() > 128.66 and x.max() < 147.81:
            m.faces.append(field)
    m.south(108.76, 35.42, 7.57, 39.05, 0.57, SLATE)
    m.south(108.76, 35.39, 7.35, 39.05, 0.22, RED)
    for x in (110.44, 140.4):
        m.shutter(x, 35.37, 5.49, 5.76, RED, sill=0.58)
    m.south(120.54, 35.34, 3.64, 15.36, 3.03, SLATE)
    m.sign("WERK 3", 121.61, 35.27, 4.22, 13.18, 1.87, CREAM)
    m.ribbon(120.54, 35.37, 1.31, 15.36, 1.73, 9)


def circle(m, x, y, radius):
    """The first six sides face the southwest camera."""
    return [
        (x + radius * math.cos(a), y + radius * math.sin(a))
        for a in (math.pi - m.bearing + i * math.tau / 12 for i in range(12))
    ]


def silos(m):
    """Two pairs either side of the west elevator and the smaller east group."""
    metal = ("929e9f", "b6c1bc", "e3e5dc", "c6cfcc", "9eaeb1", "798997")
    for x, y, top in (
        (53.73, 88.52, 21.23),
        (57.09, 88.52, 21.08),
        (68.5, 88.84, 20.93),
        (71.86, 88.84, 20.91),
        (129.94, 89.07, 17.64),
        (133.39, 89.07, 19.25),
        (134.72, 92.4, 18.58),
        (142.92, 88.48, 17.54),
    ):
        edge = circle(m, x, y, 1.59)
        for i, tint in enumerate(metal):
            a, b = edge[i], edge[i + 1]
            m.face([(*a, 4.35), (*b, 4.35), (*b, top), (*a, top)], tint)
        m.face([(*p, top) for p in edge], SLATE, shadow=True)
        m.face([(*p, top + 0.1) for p in circle(m, x, y, 1.42)], "dde3d8")
        m.block(x - 0.25, y - 0.25, top, 0.5, 0.5, 0.35, ZINC, SLATE, CREAM)
    m.block(59.42, 80.04, 10.64, 5.38, 6.81, 0.95, SLATE, ZINC, "b8c5c6")
    for x, y in ((71.86, 81.64), (68.5, 84.28)):
        m.bar((64.46, y, 11.52), (x, y, 11.52), 0.22, SLATE)
        m.bar((x, y, 11.52), (x, 86.84, 11.52), 0.22, SLATE)
    for x in (53.73, 57.09, 68.5, 71.86):
        m.bar((x, 86.84, 10.58), (x, 86.84, 20.2), 0.14, FRAME)


def band(m, first, second, tint, *, closed=False):
    """Share adjacent vertices around a rim or joint in one draw record."""
    count = len(first)
    points = np.array([*first, *second]) @ m.axes + m.origin
    strips = []
    for i in range(count if closed else count - 1):
        j = (i + 1) % count
        strips.extend(([i, j, count + j], [i, count + j, count + i]))
    colour = np.array(tuple(bytes.fromhex(tint)), float)
    m.faces.append((points, strips, colour, 0, 0, 0))


def shaft(m, x, y, height):
    """An open DN 2000 stack. Preserve the 150 mm rim even at the near edge."""
    outside = circle(m, x, y, 1.15)
    inside = circle(m, x, y, 1)
    top = [(*p, height) for p in outside]
    m.roofs.append((2, [np.array(top) @ m.axes + m.origin]))
    exterior = ("9da49e", "b1b8b0", "c8cbc2", "babfb8", "a1aaa5", "899996")
    interior = ("516368", "687478", "828984", "778280", "657170", "4f5c62")
    for i, tint in enumerate(exterior):
        a, b = outside[i], outside[i + 1]
        m.face([(*a, 0), (*b, 0), (*b, height), (*a, height)], tint)
        a, b = inside[i + 6], inside[(i + 7) % 12]
        m.face([(*a, 0), (*b, 0), (*b, height), (*a, height)], interior[i])
    band(m, top, [(*p, height) for p in inside], CREAM, closed=True)
    lip = circle(m, x, y, 1.19)[:7]
    band(
        m,
        [(*p, height - 1.04) for p in lip],
        [(*p, height - 0.96) for p in lip],
        "899897",
    )


def slabs(m, x, y, width, depth, top):
    """Stacked slabs separated by narrow shadow lines and timber spacers."""
    m.block(x, y, -0.11, width, depth, top + 0.11, "a0a9a9", "bfc4bb", "d7d9d0")
    for i, z in enumerate(np.arange(top - 0.67, 0.67, -0.67)):
        m.south(x, y - 0.05, z, width, 0.095, SLATE)
        m.west(x - 0.05, y, z, depth, 0.095, ZINC)
        if i == 0:
            for edge in (x + 0.34, x + width - 0.62):
                m.south(edge, y - 0.09, z, 0.28, 0.095, "956e4e")


def yard(m):
    # The apron rises by 0.6 m to the east. Preserve the clear strips
    # between rows, particularly the broad east–west drive at y=30 m.
    for x, y, grade, count in (
        (57.43, -6.71, 0.19, 5),
        (48.78, 20.77, 0.18, 4),
        (84.14, 17.51, 0.41, 5),
        (155.82, 31.52, 0.62, 4),
    ):
        for i in range(count):
            for j in range(2):
                h = (2.5, 3, 3.5, 2, 2.75)[(i + 2 * j) % 5]
                shaft(m, x + 2.66 * i, y + 2.68 * j, grade + h)
    for x, height in ((-25.91, 2.52), (-21.53, 2.07), (-17.06, 2.49), (-12.57, 2.83)):
        for y in (13.34, 22.42, 31.5):
            slabs(m, x, y, 3.29, 8.19, height)
    for i, height in enumerate((5.19, 5.2, 4.77, 4.73, 4.86, 4.29)):
        slabs(m, 109.83 + i * 6.29, 20.99, 5.83, 4.92, height)
    for x, y, height in (
        (43.4, 14.28, 3.14),
        (48.69, 14.28, 2.88),
        (59.18, 16.3, 3.32),
        (78.83, 17.36, 3.34),
        (93.67, 13.76, 3.89),
        (167.02, 31.03, 3.51),
    ):
        slabs(m, x, y, 4.25, 4.96, height)


@cache
def precast():
    m = Works((340.38, 768.4), (530.89, 772.62), 9.5)
    main_hall(m)
    casting_bay(m)
    silos(m)
    yard(m)
    return m


@cache
def solar_hall():
    """Complete the measured fields around two existing light strips."""
    m = Works((394.737, 569.93), (452.328, 573.416), 0)

    def field(left, front, right, back):
        # The long hall drops 78 mm over 87.47 m. Keep every strip on
        # the same LoD2 plane so the inlay shader can retain roof depth.
        plan = np.array([(left, front), (right, front), (right, back), (left, back)])
        z = 16.433 - 0.078 * plan[:, 1] / 87.47
        m.inlay(
            np.column_stack((plan, z)),
            max(1, round((back - front) / 1.65)),
            round((right - left) / 1.15),
        )

    for y in (0.67, 5.11, 10.74, 16.19, 21.75, 61.56, 67.21, 72.76, 78.29, 83.88):
        field(0.8, y, 50.07, y + 2.45)
    for y in (39.14, 44.77, 50.18, 55.8):
        field(39.27, y, 50.07, y + 2.43)
    # The nine fields already fitted by roof_observations include two
    # long pale windows flanking the centre of the nearly solid dark bank.
    for left, right in ((0.8, 6.52), (10.13, 21.06), (24.68, 28.63)):
        field(left, 27.22, right, 59.72)
    for front, back in ((27.22, 31.74), (53.92, 59.72)):
        for left, right in ((6.52, 10.13), (21.06, 24.68)):
            field(left, front, right, back)
    for front, back in ((27.22, 36.68), (48.41, 59.72)):
        field(28.63, front, 37.91, back)
    for y in (10.22, 21.61, 38.25):
        m.field(-11.74, y, -0.83, y + 2.42, 16.387)
    return m


BUILDINGS = {HALL: precast, SOLAR: solar_hall}
