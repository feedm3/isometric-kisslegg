"""Bake swimming mallards into the same depth-clipped pose format as town figures."""

import json
import math
import struct
from functools import lru_cache
from itertools import groupby

import numpy as np
from figures import figure, save_figure_sheet, save_model_strip
from PIL import Image, ImageDraw
from pose_stream import write_poses
from raster import ground, project
from shapely import LineString, Point, Polygon
from sources import ROOT
from traffic import visible_pixels

CELL, DENSITY, COLUMNS = 64, 8, 16
ANCHOR = CELL // 2
POSITION_SCALE, HEADINGS = 4, 32
MALLARD_SCALE = 0.74  # Approximately 0.62 m from bill to tail.
PAINT = (
    "35624c",
    "edba57",
    "e9dfc6",
    "925b44",
    "b6ab93",
    "655343",
    "aa825a",
    "bd864e",
    "475989",
    "26242a",
)
GREEN, GOLD, CREAM, CHESTNUT, GREY, UMBER, FAWN, OCHRE, BLUE, INK = PAINT


@lru_cache(maxsize=2 * HEADINGS)
def mallard(drake, direction, scale=1):
    heading = math.tau * direction / HEADINGS
    pixels, depth, draw_oval = figure(
        heading,
        CELL * scale,
        DENSITY * scale,
        ANCHOR * scale,
        ANCHOR * scale,
        PAINT,
        shadow=False,
    )

    def oval(center, radius, colour, lean=0.0):
        draw_oval(
            tuple(value * MALLARD_SCALE for value in center),
            tuple(value * MALLARD_SCALE for value in radius),
            colour,
            lean,
        )

    # A narrow pair of curved surface ripples starts at the flanks and fans aft.
    wake = Image.new("1", (CELL * scale, CELL * scale))
    pen = ImageDraw.Draw(wake)
    co, si = math.cos(heading), math.sin(heading)
    ox, oy = project(0, 0, 0)
    for side in (-1, 1):
        outline = []
        for a, b in [
            (-0.02, 0.17),
            (-0.34, 0.27),
            (-0.88, 0.37),
            (-0.38, 0.32),
            (-0.13, 0.25),
        ]:
            x, y = project(
                (co * a - si * b * side) * MALLARD_SCALE,
                (si * a + co * b * side) * MALLARD_SCALE,
                0,
            )
            outline.append(
                (
                    (ANCHOR + (x - ox) * DENSITY) * scale,
                    (ANCHOR + (y - oy) * DENSITY) * scale,
                )
            )
        pen.polygon(outline, fill=1)
    ripple = np.asarray(wake)
    pixels[ripple], depth[ripple] = 1, 0.01
    oval((-0.26, 0, 0.13), (0.16, 0.092, 0.058), UMBER, -0.65)
    oval((-0.04, 0, 0.095), (0.285, 0.145, 0.112), GREY if drake else FAWN)
    oval((0.14, 0, 0.13), (0.151, 0.136, 0.14), CHESTNUT if drake else FAWN)
    for side in (-1, 1):
        oval((-0.083, side * 0.081, 0.155), (0.184, 0.067, 0.055), UMBER)
        # The white-edged blue speculum peeks out near the folded wing tip.
        oval((-0.151, side * 0.109, 0.183), (0.08, 0.033, 0.022), CREAM)
        oval((-0.151, side * 0.111, 0.191), (0.059, 0.032, 0.020), BLUE)
        if not drake:
            for x in (-0.051, 0.008, 0.061):
                oval((x, side * 0.094, 0.202), (0.025, 0.029, 0.009), FAWN)
    if drake:
        oval((0.174, 0, 0.234), (0.093, 0.099, 0.035), CREAM)
    oval((0.195, 0, 0.304), (0.113, 0.106, 0.119), GREEN if drake else FAWN)
    for side in (-1, 1):
        if not drake:
            oval((0.175, side * 0.097, 0.329), (0.072, 0.013, 0.017), UMBER)
        oval((0.235, side * 0.093, 0.331), (0.018, 0.016, 0.018), INK)
    oval((0.321, 0, 0.285), (0.094, 0.061, 0.031), GOLD if drake else OCHRE)
    pixels[depth < 0] = 0
    return pixels, depth


def swim_route(cx, cy, length, width, tilt):
    ring = []
    for i in range(96):
        angle = math.tau * i / 96
        a, b = length * math.cos(angle), width * math.sin(angle)
        ring.append(
            (
                cx + a * math.cos(tilt) - b * math.sin(tilt),
                cy + a * math.sin(tilt) + b * math.cos(tilt),
            )
        )
    return LineString([*ring, ring[0]])


def schlosspark_pond(features):
    water = [
        (Polygon(p), role)
        for tags, p, role in features
        if tags.get("natural") == "water"
    ]
    # OSM way 339607517 in the local metre grid.
    witness = Point(66, 336)
    matches = [
        ring for ring, role in water if role == "outer" and ring.contains(witness)
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected one Schlosspark pond at {witness}, found {len(matches)}"
        )
    pond = matches[0]
    for ring, role in water:
        if role == "inner" and pond.covers(ring):
            pond = pond.difference(ring)
    return pond


