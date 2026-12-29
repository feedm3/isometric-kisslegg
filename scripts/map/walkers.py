"""Bake foot-anchored walking poses on individual mapped pavements and paths."""

import json
import math
import struct
from functools import cache, lru_cache

import numpy as np
from figures import figure, save_model_strip, save_palette
from PIL import Image
from pose_stream import write_poses
from raster import HEIGHT, TOWN_MARGIN, WIDTH, ground, project
from roads import ROAD, sidewalk_sides, surfaces
from shapely import LineString, Point, Polygon, union_all
from shapely.ops import substring
from sources import ROOT
from traffic import visible_pixels

STEP = 0.14  # metres per pose; ten poses make a full left/right stride
DENSITY, CELL, COLUMNS, POSITION_SCALE = 3, 23, 128, 4
ANCHOR_X, ANCHOR_Y = 10, 19
# Jacket, trousers, complexion, hair/hat. Colours are mixed for the town palette.
WARDROBES = [
    ("bc6044", "575749", "dca883", "654631"),
    ("527986", "4d5356", "ba805a", "523f35"),
    ("c69747", "51575d", "edc19b", "8b6445"),
    ("7f626b", "4c5d5a", "996747", "3e3732"),
    ("4d8174", "555665", "e4b491", "c88e54"),
    ("c6b6a0", "59586a", "b87d5b", "70524b"),
]
# The shared town palette is also used by the schoolyard, Parkfest and shoppers.
MATERIALS = tuple(
    dict.fromkeys([c for look in WARDROBES for c in look] + ["443e38", "a77b51"])
)
STREET_OUTFITS = [
    *WARDROBES,
    ("664e39", "51575d", "edc19b", "654631"),
    ("798eaf", "555665", "996747", "3e3732"),
    ("ad858e", "4d5356", "b87d5b", "70524b"),
    ("596a54", "59586a", "dca883", "8b6445"),
    ("9f3f51", "51575d", "ba805a", "523f35"),
    ("ece0cc", "575749", "996747", "3e3732"),
    ("474852", "4c5d5a", "edc19b", "c88e54"),
    ("cb925e", "555665", "b87d5b", "70524b"),
    ("89a9a0", "4d5356", "dca883", "654631"),
]

STREET_MATERIALS = tuple(
    dict.fromkeys([*MATERIALS, *(colour for look in STREET_OUTFITS for colour in look)])
)


def public_walk(tags):
    access = tags.get("foot", tags.get("access", "yes"))
    return (
        access in {"yes", "permissive", "designated", "official"}
        and not any(k in tags for k in ("access:conditional", "foot:conditional"))
        and all(
            tags.get(k, "no") == "no" for k in ("bridge", "indoor", "tunnel", "area")
        )
    )


def walking_line(tags, points, side):
    if not public_walk(tags):
        raise ValueError(f"Check foot access or ground level on way {tags['osm_id']}")
    if side == "path":
        if tags.get("highway") != "footway" or tags.get("footway") == "crossing":
            raise ValueError(f"Expected a mapped footpath on {tags['osm_id']}")
        return LineString(points)
    sides = sidewalk_sides(tags)
    if side not in sides:
        raise ValueError(f"Missing {side} sidewalk on {tags['osm_id']}")
    # Reuse the mitered inner and outer edges actually painted on the map.
    strips = [poly for layer, poly in surfaces(tags, points) if layer == "sidewalk"]
    polygon = strips[sides.index(side)]
    inner, outer = np.split(polygon, 2)
    return LineString((inner + outer[::-1]) * 0.5)


def longest_clear_section(line, obstacles):
    # Break the walk at driveways, junctions and mapped barriers. The first
    # release stays on a single side, even where an actual crossing exists.
    clear = line.difference(obstacles)
    sections = clear.geoms if hasattr(clear, "geoms") else (clear,)
    segment = max(sections, key=lambda section: section.length)
    if segment.length < 15:
        raise ValueError("No continuous 15 m walking segment")
    if line.project(Point(segment.coords[0])) > line.project(Point(segment.coords[-1])):
        segment = LineString(segment.coords[::-1])
    return substring(segment, 1.5, segment.length - 1.5)


