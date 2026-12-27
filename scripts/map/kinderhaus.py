"""Kinderhaus Regenbogen. Recessed terraces, four clusters and the retained east wing."""

import math
from functools import cache
from itertools import pairwise

import numpy as np
from civic_models import Model
from kinderhaus_garden import equipment
from roof_observations import field_meshes

SEED = 2591214481
TIMBER, BATTEN = "ceb89d", "b19a82"
FRAME, GLASS = "a43128", "415b60"
BLUE, YELLOW = "52a6c2", "edc53e"


def glazing(m, x, y, length, accent, *, west=False):
    """Tall glazed doors with coloured reveals and timber fins above the lintel."""

    def panel(offset, a, z, width, height, colour):
        if west:
            m.west(x - offset, y + a, z, width, height, colour)
        else:
            m.south(x + a, y - offset, z, width, height, colour)

    panel(0.02, 0, 0, length, 2.71, FRAME)
    count = round(length / 1.65)
    width = length / count
    for i in range(count):
        u = i * width
        panel(0.04, u + 0.08, 0.14, width - 0.14, 2.43, GLASS)
        panel(0.06, u + 0.08, 1.11, width - 0.14, 1.46, "698387" if i % 3 else "58747b")
        panel(0.08, u + 0.13, 2.41, width - 0.22, 0.12, "91a6a7")
        if i % 3 == 2:
            panel(0.11, u - 0.08, 0.92, 0.13, 0.32, "dbd1bb")
    panel(0.09, 0, 2.69, length, 0.12, accent)
    panel(0.11, 0, 2.52, length, 0.17, "4c4140")
    panel(0.1, 0, 0, 0.26, 2.71, accent)


def roof(m, x, y, width, depth, z):
    """Pale perimeter gravel, planted centre and a thin folded metal edge."""
    right, back = x + width, y + depth
    m.top(x, y, right, back, z, "c4bdab", shadow=True)
    m.top(x + 0.99, y + 1.04, right - 1.03, back - 1.08, z + 0.04, "858659")
    m.top(x + 1.09, y + 1.15, right - 1.03, back - 1.08, z + 0.06, "969669")
    m.west(x - 0.03, y, z - 0.14, depth, 0.2, "f3e8d4")
    m.south(x, y - 0.04, z - 0.14, width, 0.2, "eee2cc")
    for a, b, c, d in (
        (x, y, x + 0.23, back),
        (right - 0.23, y, right, back),
        (x, y, right, y + 0.23),
        (x, back - 0.23, right, back),
    ):
        m.top(a, b, c, d, z + 0.08, "ece6d8")


def lantern(m, x, y, width, depth, z):
    m.top(x - 0.72, y - 0.67, x + width + 0.72, y + depth + 0.67, z + 0.09, "bfb7a2")
    m.block(x, y, z, width, depth, 0.95, "786f62", "a49d90", "f9f4e3")
    m.west(x - 0.02, y + 0.15, z + 0.23, depth - 0.3, 0.55, GLASS)
    m.south(x + 0.15, y - 0.02, z + 0.20, width - 0.3, 0.48, "5a7376")
    m.top(x + 0.15, y + 0.13, x + width - 0.15, y + depth - 0.13, z + 1, "ccdcdb")


def group(m, x, y, back, z, accent):
    """Each pair opens to a different garden, under a 1.5 m deep canopy."""
    south = y == 0
    wall = y + 1.5 if south else y
    m.west(x, y, -0.5, back - y, z + 0.5, TIMBER)
    for i in range(1, round((back - y) / 0.38)):
        m.west(x - 0.02, y + 0.38 * i, 0, 0.069, z - 0.14, BATTEN)
    m.west(x - 0.04, y, 2.78, back - y, 0.054, "e6dac7")
    glazing(m, x, y + 5.3, 7.4, FRAME, west=True)
    m.south(x, wall, -0.5, 16.9, z + 0.5, "c5ae96")
    if south:
        m.south(x, 0, 2.78, 16.9, z - 2.78, TIMBER)
        for edge in (x, x + 16.4):
            m.block(edge, 0, -0.22, 0.5, 1.53, 3.01, accent, TIMBER, TIMBER)
        for i in range(1, 51):
            m.south(x + 0.33 * i, -0.02, 2.81, 0.07, 0.55, BATTEN)
        m.top(x, -0.53, x + 16.9, 1.5, 0.04, "b0a594", shadow=True)
        m.south(x, -0.53, -0.26, 16.9, 0.31, "948772")
        for i in range(1, 12):
            m.top(x + i * 1.41, -0.52, x + i * 1.41 + 0.05, 1.5, 0.05, "958d80")
        if accent == YELLOW:
            for step in (0, 1):
                front = -0.9 - step * 0.38
                m.block(
                    x + 2.8,
                    front,
                    -0.52,
                    4.65,
                    0.39,
                    0.44 - step * 0.14,
                    "877c69",
                    "a49a85",
                    "d2ccbb",
                )
        glazing(m, x + 0.5, wall, 8.44, accent)
        glazing(m, x + 11.46, wall, 4.94, FRAME)
        m.south(x + 9.18, wall - 0.05, 0.05, 2.05, 2.64, accent)
        # Paper rainbow in a low pane, visible from the children's side.
        for i, tone in enumerate(("f25031", "f9bd33", "6abe7b", "5faadb")):
            r = 0.73 - i * 0.135
            arc = [
                (x + 3.04 + r * math.cos(a), wall - 0.12, 0.51 + r * math.sin(a))
                for a in np.linspace(0, math.pi, 10)
            ]
            for a, b in pairwise(arc):
                m.bar(a, b, 0.07, tone)
    else:
        glazing(m, x + 0.4, wall, 7.4, accent)
    roof(m, x, y, 16.9, back - y, z)
    mid = x + 8.44
    m.top(mid - 0.47, y + 0.68, mid + 0.47, back - 0.67, z + 0.07, "c6beae")
    lantern(m, mid - 1.58, y + (8 if south else back - y - 14.45), 3.16, 5.75, z)
    # Two short roof vents on a shared flashing.
    m.top(mid - 4.33, y + 7.62, mid - 2.65, y + 8.62, z + 0.10, "b7b1a3")
    for edge in (mid - 4.2, mid - 3.48):
        m.block(edge, y + 7.75, z + 0.1, 0.52, 0.52, 0.41, "786f65", "6e6f67", "e4e0ce")


