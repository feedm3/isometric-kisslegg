"""Build an indexed regional scene in the town's camera coordinates."""

import gzip
import json
import math
import zipfile
from collections import defaultdict
from functools import lru_cache
from itertools import chain
from pathlib import Path
from tempfile import NamedTemporaryFile

import countryside
import farm_basins
import farm_bays
import garden_borders
import garden_cover
import gartenstrasse
import ground_surfaces
import numpy as np
import nurseries
import road_details
import site_surfaces
import wetlands
import zaisenhofen_ground
import zaisenhofen_yards
from bridges import Deck, SurveyDeck, draw_faces, is_span
from building_supplement import models as supplementary_models
from landscape import (
    draw_buildings,
    material,
    model_points,
    shadow_faces,
    survey_models,
)
from raster import project
from region_osm import OUTPUT
from region_sources import BOUNDS, filepath
from roads import ROAD, surfaces
from sources import CACHE, ORIGIN, canopy_grid, cemetery_paths, terrain_grid
from tree_mesh import Tree, draw_trees, screen_bounds
from tree_scene import merge_boundary_trees, sample_ground, survey_trees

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
        i = (e * 1000 - ORIGIN[0] - self.x) // STRIDE
        j = (n * 1000 - ORIGIN[1] - self.y) // STRIDE
        grid = detailed_terrain(e, n)
        share = grid[::STRIDE, ::STRIDE]
        height, width = share.shape
        self.data[j : j + height, i : i + width] = share

    def at(self, x, y):
        i = np.clip((x - self.x - 0.5) / STRIDE, 0, self.data.shape[1] - 1.001)
        j = np.clip((y - self.y - 0.5) / STRIDE, 0, self.data.shape[0] - 1.001)
        a, b = i.astype(int), j.astype(int)
        dx, dy = i - a, j - b
        return (self.data[b, a] * (1 - dx) + self.data[b, a + 1] * dx) * (1 - dy) + (
            self.data[b + 1, a] * (1 - dx) + self.data[b + 1, a + 1] * dx
        ) * dy


def detailed_terrain(e, n):
    source = filepath("terrain", e, n)
    cache = CACHE / "terrain-grid"
    stamp = source.stat()
    path = cache / f"{e}-{n}-{stamp.st_size}-{stamp.st_mtime_ns}.npy"
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(source) as archive:
            height = terrain_grid(archive, e, n)
        with NamedTemporaryFile(dir=cache, delete=False) as temporary:
            np.save(temporary, height)
        Path(temporary.name).replace(path)
    return np.load(path, mmap_mode="r")


def building_sprite(model):
    coords = model_points(model)
    x, y, z = coords.T
    sx, sy = project(x, y, z)
    l, t = int(sx.min()) - 3, int(sy.min()) - 6
    r, b = math.ceil(sx.max()) + 3, math.ceil(sy.max()) + 3
    rgb = np.zeros(((b - t) * 2, (r - l) * 2, 3), np.uint8)
    depth = np.full(((b - t) * 2, (r - l) * 2), -10000.0, np.float32)
    draw_buildings(rgb, depth, [model], offset=(l, t), density=2)
    return (l, t, r, b), (rgb, depth)


@lru_cache(maxsize=512)
def tree_sprite(height, radius_x, radius_y, variant, fraction_x, fraction_y, root_offset):
    """Reuse cropped depth and colour for crowns on the regional half-pixel grid."""
    model = Tree(0, 0, 0, height, radius_x, radius_y, variant, root_offset)
    x, y = project(0, 0, 0)
    l, t, r, b = screen_bounds(model)
    left = math.floor(l - x + fraction_x)
    top = math.floor(t - y + fraction_y)
    right = math.ceil(r - x + fraction_x)
    bottom = math.ceil(b - y + fraction_y)
    rgb = np.zeros(((bottom - top) * 2, (right - left) * 2, 3), np.uint8)
    depth = np.full(rgb.shape[:2], -10000.0, np.float32)
    draw_trees(
        rgb, depth, [model], offset=(x + left - fraction_x, y + top - fraction_y), density=2
    )
    return left, top, rgb, depth


def survey_sprites(items):
    for item in items:
        if not isinstance(item, Tree):
            yield item
            continue
        sx, sy = project(item.x, item.y, item.z)
        sx, sy = round(sx * 2) / 2, round(sy * 2) / 2
        col, row = math.floor(sx), math.floor(sy)
        x, y, rgb, depth = tree_sprite(
            item.height, item.radius_x, item.radius_y, item.variant,
            sx - col, sy - row, item.root_offset,
        )
        yield col + x, row + y, item.z, rgb, depth