def building_clearance(models):
    # LoD2 roof faces cover the walls and overhanging eaves. Supplementary
    # models use the same roof representation, including holes in courtyards.
    roofs = [
        Polygon(rings[0][:, :2], [r[:, :2] for r in rings[1:]]).buffer(0)
        for _, faces, _, _ in models
        for kind, rings in faces
        if kind == 2
    ]
    return union_all(roofs).buffer(0.4)


def walking_obstacles(features, buildings):
    carriageways = []
    for tags, points, _ in features:
        kind = tags.get("highway")
        if kind in ROAD and kind not in {
            "footway",
            "cycleway",
            "path",
            "pedestrian",
            "steps",
        }:
            carriageways.append(LineString(points).buffer(ROAD[kind] / 2 + 0.4))
        elif tags.get("railway") == "rail":
            carriageways.append(LineString(points).buffer(2.0))
    return union_all([*carriageways, buildings])


def walking_routes(features, definitions, buildings=None):
    obstacles = walking_obstacles(features, buildings)
    ways = {t["osm_id"]: (t, p) for t, p, _ in features if "osm_id" in t}
    for route in definitions:
        tags, points = ways[route["way"]]
        line = walking_line(tags, points, route["side"])
        stops = [
            line.interpolate(line.project(Point(points[index]))).buffer(2)
            for index, _ in tags.get("walk_stops", [])
        ]
        section = longest_clear_section(
            line, union_all([obstacles, *stops]) if stops else obstacles
        )
        if route.get("reverse"):
            section = section.reverse()
        if limits := route.get("sectionMetres"):
            start, end = limits
            if not (0 <= start < end <= section.length):
                raise ValueError(f"Walk {route['id']} has invalid section limits")
            section = substring(section, start, end)
        yield route["id"], section


@lru_cache(maxsize=384)
def person(wardrobe, heading, stride, scale=1):
    """Ray-cast small shaded ellipsoids. Every painted sample carries world Z."""
    pixels, depth, oval = figure(
        heading * math.tau / 16,
        CELL * scale,
        DENSITY * scale,
        ANCHOR_X * scale,
        ANCHOR_Y * scale,
        STREET_MATERIALS,
    )
    jacket, legs, skin, hair = STREET_OUTFITS[wardrobe]
    phase = stride * math.tau / 10
    sway = math.sin(phase) if stride >= 0 else 0
    swing = math.cos(phase) if stride >= 0 else 0
    bob = 0.035 * abs(swing)
    for sign in (-1, 1):
        reach = sign * sway
        lift = 0.10 * max(0, sign * swing)
        oval(
            (0.15 * reach, sign * 0.13, 0.52 + lift / 2),
            (0.13, 0.125, 0.45),
            legs,
            -0.65 * reach,
        )
        oval(
            (0.32 * reach + 0.045, sign * 0.13, 0.12 + lift),
            (0.20, 0.115, 0.11),
            "443e38",
        )
        oval(
            (-0.15 * reach, sign * 0.30, 1.20 + bob),
            (0.115, 0.115, 0.30),
            jacket,
            0.56 * reach,
        )
        oval((-0.28 * reach, sign * 0.30, 0.96 + bob), (0.10, 0.10, 0.125), skin)
    oval((0, 0, 1.17 + bob), (0.24, 0.32, 0.42), jacket, 0.06)
    oval((0.03, 0, 1.64 + bob), (0.185, 0.185, 0.235), skin)
    oval((-0.014, 0, 1.75 + bob), (0.194, 0.193, 0.15), hair)
    if wardrobe in (6, 9, 12):
        oval((0.08, 0, 1.86 + bob), (0.25, 0.195, 0.055), jacket)
    if wardrobe in (1, 4, 8, 13):
        oval((-0.21, 0, 1.19 + bob), (0.135, 0.21, 0.235), "a77b51")
    return pixels, depth


DETAIL_SCALE = 8


