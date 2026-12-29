"""Architectural details in metres along a surveyed factory wall."""

import math
from itertools import pairwise

import numpy as np
from civic_models import Model
from concrete_plant import lettering
from raster import AZIMUTH
from roof_arrays import TRIANGLES
from roof_inlays import GLASS, LIGHT
from shapely import box, get_parts, union_all

FRAME = "44545d"
ZINC = "899597"
CREAM = "eeeade"


class Works(Model):
    """Local X follows a wall, Y goes into the building, Z is above the apron."""

    def __init__(self, corner, end, grade):
        x, y = corner
        angle = math.atan2(end[1] - y, end[0] - x)
        super().__init__((x, y, grade), angle)
        self.bearing = AZIMUTH + angle

    def block(self, x, y, z, width, length, height, side, front, lid):
        """Pick the visible end of stock and awnings on rotated sites."""
        end = x + width if self.bearing < 0 else x
        self.west(end, y, z, length, height, side)
        self.south(x, y, z, width, height, front)
        self.top(x, y, x + width, y + length, z + height, lid, shadow=True)

    def line(self, points, y, width, tint):
        """A narrow painted stroke on a wall or sign."""
        for a, b in pairwise(points):
            dx, dz = b[0] - a[0], b[1] - a[1]
            scale = width / (2 * math.hypot(dx, dz))
            u, v = dz * scale, -dx * scale
            self.face(
                [
                    (x + side * u, y, z + side * v)
                    for (x, z), side in ((a, 1), (b, 1), (b, -1), (a, -1))
                ],
                tint,
            )

    def sign(self, word, x, y, z, width, height, colour):
        """Use the atlas lettering without storing a mesh per row of ink."""
        from landscape import triangulate

        mask = union_all(
            [
                box(l * width, b * height, r * width, t * height)
                for l, r, b, t in lettering(" ".join(word))
            ]
        )
        rgb = np.array(tuple(bytes.fromhex(colour)), float)
        # A little less than one pixel in the 30 px type. Keep counters open.
        for glyph in get_parts(mask.simplify(height * 0.034)):
            rings = []
            for ring in [glyph.exterior, *glyph.interiors]:
                u, v = np.asarray(ring.coords)[:-1].T
                p = np.column_stack((x + u, np.full_like(u, y), z + v))
                rings.append(p @ self.axes + self.origin)
            points, triangles, _ = triangulate(rings)
            # Earcut can connect three collinear points along a diagonal.
            # Quantising a zero-area triangle can turn it into stray ink.
            a, b, c = points[triangles].transpose(1, 0, 2)
            triangles = triangles[np.linalg.norm(np.cross(a - b, c - b), axis=1) > 1e-8]
            self.faces.append((points, triangles, rgb, 0, 0, 0))

    def field(self, x, y, right, back, level, *, light=False):
        """Draw a panel bank or strip light on a flat roof without raising it."""
        quad = np.array(
            [(x, y, level), (right, y, level), (right, back, level), (x, back, level)]
        )
        rows = 1 if light else max(1, round((back - y) / 1.65))
        cols = max(1, round((right - x) / (2.6 if light else 1.15)))
        self.inlay(quad, rows, cols, light)

    def inlay(self, quad, rows, cols, light=False):
        self.faces.append(
            (
                quad @ self.axes + self.origin,
                TRIANGLES,
                LIGHT if light else GLASS,
                20 if light else 19,
                rows,
                cols,
            )
        )

    def ribbon(self, x, y, z, width, height, panes, frame=FRAME):
        """A continuous sill, shaded panes and shared mullions."""
        self.south(x, y, z, width, height, frame)
        self.south(x + 0.1, y - 0.05, z + 0.1, width - 0.2, height - 0.2, "63818c")
        self.south(x + 0.1, y - 0.09, z + 0.12, width - 0.2, height * 0.39, "47616e")
        for i in range(1, panes):
            self.south(x + i * width / panes - 0.05, y - 0.13, z, 0.1, height, frame)
        self.south(x - 0.06, y - 0.16, z - 0.06, width + 0.12, 0.1, ZINC)

    def shutter(self, x, y, width, height, trim, *, sill=0):
        """Sectional door, side stops, vision panels and corner protectors."""
        self.south(x, y, sill, width, height, FRAME)
        self.south(x + 0.2, y - 0.06, sill, width - 0.4, height - 0.3, "839397")
        for i in range(1, round(height / 0.58)):
            self.south(x + 0.2, y - 0.1, sill + i * 0.58, width - 0.4, 0.048, "bcc4be")
        for side in (x - 0.1, x + width - 0.1):
            self.south(side, y - 0.12, sill, 0.2, height, trim)
            self.south(side - 0.04, y - 0.18, sill, 0.28, 0.88, "eeb644")
            for z in (0.25, 0.62):
                self.south(side - 0.04, y - 0.23, sill + z, 0.28, 0.13, FRAME)
        self.south(x - 0.1, y - 0.16, sill + height - 0.2, width + 0.2, 0.26, trim)
        self.ribbon(x + 0.34, y - 0.16, sill + 1.23, width - 0.68, 0.46, 4)
