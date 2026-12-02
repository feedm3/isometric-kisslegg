"""Bake the station track artwork along the remaining mapped railways."""

import gzip
import json
import math
from collections import Counter, defaultdict

import numpy as np
from footprint import OUTLINE
from PIL import Image, ImageDraw
from rail_masks import depth_window
from raster import project
from region_osm import OUTPUT
from region_scene import SpatialIndex, Terrain, add_survey
from region_sources import cells, inverse
from regional_traffic import road_surface, survey_depth
from roads import COLORS, ROAD, surfaces
from shapely import (
    LineString,
    MultiLineString,
    Point,
    Polygon,
    box,
    get_parts,
    line_merge,
    union_all,
)
from sources import CACHE, ORIGIN, OSM, ROOT
from station import YARD, station_track_limits
from track_art import BALLAST, BED_HALF_WIDTH, RAIL_HEAD, SLEEPER, STEEL, track_shapes

OUT = ROOT / "public/map/network-tracks"
SPAN, DENSITY = 64, 16
FOOTPRINT = Polygon(OUTLINE)
# Allow for terrain displacement when selecting source ways in east/north metres.
WORLD = Polygon([inverse(x, y, 0) for x, y in OUTLINE]).buffer(400)


def network():
    features = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    limits = station_track_limits()
    station = {
        tuple(map(tuple, p)): limits.get(t["osm_id"], YARD)
        for t, p, _ in json.loads(OSM.read_text())
        if t.get("railway") == "rail"
    }
    station_area = union_all([YARD, *limits.values()])
    tracks, bridges = [], []
    for tags, rings in features:
        points = rings[0]
        if tags.get("railway") == "rail":
            line = LineString(points).intersection(WORLD)
            key = tuple(map(tuple, points))
            limit = station.get(key, station.get(key[::-1]))
            if limit is not None:
                line = line.difference(limit)
            elif line.intersects(station_area):
                raise ValueError(
                    f"Unmatched regional railway in the station area at {points[0]}"
                )
            tracks.extend(part for part in get_parts(line) if part.length > 0)
        elif (
            tags.get("highway") in ROAD
            and tags.get("bridge") not in (None, "no")
            and WORLD.intersects(LineString(points))
        ):
            bridges.append((tags, points))
    # Join through ordinary OSM way boundaries. Junctions keep separate branches.
    return list(get_parts(line_merge(MultiLineString(tracks)))), bridges


def projected_track(line, terrain, town):
    vertices = np.asarray(line.coords)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(vertices, axis=0), axis=1))]
    _, _, height, _ = road_surface(terrain, town, vertices)

    def project_track(points, distances):
        # The trains interpolate between projected OSM vertices, including
        # on long sections where the terrain under the alignment undulates.
        return np.column_stack(project(*points.T, np.interp(distances, along, height)))

    return track_shapes(line, project_track, chunk_size=24)


def index_shapes(tracks, bridges, terrain, town):
    pages = defaultdict(list)

    def add(shape, color, polygon, width, rank):
        low = np.floor((shape.min(axis=0) - 2) / SPAN).astype(int)
        high = np.floor((shape.max(axis=0) + 2) / SPAN).astype(int)
        for x in range(low[0], high[0] + 1):
            for y in range(low[1], high[1] + 1):
                if rank < 4 or (x, y) in pages:
                    pages[x, y].append((rank, shape, color, polygon, width))

    ranks = {BALLAST: 0, SLEEPER: 1, STEEL: 2, RAIL_HEAD: 3}
    for line in tracks:
        for shape, color, polygon, width in projected_track(line, terrain, town):
            add(shape, color, polygon, width, ranks[color])
    # At turnouts the square ends of three beds have different normals.
    # A ballast cap joins them beneath the sleepers and rail heads.
    ends = Counter(
        point for line in tracks for point in (line.coords[0], line.coords[-1])
    )
    for point, count in ends.items():
        if count < 2:
            continue
        _, _, height, _ = road_surface(terrain, town, np.asarray([point]))
        ring = np.asarray(
            Point(point).buffer(BED_HALF_WIDTH + 0.03, quad_segs=8).exterior.coords
        )
        add(
            np.column_stack(project(*ring.T, height[0])),
            BALLAST,
            True,
            1,
            ranks[BALLAST],
        )
    for tags, points in bridges:
        crossing = LineString(points)
        if not any(line.intersects(crossing) for line in tracks):
            continue
        for surface, ring in surfaces(tags, points):
            x, y, _, _ = road_surface(terrain, town, ring)
            add(np.column_stack((x, y)), COLORS[surface], True, 1, 4)
    return pages


