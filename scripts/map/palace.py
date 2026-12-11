"""Neues Schloss. Fit the three storeys and ridge fittings to LGL building 845990012."""

import math
from collections import defaultdict

import numpy as np

SEED = 845990012
PLASTER = (252, 248, 236)
STONE = (172, 168, 155)
LIP = (130, 126, 116)
FRAME = (232, 231, 218)
GLASS = (74, 84, 89)
SLATE = (64, 81, 84)


def facade(patch, start, end, base, eaves, bays, *, arch=False):
    """Measure horizontally along the wall, from left to right in the camera."""
    axis = end - start
    width = np.linalg.norm(axis)
    axis /= width
    rise = eaves - base

    def panel(color, pts):
        patch(color, [(*start + x * axis, base + z) for x, z in pts])

    def rect(color, left, bottom, right, top):
        panel(color, [(left, bottom), (right, bottom), (right, top), (left, top)])

    rect(STONE, 0, 0, width, 0.32)
    for x in (0, width - 0.92):
        rect(STONE, x, 0, x + 0.92, rise)
        for z in np.arange(0.55, rise, 0.55):
            rect(LIP, x, z - 0.04, x + 0.92, z)
    for z in (5.75, 10.48, rise - 0.38):
        rect(STONE, 0, z - 0.26, width, z)
        rect(LIP, 0, z - 0.3, width, z - 0.24)
    rect(LIP, 0, rise - 0.32, width, rise)

    for i, fraction in enumerate(bays):
        x = fraction * width
        for floor, (bottom, top) in enumerate(
            ((2.02, 4.12), (6.98, 9.47), (11.43, 14.19))
        ):
            if arch and floor == 1 and i == 2:
                # The round-headed stair window on the Schloßstraße elevation.
                for radius, color in [(1.49, STONE), (1.29, GLASS)]:
                    panel(
                        color,
                        [
                            (x + radius, bottom),
                            *[
                                (
                                    x + radius * math.cos(a),
                                    bottom + 0.52 + radius * math.sin(a),
                                )
                                for a in np.linspace(0, math.pi, 17)
                            ],
                            (x - radius, bottom),
                        ],
                    )
                rect(LIP, x - 1.53, bottom - 0.15, x + 1.53, bottom)
                for dx in (-0.65, 0, 0.65):
                    rect(
                        FRAME,
                        x + dx - 0.035,
                        bottom,
                        x + dx + 0.035,
                        bottom + 1.8 - dx * dx,
                    )
                rect(FRAME, x - 1.28, bottom + 0.66, x + 1.28, bottom + 0.73)
                continue
            rect(STONE, x - 0.91, bottom - 0.08, x + 0.91, top + 0.18)
            rect(LIP, x - 0.96, bottom - 0.15, x + 0.96, bottom + 0.02)
            rect(GLASS, x - 0.68, bottom + 0.08, x + 0.68, top)
            rect((102, 115, 124), x - 0.59, bottom + 0.2, x - 0.08, top - 0.17)
            rect(FRAME, x - 0.055, bottom + 0.08, x + 0.055, top)
            for ratio in (0.36, 0.69):
                z = bottom + ratio * (top - bottom)
                rect(FRAME, x - 0.68, z - 0.045, x + 0.68, z + 0.045)


def fittings(patch):
    # The west roof has an open bell lantern between the two chimney groups.
    def column(x, y, profile, sides=8):
        prior = None
        for z, radius, color in profile:
            ring = [
                (
                    x + radius * math.cos(i * math.tau / sides),
                    y + radius * math.sin(i * math.tau / sides),
                    z,
                )
                for i in range(sides)
            ]
            if prior:
                for i in range(sides):
                    light = 0.86 - 0.14 * math.cos((i - 0.5) * math.tau / sides - 0.65)
                    patch(
                        tuple(int(v * light) for v in color),
                        [prior[i - 1], prior[i], ring[i], ring[i - 1]],
                    )
            prior = ring
        patch(color, ring)

    for x, y, height in [
        (38.34, 186.9, 33.1),
        (38.57, 186.05, 33.7),
        (38.8, 185.2, 33.1),
        (76.4, 197.6, 33.5),
        (78.3, 190.2, 33.4),
        (65.5, 183.17, 31.8),
    ]:
        column(
            x,
            y,
            [
                (29, 0.44, PLASTER),
                (height - 0.44, 0.44, PLASTER),
                (height - 0.25, 0.56, FRAME),
                (height - 0.1, 0.56, PLASTER),
                (height, 0.58, LIP),
            ],
        )
    for x, y in ((36.65, 193.05), (75.02, 203.0)):
        column(
            x,
            y,
            [
                (30.35, 0.2, SLATE),
                (31.45, 0.19, SLATE),
                (31.8, 0.32, SLATE),
                (32.05, 0.07, SLATE),
                (33.55, 0.05, SLATE),
            ],
        )
        patch(SLATE, [(x, y, 33.52), (x + 1.01, y + 0.27, 33.25), (x, y, 33.08)])
    x, y = 39.71, 181.61
    for side in (-1, 1):
        column(
            x + side * 0.57,
            y + side * 0.15,
            [(30.25, 0.14, FRAME), (33.0, 0.14, FRAME)],
            4,
        )
    column(x, y, [(31.0, 0.045, SLATE), (33.0, 0.045, SLATE)], 4)
    for z in (31.46, 32.34):
        column(x, y, [(z, 0.29, SLATE), (z + 0.22, 0.17, SLATE), (z + 0.41, 0.13, LIP)])
    column(
        x,
        y,
        [
            (32.92, 0.92, SLATE),
            (33.09, 0.96, SLATE),
            (33.61, 0.32, (104, 131, 136)),
            (34.08, 0.06, SLATE),
            (34.32, 0.2, SLATE),
            (34.5, 0.05, SLATE),
            (35.7, 0.045, SLATE),
        ],
    )
    patch(
        SLATE,
        [
            (x - 0.38, y, 35.18),
            (x + 0.38, y, 35.18),
            (x + 0.38, y, 35.3),
            (x - 0.38, y, 35.3),
        ],
    )


def draw_details(emit, rgb, depth, offset, density, walls):
    # Batch coplanar decoration by paint order. Keep the surveyed depth exactly,
    # including at the existing stork animation's west ridge anchor.
    layers = defaultdict(list)

    def patch(color, polygon):
        layers[color].append(polygon)

    for points in walls:
        start, end = points[1, :2], points[0, :2]
        width = np.linalg.norm(end - start)
        if width > 50:
            bays = np.linspace(0.045, 0.955, 19)
        elif start[0] < 30 and end[0] < 36 and width > 23:
            bays = (0.116, 0.236, 0.396, 0.577, 0.738, 0.89)
        elif start[0] > 65 and 10 < width < 11:
            bays = (0.2, 0.5, 0.8)
        else:
            continue
        facade(
            patch,
            start,
            end,
            points[:, 2].min(),
            points[:, 2].max(),
            bays,
            arch=len(bays) == 6,
        )

    fittings(patch)
    for color, polygons in layers.items():
        vertices, triangles = [], []
        for polygon in polygons:
            k = len(vertices)
            vertices.extend(polygon)
            triangles.extend((k, k + i - 1, k + i) for i in range(2, len(polygon)))
        emit(
            rgb,
            depth,
            np.array(vertices),
            np.array(triangles),
            np.array(color, float),
            offset=offset,
            density=density,
        )
