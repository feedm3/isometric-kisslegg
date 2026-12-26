"""Small fittings inside surveyed roof outlines. See docs/roof-observations.md."""

import json
from functools import cache

import numpy as np
from raster import A, B, C, D
from roof_arrays import TRIANGLES
from roof_materials import source_editions
from scipy.spatial import ConvexHull
from shapely import MultiPoint, Polygon, get_parts
from sources import ROOT
from sun import EAST, NORTH

SOURCE = ROOT / "data/roof-fixtures.json"
VIEW = np.array([-B, -A])
CAST = np.array([EAST, NORTH])
UP = np.array([0, 0, 1])
CAMERA = np.array([-B * D / C, -A * D / C, 1])
CORNERS = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * 0.5


@cache
def register():
    record = json.loads(SOURCE.read_text())
    if record["survey"] != source_editions()["survey"]:
        raise ValueError("Check roof fittings against the current survey")
    result = {}
    for seed, face, crop, items in record["checks"]:
        if crop not in record["crops"] or not items:
            raise ValueError(f"Missing roof evidence for {seed}/{face}")
        for kind, *coords in items:
            size = {"cap": 4, "shed": 6, "pale": 6, "blue": 6}.get(kind)
            if len(coords) != size or not np.isfinite(coords).all():
                raise ValueError(f"Invalid roof fitting on {seed}/{face}")
        target = result.setdefault(seed, {})
        if face in target:
            raise ValueError("Duplicate roof face in the fittings catalogue")
        target[face] = items
    return result


class Roof:
    def __init__(self, origin, normal, rings):
        if not np.isfinite(normal).all() or normal[2] <= 1e-6:
            raise ValueError("A fitting needs an upward-facing roof")
        self.origin = origin
        # At grazing angles a hundredth-pixel step in a packed vertex can
        # put thin surface details behind the roof. Keep the solid itself.
        self.front = normal @ CAMERA * C >= 0.05 * np.linalg.norm(normal)
        self.slope = normal[:2] / normal[2]
        self.shape = Polygon(rings[0][:, :2], [ring[:, :2] for ring in rings[1:]])

    def check_footprint(self, xy):
        footprint = Polygon(xy)
        if not footprint.is_valid or not self.shape.contains_properly(footprint):
            raise ValueError("Fitting crosses a roof edge or opening")

    def plane(self, xy):
        return self.origin[2] - (xy - self.origin[:2]) @ self.slope

    def surface(self, xy):
        return np.column_stack([xy, self.plane(xy)])

    def shade(self, top):
        # Intersect the atlas sun rays with this roof, not the ground.
        from landscape import triangulate

        incidence = 1 - self.slope @ CAST
        if not self.front or incidence <= 0:
            return
        travel = (top[:, 2] - self.plane(top[:, :2])) / incidence
        footprint = MultiPoint(
            np.vstack([top[:, :2], top[:, :2] + travel[:, None] * CAST])
        ).convex_hull
        inside = self.shape.buffer(-0.09, join_style="mitre")
        for part in get_parts(footprint.intersection(inside)):
            if part.geom_type != "Polygon" or part.area < 0.01:
                continue
            rings = [
                self.surface(np.array(line.coords)[:-1])
                for line in (part.exterior, *part.interiors)
            ]
            p, indices, _ = triangulate(rings)
            # Separate the ink in depth along the view ray. A vertical
            # lift also moves it up the screen, across steep roof edges.
            yield p + 0.035 * CAMERA, indices, None


def sides(base, top, colour):
    centre = base[:, :2].mean(axis=0)
    for i in range(4):
        axis = (base[i, :2] + base[i - 1, :2]) / 2 - centre
        if axis @ VIEW > 0:
            level = 0.78 - 0.27 * (axis @ CAST) / np.linalg.norm(axis)
            yield (
                np.array([base[i - 1], base[i], top[i], top[i - 1]]),
                TRIANGLES,
                np.array(colour) * level,
            )


