"""Open storage lanes, sheeted stacks and bale rows in the regional survey."""

import itertools
import json
import math
from functools import cache

import numpy as np
from building_supplement import building_survey_digest
from raster import A, B, project
from shapely import LineString, MultiPoint, Polygon, box
from sources import ROOT
from sun import EAST, NORTH

SOURCE = ROOT / "data/osm/farm-bays.json"
SHEETS = {
    "slate": "737b83",
    "graphite": "565968",
    "sage": "849b97",
    "pale": "a9b5b0",
    "mist": "b9c9c7",
    "cream": "e3dfcb",
    "green": "648d7e",
    "olive": "747c56",
    "sand": "b7ad88",
    "earth": "917356",
}
HALF_WALL = 0.13


def rgb(code):
    return np.array(tuple(bytes.fromhex(code)), float)


@cache
def register():
    record = json.loads(SOURCE.read_text())
    if record["survey"] != building_survey_digest():
        raise ValueError("Check farm structures against the current building survey")
    sites = record["places"]
    for site in sites:
        validate(site)
    return sites


def validate(site):
    """Runs form one bank of lanes, with at most one wall on any divider."""
    previous = None
    bale_area = None
    if "bales" in site:
        x0, x1, y0, y1, h, rows = site["bales"]
        if not (x0 < x1 and y0 < y1 and h > 0 and rows and min(rows) > 0):
            raise ValueError("Invalid bale stack")
        bale_area = box(x0, y0, x1, y1)
    if "apron" in site and not Polygon(site["apron"]).is_valid:
        raise ValueError("Invalid paved apron")
    for x0, x1, y0, y1, height, *cover in sorted(site["runs"], key=lambda r: r[2]):
        if not (x0 < x1 and y0 < y1 and 0 <= height <= 3):
            raise ValueError("Invalid farm bay extent")
        if previous:
            left, right, y = previous
            if y0 < y or (y0 == y and max(left, x0) >= min(right, x1)):
                raise ValueError("Overlapping lanes or disconnected divider")
        previous = x0, x1, y1
        if cover:
            start, end, panels = cover
            if not (
                x0 <= start < end <= x1 and panels and set(panels) <= SHEETS.keys()
            ):
                raise ValueError("Invalid stored material")
            if bale_area is not None and bale_area.intersects(box(start, y0, end, y1)):
                raise ValueError("Bales overlap stored material")
    if "mounds" in site:
        apron = Polygon(site.get("apron", []))
        fixed = [box(x0, y0, x1, y1) for x0, x1, y0, y1, *_ in lanes(site)]
        if bale_area is not None:
            fixed.append(bale_area)
        for x, y, u, v, width, height, sheet in site["mounds"]:
            if not (x < u and width > 0 and 0 < height <= 3 and sheet in SHEETS):
                raise ValueError("Invalid open heap")
            pad = LineString([(x, y), (u, v)]).buffer(width / 2, cap_style="flat")
            if not apron.covers(pad) or any(pad.intersects(p) for p in fixed):
                raise ValueError("Heap must stand on a clear part of the apron")
            fixed.append(pad)


