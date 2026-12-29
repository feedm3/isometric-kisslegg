"""St Gallus and Ulrich. Fit the fittings to the town LoD2 in local metres."""

import math
from functools import cache
from itertools import pairwise

from churchyard import grounds
from civic_models import Model

SEED = 3516320319
PLASTER = (252, 245, 227)
STONE = "b9ac9d"
ASHLAR = "e0d6c6"
TRIM = "fff8e4"
COPPER = "586064"
GILT = "ffd26b"


def replaced(kind, points):
    # The simplified pyramid and a spurious second roof adjoining its north
    # edge are one tower in the orthophoto and in the height raster.
    high = points[:, 2].max()
    return high > 40 and (kind == 2 or points[:, 1].min() > 44.9)


def frontage(a, b):
    # Looking at the building, local +x is right and -y is towards us.
    return Model((*a, 0), math.atan2(b[1] - a[1], b[0] - a[0]))


def arch(m, x, bottom, spring, radius, depth, colour):
    arc = [
        (
            x + radius * math.cos(i * math.pi / 12),
            -depth,
            spring + radius * math.sin(i * math.pi / 12),
        )
        for i in range(13)
    ]
    m.face([(x - radius, -depth, bottom), (x + radius, -depth, bottom), *arc], colour)


def disc(m, x, z, radius, depth, colour):
    m.face(
        [
            (
                x + radius * math.sin(i * math.pi / 12),
                -depth,
                z + radius * math.cos(i * math.pi / 12),
            )
            for i in range(24)
        ],
        colour,
    )


def stroke(m, start, end, width, depth, colour):
    x, z = start
    u, v = end
    k = width / (2 * math.hypot(u - x, v - z))
    dx, dz = (z - v) * k, (u - x) * k
    m.face(
        [
            (x + dx, -depth, z + dz),
            (u + dx, -depth, v + dz),
            (u - dx, -depth, v - dz),
            (x - dx, -depth, z - dz),
        ],
        colour,
    )


def dial(m, x):
    # Both sides have the same fixed illustrative time, including in paused views.
    z = 41.47
    for radius, depth, tint in [
        (1.42, 0.21, STONE),
        (1.29, 0.24, TRIM),
        (1.17, 0.27, "726351"),
        (1.09, 0.29, "252b3b"),
        (0.77, 0.31, "244c78"),
        (0.68, 0.32, "346698"),
    ]:
        disc(m, x, z, radius, depth, tint)
    for i in range(12):
        # The gilded marks need one sample each in the street view.
        angle = math.pi * i / 6
        dx, dz = math.sin(angle), math.cos(angle)
        stroke(
            m,
            (x + 0.82 * dx, z + 0.82 * dz),
            (x + dx, z + dz),
            0.11 if i % 3 == 0 else 0.07,
            0.34,
            GILT,
        )
    for hours, radius, width in [(10 + 1 / 6, 0.60, 0.115), (2, 0.89, 0.077)]:
        angle = hours * math.pi / 6
        tip = x + radius * math.sin(angle), z + radius * math.cos(angle)
        stroke(m, (x, z), tip, width, 0.37, GILT)
        disc(m, *tip, width * 0.77, 0.385, GILT)
    disc(m, x, z, 0.135, 0.40, "eca93c")
    disc(m, x - 0.026, z + 0.035, 0.072, 0.42, "ffef9f")


def belfry(m, length):
    middle = length / 2
    # The nDOM1 shoulder at 32-33 m is just above the nave ridge.
    for z, projection, height, colour in [
        (32.24, 0.12, 0.16, STONE),
        (32.4, 0.24, 0.22, ASHLAR),
        (32.62, 0.39, 0.14, TRIM),
        (32.76, 0.48, 0.11, COPPER),
    ]:
        m.block(
            -projection,
            -projection,
            z,
            length + 2 * projection,
            projection,
            height,
            STONE,
            colour,
            COPPER,
        )
    m.south(0, -0.035, 32.87, length, 10.25, ASHLAR)
    m.south(1.05, -0.06, 33.02, length - 2.10, 9.91, TRIM)
    for left in (0.20, length - 1.15):
        m.south(left, -0.10, 32.95, 0.95, 9.97, STONE)
        m.south(left, -0.15, 33.25, 0.82, 9.44, TRIM)
        m.south(left - 0.05, -0.17, 32.92, 1.01, 0.43, ASHLAR)
        for z, tone in ((40.94, STONE), (41.10, TRIM), (42.62, STONE), (42.80, TRIM)):
            m.south(left - 0.15, -0.20, z, 1.25, 0.15, tone)
    arch(m, middle, 33.41, 37.73, 1.35, 0.12, STONE)
    arch(m, middle, 33.59, 37.73, 1.15, 0.15, "705245")
    arch(m, middle, 33.59, 37.6, 1.04, 0.17, "382d32")
    for j in range(8):
        z = 33.80 + j * 0.56
        m.south(middle - 1.03, -0.19, z, 2.06, 0.27, "7a3531")
        m.south(middle - 1.06, -0.22, z + 0.21, 2.12, 0.09, "b95d4b")
    m.south(middle - 1.37, -0.21, 33.34, 2.74, 0.13, COPPER)
    m.south(middle - 0.18, -0.18, 38.96, 0.36, 0.37, ASHLAR)
    arch(m, middle, 28.78, 29.88, 0.52, 0.08, ASHLAR)
    arch(m, middle, 28.98, 29.77, 0.13, 0.11, "58504c")
    dial(m, middle)


