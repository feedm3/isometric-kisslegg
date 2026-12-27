"""Schlossstraße 5. Hipped roof, bell turret and the south garden elevation."""

import math
from functools import cache
from itertools import pairwise

import numpy as np
from civic_models import Model
from shapely import Polygon

SEED = 1215403492
WIDTH, LENGTH = 11.22, 17.04
SILL, METAL, FRAME, GLASS = "b9ac96", "494748", "fcf7e7", "3e515c"


def surfaces():
    # The pale path rounds the end of the hedge. The lawn widens past the
    # last pier of the garden wall. Both edges follow the DOP20 in map metres.
    edge = [(-27.26, 169.9), (-19.4, 170.0), (-16.45, 168.0)]
    yield (
        "council-lawn",
        Polygon(
            [
                *edge,
                (-15.62, 162.8),
                (-16.02, 155.3),
                (-22.53, 154.1),
                (-28.08, 156.0),
                (-30.14, 166.65),
                (-27.2, 167.44),
            ]
        ),
    )
    yield (
        "council-path",
        Polygon([*edge, (-14.99, 169.50), (-18.7, 172.0), (-27.3, 171.78)]),
    )


def window(m, centre, base, *, south=False, arch=False):
    """Deep stone reveals, narrow timber casements and fanlights on the ground floor."""

    def pane(depth, u, v, w, h, tone):
        side = m.south if south else m.west
        a, b = centre + u, -depth
        side(*(a, b) if south else (b, a), base + v, w, h, tone)

    height = 0.94 if arch else 1.48
    pane(0.03, -0.69, -0.04, 1.38, height + (0.04 if arch else 0.14), SILL)
    pane(0.05, -0.60, 0, 1.20, height, FRAME)
    pane(0.08, -0.54, 0.05, 1.08, height - 0.05, GLASS)
    pane(0.10, -0.50, 0.08, 0.43, height - 0.14, "61747a")
    if arch:
        for radius, d, colour in (
            (0.69, 0.03, SILL),
            (0.60, 0.05, FRAME),
            (0.54, 0.08, GLASS),
        ):
            arc = [
                (
                    centre + radius * math.cos(a),
                    -d,
                    base + height + radius * math.sin(a),
                )
                for a in np.linspace(0, math.pi, 13)
            ]
            m.face(arc if south else [(y, x, z) for x, y, z in arc], colour)
    pane(0.12, -0.04, 0, 0.08, 1.48, FRAME)
    pane(0.12, -0.56, 1.02 if not arch else 0.83, 1.12, 0.065, FRAME)
    pane(0.14, -0.74, -0.13, 1.48, 0.13, "938879")


def elevations(m):
    m.south(0, 0, -0.32, WIDTH, 10.46, "e3dbcd")
    m.west(0, 0, -0.32, LENGTH, 10.46, "f3edde")
    for base, height, tone in (
        (-0.25, 1.77, "d3c7b5"),
        (1.51, 0.09, "ede3d2"),
        (4.22, 0.13, "978d7f"),
        (4.35, 0.07, "f9eedb"),
        (9.74, 0.4, "d8ccba"),
    ):
        m.south(0, -0.04, base, WIDTH, height, tone)
        m.west(-0.04, 0, base, LENGTH, height, tone)
    # Quoins return round the corners. The thin west strip on the garden
    # side runs only from the little upper window to the cornice.
    for i in range(19):
        z, width = 0.02 + i * 0.51, 0.49 + 0.24 * (i % 2)
        m.south(WIDTH - width, -0.06, z, width, 0.48, "b4aa9d")
        m.west(-0.06, LENGTH - width, z, width, 0.48, "c4baaa")
        if z > 7.15:
            m.south(0, -0.06, z, 0.46, 0.48, "b4a08c")
    for x in (3.62, 7.57):
        for z in (1.66, 4.52, 7.46):
            window(m, x, z, south=True, arch=z < 2)
    window(m, 1.15, 7.46, south=True)
    for i in range(8):
        m.south(0.54 + 0.14 * i, -0.07, 0.05, 0.04, 1.32, METAL)
    m.south(0.51, -0.09, 1.12, 1.06, 0.08, METAL)
    # Rear casement divisions, delivery door and display case are inferred.
    for i, y in enumerate((1.89, 5.2, 8.52, 11.84, 15.15)):
        for z in (4.52, 7.46):
            window(m, y, z)
        if i != 2:
            window(m, y, 1.66, arch=True)
    m.west(-0.03, 7.47, 0, 2.1, 3.2, "c2b299")
    m.west(-0.06, 7.62, 0, 1.8, 3.04, "6e4935")
    for y in (7.73, 8.56):
        m.west(-0.09, y, 1.36, 0.73, 1.53, GLASS)
        m.west(-0.09, y, 0.53, 0.73, 0.63, "815a3d")
        m.west(-0.11, y, 2.46, 0.73, 0.08, "c6b090")
    m.west(-0.12, 8.26, 1.28, 0.13, 0.32, "cea458")
    m.block(-0.55, 7.4, 3.14, 0.57, 2.26, 0.13, METAL, METAL, "677576")
    m.west(-0.09, 9.95, 1.47, 0.93, 1.48, METAL)
    m.west(-0.11, 10.02, 1.54, 0.79, 1.34, "f9ecd4")
    for i in range(4):
        m.west(-0.13, 10.13, 2.01 + i * 0.19, 0.56, 0.068, "826651")
    for i in range(3):
        m.block(
            -0.33 * (i + 1),
            7.26,
            -0.42,
            0.34,
            2.52,
            0.8 - 0.14 * i,
            SILL,
            SILL,
            "d7cdbd",
        )
    for y in (7.3, 9.72):
        m.bar((-0.15, y, 1.23), (-0.89, y, 0.94), 0.051, METAL)
        m.bar((-0.89, y, 0.1), (-0.89, y, 0.95), 0.051, METAL)
    for x, y in ((-0.14, 0.29), (10.44, -0.14), (-0.14, 16.63)):
        m.bar((x, y, 0), (x, y, 9.63), 0.082, METAL)
        m.bar(
            (x, y, 9.63),
            (x - 0.53 if x < 0 else x, y if x < 0 else -0.67, 10.01),
            0.079,
            METAL,
        )


