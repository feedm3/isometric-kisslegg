"""Metre models for the static street furniture and vehicles."""

import math
from functools import cache

import numpy as np
import sun
from raster import A, B
from shapely import MultiPoint, Polygon, union_all
from traffic import car_faces

OAK, SLAT, STEEL = "886142", "b9844e", "686e68"


@cache
def fan(count):
    return np.array([[0, i, i + 1] for i in range(1, count - 1)])


def rgb(colour):
    if isinstance(colour, str):
        return np.array(tuple(bytes.fromhex(colour)), float)
    return np.asarray(colour, float)


class Mesh:
    """Local positive X follows the seat, positive Y runs to its back."""

    def __init__(self, angle):
        c, s = math.cos(angle), math.sin(angle)
        self.axes = np.array([[c, s], [-s, c]])
        self.view = self.axes @ [-B, -A]
        self.light = self.axes @ [-sun.EAST, -sun.NORTH]
        self.faces = []
        self.shadows = []

    def face(self, points, tone):
        points = np.array(points, float)
        points[:, :2] = points[:, :2] @ self.axes
        self.faces.append((points, fan(len(points)), rgb(tone)))

    def cast(self, points):
        """One silhouette per solid, so daylight passes under open benches."""
        xy = points[:, :2] + np.maximum(points[:, 2:], 0) * [sun.EAST, sun.NORTH]
        shape = MultiPoint(xy).convex_hull
        if isinstance(shape, Polygon):
            self.shadows.append(shape)

    def box(self, x, y, low, high, width, deep, tone):
        half = np.array([width, deep]) / 2
        top = (x, y) + half * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
        lid = np.column_stack([top, np.full(4, high)])
        self.face(lid, tone)
        raised = self.faces[-1][0]
        self.cast(np.vstack([raised, raised + [0, 0, low - high]]))
        # A fixed orthographic camera can see just two upright sides.
        for axis, pair in enumerate(((1, 3), (2, 0))):
            side = 1 if self.view[axis] >= 0 else -1
            start = pair[0 if side > 0 else 1]
            edge = lid[[start, (start + 1) % 4]]
            face = np.vstack([edge, edge[::-1] + [0, 0, low - high]])
            self.face(face, rgb(tone) * (0.78 + 0.19 * side * self.light[axis]))

    def panel(self, outline, depth, tone):
        """Thin graphic on the visible side of a board or pole."""
        y = math.copysign(depth, self.view[1])
        self.face([(x, y, z) for x, z in outline], tone)

    def stripe(self, left, bottom, right, top, depth, tone):
        self.panel(
            [(left, bottom), (right, bottom), (right, top), (left, top)], depth, tone
        )


def seating(m, kind):
    picnic = kind == "picnic"
    timber = "889593" if kind == "metal-bench" else SLAT
    for x in (-0.66, 0.66):
        for y in (-0.60, 0.60) if picnic else (0,):
            m.box(x, y, -0.24, 0.43, 0.12, 0.32, STEEL)
        if picnic:
            m.box(x, 0, -0.24, 0.73, 0.14, 0.32, OAK)
            m.box(x, 0, 0.22, 0.31, 0.10, 1.33, OAK)
        elif kind != "seat":
            m.box(x, 0.23, 0.28, 0.87, 0.08, 0.07, STEEL)
    for y in (-0.59, 0.59) if picnic else (0,):
        for offset in (-0.157, 0, 0.157):
            m.box(0, y + offset, 0.405, 0.46, 1.8, 0.133, timber)
    if picnic:
        for y in (-0.27, -0.09, 0.09, 0.27):
            m.box(0, y, 0.72, 0.78, 1.85, 0.16, timber)
    elif kind != "seat":
        for z in (0.58, 0.76):
            m.box(0, 0.165, z, z + 0.14, 1.8, 0.06, timber)


