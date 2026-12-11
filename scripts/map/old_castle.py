"""Altes Schloss, Kißlegg. Survey and photographic references in docs/old-castle.md."""

import math
from functools import cache

import numpy as np

SEED = 3351829782  # DEBW_001000dhiHI
BASE = 5.94
RIDGE = 36.4
PLASTER = "f4f0e2"
STONE = "9f9581"
GLASS = "536265"
TILE = "c47a58"


def house(x, y, z):
    """Local axes from the southwest corner along the south gable and ridge."""
    return -12.59 + 0.9962 * x + 0.0873 * y, -124.61 - 0.0873 * x + 0.9962 * y, z


@cache
def castle_faces():
    faces = []

    def face(points, colour, *, roof=False, windows=False):
        p = np.array(points, float)
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        normal /= np.linalg.norm(normal)
        light = 0.78 + 0.29 * np.dot(normal, [-0.6, -0.45, 0.65])
        paint = np.array(list(bytes.fromhex(colour))) * light
        indices = [[0, i, i + 1] for i in range(1, len(points) - 1)]
        faces.append((p, indices, paint, 2 if roof else int(windows)))

    def rectangle(a, b, low, high, colour, *, windows=False):
        face([(*a, low), (*b, low), (*b, high), (*a, high)], colour, windows=windows)

    def south(x, z, width, height, colour):
        left, right = x - width / 2, x + width / 2
        face(
            [
                house(u, 0, h)
                for u, h in (
                    (left, z),
                    (right, z),
                    (right, z + height),
                    (left, z + height),
                )
            ],
            colour,
        )

    # Keep both stepped parapets just above the roof planes. A separate cap
    # on every tread catches the light at the oblique angle of the atlas.
    peak, width, length = 7.6, 20.3, 15.8
    for edge, eaves, steps in [(0, 27.5, 8), (width, 21.3, 13)]:
        x1, x2 = sorted((peak, edge))
        low, high = (eaves, RIDGE) if edge == 0 else (RIDGE, eaves)
        face(
            [
                house(x1, 0, low),
                house(x2, 0, high),
                house(x2, length, high),
                house(x1, length, low),
            ],
            TILE,
            roof=True,
        )
        for i in range(steps):
            step = (edge - peak) / steps
            left, right = sorted((peak + i * step, peak + (i + 1) * step))
            top = RIDGE + 0.25 - (RIDGE - eaves) * i / steps
            south((left + right) / 2, BASE, right - left, top - BASE, PLASTER)
            for y in (0, length):
                face(
                    [
                        house(left, y - 0.15, top),
                        house(right, y - 0.15, top),
                        house(right, y + 0.24, top),
                        house(left, y + 0.24, top),
                    ],
                    "965b45",
                )
                if y == length:
                    rectangle(
                        house(right, y, 0)[:2],
                        house(left, y, 0)[:2],
                        top - 1.65,
                        top,
                        PLASTER,
                    )
                if edge == 0:
                    rectangle(
                        house(left, y + 0.24, 0)[:2],
                        house(left, y - 0.15, 0)[:2],
                        top - 1.3,
                        top,
                        STONE,
                    )

    rectangle(
        house(0, length, 0)[:2], house(0, 0, 0)[:2], BASE, 27.5, PLASTER, windows=True
    )
    south(width / 2, 10.1, width, 0.4, STONE)
    # The south-facing gable has grey surrounds, unlike the red courtyard side.
    for z, xs, height in [
        (11.4, (2.1, 5, 8, 12, 16.5), 1.7),
        (15.2, (2.1, 5, 8, 12, 16.5), 1.9),
        (19.1, (2.1, 8, 12, 16.5), 1.9),
        (23.0, (2.1, 8, 12), 1.65),
        (26.4, (2.1, 8), 1.45),
        (29.8, (5, 8), 1.35),
        (32.9, (7.5,), 1.15),
    ]:
        for x in xs:
            w = height * 0.72
            south(x, z - 0.18, w + 0.36, height + 0.36, STONE)
            south(x, z, w, height, GLASS)
            south(x, z, 0.10, height, "e3dbbf")
            south(x, z + height * 0.62, w, 0.10, "e3dbbf")

    # Two chimney stacks project through the sunlit slope.
    for y in (4.4, 10.1):
        x = 12.4
        rectangle(house(x, y, 0)[:2], house(x + 0.85, y, 0)[:2], 29, 34, "a18472")
        rectangle(house(x, y + 1.1, 0)[:2], house(x, y, 0)[:2], 29, 34, "b59580")
        face(
            [
                house(x + u, y + v, 34)
                for u, v in [(-0.1, -0.1), (0.95, -0.1), (0.95, 1.2), (-0.1, 1.2)]
            ],
            "685b51",
        )

    # North-west addition, with a single pitch up to the keep.
    rectangle((-18.1, -115.4), (-5.9, -115.9), BASE, 21.4, PLASTER, windows=True)
    rectangle((-18.1, -104.3), (-18.1, -115.4), BASE, 21.4, PLASTER, windows=True)
    face(
        [
            (-18.1, -115.4, 21.4),
            (-5.9, -115.9, 33),
            (-5.9, -104.8, 33),
            (-18.1, -104.3, 21.4),
        ],
        TILE,
        roof=True,
    )
    face([(-18.1, -115.4, 21.4), (-5.9, -115.9, 21.4), (-5.9, -115.9, 33)], PLASTER)

    # The two low service wings have independent ridges and meet the house
    # at different levels. Their end points are on the LoD2 footprint.
    def wing(a, b, c, d, eaves, ridge, colour):
        near, far = [(np.array(u) + v) / 2 for u, v in ((a, b), (d, c))]
        rectangle(a, b, BASE, eaves, PLASTER, windows=True)
        rectangle(d, a, BASE, eaves, PLASTER, windows=True)
        rectangle(b, c, BASE, eaves, PLASTER, windows=True)
        face([(*a, eaves), (*b, eaves), (*near, ridge)], PLASTER)
        face(
            [(*a, eaves), (*near, ridge), (*far, ridge), (*d, eaves)], colour, roof=True
        )
        face(
            [(*near, ridge), (*b, eaves), (*c, eaves), (*far, ridge)], colour, roof=True
        )

    wing((8.1, -110.3), (16.3, -111.6), (17, -73.8), (9.2, -73.3), 11.6, 14.2, "897571")
    wing(
        (-34.3, -105.9),
        (-34.3, -114),
        (-17.9, -114.8),
        (-17.9, -105.9),
        15.9,
        20.4,
        TILE,
    )

    # The three round corners and their conical caps are visible in plan.
    for x, y, radius, eaves, top in [
        (7.65, -126.46, 2.34, 21.7, 26.4),
        (8.75, -110.46, 2.34, 21.7, 26.4),
        (-15.3, -104.1, 1.82, 21.5, 25.6),
    ]:

        def point(i, r, x=x, y=y):
            return x + r * math.cos(i * math.pi / 6), y + r * math.sin(i * math.pi / 6)

        for i in range(12):
            a, b = point(i, radius), point(i + 1, radius)
            rectangle(a, b, BASE, eaves, PLASTER)
            rectangle(a, b, eaves - 0.22, eaves, "93543e")
            face(
                [
                    (*point(i, radius + 0.18), eaves),
                    (*point(i + 1, radius + 0.18), eaves),
                    (x, y, top),
                ],
                "b96642",
                roof=True,
            )
            if i == 8:
                # South-facing slit and the small oculus beneath the cornice.
                rectangle(a, b, 13.25, 15.35, STONE)
                rectangle(
                    np.add(a, np.subtract(b, a) * 0.16),
                    np.add(b, np.subtract(a, b) * 0.16),
                    13.4,
                    15.2,
                    GLASS,
                )
                centre = np.add(a, b) / 2
                for r, tint in [(0.45, STONE), (0.32, GLASS)]:
                    face(
                        [
                            (
                                *(centre + np.subtract(b, a) * r * math.cos(t)),
                                eaves - 1.6 + r * math.sin(t),
                            )
                            for t in np.arange(10) * math.tau / 10
                        ],
                        tint,
                    )
    return faces


def shadow_roofs():
    return [(2, [points]) for points, _, _, kind in castle_faces() if kind == 2]


def draw_castle(emit, rgb, depth, offset, density):
    for points, indices, paint, kind in castle_faces():
        emit(
            rgb,
            depth,
            points,
            indices,
            paint,
            kind,
            BASE,
            0,
            offset=offset,
            density=density,
        )
