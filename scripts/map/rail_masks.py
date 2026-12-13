"""Bake sparse foreground cutouts along the through tracks outside the station."""

import gzip
import json
import math
from functools import lru_cache

import numpy as np
from numba import njit
from railway import lines
from raster import AZIMUTH, HEIGHT, SCALE, TOWN_MARGIN, WIDTH, C, D, project
from region_scene import SpatialIndex, Terrain, add_survey
from region_sources import cells, inverse
from regional_traffic import BLOCK, survey_depth
from scipy.ndimage import binary_dilation, distance_transform_edt, map_coordinates
from shapely import Point
from sources import CACHE, ORIGIN, ROOT
from train_models import CELL, DENSITY, LENGTHS, carriage

OUT = ROOT / "public/map/rail-masks"
SPAN, STEPS = 128, 4
SLOTS = SPAN * STEPS
CLEAR, HIDDEN = 0, 1
PARTS = ("rear", "coach", "front")


def depth_window(tile, town, x, y):
    """Assemble only the current track section plus its largest possible coach."""
    relief, ground = town
    margin = CELL // (2 * DENSITY) + 2
    l, t = math.floor(x.min()) - margin, math.floor(y.min()) - margin
    r, b = math.ceil(x.max()) + margin, math.ceil(y.max()) + margin
    depth = np.empty(((b - t) * 2, (r - l) * 2), np.float32)
    for bx in range(l // BLOCK, (r - 1) // BLOCK + 1):
        for by in range(t // BLOCK, (b - 1) // BLOCK + 1):
            d, ox, oy = tile(bx, by)
            a, z = max(l, bx * BLOCK), max(t, by * BLOCK)
            c, e = min(r, (bx + 1) * BLOCK), min(b, (by + 1) * BLOCK)
            depth[2 * (z - t) : 2 * (e - t), 2 * (a - l) : 2 * (c - l)] = d[
                2 * (z - oy) : 2 * (e - oy), 2 * (a - ox) : 2 * (c - ox)
            ]
    # Match the blend of the town and regional layers on the raster boundary.
    a, z, c, e = max(l, 0), max(t, 0), min(r, WIDTH), min(b, HEIGHT)
    if a < c and z < e:
        sx = a + (np.arange((c - a) * 2) + 0.5) / 2
        sy = z + (np.arange((e - z) * 2) + 0.5) / 2
        d = relief.shape[1] // WIDTH
        fine = relief[np.ix_((sy * d).astype(int), (sx * d).astype(int))]
        edge = np.minimum(
            np.minimum(sx, WIDTH - 1 - sx), np.minimum(sy, HEIGHT - 1 - sy)[:, None]
        )
        target = depth[2 * (z - t) : 2 * (e - t), 2 * (a - l) : 2 * (c - l)]
        # A projected railway segment interpolates its two endpoint heights.
        # Only actual roofs and crowns occlude a coach on that segment.
        ex, ny = inverse(sx, sy[:, None], fine)
        bare = map_coordinates(
            ground, [ny + 999.5, ex + 999.5], order=1, mode="nearest"
        )
        town_objects = np.where(fine > bare + 0.4, fine, -10000)
        # The map opacity ramps across this same transition. Pick the dominant layer.
        np.copyto(target, town_objects, where=edge >= TOWN_MARGIN / 2)
    return depth, l, t


@lru_cache(maxsize=256)
def silhouette(kind, part, heading):
    px, py, z, _ = carriage(
        kind, part != "coach", (heading + (128 if part == "rear" else 0)) % 256
    )
    body = np.zeros((CELL, CELL), bool)
    body[py, px] = True
    heights = np.zeros((CELL, CELL), np.float32)
    heights[py, px] = z
    # The filtered outline of the 16x artwork reaches a fraction of a base
    # sample past its 2x model. Extend that nearest surface through the edge.
    y, x = np.where(binary_dilation(body, iterations=2))
    yy, xx = distance_transform_edt(~body, return_distances=False, return_indices=True)
    return x, y, heights[yy[y, x], xx[y, x]]


@njit(cache=True)
def blocked(depth, x, y, z, elevation, col, row):
    result = np.empty(x.size, np.bool_)
    for i in range(x.size):
        result[i] = depth[row + y[i], col + x[i]] > elevation + z[i] + 0.07
    return result


def pack_mask(x, y, hidden):
    if not hidden.any():
        return b""
    if hidden.all():
        return None
    cols, rows = x[hidden], y[hidden]
    l, t, r, b = cols.min(), rows.min(), cols.max() + 1, rows.max() + 1
    pixels = np.zeros((b - t, r - l), bool)
    pixels[rows - t, cols - l] = True
    return (
        bytes((l, t, r - l, b - t)) + np.packbits(pixels, bitorder="little").tobytes()
    )


def section(tile, town, kind, section_id, rail, path, start, station_length):
    step = (section_id * SLOTS + np.arange(SLOTS)) / STEPS
    valid = (
        (step >= rail[0, 0] - 0.125)
        & (step <= rail[-1, 0] + 0.125)
        & ((step < 0) | (step > station_length))
    )
    if not valid.any():
        return
    step = step[valid]
    # Match the browser's chord between couplers. The projected separation
    # includes track grade, so use the same screen endpoints for the heading.
    xy = np.array(path.coords)
    metres = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))] - start

    def endpoint(d):
        x, y = (np.interp(d, rail[:, 0], axis) for axis in rail[:, 1:3].T)
        ex, ny = (np.interp(d, metres, axis) for axis in xy.T)
        return x, y, (project(ex, ny, 0)[1] - y) / (D * SCALE)

    depth, l, t = depth_window(tile, town, *endpoint(step)[:2])
    mapping = np.zeros((3, SLOTS), dtype="<u2")
    records = {b"": CLEAR, None: HIDDEN}
    for p, part in enumerate(PARTS):
        if kind == "bodo" and part == "coach":
            continue
        half = LENGTHS[kind][int(part == "coach")] / 2
        ax, ay, az = endpoint(step - half)
        bx, by, bz = endpoint(step + half)
        angle = np.arctan2((ay - by) / C, bx - ax) - AZIMUTH
        headings = (np.floor(angle * 64 / math.pi + 0.5).astype(int) * 2) % 256
        height = (az + bz) / 2
        col = np.floor(ax + bx - 2 * l + 0.5).astype(int) - CELL // 2
        row = np.floor(ay + by - 2 * t + 0.5).astype(int) - CELL // 2
        masks = []
        for h, z, cx, cy in zip(headings, height, col, row):
            u, v, roof = silhouette(kind, part, h)
            key = pack_mask(u, v, blocked(depth, u, v, roof, z, cx, cy))
            masks.append(records.setdefault(key, len(records)))
        mapping[p, valid] = masks
    if not mapping.any():
        return
    raw = bytearray(mapping.tobytes())
    for record in list(records)[2:]:
        raw.extend(record)
    return gzip.compress(raw, compresslevel=6, mtime=0)