@cache
def close_gait(wardrobe, heading, out):
    scale = DETAIL_SCALE
    poses = [person(wardrobe, heading, stride, scale)[0] for stride in range(-1, 10)]
    folder = out / "walker-art"
    folder.mkdir(exist_ok=True)
    save_model_strip(
        poses, len(poses), folder / f"{wardrobe}-{heading}.rgba.webp", STREET_MATERIALS
    )


def ground_poses(name, line, height):
    for distance in np.arange(0, line.length, STEP):
        p = line.interpolate(distance)
        prev = line.interpolate(max(0, distance - 0.4))
        nxt = line.interpolate(min(line.length, distance + 0.4))
        direction = round(math.atan2(nxt.y - prev.y, nxt.x - prev.x) * 16 / math.tau)
        # Interpolate DGM cell centres, as the ground shader does.
        i, j = p.x + 999.5, p.y + 999.5
        if not (0 <= i < 1999 and 0 <= j < 1999):
            raise ValueError(f"Walk {name} leaves surveyed terrain")
        h = ground(height, p.x, p.y)
        px, py = [round(s * POSITION_SCALE) for s in project(p.x, p.y, h)]
        sx, sy = px / POSITION_SCALE, py / POSITION_SCALE
        radius = CELL / DENSITY
        if not (
            TOWN_MARGIN + radius < sx < WIDTH - TOWN_MARGIN - radius
            and TOWN_MARGIN + radius < sy < HEIGHT - TOWN_MARGIN - radius
        ):
            raise ValueError(f"Walk {name} leaves the detailed town")
        yield px, py, h, direction


