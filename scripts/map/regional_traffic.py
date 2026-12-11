"""Bake local road traffic against the town and regional survey in small downloadable patches."""

import gzip
import hashlib
import itertools
import json
import math
import re
import struct
import tempfile
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from bridges import Deck
from footprint import OUTLINE
from home_traffic import home_courses
from lorry import CELL, truck
from PIL import Image
from rail_crossings import rail_reservations, validate_authored_crossings
from raster import HEIGHT, TOWN_MARGIN, WIDTH, project
from region_osm import OUTPUT
from region_scene import road_bridge_blockers, survey_sprites
from region_sources import inverse
from road_itineraries import FPS, covered_span, directed_edges, fleet, plan_courses
from shapely import Polygon, intersects_xy, line_locate_point, points
from sources import CACHE, ROOT
from traffic import POSITION_SCALE, car
from vehicle_art import road_art
from world_time import WORLD_LOOP_SECONDS

HEADINGS = 32
KINDS = ("car", "wagon", "truck")
PATCH = 1536  # native pixels
BLOCK = 256  # reusable depth tile, plus the sprite radius on each edge
PAD = CELL // 4 + 1
OUT = ROOT / "public/map/road-life"
RESERVATION_SOURCES = tuple(
    ROOT / "data/road-reservations" / f"{name}.npz"
    for name in ("concrete", "residents", "shopping", "venues")
)
RAIL_TIMETABLE_SOURCES = (
    ROOT / "data/osm/rail-crossings.json",
    ROOT / "src/data/railway-turnbacks.json",
    ROOT / "src/data/station.json",
)


def course_patches(out, patches):
    """Locate a vehicle after a clock jump without fetching all road geometry."""
    courses = defaultdict(list)
    for index, (name, *_) in enumerate(patches):
        with gzip.open(out / f"{name}.pack", "rb") as stream:
            size = struct.unpack("<I", stream.read(4))[0]
            for lane in json.loads(stream.read(size))["routes"]:
                first = lane["first"]
                end = first + lane["length"] - 1
                courses[lane["course"]].append((first, end, index))
    result = {}
    for course, lanes in sorted(courses.items()):
        spans = []
        for first, end, index in sorted(lanes):
            if spans and spans[-1][1:] == [first, index]:
                spans[-1][1] = end
            else:
                spans.append([first, end, index])
        result[course] = spans
    return result


def reservation_digest():
    digest = hashlib.sha256()
    for path in (*RESERVATION_SOURCES, *RAIL_TIMETABLE_SOURCES):
        digest.update(path.read_bytes())
    return digest.hexdigest()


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