def bus(m):
    m.box(0, 0, -0.28, 2.43, 0.09, 0.09, STEEL)
    m.box(0, 0, 0.99, 1.50, 0.32, 0.17, "e6dcc0")
    for z in (1.14, 1.27, 1.39):
        m.stripe(-0.11, z, 0.11, z + 0.04, 0.11, "8c9690")
    for r, depth, tone in [
        (0.335, 0.07, "f3da60"),
        (0.297, 0.09, "317559"),
        (0.251, 0.11, "f7d95a"),
    ]:
        circle = [
            (r * math.cos(a), 2.39 + r * math.sin(a))
            for a in np.arange(16) * math.tau / 16
        ]
        m.panel(circle, depth, tone)
        if r == 0.335:
            m.cast(m.faces[-1][0])
    for x in (-0.11, 0.11):
        m.stripe(x - 0.032, 2.24, x + 0.032, 2.54, 0.13, "26664c")
    m.stripe(-0.09, 2.36, 0.09, 2.42, 0.13, "26664c")


def wayfinding(m, kind):
    if kind == "guidepost":
        m.box(0, 0, -0.25, 2.37, 0.115, 0.115, OAK)
        for s, z in [(1, 2.17), (-1, 1.92)]:
            arrow = [
                (-0.09, -0.096),
                (0.73, -0.096),
                (0.86, 0),
                (0.73, 0.096),
                (-0.09, 0.096),
            ]
            m.panel([(s * x, z + dz) for x, dz in arrow], 0.08, "ffca48")
            m.cast(m.faces[-1][0])
            m.stripe(s * 0.11, z - 0.017, s * 0.58, z + 0.017, 0.1, "745631")
    else:
        for x in (-0.64, 0.64):
            m.box(x, 0, -0.28, 1.98, 0.11, 0.13, OAK)
        m.box(0, 0, 0.91, 1.88, 1.2, 0.08, "f1e8ca")
        m.box(0, 0, 1.88, 1.99, 1.5, 0.32, "805e45")
        m.stripe(-0.54, 1.67, 0.54, 1.81, 0.07, "597960")
        m.stripe(
            -0.50, 1.06, -0.04, 1.59, 0.07, "93ac82" if kind == "map" else "91acb3"
        )
        for z in (1.18, 1.34, 1.5):
            m.stripe(0.08, z, 0.46, z + 0.052, 0.07, "9e9783")


def furniture(kind, angle):
    m = Mesh(angle)
    if kind in {"seat", "bench", "metal-bench", "picnic"}:
        seating(m, kind)
    elif kind == "stop":
        bus(m)
    elif kind in {"guidepost", "board", "map"}:
        wayfinding(m, kind)
    elif kind == "cross":
        m.box(0, 0, -0.24, 0.34, 0.5, 0.46, "b7ae97")
        m.box(0, 0, 0.34, 2.24, 0.16, 0.16, "785239")
        m.box(0, 0, 1.56, 1.72, 1.15, 0.14, "785239")
    elif kind == "lamp":
        m.box(0, 0, -0.25, 4.86, 0.1, 0.1, "80867e")
        m.box(0, -0.18, 4.82, 4.94, 0.19, 0.48, STEEL)
        m.box(0, -0.44, 4.75, 4.92, 0.33, 0.53, "f2e7c7")
        m.box(0, -0.44, 4.89, 5.01, 0.37, 0.57, "636a66")
    elif kind == "post_box":
        m.box(0, 0, -0.24, 0.91, 0.12, 0.12, STEEL)
        m.box(0, 0, 0.86, 1.47, 0.54, 0.4, "f5bd32")
        m.stripe(-0.19, 1.32, 0.19, 1.37, 0.22, "615541")
    elif kind == "waste_basket":
        m.box(0, 0, -0.16, 0.8, 0.4, 0.4, "607365")
        m.box(0, 0, 0.8, 0.86, 0.44, 0.44, "95a18d")
        m.box(0, 0, 0.86, 0.87, 0.32, 0.32, "494c40")
    else:
        raise ValueError(f"Unknown street model {kind}")
    return m


def vehicle(angle, colour, wagon):
    m = Mesh(angle)
    car_faces(angle, rgb(colour), wagon, m.face)
    m.cast(np.vstack([face for face, _, _ in m.faces]))
    return m


def shadow_shapes(mesh):
    merged = union_all(mesh.shadows).simplify(0.03)
    return [p for p in getattr(merged, "geoms", [merged]) if p.area]
