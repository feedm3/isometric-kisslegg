"""Illustrated steelwork and precast stock for Rinninger's Kißlegg works."""

import itertools
import math
from functools import cache

import numpy as np
from facades import SurveyFaces
from PIL import Image, ImageDraw, ImageFont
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
        # Preserve its industrial cladding and standing seam roof. Losing the
        # survey use here repaints the unedited wing in the transparent overlay.
        faces = SurveyFaces(
            [(kind, rings) for kind, rings in faces if rings[0][:, 0].max() > 30],
            faces.function,
        )
    return [(seed, faces, base, top)]


@cache
def lettering(text):
    """Horizontal ink runs in Pillow's bundled font, normalized to the sign."""
    # Keep capitals bold. At 31 px the unoutlined lowercase i has two
    # empty rows between its dot and stem, even on the smaller office sign.
    capitals = text.isupper()
    font = ImageFont.load_default(size=30 if capitals else 31)
    stroke = 1 if capitals else 0
    bounds = font.getbbox(text, stroke_width=stroke)
    w, h = bounds[2] - bounds[0], bounds[3] - bounds[1]
    mask = Image.new("L", (w, h))
    ImageDraw.Draw(mask).text(
        (-bounds[0], -bounds[1]), text, font=font, fill=255, stroke_width=stroke
    )
    runs = []
    for row, ink in enumerate(np.array(mask) >= 128):
        edges = np.flatnonzero(np.diff(ink, prepend=False, append=False))
        for left, right in edges.reshape(-1, 2):
            runs.append((left / w, right / w, 1 - (row + 1) / h, 1 - row / h))
    return runs


