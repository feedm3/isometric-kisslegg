"""Illustrated three-axle concrete mixer built in local metres for the traffic baker."""

import itertools
import math

import numpy as np
from raster import HEIGHT, WIDTH, draw_face

CELL = 76
DENSITY = 2


def truck(angle, body, density=DENSITY):
    """Return RGB and per-pixel height for a 7 × 2.4 m truck, centred on the lane."""
    cell = CELL * density // DENSITY
    rgb = np.zeros((cell, cell, 3), np.uint8)
    depth = np.full((cell, cell), -100.0, np.float32)
    co, si = math.cos(angle), math.sin(angle)
    paint = np.asarray(body, float)
    steel = np.array([92, 102, 98])
    cream = np.array([220, 207, 172])
    offset = (WIDTH / 2 - cell / (2 * density), HEIGHT / 2 - cell / (2 * density))

    def face(vertices, colour):
        along, side, height = np.asarray(vertices).T
        points = np.column_stack(
            (along * co - side * si, along * si + side * co, height)
        )
        triangles = [[0, i, i + 1] for i in range(1, len(points) - 1)]
        draw_face(rgb, depth, points, triangles, colour, offset=offset, density=density)

    def shell(rear, front, half_width, bottom, top, colour):
        for side in (-half_width, half_width):
            face(
                [
                    (rear, side, bottom),
                    (front, side, bottom),
                    (front, side, top),
                    (rear, side, top),
                ],
                colour * 0.79,
            )
        for end in (rear, front):
            face(
                [
                    (end, -half_width, bottom),
                    (end, half_width, bottom),
                    (end, half_width, top),
                    (end, -half_width, top),
                ],
                colour * 0.86,
            )
        face(
            [
                (rear, -half_width, top),
                (front, -half_width, top),
                (front, half_width, top),
                (rear, half_width, top),
            ],
            colour,
        )

    shell(-3.45, 3.44, 1.02, 0.68, 1.07, steel)
    shell(-3.15, 1.15, 0.95, 1.07, 1.34, steel)
    shell(1.34, 3.48, 1.11, 0.86, 1.86, paint)
    # Forward-raked glass and a painted cab roof. Keep the wide side glass
    # inside the door outline so it reads even at the native street zoom.
    for sign in (-1, 1):
        face(
            [
                (1.36, sign * 1.11, 1.86),
                (3.48, sign * 1.11, 1.86),
                (3.16, sign * 0.99, 2.77),
                (1.36, sign * 0.99, 2.77),
            ],
            paint * 0.91,
        )
        face(
            [
                (1.62, sign * 1.10, 1.97),
                (3.30, sign * 1.10, 1.97),
                (3.05, sign * 1.02, 2.64),
                (1.62, sign * 1.02, 2.64),
            ],
            [68, 96, 99],
        )
        face(
            [
                (3.491, sign * 0.66, 1.12),
                (3.491, sign * 1.0, 1.12),
                (3.491, sign * 1.0, 1.37),
                (3.491, sign * 0.66, 1.37),
            ],
            [242, 222, 167],
        )
    face(
        [
            (3.48, -1.11, 1.86),
            (3.48, 1.11, 1.86),
            (3.16, 0.99, 2.77),
            (3.16, -0.99, 2.77),
        ],
        [120, 150, 151],
    )
    face(
        [
            (1.36, -0.99, 2.77),
            (3.16, -0.99, 2.77),
            (3.16, 0.99, 2.77),
            (1.36, 0.99, 2.77),
        ],
        np.minimum(paint * 1.03 + 5, 245),
    )
    face(
        [
            (3.49, -0.54, 1.16),
            (3.49, 0.54, 1.16),
            (3.49, 0.54, 1.60),
            (3.49, -0.54, 1.60),
        ],
        [65, 76, 74],
    )

    # The belly is widest near the tandem axle. The raised rear mouth and
    # steel chute distinguish the mixer from an enclosed delivery body.
    profile = [
        (-3.00, 2.58, 0.49),
        (-2.23, 2.42, 0.89),
        (-1.47, 2.25, 1.04),
        (-1.08, 2.21, 1.05),
        (0.18, 2.04, 0.85),
        (0.99, 1.88, 0.42),
    ]
    rings = [
        [
            (x, r * math.cos(i * math.tau / 12), z + r * math.sin(i * math.tau / 12))
            for i in range(12)
        ]
        for x, z, r in profile
    ]
    for section, (a, b) in enumerate(itertools.pairwise(rings)):
        for i in range(12):
            j = (i + 1) % 12
            mid = (i + 0.5) * math.tau / 12
            light = (
                0.83
                + 0.15 * math.sin(mid)
                + 0.09 * (0.6 * si - 0.45 * co) * math.cos(mid)
            )
            colour = paint if section == 2 else cream
            face([a[i], b[i], b[j], a[j]], colour * light)
    face(rings[0], steel * 0.76)
    face(rings[-1], cream * 0.83)
    face(
        [
            (-2.93, -0.18, 2.39),
            (-2.93, 0.18, 2.39),
            (-3.50, 0.23, 1.35),
            (-3.50, -0.23, 1.35),
        ],
        steel * 1.2,
    )

    for x in (-2.44, -1.27, 2.45):
        for sign in (-1, 1):
            for r, y, colour in [
                (0.51, 1.16, [49, 49, 44]),
                (0.26, 1.18, [143, 146, 134]),
            ]:
                face(
                    [
                        (
                            x + r * math.cos(i * math.tau / 12),
                            sign * y,
                            0.54 + r * math.sin(i * math.tau / 12),
                        )
                        for i in range(12)
                    ],
                    colour,
                )
    return rgb, depth
