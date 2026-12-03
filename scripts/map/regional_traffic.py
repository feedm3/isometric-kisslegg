"""Bake local road traffic against the town and regional survey in small downloadable patches."""

import gzip
import hashlib
import itertools
import json
import math
import re
import struct
import tempfile
import zlib
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from lorry import CELL, truck
from PIL import Image
from pose_stream import read_poses
from raster import HEIGHT, TOWN_MARGIN, WIDTH, project
from region_osm import OUTPUT
from region_scene import road_bridge_blockers, survey_sprites
from region_sources import BOUNDS, inverse
from road_lanes import road_lanes
from scipy.spatial import cKDTree
from sources import CACHE, ROOT
from traffic import POSITION_SCALE, car
from vehicle_art import road_art

HEADINGS = 32
KINDS = ("car", "wagon", "truck")
STEP = 0.8
PATCH = 1536  # native pixels
BLOCK = 256  # reusable depth tile, plus the sprite radius on each edge
PAD = CELL // 4 + 1
OUT = ROOT / "public/map/road-life"


def templates(out):
    sprites = []
    sheet = Image.new("RGBA", (16 * CELL, len(KINDS) * HEADINGS // 16 * CELL))
    for kind, body in zip(KINDS, [(119, 158, 162), (187, 111, 77), (72, 126, 128)]):
        for heading in range(HEADINGS):
            angle = heading * math.tau / HEADINGS
            rgb, z = (
                truck(angle, body)
                if kind == "truck"
                else car(angle, body, kind == "wagon")
            )
            margin = (CELL - len(z)) // 2
            y, x = np.where(z > -99)
            rgba = np.dstack((rgb, np.uint8(z > -99) * 255))
            frame = len(sprites)
            road_art(f"road-{frame}", kind, heading, HEADINGS, body)
            sheet.paste(
                Image.fromarray(rgba),
                (frame % 16 * CELL + margin, frame // 16 * CELL + margin),
            )
            sprites.append((x + margin - CELL // 2, y + margin - CELL // 2, z[y, x]))
    sheet.save(out / "vehicles.webp", lossless=True, exact=True, method=6)
    return sprites


def survey_depth(terrain, objects, *, objects_only=False):
    bridges = road_bridge_blockers(terrain)

    @lru_cache(maxsize=32)
    def tile(bx, by):
        left, top = bx * BLOCK - PAD, by * BLOCK - PAD
        size = BLOCK + 2 * PAD
        if objects_only:
            depth = np.full((2 * size, 2 * size), -10000, np.float32)
        else:
            u, v = np.meshgrid(
                np.linspace(left, left + size, size // 8),
                np.linspace(top, top + size, size // 8),
            )
            elevation = 0
            for _ in range(3):
                x, y = inverse(u, v, elevation)
                elevation = np.nan_to_num(terrain.at(x, y))
            depth = np.array(
                Image.fromarray(elevation.astype("float32")).resize(
                    (2 * size, 2 * size), Image.Resampling.BILINEAR
                )
            )
        bounds = (left, top, left + size, top + size)
        for l, t, h, _, heights in itertools.chain(
            survey_sprites(objects.query(*bounds)), bridges.query(*bounds)
        ):
            x0, y0 = (l - left) * 2, (t - top) * 2
            x, y = max(x0, 0), max(y0, 0)
            r, b = (
                min(x0 + heights.shape[1], 2 * size),
                min(y0 + heights.shape[0], 2 * size),
            )
            if r > x and b > y:
                target = depth[y:b, x:r]
                np.maximum(
                    target, heights[y - y0 : b - y0, x - x0 : r - x0] + h, out=target
                )
        return depth, left, top

    return tile


def road_surface(terrain, town, xy):
    """Match the 64-native-pixel town/region transition of the tile compositor."""
    x, y = xy.T
    coarse = terrain.at(x, y)
    sx, sy = project(x, y, coarse)
    edge = np.minimum.reduce([sx, sy, WIDTH - 1 - sx, HEIGHT - 1 - sy])
    weight = np.where(
        (abs(x) < 999) & (abs(y) < 999), np.clip(edge / TOWN_MARGIN, 0, 1), 0
    )
    # DGM1 cell centres are offset by half a metre, as in the town ground painter.
    x = np.clip(x + 999.5, 0, 1998.999)
    y = np.clip(y + 999.5, 0, 1998.999)
    i, j = x.astype(int), y.astype(int)
    dx, dy = x - i, y - j
    fine = ((1 - dx) * town[j, i] + dx * town[j, i + 1]) * (1 - dy) + (
        (1 - dx) * town[j + 1, i] + dx * town[j + 1, i + 1]
    ) * dy
    height = coarse + weight * (fine - coarse)
    return *project(xy[:, 0], xy[:, 1], height), height, weight


def write_assets(terrain, objects, out):
    if (
        not (CACHE / "town-depth.npy").exists()
        or not (CACHE / "town-height.npy").exists()
    ):
        from build import main as build_town

        build_town()
    town_depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    town_height = np.load(CACHE / "town-height.npy", mmap_mode="r")
    depth_density = town_depth.shape[1] // WIDTH
    depth_tile = survey_depth(terrain, objects)
    sprites = templates(out)
    # All legacy cars are within ten native pixels of their ground anchor.
    # Measure each regional silhouette, then allow four pixels for filtering
    # and movement between the two adjacent placement records.
    legacy = read_poses(ROOT / "public/map/traffic.bin", "<i2")
    town = json.loads((ROOT / "src/data/atlas.json").read_text())["traffic"]
    core = cKDTree(legacy[:, :2] / town.get("positionScale", 1))
    clearance = {}
    for family, kind in enumerate(KINDS):
        samples = sprites[family * HEADINGS : (family + 1) * HEADINGS]
        radius = max(np.hypot(abs(x) + 1, abs(y) + 1).max() / 2 for x, y, _ in samples)
        clearance[kind] = 10 + radius + 4
    run = 0
    patches = defaultdict(list)
    features = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    for names, ref, kind, xy in road_lanes(features, terrain, town_height):
        sx, sy, h, weight = road_surface(terrain, town_height, xy)
        inside = (
            np.isfinite(h)
            & (sx >= BOUNDS[0])
            & (sx < BOUNDS[2])
            & (sy >= BOUNDS[1])
            & (sy < BOUNDS[3])
        )
        # The independently scheduled town cars own *all* approaches within
        # their projected footprint, including crossing streets with other names.
        near_core = (
            inside & (sx > -40) & (sx < WIDTH + 40) & (sy > -40) & (sy < HEIGHT + 40)
        )
        inside[near_core] &= (
            core.query(np.column_stack([sx[near_core], sy[near_core]]))[0]
            > clearance[kind]
        )
        dx, dy = np.gradient(xy, axis=0).T
        headings = (
            np.rint(np.arctan2(dy, dx) * HEADINGS / math.tau).astype(int) % HEADINGS
        )
        frames = headings + KINDS.index(kind) * HEADINGS
        # A clipped winding road can leave and reenter the atlas. Never teleport across that gap.
        splits = np.flatnonzero(np.diff(np.r_[False, inside, False])).reshape(-1, 2)
        for start, end in splits:
            if end - start < 25:
                continue
            total = int(end - start)
            phase = zlib.crc32(xy[start:end].tobytes()) / 2**32
            # One extra pose at each internal boundary lets the outgoing patch
            # interpolate exactly to the incoming patch's first ground anchor.
            labels = names[start:end]
            changes = np.flatnonzero(labels[1:] != labels[:-1]) + 1
            cuts = np.unique(np.r_[np.arange(0, total - 1, 450), changes, total - 1])
            for first, last in itertools.pairwise(cuts):
                first, stop = int(first), int(last) + 1
                mid = start + (first + stop) // 2
                patch = (math.floor(sx[mid] / PATCH), math.floor(sy[mid] / PATCH))
                section = slice(start + first, start + stop)
                poses = np.column_stack(
                    [values[section] for values in (sx, sy, h, frames, weight)]
                )
                route = {
                    "name": labels[first],
                    "ref": ref,
                    "kind": kind,
                    "run": run,
                    "first": first,
                    "total": total,
                    "phase": phase,
                }
                patches[patch].append((route, poses))
            run += 1

    index = []
    ref_counts = defaultdict(int)
    for (bx, by), lanes in sorted(patches.items()):
        origin = np.array([bx, by]) * PATCH
        tracks, records, masks = [], bytearray(), {}
        bounds = [math.inf, math.inf, -math.inf, -math.inf]
        for route, poses in lanes:
            for i, method in enumerate((min, min, max, max)):
                coords = poses[:, i % 2]
                bounds[i] = method(bounds[i], method(coords))
            tracks.append({**route, "offset": len(records) // 6, "length": len(poses)})
            if route["ref"]:
                ref_counts[route["ref"]] += 1
            for sx, sy, h, base, weight in poses:
                base = int(base)
                dx, dy, z = sprites[base]
                if weight < 1:
                    depth, left, top = depth_tile(
                        math.floor(sx / BLOCK), math.floor(sy / BLOCK)
                    )
                    front = depth[
                        round((sy - top) * 2) + dy, round((sx - left) * 2) + dx
                    ]
                if weight > 0:
                    cols = (
                        np.floor((sx + (dx + 0.5) / 2) * depth_density)
                        .astype(int)
                        .clip(0, town_depth.shape[1] - 1)
                    )
                    rows = (
                        np.floor((sy + (dy + 0.5) / 2) * depth_density)
                        .astype(int)
                        .clip(0, town_depth.shape[0] - 1)
                    )
                    fine = town_depth[rows, cols]
                    front = fine if weight == 1 else front + weight * (fine - front)
                visible = h + z + 0.06 >= front
                if visible.all():
                    frame = 1 + base
                elif not visible.any():
                    frame = 0
                else:
                    key = (
                        bytes([base])
                        + np.packbits(visible, bitorder="little").tobytes()
                    )
                    frame = len(sprites) + 1 + masks.setdefault(key, len(masks))
                records.extend(
                    struct.pack(
                        "<hhH",
                        round((sx - origin[0]) * POSITION_SCALE),
                        round((sy - origin[1]) * POSITION_SCALE),
                        frame,
                    )
                )
        header = json.dumps(
            {"origin": origin.tolist(), "poses": len(records) // 6, "routes": tracks},
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
        raw = struct.pack("<I", len(header)) + header + records + b"".join(masks)
        content = gzip.compress(raw, compresslevel=8, mtime=0)
        name = f"{bx}_{by}_{hashlib.sha256(content).hexdigest()[:12]}"
        (out / f"{name}.pack").write_bytes(content)
        index.append(
            [
                name,
                math.floor(bounds[0]) - PAD,
                math.floor(bounds[1]) - PAD,
                math.ceil(bounds[2]) + PAD,
                math.ceil(bounds[3]) + PAD,
            ]
        )
    (out / "index.json").write_text(
        json.dumps(
            {
                "cell": CELL,
                "headings": HEADINGS,
                "kinds": KINDS,
                "step": STEP,
                "positionScale": POSITION_SCALE,
                "patches": index,
            },
            separators=(",", ":"),
        )
        + "\n"
    )
    print(
        f"Regional traffic: {len(patches)} patches; directional stretches by official road: {dict(sorted(ref_counts.items()))}",
        flush=True,
    )


def bake(terrain, objects):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        stage = Path(folder)
        write_assets(terrain, objects, stage)
        index = OUT / "index.json"
        previous = json.loads(index.read_text())["patches"] if index.exists() else []
        new_index = stage / "index.json"
        current = {row[0] for row in json.loads(new_index.read_text())["patches"]}
        for asset in stage.iterdir():
            if asset != new_index:
                asset.replace(OUT / asset.name)
        new_index.replace(index)
        # Only retire files explicitly owned by the previous successful manifest.
        for name, *_ in previous:
            if name not in current and re.fullmatch(
                r"-?\d+_-?\d+(?:_[0-9a-f]{12})?", name
            ):
                (OUT / f"{name}.pack").unlink(missing_ok=True)