def paint(cell, shapes, tile, town, terrain):
    left, top = np.asarray(cell) * SPAN
    bounds = box(left, top, left + SPAN, top + SPAN)
    if not FOOTPRINT.intersects(bounds):
        return
    im = Image.new("RGBA", (SPAN * DENSITY,) * 2)
    draw = ImageDraw.Draw(im)
    track_mask = None
    for rank, points, color, polygon, width in sorted(shapes, key=lambda s: s[0]):
        if rank == 4 and track_mask is None:
            track_mask = im.getchannel("A")
        local = list(map(tuple, (points - [left, top]) * DENSITY))
        if polygon:
            draw.polygon(local, fill=color)
        else:
            draw.line(local, fill=color, width=width * DENSITY // 2)
    if track_mask is not None:
        im.putalpha(track_mask)
    if not FOOTPRINT.contains(bounds):
        mask = Image.new("L", im.size)
        ImageDraw.Draw(mask).polygon(
            list(map(tuple, (np.asarray(OUTLINE) - [left, top]) * DENSITY)), fill=255
        )
        im = Image.composite(im, Image.new("RGBA", im.size), mask)

    rgba = np.array(im)
    row, col = np.where(rgba[:, :, 3])
    if not len(row):
        return
    x, y = left + (col + 0.5) / DENSITY, top + (row + 0.5) / DENSITY
    depth, l, t = depth_window(tile, town, x, y)
    blocker = depth[((y - t) * 2).astype(int), ((x - l) * 2).astype(int)]
    covered = blocker > -9999
    if covered.any():
        # At a roof or crown, compare its height to the ground beneath it.
        wx, wy = inverse(x[covered], y[covered], blocker[covered])
        _, _, ground, _ = road_surface(terrain, town[1], np.column_stack((wx, wy)))
        hidden = blocker[covered] > ground + 0.32
        rgba[row[covered][hidden], col[covered][hidden], 3] = 0
    return Image.fromarray(rgba)


def path(level, x, y):
    return OUT / str(level) / str(x) / f"{y}.webp"


def save(image, level, cell):
    target = path(level, *cell)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, lossless=True, method=2)


def bake(terrain, objects):
    tracks, bridges = network()
    town = tuple(
        np.load(CACHE / name, mmap_mode="r")
        for name in ("town-depth.npy", "town-height.npy")
    )
    tile = survey_depth(terrain, objects, objects_only=True)
    pages = index_shapes(tracks, bridges, terrain, town[1])
    levels = {5: set()}
    for cell, shapes in sorted(pages.items()):
        image = paint(cell, shapes, tile, town, terrain)
        if image is not None and image.getbbox():
            save(image, 5, cell)
            levels[5].add(cell)
    for level in range(4, -1, -1):
        children = levels[level + 1]
        parents = {(x // 2, y // 2) for x, y in children}
        levels[level] = set()
        for x, y in sorted(parents):
            image = Image.new("RGBA", (512, 512))
            for i in range(2):
                for j in range(2):
                    child = 2 * x + i, 2 * y + j
                    if child in children:
                        with Image.open(path(level + 1, *child)) as source:
                            image.paste(
                                source.resize((256, 256), Image.Resampling.LANCZOS),
                                (i * 256, j * 256),
                            )
            if image.getbbox():
                save(image, level, (x, y))
                levels[level].add((x, y))
    manifest = {
        z: [f"{x}/{y}" for x, y in sorted(cells)] for z, cells in levels.items()
    }
    (ROOT / "src/data/network-tracks.json").write_text(
        json.dumps(manifest, separators=(",", ":")) + "\n"
    )
    print(
        "Network track tiles:",
        {z: len(cells) for z, cells in levels.items()},
        flush=True,
    )


if __name__ == "__main__":
    tracks, _ = network()
    corridor = set()
    for line in tracks:
        for d in np.linspace(0, line.length, math.ceil(line.length / 50) + 1):
            x, y = line.interpolate(d).coords[0]
            for dx in (-150, 150):
                for dy in (-150, 150):
                    corridor.add(
                        (
                            math.floor((ORIGIN[0] + x + dx - 1000) / 2000) * 2 + 1,
                            math.floor((ORIGIN[1] + y + dy) / 2000) * 2,
                        )
                    )
    selected = sorted(corridor.intersection(cells()))
    terrain = Terrain(cells())
    for e, n in selected:
        terrain.add(e, n)
    objects = SpatialIndex()
    add_survey(terrain, objects, SpatialIndex(), selected)
    bake(terrain, objects)