def encode_schedules(schedules):
    """Keep the original Float64 triples and group like bytes for gzip."""
    header = [
        [course, {**schedule, "pace": len(schedule["pace"])}]
        for course, schedule in schedules.items()
    ]
    metadata = json.dumps(header, separators=(",", ":")).encode()
    points = np.concatenate([s["pace"] for s in schedules.values()], dtype="<f8")
    # Each row has 24 bytes (elapsed, pose, rate). Transposing isolates
    # repeated high bytes without rounding times after a parked interval.
    columns = points.view(np.uint8).T.tobytes()
    return gzip.compress(struct.pack("<I", len(metadata)) + metadata + columns, mtime=0)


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
    features = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    decks = {
        tags["osm_id"]: Deck(
            tags,
            rings[0],
            lambda x, y: road_surface(terrain, town_height, np.array([[x, y]]))[2][0],
        )
        for tags, rings in features
        if covered_span(tags) and "osm_id" in tags
    }
    deck_ribbons = {
        key: deck.line.buffer(min(deck.left, -deck.right), cap_style="flat")
        for key, deck in decks.items()
    }
    outline = Polygon(OUTLINE).buffer(PAD * 2)
    patches = defaultdict(list)
    schedules = {}
    reservations = reservation_digest()
    external = load_reservations()
    main = directed_edges(features)
    routes = plan_courses(main, terrain)
    routes.extend(home_courses(features, terrain, main))
    for course, path, kind, xy, edges, pace, step, laps, phases in fleet(
        routes, external
    ):
        sx, sy, h, weight = road_surface(terrain, town_height, xy)
        span = np.asarray([path[edge].deck or 0 for edge in edges])
        for key in sorted(set(span) - {0}):
            deck = decks[key]
            if not np.isfinite(deck.z).all():
                raise ValueError(f"Unsurveyed road deck on course {course}: {key}")
            on_deck = (span == key) & intersects_xy(deck_ribbons[key], *xy.T)
            if np.any(on_deck):
                h[on_deck] = deck.height(
                    line_locate_point(deck.line, points(xy[on_deck]))
                )
                sx[on_deck], sy[on_deck] = project(*xy[on_deck].T, h[on_deck])
        inside = np.isfinite(h) & intersects_xy(outline, sx, sy)
        if not inside.any():
            continue
        ready = np.column_stack(
            (
                sx,
                sy,
                h,
                rounding_headings(xy) + KINDS.index(kind) * HEADINGS,
                weight,
            )
        )
        # At wide zoom, a town course remains visible along its complete
        # itinerary regardless of where storage or street names divide it.
        schedules[course] = {
            "purpose": "home" if any(e.destination for e in path) else "through",
            "laps": laps,
            "step": step,
            "wideView": bool(
                np.any(inside & (sx >= 0) & (sx <= WIDTH) & (sy >= 0) & (sy <= HEIGHT))
            ),
            "pace": pace.tolist(),
            "phases": [[slot, phase / FPS] for slot, phase in phases],
        }
        labels = [(path[edge].name, path[edge].ref) for edge in edges]
        # Both packages encode the shared endpoint, but only the incoming
        # section owns it while painting. Separate stretches at real land bounds.
        inside_links = inside[:-1] & inside[1:]
        banks = np.flatnonzero(np.diff(np.r_[False, inside_links, False])).reshape(
            -1, 2
        )
        for first, last in banks:
            changes = [i for i in range(first + 1, last) if labels[i] != labels[i - 1]]
            cuts = sorted({*range(first, last, 275), *changes, last})
            for a, b in itertools.pairwise(cuts):
                mid = (a + b) // 2
                patch = (math.floor(sx[mid] / PATCH), math.floor(sy[mid] / PATCH))
                road, ref = labels[a]
                route = {
                    "name": road,
                    "ref": ref,
                    "kind": kind,
                    "course": course,
                    "first": a,
                    "town": bool(0 <= sx[mid] <= WIDTH and 0 <= sy[mid] <= HEIGHT),
                }
                patches[patch].append((route, ready[a : b + 1]))
    encoded_schedules = encode_schedules(schedules)
    schedule = f"schedules-{hashlib.sha256(encoded_schedules).hexdigest()[:12]}.pack"
    (out / schedule).write_bytes(encoded_schedules)

    index = []
    wide_view_patches = []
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
        if any(schedules[route["course"]]["wideView"] for route, _ in lanes):
            wide_view_patches.append(name)
        index.append(
            [
                name,
                math.floor(bounds[0]) - PAD,
                math.floor(bounds[1]) - PAD,
                math.ceil(bounds[2]) + PAD,
                math.ceil(bounds[3]) + PAD,
            ]
        )
    if reservation_digest() != reservations:
        raise ValueError("Road reservations changed during the bake")
    (out / "index.json").write_text(
        json.dumps(
            {
                "period": WORLD_LOOP_SECONDS,
                "schedule": schedule,
                "reservations": reservations,
                "cell": CELL,
                "headings": HEADINGS,
                "kinds": KINDS,
                "maskBytes": [(len(x) + 7) // 8 for x, _, _ in sprites],
                "positionScale": POSITION_SCALE,
                "patches": index,
                "wideViewPatches": wide_view_patches,
                "coursePatches": course_patches(out, index),
            },
            separators=(",", ":"),
        )
        + "\n"
    )
    print(
        f"Regional traffic: {len(patches)} patches; directional stretches by official road: {dict(sorted(ref_counts.items()))}",
        flush=True,
    )


def load_reservations():
    external = [(xy, None, radius) for xy, radius in rail_reservations(FPS)]
    samples = WORLD_LOOP_SECONDS * FPS
    for path in RESERVATION_SOURCES:
        with np.load(path) as data:
            xy, angles, radius = (data[key] for key in ("xy", "angles", "radius"))
        expected = (len(radius), samples)
        if (
            xy.shape != (*expected, 2)
            or angles.shape != expected
            or radius.shape != (expected[0],)
            or not np.isfinite(radius).all()
            or np.any(radius <= 0)
            or not np.isfinite(angles[np.isfinite(xy).all(axis=2)]).all()
        ):
            raise ValueError(f"Invalid road reservations: {path}")
        validate_authored_crossings(path.stem, xy, radius, FPS)
        for anchors, bearings, size in zip(xy, angles, radius, strict=True):
            direction = np.column_stack((np.cos(bearings), np.sin(bearings)))
            external.append((anchors, direction, "truck" if size > 4 else "car"))
    return external


def rounding_headings(xy):
    delta = np.gradient(xy, axis=0)
    return (
        np.rint(np.arctan2(delta[:, 1], delta[:, 0]) * HEADINGS / math.tau).astype(int)
        % HEADINGS
    )


def bake(terrain, objects):
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        stage = Path(folder)
        write_assets(terrain, objects, stage)
        index = OUT / "index.json"
        previous = json.loads(index.read_text()) if index.exists() else {}
        new_index = stage / "index.json"
        manifest = json.loads(new_index.read_text())
        current = {row[0] for row in manifest["patches"]}
        for asset in stage.iterdir():
            if asset != new_index:
                asset.replace(OUT / asset.name)
        new_index.replace(index)
        # Only retire files explicitly owned by the previous successful manifest.
        old_schedule = previous.get("schedule")
        if (
            old_schedule
            and old_schedule != manifest["schedule"]
            and re.fullmatch(r"schedules-[0-9a-f]{12}\.pack", old_schedule)
        ):
            (OUT / old_schedule).unlink(missing_ok=True)
        for name, *_ in previous.get("patches", []):
            if name not in current and re.fullmatch(
                r"-?\d+_-?\d+(?:_[0-9a-f]{12})?", name
            ):
                (OUT / f"{name}.pack").unlink(missing_ok=True)


if __name__ == "__main__":
    from region_scene import SpatialIndex, Terrain, add_survey
    from region_sources import cells

    tiles = cells()
    terrain = Terrain(tiles)
    for east, north in tiles:
        terrain.add(east, north)
    objects = SpatialIndex()
    add_survey(terrain, objects, SpatialIndex(), tiles)
    bake(terrain, objects)