class Cap:
    def __init__(self, roof, x, y, width, rise):
        pitch = np.linalg.norm(roof.slope)
        if pitch < 0.001 or width <= 0:
            raise ValueError("A cap needs a pitched roof and a positive width")
        u, v = roof.slope / pitch
        self.corners = CORNERS @ np.array([[-v, u], [u, v]])
        self.centre = np.array([x, y])
        self.width = width
        self.height = roof.plane(self.centre) + rise
        self.rise = rise
        self.foot = roof.surface(self.centre + self.corners * width)
        if self.height - 0.13 <= self.foot[:, 2].max():
            raise ValueError("Cap rim intersects the roof")
        flashing = self.centre + self.corners * (width + 0.19)
        roof.check_footprint(flashing)
        self.flashing = roof.surface(flashing)
        self.top = self.square(width + 0.13, self.height)
        self.roof = roof

    def square(self, span, z):
        return np.column_stack([self.centre + self.corners * span, np.full(4, z)])

    def faces(self):
        roof, width, height = self.roof, self.width, self.height
        lid = self.top
        if roof.front:
            yield self.flashing + 0.07 * CAMERA, TRIANGLES, (88, 82, 76)
        rim = self.square(width, height - 0.13)
        yield from sides(self.foot, rim, (193, 149, 114))
        if self.rise >= 1.2:
            collar = self.square(width + 0.065, height - 0.29)
            yield from sides(collar - 0.09 * UP, collar, (136, 94, 72))
            yield collar, TRIANGLES, (210, 170, 140)
        yield from sides(lid - 0.13 * UP, lid, (113, 107, 99))
        yield lid, TRIANGLES, (225, 220, 203)
        yield self.square(width * 0.58, height), TRIANGLES, (68, 72, 73)


class Dormer:
    def __init__(self, roof, *coords):
        a, b, c = np.array(coords).reshape(3, 2)
        self.foot = roof.surface(np.array([a, b, c, a + c - b]))
        roof.check_footprint(self.foot[:, :2])
        self.rise = min(1.7, 0.78 * (self.foot[0, 2] - self.foot[2, 2]))
        if self.rise < 0.3 or self.foot[:2, 2].min() <= self.foot[2:, 2].max():
            raise ValueError("Dormer must run from its high edge towards the eave")
        self.top = self.foot + 0.105 * UP
        self.top[:2, 2] += 0.08
        self.top[2:, 2] += self.rise

    def faces(self):
        top, foot, rise = self.top, self.foot, self.rise
        a, b, c = foot[:3, :2]
        yield from sides(foot, top - 0.105 * UP, (206, 193, 166))
        yield from sides(top - 0.105 * UP, top, (97, 106, 103))
        yield top, TRIANGLES, (162, 175, 172)
        width = np.linalg.norm(b - a)
        ribs = round(width / 0.72)
        for k in range(1, ribs):
            gap = top[1] - top[0]
            start = top[0] + gap * (k / ribs) + 0.038 * UP
            end = top[3] + gap * (k / ribs) + 0.038 * UP
            offset = gap * (0.036 / width)
            yield (
                np.array([start - offset, start + offset, end + offset, end - offset]),
                TRIANGLES,
                (136, 151, 154),
            )
        if (c - b) @ VIEW <= 0:
            return
        step = foot[2] - foot[3]
        bays = max(1, round(np.linalg.norm(step) / 1.2))

        def pane(start, end, low, high, tint, relief=0.035):
            corners = np.array([[start, low], [end, low], [end, high], [start, high]])
            return (
                foot[3]
                + corners[:, 0, None] * step
                + corners[:, 1, None] * UP
                + relief * np.append((c - b) / np.linalg.norm(c - b), 0),
                TRIANGLES,
                tint,
            )

        for i in range(bays):
            yield pane(
                (i + 0.11) / bays,
                (i + 0.89) / bays,
                0.2 * rise,
                0.82 * rise,
                (66, 89, 101),
            )
            yield pane(
                (i + 0.11) / bays,
                (i + 0.89) / bays,
                0.46 * rise,
                0.74 * rise,
                (113, 147, 158),
                0.07,
            )
        yield pane(0, 1, rise - 0.12, rise, (88, 98, 101))


def solids(items, roof):
    for kind, *params in items:
        if kind == "cap":
            yield Cap(roof, *params)
        elif kind == "shed":
            yield Dormer(roof, *params)
        else:
            a, b, c = np.reshape(params, (3, 2))
            roof.check_footprint([a, b, c, a + c - b])


def fitted(items, origin, normal, rings):
    if not items:
        return
    roof = Roof(origin, normal, rings)
    for fixture in solids(items, roof):
        yield from roof.shade(fixture.top)
        yield from fixture.faces()


def structures(model):
    """Reuse the same measured outline for bounds and ground shadows."""
    from landscape import triangulate

    selected = register().get(model[0])
    if not selected:
        return
    faces = [rings for k, rings in model[1] if k == 2]
    for i, items in selected.items():
        rings = faces[i]
        points, _, normal = triangulate(rings)
        yield from solids(items, Roof(points[0], normal, rings))


def shadow_faces(model):
    for fixture in structures(model):
        points = np.vstack([fixture.foot, fixture.top])
        # Include the sides to join the projected lid to the foot of the stack.
        hull = ConvexHull(points[:, :2] + points[:, 2:] * CAST)
        yield (2, [points[hull.vertices]])
