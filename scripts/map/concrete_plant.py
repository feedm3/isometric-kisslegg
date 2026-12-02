"""Illustrated steelwork and precast stock for Rinninger's Kißlegg works."""

import math

import numpy as np
from raster import draw_face

# LoD2 represents the aggregate bin, elevator and silo bank as pitched blocks.
ELEVATOR = 997517141
SILO_HALL = 3674659589


def retained_faces(model):
    seed, faces, base, top = model
    if seed == ELEVATOR:
        return []
    if seed == SILO_HALL:
        # Keep the long east wing. The high west end is the mixing plant.
        faces = [(kind, rings) for kind, rings in faces if rings[0][:, 0].max() > 30]
    return [(seed, faces, base, top)]


class Steelwork:
    """Metres along the hall and across it, with the origin under the main bin."""

    def __init__(self, rgb, depth, offset, density, base):
        self.rgb, self.depth = rgb, depth
        self.offset, self.density, self.base = offset, density, base

    def face(self, vertices, colour):
        x, y, z = np.asarray(vertices).T
        a = -0.067
        world = np.column_stack(
            (
                22 + x * math.cos(a) - y * math.sin(a),
                864 + x * math.sin(a) + y * math.cos(a),
                self.base + z,
            )
        )
        normal = np.cross(world[1] - world[0], world[2] - world[0])
        normal /= max(0.0001, np.linalg.norm(normal))
        light = 0.83 + 0.19 * np.dot(normal, [-0.6, -0.45, 0.65])
        tint = np.frombuffer(bytes.fromhex(colour), dtype=np.uint8) * light
        draw_face(
            self.rgb,
            self.depth,
            world,
            [[0, i, i + 1] for i in range(1, len(x) - 1)],
            tint,
            offset=self.offset,
            density=self.density,
        )

    def box(self, x, y, z, w, d, h, colour):
        low = [(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)]
        high = [(px, py, z + h) for px, py, _ in low]
        for i in range(4):
            j = (i + 1) % 4
            self.face([low[i], low[j], high[j], high[i]], colour)
        self.face(high, colour)

    def ring(self, x, y, z, radius):
        angles = np.arange(32) * math.tau / 32
        return np.column_stack(
            (x + radius * np.cos(angles), y + radius * np.sin(angles), np.full(32, z))
        )

    def sleeve(self, x, y, z, r, top, upper, colour):
        a, b = self.ring(x, y, z, r), self.ring(x, y, top, upper)
        for i in range(len(a)):
            j = (i + 1) % len(a)
            self.face([a[i], a[j], b[j], b[i]], colour)
        return b

    def drum(self, x, y, z, r, top, colour):
        self.face(self.sleeve(x, y, z, r, top, r, colour), colour)

    def tower(self):
        steel, seam, silver = "65737c", "87949a", "bdc6c6"
        # Open western loading mouth. The hopper clears a mixer cab.
        for x in (-5.25, 4.6):
            for y in (-4.65, 4.15):
                self.box(x, y, 0, 0.65, 0.65, 6.6, seam)
        self.sleeve(0, 0, 4.8, 0.65, 8.2, 3.8, steel)
        self.box(-5.4, -5, 6.25, 10.8, 10, 12.5, "829198")
        for z in (6.4, 11.8, 18.55):
            self.box(-5.52, -5.12, z, 11.04, 10.24, 0.17, silver)
        self.drum(0, 0, 18.75, 4.95, 34.4, steel)
        for z in (19.15, 32.85, 34.45):
            self.drum(0, 0, z, 5.03, z + 0.17, seam)
        # Vertical seams in the corrugated casing.
        for angle in np.arange(32) * math.tau / 32:
            x, y = 4.96 * math.cos(angle), 4.96 * math.sin(angle)
            self.box(x - 0.035, y - 0.035, 19, 0.07, 0.07, 15.2, seam)
        self.face(self.sleeve(0, 0, 34.6, 5.02, 35.35, 1.05, silver), seam)
        # Six smaller binders in two rows on the south side, as in DOP20.
        for x in (-3.35, 0, 3.35):
            for y in (-9.3, -5.95):
                for dx in (-1.05, 0.86):
                    for dy in (-1.05, 0.86):
                        self.box(
                            x + dx - 0.1, y + dy - 0.1, 0, 0.4, 0.4, 0.32, "afb3a8"
                        )
                        self.box(x + dx, y + dy, 0.32, 0.20, 0.20, 9, seam)
                self.box(x - 1.11, y - 1.11, 4.7, 2.2, 0.16, 0.22, silver)
                self.box(x - 1.11, y - 1.11, 4.7, 0.16, 2.2, 0.22, silver)
                self.drum(x, y, 4.8, 0.26, 6.1, steel)
                self.sleeve(x, y, 5.6, 0.5, 9, 1.55, seam)
                self.drum(x, y, 9, 1.55, 27.7, steel)
                self.drum(x, y, 10, 1.60, 10.24, silver)
                self.face(self.sleeve(x, y, 27.7, 1.6, 28.2, 0.36, silver), silver)
                self.drum(x, y, 28.2, 0.32, 28.55, seam)
        # Service gallery below the discharge cones.
        self.box(-5.4, -11.2, 9.0, 10.8, 0.78, 0.15, silver)
        for x in np.linspace(-5.32, 5.25, 8):
            self.box(x, -11.19, 9.12, 0.08, 0.08, 1.05, seam)
        for z in (9.67, 10.11):
            self.box(-5.32, -11.19, z, 10.65, 0.08, 0.07, silver)
        # Bucket elevator and galvanized switchback stair tower to its headhouse.
        self.box(-2.0, 5.4, 0, 2.1, 2.0, 37.1, seam)
        self.box(-3.1, 5.0, 35.7, 4.6, 3.2, 2.65, steel)
        for x in (-5.4, -3.1):
            for y in (5.0, 9.3):
                self.box(x, y, 0, 0.16, 0.16, 39, silver)
        for level in range(10):
            z = level * 3.8
            north = level % 2
            y = 8.7 if north else 4.9
            self.box(-5.55, y, z, 2.85, 1, 0.18, silver)
            # Guard rails and stringers flank a flight of open steel treads.
            for x in (-5.4, -3.05):
                end = y + (0.75 if not north else 0.15)
                far = end + (-3.85 if north else 3.85)
                for lift in (0.05, 1):
                    self.face(
                        [
                            (x, end, z + lift),
                            (x, far, z + 3.8 + lift),
                            (x, far, z + 3.91 + lift),
                            (x, end, z + lift + 0.11),
                        ],
                        silver,
                    )
            for i in range(12):
                step = 8.77 - i * 0.32 if north else 5.57 + i * 0.32
                self.box(-5.33, step, z + i * 0.317, 2.24, 0.35, 0.09, seam)
        # Light fascia and service glazing over the two loading positions.
        self.box(-5.49, -4.7, 6.65, 0.08, 9.4, 0.62, "e2dfcd")
        for y in (-3.4, -1.7, 1.7, 3.4):
            self.box(-5.48, y, 13.4, 0.08, 0.82, 1.12, "455965")
        # A small works nameplate on the west-facing casing.
        self.box(-5.09, -2.45, 30.55, 0.16, 4.9, 1.65, "e6e5d8")
        for n, glyph in enumerate(
            ("110101110101101", "111010010010111", "101110100110101")
        ):
            for i, ink in enumerate(glyph):
                if ink == "1":
                    self.box(
                        -5.12,
                        1.99 - n * 1.35 - (i % 3) * 0.32,
                        31.85 - i // 3 * 0.24,
                        0.08,
                        0.34,
                        0.25,
                        "394e51",
                    )

    def stock(self):
        # Socketed shaft rings, open to the sky; the dark inner wall surrounds
        # the same ground visible through the bottom of each casting.
        for col in range(4):
            for row in range(3):
                x, y = -36 + col * 2.7, -8 + row * 2.5
                top = 1.1 + (0.82 if col % 3 else 0)
                outer = self.sleeve(x, y, 0, 1.03, top, 1.03, "bfc0b6")
                inner = self.sleeve(x, y, 0.04, 0.77, top, 0.77, "808984")
                for i in range(32):
                    j = (i + 1) % 32
                    self.face([outer[i], outer[j], inner[j], inner[i]], "dedecf")
                self.sleeve(x, y, top - 0.24, 1.08, top - 0.06, 1.08, "b4b8af")
        for col in range(4):
            for row in range(2):
                x, y = -49 + col * 4.1, -26 + row * 5.5
                for level in range(3):
                    self.box(x + 0.15, y + 0.5, level * 0.46, 0.3, 3.0, 0.13, "a08563")
                    self.box(x + 2, y + 0.5, level * 0.46, 0.3, 3.0, 0.13, "a08563")
                    self.box(x, y, level * 0.46 + 0.13, 2.6, 4, 0.32, "c7c9bd")