def dormer(m):
    """A small semicircle peeks out of the south hip, framed in dark sheet metal."""
    cx, y, base = 5.61, 0.16, 11.29
    m.south(cx - 1.04, y, base - 0.80, 2.08, 0.81, "3b3d42")
    angles = np.linspace(0, math.pi, 15)

    def arch(r, offset):
        return [
            (cx + r * math.cos(a), y - offset, base + r * math.sin(a)) for a in angles
        ]

    for radius, offset, tint in (
        (1.04, 0, "40434b"),
        (0.82, 0.04, FRAME),
        (0.72, 0.07, GLASS),
    ):
        m.face(arch(radius, offset), tint)
    for a, b in pairwise(arch(1.04, 0.02)):
        m.face([a, b, (b[0], 1.98, b[2]), (a[0], 1.98, a[2])], "42494d", shadow=True)
    for a in (math.pi / 4, math.pi / 2, 3 * math.pi / 4):
        m.bar(
            (cx, y - 0.10, base),
            (cx + 0.74 * math.cos(a), y - 0.10, base + 0.74 * math.sin(a)),
            0.033,
            FRAME,
        )
    m.south(cx - 0.86, y - 0.1, base - 0.05, 1.72, 0.1, FRAME)


def roof(m):
    # The eaves project beyond the surveyed walls and turn up to the
    # steeper clay-tile courses. The long ridge runs almost north/south.
    def corners(d, z):
        return [
            (-d, -d, z),
            (WIDTH + d, -d, z),
            (WIDTH + d, LENGTH + d, z),
            (-d, LENGTH + d, z),
        ]

    eaves, breakline = corners(0.65, 10.08), corners(-0.28, 10.61)
    ridge = [
        (5.43, 4.19, 15.81),
        (5.8, 4.19, 15.81),
        (5.8, 12.69, 15.99),
        (5.43, 12.69, 15.99),
    ]
    for i, tone in enumerate(("9f4f37", "964b36", "b36344", "b45b3e")):
        j = (i + 1) % 4
        m.face([eaves[i], eaves[j], breakline[j], breakline[i]], tone, tile=True)
        m.face([breakline[i], breakline[j], ridge[j], ridge[i]], tone, tile=True)
        # Continue from the true eave. Starting a new material at the
        # change of pitch would draw a second gutter through every hip.
        points, triangles, rgb, kind, _, _ = m.faces[-1]
        span = max(ridge[i][2], ridge[j][2]) - eaves[i][2]
        m.faces[-1] = points, triangles, rgb, kind + 16, m.origin[2] + eaves[i][2], span
        m.bar(eaves[i], eaves[j], 0.087, METAL)
        m.bar(breakline[i], ridge[i], 0.105, "c67350")
    m.face(ridge, "cb7854", shadow=True)
    m.top(-0.63, -0.63, WIDTH + 0.63, LENGTH + 0.63, 10.04, "c9baa5")
    dormer(m)
    # The rounded pediment faces the square, away from the atlas camera.
    # Only its projecting cheeks and curved cap rise above the east slope.
    x, centre = 11.03, 8.52
    arc = [
        (x, centre + 1.52 * math.cos(a), 12.6 + 1.52 * math.sin(a))
        for a in np.linspace(0, math.pi, 17)
    ]
    m.west(x - 1.68, centre - 2.1, 10.15, 4.2, 2.45, "c4b8aa")
    m.south(x - 1.68, centre - 2.1, 10.15, 1.68, 2.45, "ded2be")
    m.top(x - 1.75, centre - 2.26, x + 0.12, centre + 2.26, 12.62, SILL)
    for a, b in pairwise(arc):
        m.face(
            [a, b, (7.51, b[1], b[2]), (7.51, a[1], a[2])],
            "a46347" if a[1] > centre else "92482d",
            shadow=True,
        )
        m.bar(a, b, 0.076, "e6dcc8")
    # The small bright rectangle and two dark marks on the west slope.
    m.block(3.43, 10.47, 12.9, 0.86, 0.82, 2.43, "ae8268", "a7735f", "e5d6c1")
    m.block(3.34, 10.38, 15.3, 1.04, 1, 0.18, "776057", "594d48", "b7a99a")
    m.bar((3.86, 10.86, 15.38), (3.86, 10.86, 18.39), 0.048, "514d4e")
    for y in (5.93, 8.1):
        m.face(
            [
                (1.35, y, 11.85),
                (1.35, y + 0.76, 11.85),
                (1.94, y + 0.76, 12.44),
                (1.94, y, 12.44),
            ],
            "494e53",
        )