def crown(m):
    # Two lanterns on a chamfered square. The bottom cornice curves up
    # over the dials. The narrow staff above the upper bulb carries two arms.
    plan = [(-0.74, -1), (-0.38, -1), (0, -1), (0.38, -1), (0.74, -1)]
    for _ in range(3):
        plan.extend([(-y, x) for x, y in plan[-5:]])
    levels = [
        (42.94, 3.40, "d2c7af"),
        (43.15, 3.57, "fff6da"),
        (43.28, 3.64, "434847"),
        (43.57, 3.31, "606d6a"),
        (44.00, 3.07, "566567"),
        (44.86, 3.01, "617070"),
        (45.59, 2.84, "71807d"),
        (46.11, 2.54, "7c8984"),
        (46.60, 1.85, "778480"),
        (46.78, 1.59, "455557"),
        (46.88, 1.75, "757f77"),
        (47.16, 1.34, "3f4e4e"),
        (47.48, 1.35, "506263"),
        (47.99, 1.52, "4c5f60"),
        (48.35, 1.45, "657576"),
        (48.77, 1.12, "72827e"),
        (49.04, 0.77, "536466"),
        (49.16, 0.92, "77817b"),
        (49.48, 0.60, "536465"),
        (50.14, 0.30, "58676a"),
        (51.50, 0.08, "4b5553"),
        (51.51, 0.13, "c18928"),
        (51.60, 0.28, "d39433"),
        (51.82, 0.29, "ebad36"),
        (51.98, 0.19, "ffdb6c"),
        (52.04, 0.08, "fff1a7"),
    ]

    def ring(z, r):
        return [
            (x * r, y * r, z + (0.31 if i % 5 == 2 and z < 44 else 0))
            for i, (x, y) in enumerate(plan)
        ]

    for (z, r, _), (top, width, tone) in pairwise(levels):
        low, high = ring(z, r), ring(top, width)
        for j in range(len(plan)):
            i = j - 1
            light = 0.92 + 0.13 * math.cos(2 * j * math.pi / len(plan) + 1.24)
            tint = "".join(
                f"{min(255, round(c * light)):02x}" for c in bytes.fromhex(tone)
            )
            m.face([low[i], low[j], high[j], high[i]], tint)
    # Flat shadow lids need only the eight corners of the chamfered plan.
    corners = [p for i, p in enumerate(plan) if i % 5 in (0, 4)]
    for z, radius in [(43.12, 3.48), (45.59, 2.81), (48.35, 1.43)]:
        m.face([(x * radius, y * radius, z) for x, y in corners], "545955", shadow=True)
    m.bar((0, 0, 51.52), (0, 0, 54.45), 0.063, "665942")
    for z, radius in ((53.17, 0.79), (53.82, 0.52)):
        m.bar((-radius, 0, z), (radius, 0, z), 0.062, "665942")


def glass(m, x, sill, spring, radius, depth=0):
    """Paint the reveal first, then the leaded glass and the stone surround."""
    arch(m, x, sill - 0.13, spring, radius + 0.20, depth + 0.055, STONE)
    arch(m, x + 0.03, sill, spring, radius + 0.06, depth + 0.077, "514c48")
    arch(m, x, sill + 0.09, spring - 0.03, radius, depth + 0.095, "34434c")
    for i, tint in enumerate(("596e76", "4f636a", "566c79", "465a67")):
        w = radius * 0.49
        left = x - 0.98 * radius + i * w
        top = spring - 0.10
        m.south(
            left + 0.028, -depth - 0.11, sill + 0.16, w - 0.055, top - sill - 0.16, tint
        )
    for i in range(1, 5):
        h = sill + (spring - sill) * i / 4
        m.south(x - radius, -depth - 0.13, h - 0.055, 2 * radius, 0.068, "303d47")
    for i in (-1, 1):
        stroke(
            m,
            (x, spring),
            (x + i * radius * 0.67, spring + radius * 0.67),
            0.06,
            depth + 0.145,
            "7a8a8b",
        )
        m.south(
            x + i * (radius + 0.13) - 0.16,
            -depth - 0.18,
            spring - 0.07,
            0.32,
            0.18,
            ASHLAR,
        )
    m.south(x - 0.14, -depth - 0.18, spring + radius + 0.055, 0.28, 0.40, STONE)
    m.south(
        x - radius - 0.22, -depth - 0.22, sill - 0.10, 2 * radius + 0.44, 0.16, "9e543a"
    )


