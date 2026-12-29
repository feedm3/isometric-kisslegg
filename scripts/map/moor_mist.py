"""Bake terrain-aware morning mist and the navigable edge in town-camera pixels."""

import gzip
import json
from pathlib import Path

import cv2
import numpy as np
from raster import project
from regional_pack import height_grid
from scipy.ndimage import (
    binary_fill_holes,
    distance_transform_edt,
    gaussian_filter,
    label,
)
from shapely import LineString, Point, Polygon, box, contains_xy, get_coordinates
from venue_survey import solid_faces

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "public/map"
STEP = 32
CELL = 512
BACKGROUND = (237, 238, 229)
# Projected extent of the bottling hall, storage tanks and returns yard.
# The site sits in the existing terrain apron. The eastern tanks meet the
# fog over the L 330 traffic handoff.
KRUMBACH = Polygon(
    [(-8144, 2771), (-8541, 2812), (-8674, 3211), (-8072, 3225), (-7899, 2875)]
)


def distance(mask):
    return distance_transform_edt(~mask) * STEP


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def survey(outline, x, y):
    """Use only the committed survey cells intersecting the simulation area."""
    terrain = np.full(x.shape, np.nan)
    buildings = np.zeros(x.shape, bool)
    stride = CELL // STEP
    for row in range(0, len(y), stride):
        for col in range(0, x.shape[1], stride):
            left, top = x[row, col], y[row, col]
            if not outline.intersects(box(left, top, left + CELL, top + CELL)):
                continue
            path = MAP / f"regional-geometry/{left // CELL}/{top // CELL}.pack"
            with gzip.open(path) as source:
                pack = json.load(source)
            low, span, _ = pack[5]
            grid = height_grid(pack)
            terrain[row : row + stride, col : col + stride] = (
                low + grid[:-1:2, :-1:2] / 255 * span
            )
            points = [np.reshape(f[0], (-1, 4))[:, :2] for f in solid_faces(pack[3])]
            if points:
                faces = np.vstack(points)
                u, v = np.rint(faces.T / STEP).astype(int)
                valid = (u >= 0) & (u < stride) & (v >= 0) & (v < stride)
                buildings[row + v[valid], col + u[valid]] = True
    # Unmeasured cells are not low ground. Extend the nearest survey sample
    # so the relief filters never create a cliff along a cell boundary.
    nearest = distance_transform_edt(
        np.isnan(terrain), return_distances=False, return_indices=True
    )
    return terrain[tuple(nearest)], buildings


def lake_shores(outline, x, y):
    water = np.zeros(x.shape, bool)
    with gzip.open(ROOT / "data/osm/region.json.gz") as source:
        for tags, rings in json.load(source):
            if tags.get("natural") != "water" or len(rings[0]) < 10:
                continue
            lake = Polygon(np.column_stack(project(*np.asarray(rings[0]).T, 0))).buffer(
                0
            )
            if lake.area > 100000 and lake.intersects(outline):
                water |= contains_xy(lake, x, y)
    return water


def exits(outline):
    """Keep the original traffic cut hidden even where a farm extends the view."""
    rail = json.loads((ROOT / "src/data/railway.json").read_text())
    for path in rail.values():
        line = LineString([(x, y) for _, x, y, *_ in path])
        yield from get_coordinates(line.intersection(outline.boundary))
    road = MAP / "road-life"
    index = json.loads((road / "index.json").read_text())
    for name, l, t, r, b in index["patches"]:
        if not outline.boundary.intersects(box(l, t, r, b)):
            continue
        with gzip.open(road / f"{name}.pack") as source:
            header = json.loads(source.read(int.from_bytes(source.read(4), "little")))
            poses = np.frombuffer(
                source.read(header["poses"] * 6), dtype="<i2"
            ).reshape(-1, 3)
        xy = poses[:, :2] / index["positionScale"] + header["origin"]
        for lane in header["routes"]:
            if lane["length"] < 2:
                continue
            i = lane["offset"]
            line = LineString(xy[i : i + lane["length"]])
            yield from get_coordinates(line.intersection(outline.boundary))


