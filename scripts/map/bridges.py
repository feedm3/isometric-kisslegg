"""Illustrated decks and open railings on mapped road, path and railway spans."""

import gzip
import json
from functools import cache, lru_cache

import numpy as np
from PIL import Image, ImageDraw
from raster import A, B, draw_face, ground, project
from roads import COLORS, ROAD, ribbon_axes, sidewalk_sides, surfaces
from shapely import LineString, Point, Polygon, STRtree
from sources import ROOT


def is_span(tags):
    return tags.get("bridge", "no") != "no" and (
        tags.get("highway") in ROAD or tags.get("railway") == "rail"
    )


@lru_cache(maxsize=1)
def mapped_spans():
    with gzip.open(ROOT / "data/osm/region.json.gz") as source:
        return STRtree([LineString(r[0]) for t, r in json.load(source) if is_span(t)])


class SurveyDeck(list):
    """Retain the original LoD2 slab footprint for canopy exclusion."""


def replaces_slab(faces):
    spans = mapped_spans()
    for kind, rings in faces:
        if kind == 2:
            roof = Polygon(rings[0][:, :2]).buffer(0)
            for i in spans.query(roof, predicate="intersects"):
                if spans.geometries[i].intersection(roof).length > 1:
                    return True
    return False


class Deck:
    def __init__(self, tags, points, elevation):
        self.tags = tags
        self.elevation = elevation
        axes = ribbon_axes(points)
        if axes is None:
            raise ValueError("Bridge needs two distinct points")
        self.p, lengths, _, self.normal = axes
        self.line = LineString(self.p)
        self.arc = np.r_[0, np.cumsum(lengths)]
        self.rail = tags.get("railway") == "rail"
        self.timber = tags.get("bridge") == "boardwalk" or tags.get("surface") in {
            "wood",
            "wooden",
        }
        half = (3.4 if self.rail else ROAD[tags["highway"]]) / 2
        sides = sidewalk_sides(tags)
        self.left = half + (1.85 if "left" in sides else 0.20)
        self.right = -half - (1.85 if "right" in sides else 0.20)
        # A span crosses the hollow in the DGM. Long boardwalks and actual
        # rail alignments retain their mapped bends and local grades.
        anchors = self.p if self.timber or self.rail else self.p[[0, -1]]
        self.grades = self.arc if len(anchors) == len(self.p) else self.arc[[0, -1]]
        self.z = np.asarray([elevation(x, y) for x, y in anchors])

    def height(self, distance):
        return np.interp(distance, self.grades, self.z)

    def vertices(self, distances, side, lift):
        center = np.column_stack(
            [np.interp(distances, self.arc, col) for col in self.p.T]
        )
        normal = np.column_stack(
            [np.interp(distances, self.arc, col) for col in self.normal.T]
        )
        return np.column_stack((center + side * normal, self.height(distances) + lift))

    def landings(self, color, left, right, lift):
        # Carry each surface just onto the bank, following the cross slope
        # of the terrain there. Otherwise the straight end of the deck can
        # leave a grass-coloured slit against a non-planar approach.
        for end, neighbor in ((0, 1), (-1, -2)):
            edge = np.array([left[end], right[end]])
            direction = self.p[end] - self.p[neighbor]
            bank = edge + direction / np.linalg.norm(direction) * 1.1
            near = np.column_stack(
                (edge, np.repeat(self.height(self.arc[end]) + lift, 2))
            )
            far = np.column_stack(
                (bank, [self.elevation(x, y) + lift for x, y in bank])
            )
            yield color, np.vstack((near, far[::-1]))

    def shadow(self):
        # Cast the outer deck edges onto the local ground in the same sunlight
        # as the buildings. On a bank the shadow meets the edge of the deck.
        edges = []
        for side in (self.left, self.right):
            edge = self.vertices(self.arc, side, 0)
            samples = []
            for i in range(len(edge) - 1):
                count = max(1, int(np.ceil((self.arc[i + 1] - self.arc[i]) / 2)))
                samples.extend(np.linspace(edge[i], edge[i + 1], count, endpoint=False))
            samples.append(edge[-1])
            xy = np.array(samples)
            terrain = np.array([self.elevation(x, y) for x, y, _ in xy])
            rise = np.clip(xy[:, 2] - terrain, 0, 15)
            xy[:, 0] += 0.55 * rise
            xy[:, 1] += 0.35 * rise
            xy[:, 2] = [self.elevation(x, y) for x, y, _ in xy]
            edges.append(xy)
        return np.vstack((edges[0], edges[1][::-1]))

    def faces(self):
        arc = self.arc
        timber = self.timber
        side_color = "#816d50" if timber else "#918a79"
        top_color = "#c7a77b" if timber else "#cbc3ae"
        beam = "#806d51" if timber else "#6c7974"
        cap = "#b29871" if timber else "#9eaaa0"

        def ribbon(color, side_a, z_a, side_b, z_b, distances=arc):
            a = self.vertices(distances, side_a, z_a)
            b = self.vertices(distances, side_b, z_b)
            for i in range(len(distances) - 1):
                yield color, np.array([a[i], a[i + 1], b[i + 1], b[i]])

        # Fascia first, followed by the deck, markings and the open parapets.
        depth = 0.24 if timber else 0.46
        # Short abutments support each end. Stop at the sampled bank height.
        length = arc[-1]
        seat = min(1.25, length / 5)
        for along in ([0.15, seat], [length - seat, length - 0.15]):
            a = self.vertices(along, self.left - 0.08, -depth)
            b = self.vertices(along, self.right + 0.08, -depth)
            outline = np.vstack((a, b[::-1]))
            bottom = outline.copy()
            bottom[:, 2] = [min(z, self.elevation(x, y)) for x, y, z in outline]
            for i in range(4):
                j = (i + 1) % 4
                yield (
                    "#a09883",
                    np.array([bottom[i], bottom[j], outline[j], outline[i]]),
                )
        for edge in (self.left, self.right):
            yield from ribbon(side_color, edge, -depth, edge, 0)
        yield from ribbon(top_color, self.right, 0, self.left, 0)
        if self.rail:
            yield from ribbon("#938f7c", -1.35, 0.02, 1.35, 0.02)
            for edge in (-0.72, 0.72):
                yield from ribbon("#645f54", edge - 0.06, 0.06, edge + 0.06, 0.06)
        else:
            for surface, polygon in surfaces(self.tags, self.p):
                if surface == "curb":
                    continue
                count = len(polygon) // 2
                left, right = polygon[:count], polygon[count:][::-1]
                distances = (
                    arc
                    if surface != "mark"
                    else [self.line.project(Point(xy)) for xy in (left + right) / 2]
                )
                z = self.height(distances) + (0.03 if surface == "mark" else 0.015)
                material = COLORS[surface]
                if surface in {"path", "planks"}:
                    if timber:
                        material = top_color
                    elif self.tags.get("surface") == "metal":
                        material = "#a9ada2"
                if surface != "mark":
                    yield from self.landings(material, left, right, 0.015)
                for i in range(count - 1):
                    yield (
                        material,
                        np.column_stack(
                            (
                                [left[i], left[i + 1], right[i + 1], right[i]],
                                z[[i, i + 1, i + 1, i]],
                            )
                        ),
                    )
        if timber:
            for s in np.arange(0.65, arc[-1] - 0.1, 0.65):
                yield from ribbon(
                    "#ae926c", self.right, 0.025, self.left, 0.025, [s, s + 0.035]
                )
        # Far railing first for the projected regional ground painter.
        edges = sorted(
            (self.left, self.right), key=lambda e: -e * (self.normal[0] @ [B, A])
        )
        for side in edges:
            inset = side - np.sign(side) * 0.12
            posts = np.linspace(0.13, arc[-1] - 0.13, max(2, round(arc[-1] / 2.2) + 1))
            for s in posts:
                yield from ribbon(
                    beam, inset, 0.015, inset, 0.99, [s - 0.065, s + 0.065]
                )
            yield from ribbon(beam, inset, 0.44, inset, 0.51)
            yield from ribbon(beam, inset, 0.91, inset, 1.01)
            yield from ribbon(cap, inset - 0.055, 1.01, inset + 0.055, 1.01)