class Steelwork:
    """Paint plant geometry in metres relative to a surveyed building and its bearing."""

    def __init__(
        self, rgb, depth, offset, density, base, origin=(22, 864), angle=-0.067
    ):
        self.rgb, self.depth = rgb, depth
        self.offset, self.density, self.base = offset, density, base
        self.origin, self.angle = origin, angle

    def face(self, vertices, colour):
        x, y, z = np.asarray(vertices).T
        a = self.angle
        world = np.column_stack(
            (
                self.origin[0] + x * math.cos(a) - y * math.sin(a),
                self.origin[1] + x * math.sin(a) + y * math.cos(a),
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

        # The works photos show the dark name wrapped around the drum
        # above the west loading bay, continuing towards the south silos.
        def band(start, end, lower, upper, radius, colour):
            def at(u, z):
                angle = math.pi + u * math.pi / 2
                return radius * math.cos(angle), radius * math.sin(angle), z

            # Keep each chord outside the ribs and the lettering off the backing.
            steps = max(1, math.ceil((end - start) * 16))
            for a, b in itertools.pairwise(np.linspace(start, end, steps + 1)):
                self.face(
                    [at(a, lower), at(b, lower), at(b, upper), at(a, upper)], colour
                )

        band(0, 1, 30.45, 32.76, 5.03, "f3f0e2")
        for l, r, b, t in lettering("Rinninger"):
            band(
                0.03 + l * 0.94,
                0.03 + r * 0.94,
                30.92 + b * 1.53,
                30.92 + t * 1.53,
                5.05,
                "283237",
            )

    def sign(self, text, x, y, z, width, height, colour):
        for left, right, bottom, top in lettering(text):
            l, r = x + left * width, x + right * width
            b, t = z + bottom * height, z + top * height
            self.face([(l, y, b), (r, y, b), (r, y, t), (l, y, t)], colour)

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


def administration(rgb, depth, offset, density, base):
    """Dress the south elevation of LoD2 building 889764393 on Stolzenseeweg."""
    office = Steelwork(
        rgb, depth, offset, density, base, origin=(-11.9, 791), angle=-0.058
    )
    pale, metal, glass = "dedfd8", "405862", "427589"
    # South-west and south-east wings retain their surveyed roofs and rear walls.
    for x, width, height in [(-23.2, 23.2, 3.8), (7.2, 26.2, 6.65)]:
        office.box(x, 1.30, 0, width, 0.75, height, pale)
        levels = (0.95,) if x < 0 else (0.95, 3.75)
        for level in levels:
            top_floor = level > 3
            office.box(
                x + 0.2,
                1.22,
                level,
                width - 0.4,
                0.13,
                1.92 if top_floor else 1.45,
                metal,
            )
            for i in range(6):
                bay = (width - 0.8) / 6
                left = x + 0.4 + bay * i
                office.box(
                    left,
                    1.17,
                    level + 0.13,
                    bay - 0.14,
                    0.10,
                    1.52 if top_floor else 1.16,
                    glass,
                )
                for slat in range(8 if top_floor else 6):
                    office.box(
                        left,
                        1.13,
                        level + 0.33 + 0.17 * slat,
                        bay - 0.14,
                        0.08,
                        0.105,
                        "aab9ba",
                    )
        office.box(x, 1.25, height - 0.13, width, 0.82, 0.16, "a9b5b7")
    # Two-storey timber entrance block, three full-height windows and a white portal.
    office.box(-0.05, -0.10, 0, 7.45, 19.65, 7.65, "aa7951")
    for x in np.arange(0.05, 7.35, 0.27):
        office.box(x, -0.13, 0, 0.06, 0.04, 7.56, "8b6446")
    for i, y in enumerate(np.arange(0.1, 19.4, 0.33)):
        office.box(-0.08, y, 0, 0.04, 0.08, 7.56, ("926f4d", "b18559", "966d4c")[i % 3])
    office.box(-0.08, -0.14, 7.63, 7.53, 19.75, 0.13, "657078")
    for x in (0.46, 2.77, 5.08):
        office.box(x, -0.16, 2.6, 1.88, 0.08, 4.35, metal)
        office.box(x + 0.08, -0.18, 2.66, 1.72, 0.05, 4.21, glass)
    office.box(2.07, -0.19, 0.04, 3.78, 0.09, 2.92, "315767")
    office.box(3.91, -0.25, 0.04, 0.07, 0.07, 2.92, "bbc7c6")
    for x in (1.80, 5.78):
        office.box(x, -1.30, 0, 0.29, 1.30, 3.06, pale)
    office.box(1.80, -1.30, 2.90, 4.27, 1.32, 0.42, pale)
    office.box(1.65, -1.40, 0, 4.55, 1.44, 0.09, "b7b7ab")
    # Freestanding dark wordmark and red RIKI ring over the entrance.
    for x in (0.7, 3.55, 6.45):
        office.box(x, 0.65, 7.75, 0.08, 0.10, 0.95, metal)
    office.box(0.18, 0.61, 8.35, 6.92, 0.1, 0.08, metal)
    office.sign("Rinninger", 0.18, 0.53, 8.46, 4.65, 0.96, "223139")
    office.sign("RIKI", 4.91, 0.52, 8.49, 2.05, 0.80, "c43e29")
    arc = np.linspace(-2.2, 1.55, 33)
    for t, u in itertools.pairwise(arc):
        office.face(
            [
                (6.35 + r * math.cos(a), 0.54, 8.91 + r * math.sin(a))
                for a, r in [(t, 1.05), (u, 1.05), (u, 0.93), (t, 0.93)]
            ],
            "cd4934",
        )

    # Slender planted trees flank the entrance and interrupt the east window band.
    for x, height in [(0.05, 6.1), (12.3, 5.2), (30.4, 4.65)]:
        y = -1.65 if x < 1 else -0.52
        office.box(x - 0.82, y - 0.71, 0.05, 1.64, 1.42, 0.15, "967b65")
        office.drum(x, y, 0.18, 0.13, 1.35, "74684b")
        levels = [(0.13, 0.33), (0.26, 0.88), (0.53, 0.96), (0.79, 0.66), (1, 0.07)]
        for band, ((z, r), (top, upper)) in enumerate(itertools.pairwise(levels)):
            office.sleeve(
                x,
                y,
                z * height,
                r,
                top * height,
                upper,
                ("718363", "72865f", "7a8e68", "82986d")[band],
            )
