"""The primary school's courtyard, registered to the DOP20 and LoD2 survey."""

import itertools
import json
import math
import struct
from dataclasses import dataclass

import numpy as np
from figures import figure, save_figure_sheet
from landscape import (
    PALETTE,
    GroundWindow,
    buildings,
    draw_buildings,
    shade_ground,
    triangulate,
)
from lossless_webp import save_lossless_webp
from PIL import Image
from pose_stream import write_poses
from raster import WIDTH, draw_face, ground, project
from region_sources import inverse
from scene_tiles import save_tile
from shapely import MultiPoint, Polygon, contains_xy, union_all
from sources import CACHE, ROOT
from walkers import MATERIALS, WARDROBES
from world_time import WORLD_LOOP_SECONDS

DENSITY, CELL, AX, AY = 6, 66, 32, 49
PAINT = (*MATERIALS, "de714d", "4097ac", "e4b741", "926eae", "549572")
# Coordinates in metres relative to the mast, with y along the long wing's
# perpendicular. Survey origin is 566000 E, 5293000 N (EPSG:25832).
MAST = np.array([374.6, 114.9])
ROT = math.atan2(0.034, 1)
EAST = np.array([math.cos(ROT), math.sin(ROT)])
NORTH = np.array([-EAST[1], EAST[0]])
SCHOOL_ID = 4166169783
BOUNDS = (2944, 740, 3224, 952)
NET_LEVELS = (
    (3.38, 0.22),
    (2.65, 1.06),
    (2.13, 1.92),
    (1.66, 2.80),
    (1.21, 3.65),
    (0.76, 4.48),
    (0.18, 5.83),
)
NET_SIDES = 14


CANOPY_EDGES = [
    ((351.89, 101.40), (355.88, 101.54)),
    ((351.74, 107.90), (356.20, 108.05)),
    ((353.34, 121.23), (358.75, 121.41)),
    ((353.22, 124.38), (358.62, 124.56)),
    ((352.16, 132.54), (356.44, 132.69)),
    ((351.65, 140.94), (354.50, 141.04)),
]


def world(x, y):
    return MAST + EAST * x + NORTH * y


def courtyard_wing(model):
    """Set back the upper floors above the one-storey roof seen in DOP20/nDOM1."""
    seed, faces, base, top = model
    west = np.array([345.550, 124.040])
    east = np.array([350.940, 124.230])
    # The low roof continues north to the short tall return near N 138.
    setback = np.array([-0.46, 13.65])
    corrected = []
    roof_z = None
    changed = 0
    for kind, rings in faces:
        p = rings[0]
        on_west = np.linalg.norm(p[:, :2] - west, axis=1) < 0.01
        on_east = np.linalg.norm(p[:, :2] - east, axis=1) < 0.01
        if not on_east.any():
            corrected.append((kind, rings))
            continue
        changed += 1
        moved = p.copy()
        moved[on_west | on_east, :2] += setback
        if kind == 2:
            roof_z = p[on_west][0, 2]
            # Keep the southern wing attached along the long western edge.
            moved = np.insert(moved, np.flatnonzero(on_west)[0], p[on_west][0], axis=0)
        corrected.append((kind, [moved, *rings[1:]]))
    if changed != 3 or roof_z is None:
        raise ValueError(
            "Check the upper courtyard setback against the new LoD2 edition"
        )
    return_wall = np.array(
        [
            (*west, roof_z),
            (*west, base),
            (*(west + setback), base),
            (*(west + setback), roof_z),
        ]
    )
    corrected.append((1, [return_wall]))
    return seed, corrected, base, top