def visit_survey(terrain, shadows, tiles, add_building, add_tree):
    """Visit one shared crown catalogue alongside the surveyed buildings."""
    yards = list(farm_bays.selected(set(tiles)))
    replaced = {seed for yard in yards for seed in yard.get("replaces", [])}
    replaced.update(zaisenhofen_ground.OPEN_GROUND)
    clearings = list(farm_bays.clearings(yards))
    if nurseries.TILE in tiles:
        for site in nurseries.register():
            clearings.extend(nurseries.clearings(site))
    count = 0
    crowns = []
    angles = np.arange(12) * math.tau / 12
    cos, sin = np.cos(angles), np.sin(angles)
    for k, (e, n) in enumerate(tiles):
        ox, oy = e * 1000 - ORIGIN[0], n * 1000 - ORIGIN[1]
        height = detailed_terrain(e, n)

        def elevation(x, y, height=height, ox=ox, oy=oy):
            return sample_ground(height, x, y, ox, oy)

        with zipfile.ZipFile(filepath("buildings", e, n)) as source:
            models = [
                model for model in chain(
                    survey_models(source, BOUNDS),
                    supplementary_models((e, n), terrain.at, BOUNDS),
                )
                if model[0] not in replaced
            ]
        for model in models:
            if model[0] in farm_basins.SITES:
                # The original roof footprint still keeps crowns off the basin.
                add_building(farm_basins.model(model, terrain.at, shadows))
                continue
            add_building(model)
            for kind, rings in shadow_faces(model):
                if kind != 2 or isinstance(model[1], SurveyDeck):
                    continue
                x, y, z = rings[0].T
                h = z - model[2]
                sx, sy = project(x + h * 0.55, y + h * 0.35, model[2])
                poly = np.column_stack([sx, sy])
                shadows.add((sx.min(), sy.min(), sx.max(), sy.max()), poly)
        count += len(models)
        with zipfile.ZipFile(filepath("canopy", e, n)) as source:
            canopy = canopy_grid(source, e, n)
        for tree in survey_trees((e, n), canopy, elevation, models, clearings=clearings):
            l, t, r, b = screen_bounds(tree)
            if r < BOUNDS[0] - 160 or l > BOUNDS[2] + 160 or b < BOUNDS[1] - 160 or t > BOUNDS[3] + 160:
                continue
            crowns.append(tree)
        if k % 8 == 0:
            print(
                f"Survey {k + 1}/{len(tiles)} · {count} buildings · {len(crowns)} crowns",
                flush=True,
            )
    for yard in yards:
        model = farm_bays.model(yard, terrain.at, shadows)
        if model is not None:
            add_building(model)
    if nurseries.TILE in tiles:
        for model in nurseries.shelters(terrain.at, shadows):
            add_building(model)
    if zaisenhofen_yards.WEST in tiles:
        add_building(zaisenhofen_yards.shelters(terrain.at, shadows))
    for model in zaisenhofen_yards.models(tiles, terrain.at, shadows):
        add_building(model)
    crowns = merge_boundary_trees(crowns)
    for tree in crowns:
        add_tree(tree)
        sx, sy = project(
            tree.x + tree.height * 0.45 + cos * tree.radius_x,
            tree.y + tree.height * 0.32 + sin * tree.radius_y * 0.72,
            tree.z,
        )
        shade = np.column_stack([sx, sy])
        shadows.add((sx.min(), sy.min(), sx.max(), sy.max()), shade)
    return count, len(crowns)


def add_survey(terrain, objects, shadows, tiles):
    def add_building(model):
        bounds, sprite = building_sprite(model)
        l, t = bounds[:2]
        objects.add(bounds, (l, t, 0.0, *sprite))

    def add_tree(tree):
        left, top, right, bottom = screen_bounds(tree)
        objects.add((left - 1, top - 1, right + 1, bottom + 1), tree)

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
            if (
                tags["highway"] == "service"
                and tags.get("osm_id") in zaisenhofen_ground.AISLES
            ):
                continue
            for surface, polygon in surfaces(tags, rings[0]):
                x, y = polygon.T
                h = np.nan_to_num(terrain.at(x, y))
                poly = np.column_stack(project(x, y, h))
                ground.add(
                    (*poly.min(axis=0), *poly.max(axis=0)),
                    ("road-" + surface, 0, [poly]),
                )
            continue
        # Surface channels come from the ATKIS layer below. The OSM way
        # extract also contains hidden drains and routing segments.
        if tags.get("waterway") and not material(tags):
            continue
        # One OSM scrub ring follows the coarse wetland boundary into the
        # mown fields. The DOP20 margin replaces that ring at Lautersee.
        if tags.get("natural") == "scrub" and countryside.is_pond_margin(rings):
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
            continue
        ground.add((left - 30, top - 30, right + 30, bottom + 30), (group, width, projected))
    for group, rings in chain(
        garden_cover.surfaces()[0],
        countryside.field_surfaces()[0],
        garden_cover.margins()[0],
        ground_surfaces.surfaces()[0],
        site_surfaces.surfaces()[0],
        farm_bays.floor_marks(),
        nurseries.floor_marks(),
        gartenstrasse.surfaces()[0],
        garden_borders.surfaces()[0],
        countryside.pools()[0],
        wetlands.surfaces()[0],
        countryside.pond_surfaces()[0],
        countryside.waterways()[0],
        road_details.paint()[0],
    ):
        projected = []
        for points in rings:
            xy = np.asarray(points)
            x, y = xy.T
            h = np.nan_to_num(terrain.at(x, y))
            projected.append(np.column_stack(project(x, y, h)))
        outer = projected[0]
        ground.add((*outer.min(axis=0), *outer.max(axis=0)), (group, 0, projected))
    return ground