def save_walkers(frames, details, bodies, binary, out):
    """Keep each stride once, followed by opaque cutouts for its hidden samples."""
    codes = sorted(bodies)
    index = {code: i for i, code in enumerate(codes)}
    cells = [bodies[code] for code in codes]
    cuts = []
    remap = []
    for raw, code in zip(frames, details, strict=True):
        body = index[abs(code)]
        if code >= 0:
            remap.append(body)
            continue
        remap.append(len(cells))
        cuts.append(body)
        # Palette entry 1 is the translucent shadow. Entry 2 erases both
        # shadow and clothing completely where foreground scenery hides them.
        original = np.frombuffer(cells[body], np.uint8)
        visible = np.frombuffer(raw, np.uint8)
        hidden = (original != 0) & (visible == 0)
        if not np.array_equal(np.where(hidden, 0, original), visible):
            raise ValueError("A walker mask changed the underlying stride")
        cells.append((hidden.astype(np.uint8) * 2).tobytes())

    grid = np.frombuffer(b"".join(cells), np.uint8).reshape(-1, CELL, CELL)
    y, x = np.where(np.any(grid, axis=0))
    left, top = int(x.min()), int(y.min())
    width, height = int(np.ptp(x)) + 1, int(np.ptp(y)) + 1
    sheet = Image.new("P", (COLUMNS * width, math.ceil(len(cells) / COLUMNS) * height))
    for i, cell in enumerate(grid[:, top : top + height, left : left + width]):
        sheet.paste(
            Image.frombytes("P", (width, height), cell.tobytes()),
            ((i % COLUMNS) * width, (i // COLUMNS) * height),
        )
    poses = np.frombuffer(binary, dtype="<u2").reshape(-1, 3)
    poses[:, 2] = np.asarray(remap, dtype="<u2")[poses[:, 2]]
    save_palette(sheet, out / "walkers.webp", STREET_MATERIALS)
    write_poses(out / "walkers.bin", binary)
    (out / "walker-models.bin").write_bytes(np.array(codes, dtype="<i2").tobytes())
    return {
        "frame": {"left": left, "top": top, "width": width, "height": height},
        "firstCut": len(codes),
        "cuts": cuts,
    }


def bake_walks(features, height, world, world_density, models, out):
    definitions = json.loads((ROOT / "data/walks.json").read_text())
    if len(definitions) > len(STREET_OUTFITS):
        raise ValueError("Assign each pedestrian route its own outfit")
    frames = {}
    details = []
    bodies = {}
    binary = bytearray()
    routes = []
    paths = []
    advances = {
        route["id"]: route["phaseAdvance"]
        for route in definitions
        if "phaseAdvance" in route
    }
    col_centres = (np.arange(CELL) + 0.5 - ANCHOR_X) / DENSITY
    row_centres = (np.arange(CELL) + 0.5 - ANCHOR_Y) / DENSITY
    for name, line in walking_routes(features, definitions, building_clearance(models)):
        poses = list(ground_poses(name, line, height))
        paths.append(poses)
        routes.append({"id": name, "length": len(poses)})
        if name in advances:
            routes[-1]["phaseAdvance"] = advances[name]
    for returning in (False, True):
        for route_index, (poses, route) in enumerate(zip(paths, routes, strict=True)):
            count = len(poses)
            route["returnOffset" if returning else "offset"] = len(binary) // 6
            # A clearly visible starting point is also a good first view for
            # readers who leave motion paused.
            target_start = (0.18 + (route_index * 0.39) % 0.65) * (count - 1)
            best_distance = math.inf
            for index in range(count):
                physical = count - 1 - index if returning else index
                px, py, h, direction = poses[physical]
                sx, sy = px / POSITION_SCALE, py / POSITION_SCALE
                heading = (direction + (8 if returning else 0)) % 16
                stride = -1 if index in (0, count - 1) else index % 10
                pixels, z = person(route_index, heading, stride)
                cols = ((sx + col_centres) * world_density).astype(int)
                rows = ((sy + row_centres) * world_density).astype(int)
                mask = visible_pixels(z, h, world[np.ix_(rows, cols)])
                sprite = pixels.copy()
                sprite[~mask] = 0
                candidate_distance = abs(physical - target_start)
                if (
                    not returning
                    and candidate_distance < best_distance
                    and np.count_nonzero(sprite > 1)
                    >= 0.98 * np.count_nonzero(pixels > 1)
                ):
                    route["startPose"] = physical
                    best_distance = candidate_distance
                key = sprite.tobytes()
                frame = frames.setdefault(key, len(frames))
                if frame == len(details):
                    wardrobe = route_index
                    code = 1 + (wardrobe * 16 + heading) * 11 + stride + 1
                    if sprite.any():
                        bodies[code] = pixels.tobytes()
                        details.append(
                            code if np.array_equal(sprite, pixels) else -code
                        )
                        close_gait(wardrobe, heading, out)
                    else:
                        bodies[0] = key
                        details.append(0)
                binary.extend(struct.pack("<hhH", px, py, frame))
            if not returning:
                if "startPose" not in route:
                    raise ValueError(f"Walk {route['id']} needs a visible start")
                x, y = np.array(poses)[:, :2].T / POSITION_SCALE
                radius = CELL / DENSITY
                route["bounds"] = [
                    math.floor(min(x) - radius),
                    math.floor(min(y) - radius),
                    math.ceil(max(x) + radius),
                    math.ceil(max(y) + radius),
                ]
    manifest = {
        "step": STEP,
        "cell": CELL,
        "columns": COLUMNS,
        "density": DENSITY,
        "positionScale": POSITION_SCALE,
        "anchorX": ANCHOR_X,
        "anchorY": ANCHOR_Y,
        "routes": routes,
        **save_walkers(frames, details, bodies, binary, out),
    }
    (ROOT / "src/data/walks.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    # Repaint the walkers from the cached town survey without the tile bake.
    from building_supplement import models as supplementary_models
    from landscape import buildings
    from sources import CACHE, OSM

    height = np.load(CACHE / "town-height.npy", mmap_mode="r")
    models = buildings()
    models.extend(
        supplementary_models(
            (565, 5292),
            lambda x, y: height[int(y + 1000), int(x + 1000)],
            (0, 0, WIDTH, HEIGHT),
        )
    )
    depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    bake_walks(
        json.loads(OSM.read_text()),
        height,
        depth,
        depth.shape[1] // WIDTH,
        models,
        ROOT / "public/map",
    )