def sundial(m):
    # The painted dial is between the two openings east of the porch.
    x, z = 18.14, 14.14
    m.south(x - 1.07, -0.07, z - 1.32, 2.14, 1.87, "e6cd9f")
    disc(m, x, z - 0.32, 0.90, 0.09, "b95e43")
    disc(m, x, z - 0.14, 0.74, 0.11, "f3e5b7")
    for angle in range(-60, 61, 20):
        u, v = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        stroke(
            m,
            (x + u * 0.71, z - 0.23 - v * 0.71),
            (x + u * 0.89, z - 0.23 - v * 0.89),
            0.05,
            0.13,
            "693d35",
        )
    disc(m, x, z + 0.34, 0.17, 0.15, "dd9b36")
    m.bar((x, -0.18, z + 0.30), (x - 0.41, -0.79, z - 0.23), 0.033, "554c3e")


def nave():
    m = frontage((-61.67, 33.50), (-20.34, 40.35))

    # This wall falls by 0.63 m along its 41.9 m run.
    def course(left, right, z, height, depth, tone):
        def edge(u, h):
            return u, -depth, z + h - u * 0.015

        m.face(
            [edge(left, 0), edge(right, 0), edge(right, height), edge(left, height)],
            tone,
        )

    for start, end in [(0.01, 25.43), (33.87, 41.89)]:
        course(start, end, 8.64, 0.66, 0.10, "c4baaa")
        course(start, end, 9.30, 0.13, 0.13, ASHLAR)
        course(start, end, 17.12, 0.11, 0.11, STONE)
        course(start, end, 17.23, 0.19, 0.18, TRIM)
        course(start, end, 17.42, 0.14, 0.27, COPPER)
    for x in (2.90, 8.09, 14.47, 21.78, 38.13):
        glass(m, x, 10.77 - x * 0.013, 15.58 - x * 0.015, 0.97)
    for x in (0.21, 11.39, 24.62, 34.66, 41.48):
        m.south(x, -0.06, 9.15, 0.29, 7.94 - x * 0.015, ASHLAR)
    for x in (11.52, 41.72):
        m.bar((x, -0.21, 9.12), (x, -0.21, 17.44 - x * 0.015), 0.081, COPPER)
        m.bar((x, -0.21, 9.12), (x, -0.42, 8.75), 0.081, COPPER)
    sundial(m)
    # Nave gutter, ridge and small copper finial at the choir.
    m.bar((-0.28, 9.87, 28.10), (41.90, 10.47, 28.10), 0.17, "ad5436")
    m.bar((41.77, 10.47, 28.03), (41.77, 10.47, 29.46), 0.078, COPPER)
    m.block(41.57, 10.27, 28.36, 0.40, 0.40, 0.37, "7a674c", "ac8b5a", "deaf69")
    for x, y, width, rise in [
        (11.52, 3.12, 2.45, 1.62),
        (19.9, 7.06, 2.04, 0.66),
        (26.45, 2.9, 1.94, 0.68),
    ]:
        dormer(m, x, y, 17.59 - 0.015 * x + 1.056 * y, width, rise)
    return m


def dormer(m, x, y, z, width, rise):
    l, r = x - width / 2, x + width / 2
    if rise < 1:
        m.south(l, y, z - 0.18, width, rise + 0.18, "604939")
        m.south(l + 0.1, y - 0.04, z + 0.13, width - 0.2, rise - 0.24, "655647")
        m.face([(l, y, z), (l, y + rise + 0.2, z + rise), (l, y, z + rise)], ASHLAR)
        m.top(l - 0.10, y - 0.17, r + 0.10, y + rise + 0.17, z + rise, "95492e")
        return
    m.south(l, y, z - 0.15, width, rise + 0.15, TRIM)
    m.west(l, y, z - 0.15, rise + 0.15, rise + 0.15, ASHLAR)
    for u in (l + 0.31, x + 0.13):
        m.south(u, y - 0.05, z + 0.14, 0.76, 1.19, "405665")
        m.south(u + 0.34, y - 0.09, z + 0.14, 0.072, 1.19, ASHLAR)
    peak = z + rise + 1.13
    m.face([(l, y, z + rise), (r, y, z + rise), (x, y, peak)], TRIM)
    for edge, colour in ((l - 0.14, "cb6f49"), (r + 0.14, "a95035")):
        m.face(
            [
                (edge, y - 0.13, z + rise),
                (x, y - 0.13, peak),
                (x, y + 3.17, peak),
                (edge, y + 3.17, z + rise),
            ],
            colour,
            tile=True,
        )
        m.bar((edge, y - 0.14, z + rise), (x, y - 0.14, peak), 0.065, STONE)