def bake(terrain, objects):
    railways = json.loads((ROOT / "src/data/railway.json").read_text())
    town = tuple(
        np.load(CACHE / name, mmap_mode="r")
        for name in ("town-depth.npy", "town-height.npy")
    )
    tile = survey_depth(terrain, objects, objects_only=True)
    OUT.mkdir(exist_ok=True)
    known = {}
    for kind, path, station in lines():
        print(f"Baking {kind} countryside visibility", flush=True)
        rail = np.array(railways[kind])
        start = path.project(Point(station.coords[0]))
        present = []
        for index in range(
            math.floor(rail[0, 0] / SPAN), math.floor(rail[-1, 0] / SPAN) + 1
        ):
            result = section(
                tile,
                town,
                kind,
                index,
                rail,
                path,
                start,
                math.floor(station.length * STEPS) / STEPS,
            )
            if result is not None:
                (OUT / f"{kind}-{index}.pack").write_bytes(result)
                present.append(index)
        known[kind] = present
    (ROOT / "src/data/rail-masks.json").write_text(
        json.dumps(known, separators=(",", ":")) + "\n"
    )
    pages = {f"{kind}-{page}.pack" for kind, pages in known.items() for page in pages}
    for old in OUT.glob("*.pack"):
        if old.name not in pages:
            old.unlink()


if __name__ == "__main__":
    # Include adjacent survey cells: a foreground crown can project over the
    # train from beyond a railway or a cell boundary.
    relevant = set()
    for _, path, _ in lines():
        for d in np.arange(0, path.length, 30):
            x, y = path.interpolate(d).coords[0]
            for dx in (-150, 150):
                for dy in (-150, 150):
                    relevant.add(
                        (
                            math.floor((ORIGIN[0] + x + dx - 1000) / 2000) * 2 + 1,
                            math.floor((ORIGIN[1] + y + dy) / 2000) * 2,
                        )
                    )
    tiles = sorted(relevant.intersection(cells()))
    terrain = Terrain(cells())
    for e, n in tiles:
        terrain.add(e, n)
    objects = SpatialIndex()
    add_survey(terrain, objects, SpatialIndex(), tiles)
    bake(terrain, objects)