class Schoolyard:
    def __init__(self, height, bounds=BOUNDS, density=DENSITY):
        self.bounds = bounds
        self.density = density
        self.height = height
        l, t, r, b = self.bounds
        self.depth = np.full(
            ((b - t) * self.density, (r - l) * self.density), -100, np.float32
        )
        self.rgb = np.zeros((*self.depth.shape, 3), np.uint8)

    def mesh(self, points, indices, tint):
        draw_face(
            self.rgb,
            self.depth,
            points,
            indices,
            np.array(tuple(bytes.fromhex(tint)), float),
            offset=self.bounds[:2],
            density=self.density,
        )

    def face(self, vertices, tint):
        points = []
        for x, y, z in vertices:
            e, n = world(x, y)
            points.append((e, n, ground(self.height, e, n) + z))
        self.mesh(
            np.array(points), [[0, i, i + 1] for i in range(1, len(points) - 1)], tint
        )

    def rectangle(self, x, y, w, h, z, tint):
        self.face([(x, y, z), (x + w, y, z), (x + w, y + h, z), (x, y + h, z)], tint)

    def tube(self, a, b, radius, tint):
        # Four faces are enough for a shaded cable at atlas scale.
        a, b = np.array(a), np.array(b)
        axis = b - a
        axis /= np.linalg.norm(axis)
        seed = (0, 0, 1) if abs(axis[2]) < 0.9 else (0, 1, 0)
        side = np.cross(axis, seed)
        side *= radius / np.linalg.norm(side)
        up = np.cross(axis, side)
        ring = [side, up, -side, -up]
        for i, v in enumerate(ring):
            w = ring[i - 1]
            self.face([a + v, b + v, b + w, a + w], tint)

    def school(self, updated):
        draw_buildings(
            self.rgb,
            self.depth,
            [updated],
            offset=self.bounds[:2],
            density=self.density,
        )
        faces = updated[1]
        for kind, rings in faces:
            if kind == 2:
                p, indices, _ = triangulate(rings)
                self.mesh(p, indices, "a5a395")

        # Narrow gaps between panel rows reveal the flat roof. Each array
        # follows the surveyed wing instead of extending across its setbacks.
        def quad(origin, across, forward, x, y, w, h, tint):
            self.mesh(
                np.array(
                    [
                        origin + across * a + forward * b
                        for a, b in [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
                    ]
                ),
                [[0, 1, 2], [0, 2, 3]],
                tint,
            )

        across, forward = np.r_[EAST, 0], np.r_[NORTH, 0]
        for origin, cols, rows in [
            ((358.8, 142.3, 20.80), 25, 6),
            ((334.8, 110.5, 23.91), 6, 24),
        ]:
            for j in range(rows):
                for i in range(cols):
                    quad(
                        origin,
                        across,
                        forward,
                        i * 1.72,
                        j * 1.60,
                        1.65,
                        1.37,
                        ("647c89", "687e89", "708591")[(i + 2 * j) % 3],
                    )
        # Cream panels, white reveals and horizontal banks of classroom windows.
        origin = np.array([358.12, 141.20, 9.50])
        up = np.array([0, 0, 1])
        quad(origin, across, up, 0, 0, 45.9, 11.30, "e6ce9f")
        for floor in range(3):
            y = 0.82 + floor * 3.48
            for i in range(20):
                x = 0.42 + i * 2.27
                quad(origin, across, up, x, y, 1.95, 1.98, "f3e7d0")
                quad(origin, across, up, x + 0.10, y + 0.14, 1.74, 1.70, "536874")
                quad(origin, across, up, x + 0.88, y + 0.14, 0.08, 1.70, "c4c9ba")
                blind = (i * 3 + floor * 7) % 13
                if blind < 4:
                    quad(origin, across, up, x + 0.10, y + 1.24, 1.74, 0.60, "c1b399")
                else:
                    quad(origin, across, up, x + 0.10, y + 1.45, 1.74, 0.34, "758791")
            quad(origin, across, up, 0, y + 2.01, 45.9, 0.16, "b8ac90")

        self.kindernest_entrance()

    def kindernest_entrance(self):
        # Local EPSG:25832 metres. DOP20 separates the short enclosed extension
        # from the longer open canopy. nDOM1 measures both roofs at 3.3–3.7 m.
        def face(vertices, tint):
            self.mesh(np.asarray(vertices), [[0, 1, 2], [0, 2, 3]], tint)

        def slab(corners, top, thickness, roof, fascia, edges=(0, 1, 2, 3)):
            for edge in edges:
                a, b = corners[edge], corners[(edge + 1) % 4]
                face(
                    [
                        (*a, top - thickness),
                        (*b, top - thickness),
                        (*b, top),
                        (*a, top),
                    ],
                    fascia,
                )
            face([(*p, top) for p in corners], roof)

        # The photographed red glazing faces east into the yard. The near
        # (south) return closes the building under its own flat roof.
        annex = [(345.48, 119.72), (351.15, 119.91), (350.51, 138.15), (344.85, 137.96)]
        floor = ground(self.height, 348, 129)
        roof_z = floor + 3.46
        for i, (a, b) in enumerate(zip(annex, annex[1:] + annex[:1], strict=True)):
            face(
                [(*a, floor - 0.2), (*b, floor - 0.2), (*b, roof_z), (*a, roof_z)],
                "ae674e" if i == 1 else "cfbe9f",
            )
        for y in np.arange(120.65, 137.0, 2.4):
            x = 351.15 - (y - 119.91) * 0.035 + 0.035
            face(
                [
                    (x, y, floor + 0.48),
                    (x - 0.065, y + 1.86, floor + 0.48),
                    (x - 0.065, y + 1.86, floor + 2.55),
                    (x, y, floor + 2.55),
                ],
                "617479",
            )
        slab(annex, roof_z + 0.12, 0.20, "98968b", "dad4c3")

        # Each pair marks the west and east drip edges at one cross-section.
        # A short connector joins the passage to the annex. The covered
        # walkway continues south past the enclosed building.
        canopy_z = floor + 3.71
        for i, ((w0, e0), (w1, e1)) in enumerate(itertools.pairwise(CANOPY_EDGES)):
            slab(
                [w0, e0, e1, w1],
                canopy_z,
                0.19,
                "909279",
                "d4d1c0",
                [1, 3]
                + ([0] if i == 0 else [])
                + ([2] if i == len(CANOPY_EDGES) - 2 else []),
            )
            for a, b in [(w0, w1), (e0, e1)]:
                dx = 0.11 if a == w0 else -0.11
                face(
                    [
                        (*a, canopy_z + 0.014),
                        (*b, canopy_z + 0.014),
                        (b[0] + dx, b[1], canopy_z + 0.014),
                        (a[0] + dx, a[1], canopy_z + 0.014),
                    ],
                    "dfddce",
                )
        slab(
            [(351.0, 121.15), CANOPY_EDGES[2][0], CANOPY_EDGES[3][0], (350.9, 124.30)],
            canopy_z,
            0.19,
            "959489",
            "d4d1c0",
        )
        for w, e in CANOPY_EDGES[:-1]:
            for x, y in [(w[0] + 0.19, w[1] + 0.18), (e[0] - 0.19, e[1] + 0.18)]:
                z = ground(self.height, x, y)
                face(
                    [
                        (x - 0.09, y, z),
                        (x + 0.09, y, z),
                        (x + 0.09, y, canopy_z - 0.16),
                        (x - 0.09, y, canopy_z - 0.16),
                    ],
                    "999d96",
                )
                face(
                    [
                        (x - 0.09, y, z),
                        (x - 0.09, y + 0.16, z),
                        (x - 0.09, y + 0.16, canopy_z - 0.16),
                        (x - 0.09, y, canopy_z - 0.16),
                    ],
                    "d5d4c7",
                )

    def courtyard(self, school):
        # Paving perimeter and the inset rectangular fall surface follow the orthophoto.
        # Invert the camera against the terrain for each paving sample. Large
        # planar polygons can bridge hollows and cover an inset surface.
        x0, y0 = self.bounds[:2]
        row, col = np.ogrid[: self.depth.shape[0], : self.depth.shape[1]]
        u, v = x0 + (col + 0.5) / self.density, y0 + (row + 0.5) / self.density
        elevation = ground(self.height, *MAST)
        for _ in range(4):
            e, n = inverse(u, v, elevation)
            fx, fy = e + 999.5, n + 999.5
            i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
            dx, dy = fx - i, fy - j
            elevation = (
                (1 - dy) * ((1 - dx) * self.height[j, i] + dx * self.height[j, i + 1])
                + dy
                * ((1 - dx) * self.height[j + 1, i] + dx * self.height[j + 1, i + 1])
            ) + 0.035
        e, n = e - MAST[0], n - MAST[1]
        x, y = e * EAST[0] + n * EAST[1], e * NORTH[0] + n * NORTH[1]
        perimeter = Polygon(
            [
                (-22, -13),
                (12, -13),
                (18, -3),
                (18, 21),
                (11, 24),
                (-23, 24),
            ]
        )
        mask = contains_xy(perimeter, x, y) & (elevation >= self.depth)
        joints = (y % 0.38 < 0.032) | (
            (x + np.floor(y / 0.38) % 2 * 0.32) % 0.64 < 0.032
        )
        sand = (x > -6.3) & (x < 6.1) & (y > -6.8) & (y < 16.75)

        def paint(area, colour):
            self.rgb[area & mask] = tuple(bytes.fromhex(colour))

        paint(mask, "c4c0af")
        paint(joints, "b9b5a6")
        # The canopy shades the paving along the open passage. Use the same
        # light direction as the town's projected building shadows.
        west, east = zip(*CANOPY_EDGES, strict=True)
        shade = contains_xy(
            Polygon([*west, *east[::-1]]), e + MAST[0] - 1.9, n + MAST[1] - 1.2
        )
        paint(shade, "aaa899")
        paint(shade & joints, "a19f90")
        paint(sand, "d7a353")
        for cx, cy, outer, inner in [
            (-1.6, 13.3, "c87e4c", "acb888"),
            (2.2, 8.6, "859c75", "cf8156"),
        ]:
            circle = ((x - cx) / 1.94) ** 2 + ((y - cy) / 1.58) ** 2
            paint(circle < 1, outer)
            paint(circle < 0.23, inner)
        # Cast each roof triangle onto the paving using the town light vector.
        # Triangles preserve the concave outline in the corner of the school.
        shadows = []
        for kind, rings in school[1]:
            if kind != 2:
                continue
            vertices, triangles, _ = triangulate(rings)
            for tri in triangles:
                p = vertices[tri]
                shifted = p[:, :2] + (p[:, 2:3] - school[2]) * [0.55, 0.35]
                shadows.append(MultiPoint(np.vstack([p[:, :2], shifted])).convex_hull)
        in_shadow = mask & contains_xy(union_all(shadows), e + MAST[0], n + MAST[1])
        self.rgb[in_shadow] = (self.rgb[in_shadow] * 0.76).astype(np.uint8)
        self.depth[mask] = elevation[mask]
        for x, y in [(-8.1, -2), (-8.1, 10), (7.2, 6), (7.2, 13)]:
            for end in (-1.25, 1.25):
                self.rectangle(x - 0.21, y + end - 0.12, 0.42, 0.24, 0.25, "615d53")
                self.tube((x, y + end, 0.08), (x, y + end, 0.49), 0.13, "666257")
            for i in range(3):
                self.rectangle(x - 0.28 + 0.21 * i, y - 1.6, 0.18, 3.2, 0.51, "926e4c")
        for i, (x, y) in enumerate(
            [
                (-7.3, -7.4),
                (-7.3, -1.7),
                (-7.3, 4.2),
                (-7.3, 11.3),
                (-7.3, 17.4),
                (-1, 17.6),
            ]
        ):
            self.face(
                [
                    (x + 1.25 + 1.46 * math.cos(a), y + 0.65 + 1.0 * math.sin(a), 0.065)
                    for a in np.arange(16) * math.tau / 16
                ],
                "aca896",
            )
            self.rectangle(x - 0.8, y - 0.8, 1.6, 1.6, 0.10, "958b75")
            self.tube((x, y, 0.1), (x, y, 2.4), 0.10, "846c51")
            rings = []
            for radius, z in [
                (0.14, 1.7),
                (1.05, 2.15),
                (1.13, 3.03),
                (0.64, 3.62),
                (0.12, 3.86),
            ]:
                rings.append(
                    [
                        (x + radius * math.cos(a + i), y + radius * math.sin(a + i), z)
                        for a in np.arange(7) * math.tau / 7
                    ]
                )
            for lower, upper in itertools.pairwise(rings):
                for k in range(7):
                    self.face(
                        [lower[k - 1], lower[k], upper[k], upper[k - 1]],
                        ("9b6145", "b2734a", "a86646", "be8054")[(k + i) % 4],
                    )

    def net(self):
        def at(r, a, z):
            return (r * math.cos(a), r * math.sin(a), z)

        # Rings cast oblique, widening shadows onto the ochre safety surface.
        sides = NET_SIDES
        for r, z in NET_LEVELS[:-1]:
            for k in range(sides):
                a, b = math.tau * k / sides, math.tau * (k + 1) / sides
                self.face(
                    [
                        (
                            rad * math.cos(t) + 0.55 * z,
                            rad * math.sin(t) + 0.35 * z,
                            0.07,
                        )
                        for rad, t in [
                            (r - 0.04, a),
                            (r - 0.04, b),
                            (r + 0.04, b),
                            (r + 0.04, a),
                        ]
                    ],
                    "ae894c",
                )
        self.tube((0.0, 0.0, 0.09), (0.0, 0.0, 6.05), 0.13, "8b9082")
        self.tube((0.0, 0.0, 5.96), (0.0, 0.0, 6.17), 0.16, "c46b47")
        for row, (r, z) in enumerate(NET_LEVELS):
            for k in range(sides):
                a = math.tau * (k + 0.5 * (row % 2)) / sides
                self.tube(at(r, a, z), at(r, a + math.tau / sides, z), 0.053, "426a64")
                if row + 1 < len(NET_LEVELS):
                    rr, zz = NET_LEVELS[row + 1]
                    for sign in (-1, 1):
                        self.tube(
                            at(r, a, z),
                            at(rr, a + sign * math.pi / sides, zz),
                            0.037,
                            "815854",
                        )
            if 0 < row < 6:
                radius = min(1.05, r - 0.06)
                for k in range(18):
                    a, b = math.tau * k / 18, math.tau * (k + 1) / 18
                    self.tube(at(radius, a, z), at(radius, b, z), 0.072, "405d59")
                    if k % 3 == 0:
                        self.tube(at(0.13, a, z), at(radius, a, z), 0.042, "536461")


def climb_anchor(row, side):
    # Face the middle of one straight rope. The next ring has a vertex ahead.
    radius, level = NET_LEVELS[row]
    angle = math.tau * (side + 0.5 * (1 - row % 2)) / NET_SIDES
    r = radius * math.cos(math.pi / NET_SIDES) + 0.08
    return (
        "climb",
        r * math.cos(angle),
        r * math.sin(angle),
        level - 0.08,
        angle + math.pi,
    )


def hop_height(phase, period):
    # Four tenths in the air with a short bend before takeoff and after landing.
    t = (phase - 0.5) * period
    if abs(t) < 0.2:
        return 4.905 * (0.2**2 - t**2)
    return -0.13 * math.sin(math.pi * min(1, (abs(t) - 0.2) / 0.32))


@dataclass(frozen=True)
class Salute:
    look: float
    reach: float
    swing: float


def overflight(route):
    """Once per flight. The shadow sweeps from the teacher to hop-5 at 681.77 s."""
    # Whole beats start and end at rest. Let the teacher notice the plane
    # first, then the clapping child, then the two children on the targets.
    # Each row: nearest rest, beats, sample intervals, raise, lower.
    actions = {
        "teacher-9": (679.1, 2, 36, 2, 23),
        "play-8": (679.5, 1, 28, 1, 22),
        "hop-6": (679.8, 1, 24, 8, 18),
        "hop-5": (679.6, 2, 40, 8, 31),
    }
    key = route["id"]
    if key not in actions:
        return None
    near, beats, steps, rise, fall = actions[key]
    period = WORLD_LOOP_SECONDS / round(WORLD_LOOP_SECONDS / route["period"])
    phase = route["phase"]
    start = (round(near / period + phase) - phase) * period
    duration = period * beats

    def ease(t):
        u = min(1, max(0, t))
        return u * u * (3 - 2 * u)

    def pose(j):
        reach = ease(min(j - rise, fall + 5 - j) / 5)
        look = ease(min(j - max(0, rise - 2), min(steps, fall + 7) - j) / 5)
        swing, beat = 0, 0
        if key == "hop-6":
            # The orange coat does a star jump under the leading wing.
            seconds = (j - 18) * duration / steps
            beat = hop_height(0.5 + seconds / period, period)
        elif key != "teacher-9":
            # A broad wave, then a smaller answering one on the other side.
            cadence = 8 if key == "play-8" else 10
            swing = math.sin(math.tau * (j - rise - 5) / cadence)
        return beat, Salute(look, reach, swing)

    return start, duration, [pose(j) for j in range(steps + 1)]


def pupil(role, index, heading, beat, scale=1, salute=None):
    pixels, depth, oval = figure(
        heading,
        CELL * scale,
        DENSITY * scale,
        AX * scale,
        AY * scale,
        PAINT,
        shadow=role != "climb",
    )
    coat, pants, skin, hair = WARDROBES[index % len(WARDROBES)]
    adult = role == "teacher"
    unit = 1.0 if adult else 0.79
    climbing = role == "climb"
    hopping = role == "hop"
    # The ray-cast shadow stays on the ground during a jump.
    lift = max(0, beat) / unit if hopping else 0
    bend = max(0, -beat) / unit if hopping else 0
    if climbing:
        bend = 0.06 + 0.07 * (1 - beat)
    lean = 0.34 if climbing else 0.6 * bend
    up = lift - bend
    if not adult:
        coat = PAINT[len(MATERIALS) + index % 5]

    def shape(p, radius, colour):
        oval(np.array(p) * unit, np.array(radius) * unit, colour)

    def limb(a, b, r, colour):
        for fraction in np.linspace(0, 1, 5):
            shape(
                np.array(a) * (1 - fraction) + np.array(b) * fraction, (r, r, r), colour
            )

    def raised(shoulder, elbow, hand, sign):
        # Point forwards or wave to the side. Two articulated arm segments
        # keep the hands outside the head silhouette, even mid-swing.
        amount = salute.reach
        direction = 0.21 if adult else (1.74 if sign > 0 else 1.37)
        upper = -1.31 + (1.84 if adult else 2.0) * amount
        fore = -0.61 + (1.52 if adult else 1.70 if index == 5 else 2.03) * amount
        fore += 0.53 * salute.swing * amount

        def segment(angle, length):
            horizontal = length * math.cos(angle)
            return np.array(
                [
                    horizontal * math.cos(direction),
                    sign * horizontal * math.sin(direction),
                    length * math.sin(angle),
                ]
            )

        arm = shoulder + segment(upper, 0.32)
        palm = arm + segment(fore, 0.36)
        e = elbow + (arm - elbow) * amount
        h = hand + (palm - hand) * amount
        if amount > 0.5:
            shape(h, (0.09, 0.094, 0.12), skin)
            if adult:
                limb(h, h + segment(fore, 0.14), 0.041, skin)
        return e, h

    for sign in (-1, 1):
        reach = sign * beat
        foot = (0.10 if climbing else 0.04, sign * 0.14, 0.11 + lift)
        hip = (0.32 * lean, sign * 0.14, 0.91 + up)
        knee = (0.10 + bend + 0.5 * lift, sign * 0.16, (foot[2] + hip[2]) / 2)
        limb(hip, knee, 0.125, pants)
        limb(knee, foot, 0.105, pants)
        shape(foot, (0.16, 0.11, 0.09), "443e38")
        shoulder = (lean, sign * 0.23, 1.36 + up)
        if climbing:
            # Slide one grip at a time along the adjoining upper edges.
            r, z = NET_LEVELS[index + 1]
            rr, zz = NET_LEVELS[index + 2]
            across = 0.19 + 0.16 * max(reach, 0)
            forward = r * math.cos(math.pi / NET_SIDES) + 0.08 - rr
            hand = (
                forward / unit + across * math.tan(math.pi / NET_SIDES),
                sign * across,
                (zz - z + 0.08) / unit,
            )
        elif adult:
            hand = (0.12, sign * 0.31, 0.94)
        elif hopping:
            hand = (0.26 - bend, sign * (0.38 + lift), 1.06 + up + 2.6 * lift)
        else:
            hand = (0.35, sign * (0.075 + 0.26 * beat**2), 1.32 + 0.08 * beat)
        elbow = (
            (shoulder[0] + hand[0]) / 2,
            sign * max(0.34, abs(hand[1])),
            (shoulder[2] + hand[2]) * 0.5 - 0.13,
        )
        if salute and salute.reach and (sign == 1 or index == 5):
            elbow, hand = raised(shoulder, elbow, hand, sign)
        limb(shoulder, elbow, 0.103, coat)
        limb(elbow, hand, 0.084, skin)
    shape((0.70 * lean, 0, 1.14 + up), (0.235, 0.30, 0.39), coat)
    look = salute.look if salute else 0
    shape((lean + 0.035, 0, 1.65 + up + 0.035 * look), (0.197, 0.202, 0.234), skin)
    shape(
        (lean - 0.025 - 0.105 * look, 0, 1.765 + up - 0.067 * look),
        (0.202, 0.208, 0.148),
        hair,
    )
    return pixels, depth


def courtyard_image(height, scene, model, corrected, bounds, density):
    yard = Schoolyard(height, bounds, density)
    yard.school(corrected)
    yard.courtyard(corrected)
    yard.net()
    l, t, r, b = bounds
    scene_density = scene.shape[1] / WIDTH

    def samples(origin, count):
        return ((origin + (np.arange(count) + 0.5) / density) * scene_density).astype(
            int
        )

    background = scene[
        np.ix_(samples(t, yard.depth.shape[0]), samples(l, yard.depth.shape[1]))
    ]
    # Replacing a roof also uncovers scenery. Match the original school's
    # z samples on the cached town grid, so other foreground buildings survive.
    old_depth = np.full(
        (round((b - t) * scene_density), round((r - l) * scene_density)),
        -100,
        np.float32,
    )
    draw_buildings(
        np.zeros((*old_depth.shape, 3), np.uint8),
        old_depth,
        [model],
        offset=(l, t),
        density=scene_density,
    )
    old = old_depth[
        np.ix_(samples(0, yard.depth.shape[0]), samples(0, yard.depth.shape[1]))
    ]
    replaced = (old > -99) & (np.abs(old - background) < 0.01)
    y, x = np.ogrid[: yard.depth.shape[0], : yard.depth.shape[1]]
    east, north = inverse(l + (x + 0.5) / density, t + (y + 0.5) / density, background)
    # Restore exposed lawn and the shadow formerly cast by the removed bay.
    # Shade it with the same terrain, light and roof projection as the town.
    window = GroundWindow(324, 81, 418, 171, resolution=8)
    lawn = Image.new(
        "RGB", window.point(window.east, window.south), PALETTE["residential"]
    )
    lawn_rgb, lawn_z = shade_ground(
        lawn, height, [corrected], [], density, bounds=bounds, window=window
    )
    bay = np.array(
        [(345.55, 124.04), (350.94, 124.23), (350.48, 137.88), (345.09, 137.69)]
    )
    displaced = bay + (model[3] - model[2]) * np.array([0.55, 0.35])
    former_shadow = MultiPoint(np.vstack((bay, displaced))).convex_hull.buffer(1.2)
    terrain = np.abs(lawn_z - background) < 0.10
    bare = (yard.depth < -99) & (
        replaced | (terrain & contains_xy(former_shadow, east, north))
    )
    background[replaced] = -100
    yard.rgb[bare], yard.depth[bare] = lawn_rgb[bare], lawn_z[bare]
    mask = (yard.depth > -99) & (yard.depth + 0.10 >= background)
    image = Image.fromarray(np.dstack((yard.rgb, mask.astype(np.uint8) * 255)))
    return image, np.maximum(yard.depth, background)


def bake_schoolyard(height, scene, models, out):
    model = next(m for m in models if m[0] == SCHOOL_ID)
    corrected = courtyard_wing(model)
    image, visible_depth = courtyard_image(
        height, scene, model, corrected, BOUNDS, DENSITY
    )
    save_lossless_webp(image, out / "schoolyard-decor.webp")
    l, t, r, b = BOUNDS
    # Limit temporary survey arrays and mobile textures to one 48-native-pixel block.
    tiles = []
    for y in range(t, b, 48):
        for x in range(l, r, 48):
            bounds = (x, y, min(r, x + 48), min(b, y + 48))
            tile, _ = courtyard_image(height, scene, model, corrected, bounds, 18)
            saved = save_tile(tile, out / "schoolyard-close", x, y, 18)
            if saved:
                tiles.append(saved)

    # Climbers face the mast on distinct sides of the net, resting their
    # feet on a ring between reaches. The children on the painted circles hop.
    actors = [climb_anchor(i, side) for i, side in enumerate((-6, -3, 0, 4), 1)]
    actors += [
        ("hop", -1.6, 13.3, 0, 0.4),
        ("hop", 2.2, 8.6, 0, -2.8),
        ("play", -3.3, 6.6, 0, 0.35),
        ("play", 0.6, 14.4, 0, -2.68),
        ("teacher", 8.6, 1.5, 0, 2.8),
        ("teacher", -9.8, 7.8, 0, -0.3),
        ("teacher", -10.8, 8.4, 0, -0.5),
    ]
    frames, routes, poses = [], [], bytearray()
    groups = []
    scale = 4
    for i, (role, x, y, lift, yaw) in enumerate(actors):
        count = 1 if role == "teacher" else 20
        routes.append(
            {
                "id": f"{role}-{i + 1}",
                "offset": len(poses) // 6,
                "length": count,
                "period": round((4.8 if role == "climb" else 2.1) + 0.19 * (i % 4), 2),
                "phase": round((i * 0.31) % 1, 2),
            }
        )
        e, n = world(x, y)
        z = ground(height, e, n) + (lift if role == "climb" else 0.04)
        px, py = (round(v * 4) for v in project(e, n, z))
        row = round((py / 4 - t) * DENSITY) - AY
        col = round((px / 4 - l) * DENSITY) - AX
        foreground = visible_depth[row : row + CELL, col : col + CELL]
        rows = (
            (py / 4 - t) * DENSITY + (np.arange(CELL * scale) + 0.5) / scale - AY
        ).astype(int)
        cols = (
            (px / 4 - l) * DENSITY + (np.arange(CELL * scale) + 0.5) / scale - AX
        ).astype(int)
        close = visible_depth[np.ix_(rows, cols)]
        # A returning hop or reach often revisits the very same pose.
        # Pair the two densities so a fine detail never disappears just
        # because two silhouettes look identical in the preview.
        first_frame = len(frames)
        unique = {}
        for j in range(count):
            beat = math.sin(math.tau * j / count)
            if role == "hop":
                beat = hop_height(j / count, routes[-1]["period"])
            pixels, depth = pupil(role, i, ROT + yaw, beat)
            sprite = np.where(z + depth + 0.04 >= foreground, pixels, 0).astype(
                np.uint8
            )
            if np.count_nonzero(sprite > 1) < np.count_nonzero(pixels > 1) * 0.52:
                raise ValueError(f"{role} {i + 1} is hidden in the courtyard")
            high_pixels, high_z = pupil(role, i, ROT + yaw, beat, scale)
            high = np.where(z + high_z + 0.04 >= close, high_pixels, 0).astype(np.uint8)
            pair = sprite.tobytes(), high.tobytes()
            frame = unique.setdefault(pair, first_frame + len(unique))
            poses.extend(struct.pack("<hhH", px, py, frame))
        frames.extend(preview for preview, _ in unique)
        file = f"schoolyard-close/actor-{i}.rgba.webp"
        picture = save_figure_sheet(
            [detail for _, detail in unique], out / file, CELL * scale, 4, PAINT
        )
        flyby = overflight(routes[-1])
        if flyby:
            start, duration, motions = flyby
            gestures = {}
            sequence = []
            for beat, salute in motions:
                body, depth = pupil(role, i, ROT + yaw, beat, scale, salute)
                clipped = np.where(z + depth + 0.04 >= close, body, 0)
                if np.count_nonzero(clipped > 1) < np.count_nonzero(body > 1) * 0.95:
                    raise ValueError(f"{role} {i + 1} cannot see the plane")
                sequence.append(gestures.setdefault(clipped.tobytes(), len(gestures)))
            path = f"schoolyard-close/flyby-{i}.rgba.webp"
            routes[-1]["flyby"] = {
                "start": start,
                "duration": duration,
                "poses": sequence,
                "art": path,
                "frame": save_figure_sheet(gestures, out / path, CELL * scale, 4, PAINT),
            }
        groups.append(
            {
                "first": i,
                "count": 1,
                "firstFrame": first_frame,
                "bounds": [
                    *(np.floor([px / 4, py / 4]) - 12),
                    *(np.ceil([px / 4, py / 4]) + 12),
                ],
                "art": file,
                "frame": picture,
            }
        )
    columns = 16
    frame = save_figure_sheet(
        frames, out / "schoolyard.rgba.webp", CELL, columns, PAINT
    )
    write_poses(out / "schoolyard.bin", poses)
    manifest = {
        "bounds": list(BOUNDS),
        "decorTiles": tiles,
        "details": [{"scale": scale, "columns": 4, "groups": groups}],
        "focus": [3068, 829, 3208, 931],
        "decor": {"left": l, "top": t, "width": r - l, "height": b - t},
        "cell": CELL,
        "density": DENSITY,
        "columns": columns,
        "frame": frame,
        "anchorX": AX,
        "anchorY": AY,
        "positionScale": 4,
        "routes": routes,
    }
    (ROOT / "src/data/schoolyard.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )


if __name__ == "__main__":
    bake_schoolyard(
        np.load(CACHE / "town-height.npy", mmap_mode="r"),
        np.load(CACHE / "town-depth.npy", mmap_mode="r"),
        buildings(),
        ROOT / "public/map",
    )