def bell(m):
    x, y = 5.62, 8.53
    for z, half, height, body, lid in (
        (15.47, 0.57, 0.65, "47454a", "636465"),
        (16.06, 0.69, 0.13, "37363e", "b0ac9b"),
        (16.19, 0.54, 0.64, "423532", "59453a"),
        (16.83, 0.74, 0.14, "494347", "7a827f"),
    ):
        m.block(x - half, y - half, z, 2 * half, 2 * half, height, body, body, lid)
    for i in range(3):
        z = 16.27 + i * 0.17
        m.south(x - 0.44, y - 0.57, z, 0.88, 0.10, "99816c")
        m.west(x - 0.57, y - 0.44, z, 0.88, 0.10, "b8a188")
    for d, e, low, high in ((0.75, 0.46, 16.96, 17.23), (0.46, 0.04, 17.23, 18.04)):
        for s in (-1, 1):
            m.face(
                [
                    (x - d, y + s * d, low),
                    (x + d, y + s * d, low),
                    (x + e, y + s * e, high),
                    (x - e, y + s * e, high),
                ],
                "424b50",
                shadow=True,
            )
            m.face(
                [
                    (x + s * d, y - d, low),
                    (x + s * d, y + d, low),
                    (x + s * e, y + e, high),
                    (x + s * e, y - e, high),
                ],
                "6e8586",
                shadow=True,
            )
    m.bar((x, y, 17.98), (x, y, 18.46), 0.052, METAL)
    m.block(x - 0.11, y - 0.11, 18.40, 0.22, 0.22, 0.20, "657c68", "536553", "8ca180")


def courtyard(m):
    # Clip the hedge below the two garden windows. The short third bay
    # to the west remains clear beside the gate.
    for i, height in enumerate((1.13, 1.38, 1.33, 1.48, 1.42, 1.35, 1.19)):
        x, y = 3.63 + i * 1.02, -0.81 - (i % 3) * 0.07
        angles = np.arange(6) * math.tau / 6 + 0.21 * (i % 2)
        base, rim, cap = [
            [(x + r * math.cos(a), y + r * math.sin(a), z) for a in angles]
            for r, z in ((0.55, -0.12), (0.78, height - 0.49), (0.45, height))
        ]
        for j in range(6):
            k = (j + 1) % 6
            side = "527148" if j < 4 else "43613e"
            top = "73905a" if j < 4 else "617e4e"
            m.face([base[j], base[k], rim[k], rim[j]], side)
            m.face([rim[j], rim[k], cap[k], cap[j]], top, shadow=True)
        m.face(cap, "83a167", shadow=True)
    # The low wall on the garden side separates the lawn and the rear court.
    # A wrought-iron panel runs between each pair of piers.
    for y in (0, -2.57, -5.14):
        m.block(-0.2, y - 0.2, -0.33, 0.4, 0.4, 1.94, "ece2cf", "d1c5ae", "948577")
        m.block(-0.23, y - 0.23, 1.6, 0.46, 0.46, 0.12, "826f60", "796958", "a09688")
    m.block(-0.12, -5.14, -0.26, 0.24, 5.14, 0.65, "dccfbd", SILL, "a19588")
    for start in (-5.14, -2.57):
        for i in range(1, 13):
            m.west(-0.03, start + 0.193 * i, 0.38, 0.046, 1.03, METAL)
        for z in (0.46, 1.21):
            m.west(-0.04, start, z, 2.57, 0.073, METAL)
    # The green and white poles at the corner of the square are visible
    # edge-on from the southwest. The eastern murals stay out of sight.
    for y in (0.89, 2.44):
        m.block(12.99, y - 0.14, 0.02, 0.28, 0.28, 0.40, METAL, METAL, SILL)
        for i in range(12):
            m.bar(
                (13.13, y, 0.42 + i * 0.54),
                (13.13, y, 0.96 + i * 0.54),
                0.071,
                "538765" if i % 2 else "fcf7e7",
            )
        m.block(13.02, y - 0.11, 6.90, 0.22, 0.22, 0.16, "bf9a57", "977840", "e2c47d")


@cache
def town_hall():
    # Southwest corner and roof heights are from the Kißlegg LoD2 survey.
    m = Model((-27.47, 172.8, 7.39), 0.0489)
    elevations(m)
    roof(m)
    bell(m)
    courtyard(m)
    return m