def bake_ducks(features, height, scene, scene_density, out):
    pond = schlosspark_pond(features)
    # Keep both loops in the open water between foreground crowns.
    swims = [swim_route(27, 329.5, 6, 1.8, 0.36), swim_route(71, 333, 4.5, 1.3, -0.09)]
    # Members of each group share a pace and keep their spacing around the loop.
    flock = [
        (0, True, 0.07),
        (0, False, 0.44),
        (1, False, 0.17),
        (1, True, 0.50),
        (1, False, 0.84),
    ]
    frames, anchors, codes = {}, [], []
    binary = bytearray()
    samples = (np.arange(CELL) + 0.5 - ANCHOR) / DENSITY
    tracks = {}
    for group, drake in dict.fromkeys((group, drake) for group, drake, _ in flock):
        path = swims[group]
        if not pond.covers(path.buffer(1)):
            raise ValueError(
                f"Swim loop {group} crosses the Schlosspark pond bank or an island"
            )
        count = math.ceil(path.length / 0.12)
        period = path.length / (0.46, 0.52)[group]
        tracks[group, drake] = {
            "offset": len(binary) // 6,
            "length": count,
            "period": round(period, 3),
        }
        obscured = []
        for step in range(count):
            at = path.length * step / count
            p = path.interpolate(at)
            before, after = (
                path.interpolate((at + delta) % path.length) for delta in (-0.08, 0.08)
            )
            heading = math.atan2(after.y - before.y, after.x - before.x)
            bearing = round(heading * HEADINGS / math.tau) % HEADINGS
            pixels, z = mallard(drake, bearing)
            level = ground(height, p.x, p.y)
            px, py = [round(v * POSITION_SCALE) for v in project(p.x, p.y, level)]
            anchors.append((px / POSITION_SCALE, py / POSITION_SCALE))
            rows = ((py / POSITION_SCALE + samples) * scene_density).astype(int)
            cols = ((px / POSITION_SCALE + samples) * scene_density).astype(int)
            mask = visible_pixels(z, level, scene[np.ix_(rows, cols)])
            body = pixels > 1  # Exclude the translucent wake.
            obscured.append(
                np.count_nonzero(mask & body) < 0.3 * np.count_nonzero(body)
            )
            key = np.where(mask, pixels, 0).astype(np.uint8).tobytes()
            frame = frames.setdefault(key, len(frames))
            if frame == len(codes):
                code = 1 + int(drake) * HEADINGS + bearing
                visible = np.count_nonzero(mask & (pixels != 0))
                codes.append(
                    0
                    if not visible
                    else code
                    if visible == np.count_nonzero(pixels)
                    else -code
                )
            binary.extend(struct.pack("<hhH", px, py, frame))
        # Include the seam of the loop when checking time behind a foreground tree.
        longest = max(
            (sum(1 for _ in run) for hidden, run in groupby(obscured * 2) if hidden),
            default=0,
        )
        if min(longest, count) * period / count > 3:
            raise ValueError(
                f"Swim loop {group} hides a mallard for over three seconds"
            )
    folder = out / "duck-art"
    folder.mkdir(exist_ok=True)
    (folder / "frames.bin").write_bytes(np.array(codes, dtype="<i2").tobytes())
    for drake in (False, True):
        for first in range(0, HEADINGS, 8):
            poses = [mallard(drake, i, scale=3)[0] for i in range(first, first + 8)]
            file = folder / f"{(int(drake) * HEADINGS + first) // 8}.rgba.webp"
            save_model_strip(poses, 8, file, PAINT, (208, 235, 219, 112))
    routes = [
        {"id": f"mallard-{i + 1}", **tracks[group, drake], "phase": phase}
        for i, (group, drake, phase) in enumerate(flock)
    ]
    frame = save_figure_sheet(
        frames, out / "ducks.webp", CELL, COLUMNS, PAINT, (208, 235, 219, 112)
    )
    write_poses(out / "ducks.bin", binary)
    margin = ANCHOR / DENSITY
    bounds = [
        *np.floor(np.min(anchors, axis=0) - margin),
        *np.ceil(np.max(anchors, axis=0) + margin),
    ]
    manifest = {
        "sheetPath": "ducks.webp",
        "bounds": list(map(int, bounds)),
        "models": {"folder": "duck-art", "columns": 8, "density": 24},
        "cell": CELL,
        "columns": COLUMNS,
        "density": DENSITY,
        "anchorX": ANCHOR,
        "anchorY": ANCHOR,
        "positionScale": POSITION_SCALE,
        "frame": frame,
        "routes": routes,
    }
    (ROOT / "src/data/ducks.json").write_text(json.dumps(manifest, indent=2) + "\n")
