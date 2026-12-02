"""Build an indexed regional scene in the town's camera coordinates."""

import gzip
import io
import json
import math
import re
import zipfile
from collections import defaultdict
from functools import lru_cache
from itertools import chain

import ground_surfaces
import numpy as np
from bridges import Deck, SurveyDeck, draw_faces, is_span
from building_supplement import models as supplementary_models
from landscape import draw_buildings, draw_trees, material, survey_models
from PIL import Image, ImageDraw
from raster import HEIGHT, SCALE, WIDTH, D, project
from region_osm import OUTPUT
from region_sources import BOUNDS, filepath
from roads import ROAD, surfaces
from scipy.ndimage import maximum_filter
from sources import ORIGIN, cemetery_paths

STRIDE = 10
BLOCK = 2048


class SpatialIndex:
    def __init__(self):
        self.items = []
        self.bins = defaultdict(list)

    def add(self, bounds, item):
        l, t, r, b = bounds
        if r < BOUNDS[0] or l > BOUNDS[2] or b < BOUNDS[1] or t > BOUNDS[3]:
            return
        idx = len(self.items)
        self.items.append((bounds, item))
        for x in range(math.floor(l / BLOCK), math.floor(r / BLOCK) + 1):
            for y in range(math.floor(t / BLOCK), math.floor(b / BLOCK) + 1):
                self.bins[x, y].append(idx)

    def query(self, l, t, r, b):
        ids = set()
        for x in range(l // BLOCK, (r - 1) // BLOCK + 1):
            for y in range(t // BLOCK, (b - 1) // BLOCK + 1):
                ids.update(self.bins.get((x, y), ()))
        return [
            item
            for i in sorted(ids)
            for (x, y, X, Y), item in (self.items[i],)
            if x < r and y < b and X >= l and Y >= t
        ]


class Terrain:
    def __init__(self, tiles):
        low = np.min(tiles, axis=0) * 1000 - ORIGIN[:2]
        extent = (np.max(tiles, axis=0) - np.min(tiles, axis=0) + 2) * 1000 // STRIDE
        self.x, self.y = low
        self.data = np.full((extent[1], extent[0]), np.nan, np.float32)

    def add(self, e, n):
        with zipfile.ZipFile(filepath("terrain", e, n)) as z:
            for name in z.namelist():
                if not name.endswith(".xyz"):
                    continue
                xyz = np.loadtxt(z.open(name))
                i = (xyz[:, 0] - ORIGIN[0] - self.x).astype(int)
                j = (xyz[:, 1] - ORIGIN[1] - self.y).astype(int)
                sample = (i % STRIDE == 0) & (j % STRIDE == 0)
                self.data[j[sample] // STRIDE, i[sample] // STRIDE] = (
                    xyz[sample, 2] - ORIGIN[2]
                )

    def at(self, x, y):
        i = np.clip((x - self.x - 0.5) / STRIDE, 0, self.data.shape[1] - 1.001)
        j = np.clip((y - self.y - 0.5) / STRIDE, 0, self.data.shape[0] - 1.001)
        a, b = i.astype(int), j.astype(int)
        dx, dy = i - a, j - b
        return (self.data[b, a] * (1 - dx) + self.data[b, a + 1] * dx) * (1 - dy) + (
            self.data[b + 1, a] * (1 - dx) + self.data[b + 1, a + 1] * dx
        ) * dy


def building_sprite(model):
    coords = np.vstack([rings[0] for _, rings in model[1]])
    x, y, z = coords.T
    sx, sy = project(x, y, z)
    l, t = int(sx.min()) - 3, int(sy.min()) - 6
    r, b = math.ceil(sx.max()) + 3, math.ceil(sy.max()) + 3
    rgb = np.zeros(((b - t) * 2, (r - l) * 2, 3), np.uint8)
    depth = np.full(((b - t) * 2, (r - l) * 2), -10000.0, np.float32)
    draw_buildings(rgb, depth, [model], offset=(l, t), density=2)
    return (l, t, r, b), (rgb, depth)


@lru_cache(maxsize=2048)
def tree_sprite(height, radius, variant):
    # A reusable 3D crown with relative world heights. A regional tile adds
    # the surveyed ground elevation when testing it against walls and roofs.
    half = math.ceil(radius * SCALE * 1.25) + 2
    rise = math.ceil((height * D + radius) * SCALE) + 2
    w, h = 2 * half + 1, rise + 3
    rgb = np.zeros((h * 2, w * 2, 3), np.uint8)
    depth = np.full((h * 2, w * 2), -10000.0, np.float32)
    draw_trees(
        rgb,
        depth,
        [(0.0, 0.0, 0.0, height, radius)],
        offset=(WIDTH // 2 - half, HEIGHT // 2 - rise),
        seed=variant,
        density=2,
    )
    return half, rise, rgb, depth


def visit_survey(terrain, shadows, tiles, add_building, add_tree):
    """Use identical surveyed roofs and deterministic crowns at every density."""
    count = 0
    crowns = 0
    for k, (e, n) in enumerate(tiles):
        mask = Image.new("1", (2000, 2000))
        md = ImageDraw.Draw(mask)
        ox, oy = e * 1000 - ORIGIN[0], n * 1000 - ORIGIN[1]
        with zipfile.ZipFile(filepath("buildings", e, n)) as source:
            for model in chain(
                survey_models(source, BOUNDS),
                supplementary_models((e, n), terrain.at, BOUNDS),
            ):
                add_building(model)
                count += 1
                for kind, rings in model[1]:
                    if kind != 2:
                        continue
                    p = rings[0]
                    x, y, z = p.T
                    md.polygon(
                        [(int(i - ox), int(j - oy)) for i, j in p[:, :2]], fill=1
                    )
                    if isinstance(model[1], SurveyDeck):
                        continue
                    h = z - model[2]
                    sx, sy = project(x + h * 0.55, y + h * 0.35, model[2])
                    poly = np.column_stack([sx, sy])
                    shadows.add((sx.min(), sy.min(), sx.max(), sy.max()), poly)
        cn = np.zeros((2000, 2000), np.float32)
        with zipfile.ZipFile(filepath("canopy", e, n)) as source:
            for name in source.namelist():
                if not name.endswith(".tif"):
                    continue
                ex, ny = map(int, re.search(r"_32_(\d+)_(\d+)_1_bw.tif", name).groups())
                i, j = (ex - e) * 1000, (ny - n) * 1000
                cn[j : j + 1000, i : i + 1000] = np.asarray(
                    Image.open(io.BytesIO(source.read(name)))
                )[::-1]
        clean = np.where(maximum_filter(np.asarray(mask), size=9), 0, cn)
        # 2 m candidate grid; one crown for each local maximum and 6 m cell.
        h = clean[::2, ::2]
        peaks = (h >= maximum_filter(h, size=7)) & (h > 3.5) & (h < 43)
        jj, ii = np.where(peaks)
        if len(ii):
            _, unique = np.unique((jj // 3) * 1000 + ii // 3, return_index=True)
            jj, ii = jj[unique], ii[unique]
            x, y = ox + ii * 2, oy + jj * 2
            ground_z = terrain.at(x, y)
            sx, sy = project(x, y, ground_z)
            for i, j, px, py, ht, elevation in zip(ii, jj, sx, sy, h[jj, ii], ground_z):
                if not np.isfinite(py):
                    continue
                if not (
                    BOUNDS[0] - 100 < px < BOUNDS[2] + 100
                    and BOUNDS[1] - 100 < py < BOUNDS[3] + 180
                ):
                    continue
                radius = round(np.clip(ht * 0.31, 1.7, 7.5) * 2) / 2
                add_tree(
                    round(px),
                    round(py),
                    elevation,
                    round(ht),
                    radius,
                    int((i * 73 + j * 59) % 12),
                )
                # Ground footprint cast by the crown in the same sunlight as the roofs.
                dx, dy = project(ht * 0.55, ht * 0.35, 0)
                cx, cy = px + dx - WIDTH / 2, py + dy - HEIGHT / 2
                angle = np.arange(8) * math.pi / 4
                shade = np.column_stack(
                    [
                        cx + radius * SCALE * np.cos(angle),
                        cy + radius * SCALE * 0.62 * np.sin(angle),
                    ]
                )
                shadows.add((*shade.min(axis=0), *shade.max(axis=0)), shade)
                crowns += 1
        if k % 8 == 0:
            print(
                f"Survey {k + 1}/{len(tiles)} · {count} buildings · {crowns} crowns",
                flush=True,
            )
    return count, crowns


def add_survey(terrain, objects, shadows, tiles):
    def add_building(model):
        bounds, sprite = building_sprite(model)
        l, t = bounds[:2]
        objects.add(bounds, (l, t, 0.0, *sprite))

    def add_tree(px, py, elevation, height, radius, variant):
        half, rise, rgb, heights = tree_sprite(height, radius, variant)
        left, top = px - half, py - rise
        h, w = np.array(heights.shape) // 2
        objects.add(
            (left, top, left + w, top + h), (left, top, elevation, rgb, heights)
        )

    return visit_survey(terrain, shadows, tiles, add_building, add_tree)


def road_bridge_blockers(terrain):
    """Road structures that can occlude vehicles travelling beneath a span."""
    index = SpatialIndex()
    for tags, rings in json.loads(gzip.decompress(OUTPUT.read_bytes())):
        if not is_span(tags) or tags.get("highway") not in ROAD:
            continue
        deck = Deck(tags, rings[0], terrain.at)
        if not np.isfinite(deck.z).all():
            continue
        faces = [
            (color, face) for color, face in deck.faces() if np.isfinite(face).all()
        ]
        points = np.column_stack(project(*np.vstack([face for _, face in faces]).T))
        l, t = np.floor(points.min(axis=0)).astype(int) - 1
        r, b = np.ceil(points.max(axis=0)).astype(int) + 1
        depth = np.full((2 * (b - t), 2 * (r - l)), -10000, np.float32)
        rgb = np.empty((*depth.shape, 3), np.uint8)
        draw_faces(rgb, depth, faces, (l, t), 2)
        index.add((l, t, r, b), (l, t, 0, None, depth))
    return index


def read_ground(terrain):
    ground = SpatialIndex()
    features = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    features.extend(({"highway": "footway"}, [path]) for path in cemetery_paths())
    for tags, rings in features:
        if is_span(tags):
            deck = Deck(tags, rings[0], terrain.at)
            if np.isfinite(deck.z).all():
                shadow = np.column_stack(project(*deck.shadow().T))
                if np.isfinite(shadow).all():
                    ground.add(
                        (*shadow.min(axis=0), *shadow.max(axis=0)),
                        ("span-shadow", 0, [shadow]),
                    )
                for color, face in deck.faces():
                    poly = np.column_stack(project(*face.T))
                    if np.isfinite(poly).all():
                        ground.add(
                            (*poly.min(axis=0), *poly.max(axis=0)),
                            ("bridge-" + color, 0, [poly]),
                        )
            continue
        if tags.get("highway") in ROAD:
            for surface, polygon in surfaces(tags, rings[0]):
                x, y = polygon.T
                h = np.nan_to_num(terrain.at(x, y))
                poly = np.column_stack(project(x, y, h))
                ground.add(
                    (*poly.min(axis=0), *poly.max(axis=0)),
                    ("road-" + surface, 0, [poly]),
                )
            continue
        projected = []
        for points in rings:
            p = np.array(points)
            x, y = p.T
            h = np.nan_to_num(terrain.at(x, y))
            projected.append(np.column_stack(project(x, y, h)))
        coords = np.vstack(projected)
        left, top = coords.min(axis=0)
        right, bottom = coords.max(axis=0)
        kind = material(tags)
        if kind:
            group, width = kind, 0
        elif tags.get("railway") == "rail":
            group, width = "rail", 2
        else:
            group, width = "stream", 5 if tags.get("waterway") == "river" else 2
        ground.add(
            (left - 30, top - 30, right + 30, bottom + 30), (group, width, projected)
        )
    for group, rings in ground_surfaces.surfaces()[0]:
        projected = []
        for points in rings:
            xy = np.asarray(points)
            x, y = xy.T
            h = np.nan_to_num(terrain.at(x, y))
            projected.append(np.column_stack(project(x, y, h)))
        outer = projected[0]
        ground.add((*outer.min(axis=0), *outer.max(axis=0)), (group, 0, projected))
    return ground