@cache
def kinderhaus():
    # Coordinates on the southwest corner of the first southern cluster.
    # LoD2 face vertices snap to this 3.2 degree grid within 15 cm.
    m = Model((298.10, 366.63, 10.4), 0.0558)
    for x, y, back, z, accent in (
        (-8.18, 17.9, 39, 3.51, "75ae71"),
        (0, 0, 17.9, 3.46, BLUE),
        (16.4, 17.9, 43.6, 3.48, "d88c50"),
        (24.6, 0, 17.9, 3.46, YELLOW),
    ):
        group(m, x, y, back, z, accent)
    for x, right, back in [(8.72, 16.4, 21), (33.3, 40.94, 24.9)]:
        m.top(x, 17.9, right, back, 3.47, "c4bcaa", shadow=True)
        glazing(m, x, 17.9, right - x, FRAME)
        m.south(x, 17.9, 2.78, right - x, 0.69, TIMBER)
        m.top(x, 18.16, right, back - 0.26, 3.52, "a9a27e")

    # Retained east block. The entrance faces away from the atlas camera.
    m.west(40.91, 24.9, -0.4, 18.7, 4.13, TIMBER)
    m.south(41.47, 12.57, -0.52, 25.4, 4.26, TIMBER)
    for i in range(65):
        m.south(41.69 + i * 0.38, 12.55, 0, 0.065, 3.59, BATTEN)
    m.south(41.47, 12.53, 2.79, 25.4, 0.064, "e6dac7")
    glazing(m, 41.72, 12.57, 14.09, FRAME)
    glazing(m, 40.91, 28.1, 9.43, FRAME, west=True)
    roof(m, 40.91, 12.57, 25.96, 31.03, 3.77)
    # LoD2 projects the southeast roof about 1.3 m beyond the long wall.
    # Model the lip as a shallow canopy, leaving the timber line continuous.
    m.block(58.98, 11.31, 3.57, 7.95, 1.31, 0.26, "b9ac96", "ded5c0", "bdb7aa")
    m.top(58.98, 11.31, 66.93, 11.52, 3.87, "ece6d8")
    m.top(58.98, 11.52, 59.17, 12.57, 3.87, "ece6d8")
    m.top(66.74, 11.52, 66.93, 12.57, 3.87, "ece6d8")
    for i in range(4):
        lantern(m, 49.35, 18.47 + i * 4.15, 7.43, 2.74, 3.77)
    for x, y in ((60.0, 22.15), (59.6, 28.9), (62.84, 30.65)):
        m.block(x, y, 3.8, 0.68, 0.64, 0.3, "847c74", "9a9686", "e4dece")

    # The array wraps the four light wells. Split it at the cross paths.
    for corners, indices, tint, lift in field_meshes(
        [
            ("dark", 43.18, 35.17, 61.6, 35.17, 61.6, 40.51),
            ("dark", 43.18, 25.1, 48.32, 25.1, 48.32, 34.67),
            ("dark", 43.18, 15.0, 48.32, 15.0, 48.32, 24.57),
        ]
    ):
        local = np.column_stack((corners, np.full(len(corners), 3.86 + lift)))
        m.faces.append((local @ m.axes + m.origin, indices, tint, 0, 0, 0))
    garden = equipment()
    m.faces.extend(garden.faces)
    m.roofs.extend(garden.roofs)
    return m