def town_decks(features, height):
    def elevation(x, y):
        return ground(height, np.clip(x, -999, 999), np.clip(y, -999, 999))

    return [Deck(tags, p, elevation) for tags, p, _ in features if is_span(tags)]


def paint_decks(rgb, depth, decks, offset, density):
    # The road joins the approach at grade. Rasterize the deck independently
    # of the terrain (whose coarse samples can protrude through the slab).
    for deck in decks:
        center = np.column_stack(project(*deck.p.T, deck.height(deck.arc)))
        lo = (
            np.floor((center.min(axis=0) - 50 - offset) * density)
            .astype(int)
            .clip(0, None)
        )
        hi = np.ceil((center.max(axis=0) + 50 - offset) * density).astype(int)
        hi = np.minimum(hi, depth.shape[::-1])
        if np.any(hi <= lo):
            continue
        x, y = lo
        r, b = hi
        patch = rgb[y:b, x:r]
        shadow = (np.column_stack(project(*deck.shadow().T)) - offset) * density - lo
        mask = Image.new("1", (r - x, b - y))
        ImageDraw.Draw(mask).polygon([tuple(p) for p in shadow], fill=1)
        shaded = np.asarray(mask)
        patch[shaded] = patch[shaded] * 0.83
        z = np.full((b - y, r - x), -np.inf, np.float32)
        draw_faces(patch, z, deck.faces(), lo / density + offset, density)
        np.copyto(depth[y:b, x:r], z, where=np.isfinite(z))


def draw_faces(rgb, depth, faces, offset, density):
    for color, face in faces:
        draw_face(
            rgb,
            depth,
            face,
            [[0, 1, 2], [0, 2, 3]],
            bytes_to_rgb(color),
            offset=offset,
            density=density,
        )


@cache
def bytes_to_rgb(color):
    return np.frombuffer(bytes.fromhex(color[1:]), dtype=np.uint8)