def selected(tiles):
    """Keep local station and inspection exports within their surveyed terrain."""
    for site in register():
        bounds = site["image"][0]
        if all(
            ((x - 1000) // 2000 * 2 + 1, y // 2000 * 2) in tiles
            for x in bounds[::2]
            for y in bounds[1::2]
        ):
            yield site


def axes(site):
    angle = math.radians(site["angle"])
    c, s = math.cos(angle), math.sin(angle)
    return np.array([[c, s], [-s, c]])


def lanes(site):
    # The measured gap between adjacent lanes describes one shared divider.
    runs = [list(row) for row in sorted(site["runs"], key=lambda r: r[2])]
    for a, b in itertools.pairwise(runs):
        if 0 <= b[2] - a[3] < 0.7 and max(a[0], b[0]) < min(a[1], b[1]):
            a[3] = b[2] = (a[3] + b[2]) / 2
    return runs


def clearings(sites):
    """Keep crowns and generic yard markings off measured storage surfaces."""
    for site in sites:
        basis, centre = axes(site), site["centre"]
        if "apron" in site:
            yield np.asarray(site["apron"]) @ basis + centre
        pads = lanes(site)
        if "bales" in site:
            pads.append(site["bales"])
        for x0, x1, y0, y1, *_ in pads:
            outline = box(x0, y0, x1, y1).exterior.coords
            yield np.asarray(outline) @ basis + centre


def floor_marks():
    """Ground paths stay flush on the slopes, even on entirely empty slabs."""
    for site in register():
        basis, centre = axes(site), site["centre"]

        def slab(x, y, right, back, basis=basis, centre=centre):
            outline = box(x, y, right, back).segmentize(4).exterior.coords
            return [np.asarray(outline) @ basis + centre]

        if "apron" in site:
            outline = Polygon(site["apron"]).segmentize(4).exterior.coords
            yield "hardstanding", [np.asarray(outline) @ basis + centre]
        for x0, x1, y0, y1, _, *cover in lanes(site):
            yield "slab-light", slab(x0, y0, x1, y1)
            for x in np.arange(x0 + 5, x1 - 0.5, 5):
                if not cover or x < cover[0] or x > cover[1]:
                    yield "yard-joint", slab(x - 0.065, y0, x + 0.065, y1)
        # Low training poles visible on the riding surface instead of a hall.
        for line in site.get("poles", []):
            edge = np.reshape(line, (2, 2)) @ basis + centre
            dx, dy = edge[1] - edge[0]
            normal = np.array([dy, -dx]) * (0.13 / math.hypot(dx, dy))
            points = np.vstack((edge - normal, edge[::-1] + normal))
            yield "riding-edge", [points + [0.12, 0.09]]
            yield "court-line", [points]


@cache
def strip(n):
    """Triangle pairs connecting consecutive cross sections."""
    starts = np.arange(n - 1) * 2
    return (starts[:, None, None] + np.array([[0, 2, 3], [0, 3, 1]])).reshape(-1, 3)


class Yard:
    """Colour meshes also supply ordinary untextured rings for survey bounds."""

    def __init__(self, site, elevation):
        self.basis = axes(site)
        self.centre = site["centre"]
        self.view = self.basis @ [-B, -A]
        self.light = self.basis @ [-EAST, -NORTH]
        self.elevation = elevation
        self.faces = []
        self.shadows = []

    def __iter__(self):
        for xyz, _, _ in self.faces:
            yield 0, [xyz]

    def place(self, points):
        xyz = np.asarray(points, dtype=float).reshape(-1, 3).copy()
        xyz[:, :2] = xyz[:, :2] @ self.basis + self.centre
        xyz[:, 2] += self.elevation(*xyz[:, :2].T)
        return xyz

    def ribbon(self, edges, colour):
        self.faces.append((self.place(edges), strip(len(edges)), colour))

    def shade(self, x0, x1, y0, y1, h):
        # Break silhouettes with the terrain on long, sloping yards.
        knots = np.linspace(x0, x1, math.ceil((x1 - x0) / 8) + 1)
        for a, b in itertools.pairwise(knots):
            xy = (
                np.array([[a, y0], [a, y1], [b, y0], [b, y1]]) @ self.basis
                + self.centre
            )
            self.cast(xy, h)

    def cast(self, xy, h):
        x, y = np.vstack((xy, xy + [h * EAST, h * NORTH])).T
        outline = MultiPoint(
            np.column_stack(project(x, y, self.elevation(x, y)))
        ).convex_hull
        self.shadows.append((outline.bounds, np.asarray(outline.exterior.coords)[:-1]))

    def side_tones(self, facing):
        shade = 0.14 * facing
        return (0.8 - shade, 0.99 - shade * 0.28, 1.01 + shade * 0.28, 0.8 + shade)

    def wall(self, x0, x1, y, h):
        # A low retaining wall has a pale rim, a shaded outer face and an
        # exposed end. Only one long face is visible in the fixed camera.
        lo, hi = y - HALF_WALL, y + HALF_WALL
        knots = np.linspace(x0, x1, math.ceil((x1 - x0) / 5) + 1)
        self.ribbon([[(x, lo, h), (x, hi, h)] for x in knots], rgb("e8e1cd"))
        x = x1 if self.view[0] > 0 else x0
        edge = hi if self.view[1] > 0 else lo
        for axis, points in enumerate(([(x, lo), (x, hi)], [(u, edge) for u in knots])):
            sun = self.light[axis] * np.sign(self.view[axis])
            self.ribbon(
                [[(u, v, -0.15), (u, v, h)] for u, v in points],
                rgb("c8bfaa") * (0.82 + 0.21 * sun),
            )
        self.shade(x0, x1, lo, hi, h)

    def stock(self, lo, hi, height, start, end, panels):
        """Low bevels at the ends. Narrow dark strips follow the sheet joins."""
        width, depth = hi - lo, end - start
        peak = height + min(width * 0.06, 0.48)
        y = np.linspace(lo + HALF_WALL, hi - HALF_WALL, 5)
        z = np.array([height * 0.74, peak * 0.96, peak, peak * 0.96, height * 0.74])
        tones = self.side_tones(self.light[1])
        earth = panels == ["earth"]
        ramp = min(depth / 4, peak * (1.3 if earth else 0.45))

        def section(x):
            fraction = min(1.0, (x - start) / ramp, (end - x) / ramp)
            return np.column_stack((np.full(5, x), y, z * (0.6 + 0.4 * fraction)))

        step = depth / len(panels)
        cuts = [start, start + ramp, end - ramp, end]
        # Bound segment length for accurate relief, including loose earth.
        for i in range(len(panels)):
            a = start + i * step
            if i:
                cuts.extend((a - 0.07, a + 0.07))
            cuts.extend(np.linspace(a, a + step, math.ceil(step / 6) + 1)[1:-1])
        cuts.sort()
        for a, b in itertools.pairwise(cuts):
            mid = (a + b) / 2
            color = rgb(SHEETS[panels[int((mid - start) / step)]])
            if b - a < 0.15:
                color *= 0.66
            elif a == start or b == end:
                color *= 0.86
            left, right = section(a), section(b)
            for i, tone in enumerate(tones):
                self.ribbon([left[i : i + 2], right[i : i + 2]], color * tone)
        front = self.view[0] < 0
        edge = section(start if front else end)
        base = edge.copy()
        base[:, 2] = -0.10
        self.ribbon(
            list(zip(edge, base)), rgb(SHEETS[panels[0 if front else -1]]) * 0.74
        )
        self.shade(start, end, lo, hi, height * 0.75)

    def bales(self, left, right, low, high, h, rows):
        pitch = (right - left) / max(rows)
        spacing = (high - low) / len(rows)
        theta = np.arange(8) * math.pi / 4
        ring = np.column_stack([np.cos(theta), np.sin(theta)]) * (
            min(pitch, spacing) * 0.485
        )
        lid = np.array([[0, i, i + 1] for i in range(1, 7)])
        for k, count in enumerate(rows):
            y = low + spacing * (k + 0.5)
            self.shade(
                right - count * pitch, right, y - spacing / 2, y + spacing / 2, h
            )
            for j in range(count):
                x = right - pitch * (j + 0.5)
                tone = rgb("e5ead6" if (k + j) % 3 else "dce6d5")
                xy = ring + [x, y]
                top = np.column_stack((xy, np.full(8, h)))
                self.faces.append((self.place(top), lid, tone))
                for i in range(8):
                    edge = top[[i - 1, i]]
                    normal = (ring[i - 1] + ring[i]) / np.linalg.norm(
                        ring[i - 1] + ring[i]
                    )
                    if normal @ self.view <= 0:
                        continue
                    self.ribbon(
                        [edge, edge - [0, 0, h + 0.15]],
                        tone * (0.75 + 0.24 * (normal @ self.light)),
                    )

    def mound(self, x, y, u, v, width, height, sheet):
        """A low freestanding heap has no concrete divider to hide the skirt."""
        axis = np.array([u - x, v - y])
        length = np.linalg.norm(axis)
        normal = np.array([-axis[1], axis[0]]) / length
        end = min(0.27, width * 0.45 / length)
        knots = [0, end, 0.5, 1 - end, 1]
        radii = [0.42, 0.93, 1, 0.93, 0.42]
        sections = []
        for t, radius in zip(knots, radii, strict=True):
            centre = np.array([x, y]) + t * axis
            offsets = np.linspace(-0.5, 0.5, 5) * width * radius
            xy = centre + offsets[:, None] * normal
            z = np.array([-0.08, height * 0.84, height, height * 0.84, -0.08])
            if t in (0, 1):
                z.fill(-0.08)
            sections.append(np.column_stack((xy, z)))
        for i, tone in enumerate(self.side_tones(self.light @ normal)):
            self.ribbon([p[i : i + 2] for p in sections], rgb(SHEETS[sheet]) * tone)
        edge = np.vstack([p[[0, -1], :2] for p in sections])
        self.cast(edge @ self.basis + self.centre, height * 0.35)


def model(site, elevation, shadows):
    yard = Yard(site, elevation)
    walls = {}
    for x0, x1, y0, y1, h, *cover in lanes(site):
        if h:
            for y in (y0, y1):
                a, b, z = walls.get(y, (x0, x1, h))
                walls[y] = (min(a, x0), max(b, x1), max(h, z))
        if cover:
            yard.stock(y0, y1, h, *cover)
    for y, (a, b, z) in walls.items():
        yard.wall(a, b, y, z)
    if "bales" in site:
        yard.bales(*site["bales"])
    for mound in site.get("mounds", []):
        yard.mound(*mound)
    if not yard.faces:
        return None
    for bounds, points in yard.shadows:
        shadows.add(bounds, points)
    points = np.vstack([p for p, _, _ in yard.faces])
    if not np.isfinite(points).all():
        raise ValueError("Missing storage yard terrain")
    return (
        -site.get("way", site.get("replaces", [0])[0]),
        yard,
        points[:, 2].min(),
        points[:, 2].max(),
    )