def porch():
    m = frontage((-55.49, 32.20), (-51.56, 32.85))
    for z, w, d, colour in [
        (8.64, 3.59, 0.92, "9d9383"),
        (8.79, 3.31, 0.63, "b7ad9c"),
        (8.91, 3.12, 0.33, "d2c8b7"),
    ]:
        m.block(1.99 - w / 2, -d, z, w, d, 0.15, STONE, STONE, colour)
    for bottom, spring, r, depth, colour in [
        (9.06, 10.64, 1.30, 0.07, STONE),
        (9.06, 10.64, 1.16, 0.09, TRIM),
        (9.06, 10.64, 1.00, 0.13, "493e39"),
        (9.06, 10.49, 0.83, 0.16, "674433"),
    ]:
        arch(m, 1.99, bottom, spring, r, depth, colour)
    for x in (1.29, 2.06):
        for z in (9.25, 9.91):
            m.south(x, -0.18, z, 0.63, 0.52, "906044")
    m.south(1.94, -0.20, 9.09, 0.10, 2.19, "402f26")
    m.south(0, -0.09, 11.68, 3.97, 0.16, TRIM)
    for edge in (-0.11, 4.1):
        m.bar((edge, -0.09, 11.67), (2.64, -0.09, 13.63), 0.1, TRIM)
    disc(m, 2.40, 12.31, 0.22, 0.15, STONE)
    return m


def chapel():
    # The 31 vertices on the southern curve fit a 4.29 m radius.
    x, y = -32.588, 39.242
    m = Model((x, y, 0))

    def point(angle, r, z):
        return r * math.sin(angle), -r * math.cos(angle), z

    for j in range(24):
        a = -1.194 + 2.715 * j / 24
        b = a + 2.715 / 24
        for z, h, r, tone in [
            (8.5, 0.69, 4.34, "b8ac9a"),
            (9.19, 0.13, 4.39, ASHLAR),
            (17.03, 0.22, 4.38, STONE),
            (17.25, 0.17, 4.46, TRIM),
            (17.42, 0.12, 4.53, COPPER),
        ]:
            m.face(
                [
                    point(a, r, z),
                    point(b, r, z),
                    point(b, r, z + h),
                    point(a, r, z + h),
                ],
                tone,
            )
        m.face(
            [
                point(a, 4.53, 17.54),
                point(b, 4.53, 17.54),
                point(b, 3.98, 18.05),
                point(a, 3.98, 18.05),
            ],
            "bb6240",
            tile=True,
        )
    for angle in (-0.79, 0.16, 1.11):
        u, v, _ = point(angle, 4.30, 0)
        bay = Model((x + u, y + v, 0), angle)
        if angle == 0.16:
            arch(bay, 0, 10.77, 15.26, 1.09, 0.06, STONE)
            arch(bay, 0.05, 10.90, 15.23, 0.94, 0.085, "eee5d3")
            bay.south(-1.07, -0.12, 10.79, 2.14, 0.12, "ae5636")
        else:
            glass(bay, 0, 10.87, 15.18, 0.87)
        m.faces.extend(bay.faces)
    return m


@cache
def details():
    model = Model((-66.66, 42.1, 0), math.atan2(1.29, 6.34))
    crown(model)
    south = frontage((-69.23, 38.45), (-62.89, 39.74))
    west = frontage((-70.44, 44.43), (-69.23, 38.45))
    belfry(south, 6.47)
    belfry(west, 6.10)
    for z in (16.25, 22.65):
        arch(west, 3.05, z, z + 0.95, 0.31, 0.14, STONE)
        arch(west, 3.05, z + 0.11, z + 0.91, 0.19, 0.17, "494847")
    end = frontage((-62.94, 39.73), (-61.67, 33.50))
    glass(end, 3.09, 10.94, 15.55, 1.12)
    arch(end, 3.09, 18.37, 19.75, 0.52, 0.09, STONE)
    arch(end, 3.09, 18.52, 19.68, 0.39, 0.14, "475962")
    choir = frontage((-21.11, 45.02), (-16.25, 45.83))
    glass(choir, 2.68, 12.21, 17.73, 1.08)
    choir.south(0, -0.12, 11.02, 4.94, 0.22, STONE)
    choir.south(1.87, -0.17, 9.23, 1.58, 1.43, STONE)
    choir.south(2.0, -0.2, 9.32, 1.32, 1.21, "4f574f")
    for section in (south, west, end, nave(), porch(), chapel(), choir, grounds()):
        model.faces.extend(section.faces)
        model.roofs.extend(section.roofs)
    return model
