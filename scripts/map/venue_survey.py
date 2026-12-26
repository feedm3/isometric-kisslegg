"""Sample height and foreground geometry from the published regional survey cells."""

import gzip
import json
import math
from functools import cache, lru_cache

import numpy as np
from raster import SCALE, A, B, C, D, project, triangle
from region_sources import inverse
from regional_pack import STREET_MATERIAL, height_grid
from shapely import LineString, STRtree, box
from shapely.affinity import rotate, translate
from sources import ROOT

PACKS = ROOT / "public/map/regional-geometry"
SPAN = json.loads((ROOT / "src/data/geometry.json").read_text())["span"]


@cache
def cell(col, row):
    pack = json.loads(gzip.decompress((PACKS / str(col) / f"{row}.pack").read_bytes()))
    low, extent, _ = pack[5]
    return pack[3], pack[4], low + height_grid(pack).astype(float) * (extent / 255)


def elevation(u, v):
    col, row = math.floor(u / SPAN), math.floor(v / SPAN)
    z = cell(col, row)[2]
    x, y = (u / SPAN - col) * 32, (v / SPAN - row) * 32
    i, j = int(x), int(y)
    a, b = x - i, y - j
    return (1 - b) * ((1 - a) * z[j, i] + a * z[j, i + 1]) + b * (
        (1 - a) * z[j + 1, i] + a * z[j + 1, i + 1]
    )


def world(uv):
    return np.array(inverse(*uv, elevation(*uv)))


def pixel(xy):
    z = 0
    for _ in range(4):
        u, v = project(*xy, z)
        z = elevation(u, v)
    return project(*xy, z)


@cache
def tree_models():
    return json.loads(gzip.decompress((PACKS / "trees.pack").read_bytes()))


def solid_faces(faces):
    """Keep the original roof for clearance and foreground measurements.

    Roof ink adds no height. In particular a painted tank disc uses a square
    with transparent corners that cannot hide passing actors.
    """
    return (
        face for face in faces if face[3] != STREET_MATERIAL and not 19 <= face[3] <= 21
    )


@lru_cache(maxsize=32)
def depth_tile(col, row, density=2):
    # Sample the same projected roof, wall and crown triangles
    # as RegionalGeometry. Terrain is the support plane, not a foreground mask.
    depth = np.full((density * SPAN, density * SPAN), -10000, np.float32)
    rgb = np.zeros((*depth.shape, 3), np.uint8)
    colour = np.zeros(3)

    def paint(points, indices):
        points[:, :2] *= density
        for ids in np.array(indices).reshape(-1, 3):
            triangle(rgb, depth, points[ids], colour)

    faces, trees, _ = cell(col, row)
    for coords, indices, *_ in solid_faces(faces):
        paint(np.array(coords, float).reshape(-1, 4), indices)
    for u, v, base, height, radius_x, radius_y, variant in trees:
        for coords, indices, _ in tree_models()[variant]:
            x, y, z = np.array(coords).reshape(-1, 3).T
            x, y = x * radius_x, y * radius_y
            paint(
                np.column_stack(
                    [
                        u + SCALE * (A * x - B * y),
                        v - SCALE * (C * (B * x + A * y) + D * z * height),
                        base + z * height,
                        np.zeros_like(z),
                    ]
                ),
                indices,
            )
    return depth


def foreground(u, v, axis, vertical=None, *, density=2):
    xs = np.floor(density * (u + axis)).astype(int)
    ys = np.floor(density * (v + (axis if vertical is None else vertical))).astype(int)
    size = density * SPAN
    result = np.empty((len(ys), len(xs)), np.float32)
    for col in np.unique(xs // size):
        for row in np.unique(ys // size):
            ix, iy = xs // size == col, ys // size == row
            result[np.ix_(iy, ix)] = depth_tile(col, row, density)[
                np.ix_(ys[iy] % size, xs[ix] % size)
            ]
    return result


@cache
def through_roads():
    features = json.loads(
        gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
    )
    return STRtree(
        [
            LineString(paths[0])
            for tags, paths in features
            if tags.get("highway") in ("primary", "secondary", "tertiary")
        ]
    )


def check_parked_spaces(venue, sites):
    roads = through_roads()
    footprints = []
    for u, v, _, heading in sites:
        car = rotate(box(-2.2, -0.92, 2.2, 0.92), heading * 360 / 32)
        footprint = translate(car, *world((u, v)))
        if any(footprint.intersects(other) for other in footprints):
            raise ValueError(f"{venue}: overlapping parked cars at {u}, {v}")
        if footprint.distance(roads.geometries[roads.nearest(footprint)]) < 3:
            raise ValueError(
                f"{venue}: parked car encroaches on a through road at {u}, {v}"
            )
        footprints.append(footprint)
