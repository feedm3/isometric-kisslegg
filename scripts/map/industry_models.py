"""Architectural details in metres along a surveyed factory wall."""

import math
from itertools import pairwise

import numpy as np
from civic_models import Model
from raster import AZIMUTH
from roof_arrays import TRIANGLES
from roof_inlays import GLASS, LIGHT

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

    def cladding(self, x, y, z, width, height, tint, *, west=False):
        """A single wall with folded seams behind the glazing and trim."""
        u, v = (x, y + width) if west else (x + width, y)
        wall = np.array([(x, y, z), (u, v, z), (u, v, z + height), (x, y, z + height)])
        rgb = np.array(tuple(bytes.fromhex(tint)), float)
        # Material 18 already draws the long seams of sheet roofs at 1.54 m
        # pitch. Its U axis follows the wall without extra geometry per seam.
        self.faces.append(
            (wall @ self.axes + self.origin, TRIANGLES, rgb, 18, 0, width)
        )

    def line(self, points, y, width, tint):
        """A narrow edge or hose in a vertical plane."""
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