def landscape(outline, x, y):
    inside = contains_xy(outline, x, y)
    shore = distance(~inside) - distance(inside)
    terrain, buildings = survey(outline, x, y)
    homes = buildings & inside
    roofs = distance(homes | (buildings & (distance(homes) < 245)))
    villages = np.zeros_like(inside)

    def mark(mask, p):
        row = round((p.y - y[0, 0]) / STEP)
        col = round((p.x - x[0, 0]) / STEP)
        if not (0 <= row < mask.shape[0] and 0 <= col < mask.shape[1]):
            raise ValueError(f"{p} lies outside the mist canvas")
        mask[row, col] = True

    for item in json.loads((ROOT / "src/data/settlements.json").read_text()):
        point = Point(item["point"])
        if outline.contains(point):
            mark(villages, point)
    # Wildlife and garden discoveries can sit well away from a building.
    # Give their camera targets the same clear approach as an outlying roof.
    for site in json.loads((ROOT / "src/data/resident-discoveries.json").read_text()):
        mark(homes, Point(site["point"]))
    roofs = np.minimum(roofs, distance(homes))
    # Sheltered hollows fill first. Reserve space around each village, barn
    # and lakeshore, then close narrow channels between neighbouring farms.
    relief = gaussian_filter(terrain, 3) - gaussian_filter(terrain, 25)
    fields = gaussian_filter(np.random.default_rng(42).normal(size=x.shape), [22, 33])
    bare = shore - 1420 + np.clip(relief * 49, -550, 560) + 330 * fields / fields.std()
    lakes = lake_shores(outline, x, y) & (shore > -480)
    core = np.maximum.reduce(
        [bare, 755 - roofs, 980 - distance(villages), 625 - distance(lakes)]
    )
    core = gaussian_filter(core, [8, 11])
    core = gaussian_filter(np.maximum(core, 510 - roofs), 4)
    joined = binary_fill_holes(
        distance_transform_edt(distance(core > 0) <= 680) * STEP > 680
    )
    groups, _ = label(joined)
    main = groups == groups[y.shape[0] // 2, x.shape[1] // 2]
    depth = gaussian_filter(distance(~main) - distance(main), 3)
    # Move the zero crossing to preserve the original illustrated area.
    rank = -int(inside.sum())
    depth -= np.partition(depth.ravel(), rank)[rank]
    crossings = np.zeros_like(inside)
    protected = np.zeros_like(inside)
    for p in exits(outline):
        mark(crossings, Point(p))
        # A vehicle disappears in this texel. Keep two more fully opaque
        # on each side, even where an exit lies directly beside a building.
        col = int((p[0] - x[0, 0]) // STEP)
        row = int((p[1] - y[0, 0]) // STEP)
        protected[row - 2 : row + 3, col - 2 : col + 3] = True
    return (
        depth,
        roofs,
        gaussian_filter(terrain, 2),
        shore,
        distance(crossings),
        # Feather along the road three times as far as across the narrow
        # gap between the traffic cut and the tanks.
        distance_transform_edt(~protected, sampling=(STEP, STEP / 3)),
    )


def noise(u, v):
    """Five octaves of rotated value noise, stable across export runs."""
    table = np.random.default_rng(71355).uniform(-1, 1, 65536)
    value = 0
    weight = 0.59
    for _ in range(5):
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        p, q = smooth(u - i), smooth(v - j)
        k = (i + j * 256) % 65536
        value += weight * (
            (table[k] * (1 - p) + table[(k + 1) % 65536] * p) * (1 - q)
            + (table[(k + 256) % 65536] * (1 - p) + table[(k + 257) % 65536] * p) * q
        )
        weight *= 0.58
        u, v = u * 1.78 + v * 1.05 + 25, v * 1.78 - u * 1.05
    return value


def mist(outline, terrain, bounds):
    left, top, right, bottom = bounds
    x, y = np.meshgrid(np.arange(left, right, STEP), np.arange(top, bottom, STEP))
    depth, roofs, height, shore, traffic, handoff = landscape(outline, x, y)
    yard = distance(contains_xy(KRUMBACH, x, y))
    depth = np.maximum(depth, 780 - yard)
    roofs = np.minimum(roofs, yard)
    u, v = x / STEP, y / STEP
    broad = noise(u / 34, v / 23)
    detail = noise(u / 16 + 1.35 * broad, v / 10 - 1.2 * broad)
    field = smooth((roofs - 140) / 1220)
    valley = np.clip((22 - height) / 25, -1, 1)
    shelter = smooth((depth + 800) / 950) * (1 - smooth((roofs - 115) / 500))
    haze = (
        depth
        - 25
        - field * (130 + 170 * valley)
        - 485 * broad
        - 138 * detail
        + 420 * shelter
    )
    spread = 555 + field * 595
    alpha = 1 - smooth((haze + 0.86 * spread) / (2.15 * spread))
    alpha *= 1 - 0.98 * smooth((depth - 150) / 400) * (1 - smooth((roofs - 95) / 240))
    # No hard tile edge or vehicle handoff may show through even at street zoom.
    visible = contains_xy(terrain, x, y)
    clearance = distance(~visible)
    fade = smooth((clearance - 96) / 430) * smooth(
        (traffic + np.minimum(shore, 0) - 144) / 430
    )
    # Just two samples separate the opaque cut from the tank lids. Widen
    # that transition towards the fields so the guard has no square edges.
    feather = 64 + 128 * smooth((yard - 64) / 128)
    approach = smooth((clearance - 96) / 105) * smooth(handoff / feather)
    fade = np.maximum(fade, approach * smooth((430 - yard) / 320))
    alpha = 1 - (1 - alpha) * fade
    # Use a simplified inland contour for camera constraints. This follows
    # concave bays and remains independent of the horizon's fine texture.
    rings, _ = cv2.findContours(
        np.uint8((depth > 380) & (distance(alpha > 0.53) > 96)),
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE,
    )
    ring = max(rings, key=cv2.contourArea).reshape(-1, 2) * STEP + [left, top]
    camera = Polygon(ring).simplify(38).exterior.coords
    # The outermost pixels match the plain CSS background on ultrawide screens.
    border = np.minimum.reduce([x - left, right - x - STEP, y - top, bottom - y - STEP])
    blend = (
        smooth((border - 96) / 1152)
        * smooth((depth + 2280) / 1350)
        * smooth((2440 - depth) / 950)
    )
    tone = (10 * broad + 5 * detail - 5) * blend
    light = (valley * 3 + 4 * broad) * blend
    rgb = BACKGROUND + np.stack([tone + light, tone, tone - light], axis=-1)
    pixels = np.dstack((rgb, 255 * alpha)).round().clip(0, 255).astype(np.uint8)
    return pixels, [[round(a), round(b)] for a, b in camera[:-1]]
