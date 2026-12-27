"""Small architectural details in local metres for the fire station and Kinderhaus."""

import math

import facades
import numpy as np


class Model:
    """Collect convex surfaces in survey coordinates for all three map painters."""

    def __init__(self, origin, angle=0):
        self.origin = np.array(origin)
        c, s = math.cos(angle), math.sin(angle)
        self.axes = np.array([(c, s, 0), (-s, c, 0), (0, 0, 1)])
        self.faces = []
        self.roofs = []

    def face(self, corners, tint, *, tile=False, shadow=False):
        points = np.asarray(corners) @ self.axes + self.origin
        material = (0, 0, 0)
        if tile:
            edge, slope = points[1:3] - points[0]
            normal = np.cross(edge, slope)
            material = facades.roof(points, normal / np.linalg.norm(normal), False)
        if shadow or tile:
            self.roofs.append((2, [points]))
        triangles = [[0, i, i + 1] for i in range(1, len(points) - 1)]
        rgb = np.array(tuple(bytes.fromhex(tint)), float)
        self.faces.append((points, triangles, rgb, *material))

    def top(self, left, front, right, back, z, tint, *, shadow=False):
        self.face(
            [(left, front, z), (right, front, z), (right, back, z), (left, back, z)],
            tint,
            shadow=shadow,
        )

    def south(self, x, y, z, width, height, tint):
        self.face(
            [
                (x, y, z),
                (x + width, y, z),
                (x + width, y, z + height),
                (x, y, z + height),
            ],
            tint,
        )

    def west(self, x, y, z, width, height, tint):
        self.face(
            [
                (x, y, z),
                (x, y + width, z),
                (x, y + width, z + height),
                (x, y, z + height),
            ],
            tint,
        )

    def block(self, x, y, z, width, length, height, side, front, lid):
        self.west(x, y, z, length, height, side)
        self.south(x, y, z, width, height, front)
        self.top(x, y, x + width, y + length, z + height, lid, shadow=True)

    def bar(self, a, b, radius, tint):
        """A narrow upright, rail or brace, including the side facing the viewer."""
        a, b = np.array(a), np.array(b)
        along = b - a
        u = np.cross(along, (0, 0, 1))
        if np.linalg.norm(u) < 1e-6:
            u = np.array([1.0, 0, 0])
        v = np.cross(along, u)
        u = u * (radius / np.linalg.norm(u))
        v = v * (radius / np.linalg.norm(v))
        self.face([a - u, a + u, b + u, b - u], tint, shadow=True)
        self.face([a - v, a + v, b + v, b - v], tint, shadow=True)
