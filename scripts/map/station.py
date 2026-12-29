"""Bake the Kißlegg platform tracks and miniature trains from the town OSM extract."""

import gzip
import json
import math
import struct

import numpy as np
from lossless_webp import save_lossless_webp
from PIL import Image, ImageDraw
from platform_models import save_platform_models, station_geometry
from pose_stream import pose_deltas
from raster import HEIGHT, TOWN_MARGIN, WIDTH
from region_scene import SpatialIndex, Terrain, add_survey
from region_sources import inverse
from regional_traffic import BLOCK, road_surface, survey_depth
from shapely import LineString, Point, box, get_coordinates, line_interpolate_point
from sources import CACHE, OSM, ROOT
from track_art import track_shapes
from train_models import CELL, DENSITY, PADDING, carriage, formation
from vehicle_art import train_art

# Signed, connected OSM ways in travel order. Each stop is the matching
# railway=stop node from the same extract, in the atlas's local survey metres.
TRACKS = [
    (
        "ice",
        [-1382377055, -119895157],
        5538865683,
    ),
    (
        "bodo",
        [
            847730112,
            660915397,
            546128575,
            972066808,
            847730106,
            847730113,
            11252411,
        ],
        5538865682,
    ),
    (
        "arverio",
        [119895130, 972066812, 972066811, 972066810, 972066809, 778326144],
        6187747980,
    ),
]
YARD = box(-139, 690, 440, 765)
# Separate running sections end before the next shared switch.
RUNNING_LIMITS = {
    "ice": box(-150, 500, 447, 855),
    "bodo": box(-150, 710, 820, 975),
    "arverio": box(-139, 715, 650, 840),
}
STEP = 0.25
CAMERA_STRIDE = 64  # one projected camera anchor every 16 metres


def track_line(ways, ids, kind):
    coords = []
    for way in ids:
        points = ways[abs(way)][:: 1 if way > 0 else -1]
        if coords and coords[-1] != points[0]:
            raise ValueError(f"Disconnected railway at OSM way {abs(way)}")
        coords.extend(points[1:] if coords else points)
    return LineString(coords).intersection(RUNNING_LIMITS[kind])


def samples(line, distances):
    return get_coordinates(line_interpolate_point(line, distances))


def bake(terrain, objects):
    out = ROOT / "public/map/station"
    out.mkdir(exist_ok=True)
    town_height = np.load(CACHE / "town-height.npy", mmap_mode="r")
    town_depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    tile = survey_depth(terrain, objects)
    features = json.loads(OSM.read_text())

    # Match the regional/town blend used by the road baker. All foreground
    # queries use the same height buffer for the track and rolling stock.
    def foreground(x, y):
        bx = np.floor_divide(x, BLOCK).astype(int)
        by = np.floor_divide(y, BLOCK).astype(int)
        z = np.empty(x.shape, np.float32)
        for i, j in set(zip(bx.flat, by.flat)):
            mask = (bx == i) & (by == j)
            data, left, top = tile(int(i), int(j))
            z[mask] = data[
                ((y[mask] - top) * 2).astype(int), ((x[mask] - left) * 2).astype(int)
            ]
        edge = np.minimum.reduce([x, y, WIDTH - 1 - x, HEIGHT - 1 - y])
        inside = edge > 0
        if inside.any():
            d = town_depth.shape[1] // WIDTH
            fine = town_depth[(y[inside] * d).astype(int), (x[inside] * d).astype(int)]
            z[inside] += np.clip(edge[inside] / TOWN_MARGIN, 0, 1) * (fine - z[inside])
        return z

    def project_xy(points):
        x, y, h, _ = road_surface(terrain, town_height, np.asarray(points))
        return np.column_stack([x, y]), h

    ways = {t["osm_id"]: p for t, p, _ in features if t.get("railway") == "rail"}
    stops = {
        node: points[index]
        for tags, points, _ in features
        for index, node in tags.get("rail_stops", [])
    }
    fine_depth = station_geometry(terrain)
    decor = track_art(features, ways, project_xy, foreground, fine_depth, out)
    services, bounds = bake_formations(
        fine_depth, ways, stops, project_xy, foreground, decor, out
    )
    stop_xy, _ = project_xy([stops[TRACKS[0][-1]]])
    bounds += [
        [d["left"], d["top"] - 25, d["left"] + d["width"], d["top"] + d["height"] + 25]
        for d in decor
        if d["density"] == 2
    ]
    (ROOT / "src/data/station.json").write_text(
        json.dumps(
            {
                "coachCell": CELL,
                "coachPadding": PADDING,
                "point": np.rint(stop_xy[0]).astype(int).tolist(),
                "bounds": bounds,
                "cameraStep": CAMERA_STRIDE * STEP,
                "services": services,
            },
            indent=2,
        )
        + "\n"
    )


def station_track_limits():
    return {
        abs(way): RUNNING_LIMITS[kind].union(YARD)
        for kind, ids, _ in TRACKS
        for way in ids
    }


def middle_track(strip, out, file):
    """Keep the cropped detail strip's exact map bounds at four samples per pixel."""
    middle = file.replace("track-detail-", "track-mid-")
    size = tuple(math.ceil(edge / 4) for edge in strip.size)
    # Average coverage across each group of fine rail/foreground samples.
    # A small RGBA palette keeps antialiased edges inexpensive to transfer.
    image = strip.resize(size, Image.Resampling.BOX)
    image.quantize(colors=255, method=Image.Quantize.FASTOCTREE).save(
        out / middle, format="WEBP", lossless=True
    )
    return middle


def track_art(features, ways, project_xy, foreground, fine_depth, out):
    # Render static detail into cropped strips. Only the painted pixels enter
    # the depth test, keeping both the strips and their decoded textures small.
    shapes = []

    def shape(points, colour, polygon=False, width=1):
        xy, _ = project_xy(points)
        shapes.append((xy, colour, polygon, width))

    for tags, points, _ in features:
        if tags.get("railway") == "platform" and tags.get("osm_id") in (
            120328707,
            215656724,
        ):
            shape(points, "#c9bfaa", True)
            shape(points, "#ede2c7", width=2)
    limits = station_track_limits()
    for way, points in ways.items():
        line = LineString(points).intersection(limits.get(way, YARD))
        if line.is_empty or line.geom_type != "LineString":
            continue
        shapes.extend(track_shapes(line, lambda xy, _: project_xy(xy)[0]))
    decor = []
    for span, density in ((256, 2), (64, 16)):
        # Composite each rail feature at its sampled height. Terrain tolerance
        # allows for the regional grid's ground interpolation between OSM vertices.
        allxy = np.vstack([s[0] for s in shapes])
        for left in range(
            math.floor(allxy[:, 0].min() / span) * span,
            math.ceil(allxy[:, 0].max() / span) * span,
            span,
        ):
            right = left + span
            relevant = [
                s
                for s in shapes
                if s[0][:, 0].min() <= right + 2 and s[0][:, 0].max() >= left - 2
            ]
            near = np.vstack(
                [
                    s[0][(s[0][:, 0] >= left - 12) & (s[0][:, 0] <= right + 12)]
                    for s in relevant
                ]
            )
            if not len(near):
                continue
            top = math.floor(near[:, 1].min()) - 16
            bottom = math.ceil(near[:, 1].max()) + 16
            im = Image.new("RGBA", (span * density, (bottom - top) * density))
            draw = ImageDraw.Draw(im)
            for pts, col, poly, width in relevant:
                local = list(map(tuple, (pts - [left, top]) * density))
                if poly:
                    draw.polygon(local, fill=col)
                else:
                    draw.line(local, fill=col, width=width * density // 2)
            rgba = np.array(im)
            row, col = np.where(rgba[:, :, 3] > 0)
            x = left + (col + 0.5) / density
            y = top + (row + 0.5) / density
            z = np.zeros_like(x)
            for _ in range(3):
                wx, wy = inverse(x, y, z)
                _, z = project_xy(np.column_stack([wx, wy]))
            if density == 2:
                blocker = foreground(x, y)
            else:
                blocker = fine_depth((left, top, right, bottom))[row, col]
                # South of the platform the original town/country blend owns
                # foreground depth across the map seam.
                town = y > 0
                if town.any():
                    blocker[town] = foreground(x[town], y[town])
            blocked = blocker > z + 0.32
            rgba[row[blocked], col[blocked], 3] = 0
            im = Image.fromarray(rgba)
            crop = im.getbbox()
            if crop:
                file = (
                    f"track-{left}.webp"
                    if density == 2
                    else f"track-detail-{left}.webp"
                )
                strip = im.crop(crop)
                if density == 2:
                    save_lossless_webp(strip, out / file)
                else:
                    strip.save(out / file, lossless=True)
                decor.append(
                    {
                        "file": file,
                        "density": density,
                        "left": left + crop[0] / density,
                        "top": top + crop[1] / density,
                        "width": (crop[2] - crop[0]) / density,
                        "height": (crop[3] - crop[1]) / density,
                        **({"middle": middle_track(strip, out, file)} if density == 16 else {}),
                    }
                )
    return decor


def pack_formations(poses, variants, template_count):
    # Consecutive cuts through the same carriage agree over most of its
    # silhouette. Store each mask byte across all cuts before the next byte.
    groups = [[] for _ in range(template_count)]
    for old_id, (base, mask) in enumerate(variants):
        groups[base].append((old_id, mask))
    remap = np.empty(len(variants), dtype="<u2")
    records = bytearray()
    clear_id = 0
    owners = {}
    for base, group in enumerate(groups):
        masks = []
        for old_id, mask in group:
            if mask:
                masks.append(mask)
            new_id = clear_id + len(masks) if mask else clear_id
            if new_id > 65535:
                raise ValueError("Too many train visibility variants")
            remap[old_id] = new_id
        # Opposite cabs can have identical cuts. Share the whole matrix
        # only when every column agrees, retaining each heading's own IDs.
        owner = owners.setdefault(tuple(masks), base) if masks else base
        records.extend(struct.pack("<HH", len(masks), owner))
        if masks and owner == base:
            matrix = np.frombuffer(b"".join(masks), np.uint8).reshape(len(masks), -1)
            records.extend(matrix.T.tobytes())
        clear_id += 1 + len(masks)
    rows = np.frombuffer(poses, "<u2").reshape(-1, 3).copy()
    rows[:, 2] = remap[rows[:, 2]]
    return gzip.compress(
        struct.pack("<I", rows.nbytes) + pose_deltas(rows) + records, mtime=0
    )


def bake_formations(fine_depth, ways, stops, project_xy, foreground, decor, out):
    # Store reusable unoccluded carriage images plus the occasional foreground
    # mask separately so a moving train never needs a full scene-sized canvas.
    frames, variants, poses, routes = {}, {}, bytearray(), []
    guides, bounds, platform = [], [], []
    for kind, ids, node in TRACKS:
        stop = stops[node]
        line = track_line(ways, ids, kind)
        if line.distance(Point(stop)) > 0.01:
            raise ValueError(f"Missing OSM stop {node}")
        distance = np.arange(0, line.length, STEP)
        xy, h = project_xy(samples(line, distance))
        tangents = samples(line, np.minimum(line.length, distance + 6)) - samples(
            line, np.maximum(0, distance - 6)
        )
        angles = np.rint(
            np.arctan2(tangents[:, 1], tangents[:, 0]) * 128 / math.tau
        ).astype(int)
        guides.append(
            {
                "id": kind,
                "stop": line.project(Point(stop)),
                "platformY": round(float(project_xy([stop])[0][0, 1])),
                "coaches": formation(kind),
                "length": float(distance[-1]),
                "points": np.rint(np.vstack([xy[::CAMERA_STRIDE], xy[-1]]))
                .astype(int)
                .tolist(),
            }
        )
        for start in range(0, len(xy), 512):
            section = xy[start : start + 513]
            bounds.append(
                [
                    *(np.floor(section.min(axis=0)) - PADDING).astype(int).tolist(),
                    *(np.ceil(section.max(axis=0)) + PADDING).astype(int).tolist(),
                ]
            )
        for part in ("rear", "coach", "front"):
            routes.append({"offset": len(poses) // 6, "length": len(distance)})
            coaches = guides[-1]["coaches"]
            for j, coach in enumerate(coaches):
                if part != (
                    "rear" if j == 0 else "front" if j == len(coaches) - 1 else "coach"
                ):
                    continue
                distance_at_stop = guides[-1]["stop"] + coach["shift"]
                sample = math.floor(distance_at_stop / STEP + 0.5)
                heading = int(
                    (2 * angles[sample] + (128 if part == "rear" else 0)) % 256
                )
                # Use the same fractional ground anchor as the browser's interpolated dwell pose.
                position = np.array(
                    [
                        np.interp(distance_at_stop, distance, np.rint(axis * 4) / 4)
                        for axis in xy.T
                    ]
                )
                platform.append(
                    (
                        routes[-1]["offset"] + sample,
                        (kind, part != "coach", heading),
                        position,
                        np.interp(distance_at_stop, distance, h),
                        f"{kind}-{j}",
                    )
                )
            for (sx, sy), elevation, angle in zip(xy, h, angles):
                heading = int((2 * angle + (128 if part == "rear" else 0)) % 256)
                key = (kind, part != "coach", heading)
                base = frames.setdefault(key, len(frames))
                px, py, height, _ = carriage(*key)
                sx, sy = round(sx * 4), round(sy * 4)
                cx = sx / 4 + (px + 0.5 - CELL / 2) / DENSITY
                cy = sy / 4 + (py + 0.5 - CELL / 2) / DENSITY
                front = foreground(cx, cy)
                visible = elevation + height + 0.07 >= front
                mask = (
                    b""
                    if visible.all()
                    else np.packbits(visible, bitorder="little").tobytes()
                )
                variant = variants.setdefault((base, mask), len(variants))
                poses.extend(struct.pack("<hhH", sx, sy, variant))
    print(
        f"{len(frames)} train templates, {len(variants)} visibility variants",
        flush=True,
    )
    columns = math.ceil(math.sqrt(len(frames)))
    # Crop the shared cell to the silhouette envelope of these actual headings.
    coords = [carriage(*key)[:2] for key in frames]
    l = min(p[0].min() for p in coords)
    t = min(p[1].min() for p in coords)
    w = max(p[0].max() for p in coords) - l + 1
    h = max(p[1].max() for p in coords) - t + 1
    sheet = Image.new("RGBA", (columns * w, math.ceil(len(frames) / columns) * h))
    for key, idx in frames.items():
        train_art(*key)
        px, py, _, rgb = carriage(*key)
        frame = np.zeros((h, w, 4), np.uint8)
        frame[py - t, px - l, :3] = rgb
        frame[py - t, px - l, 3] = 255
        sheet.paste(Image.fromarray(frame), ((idx % columns) * w, (idx // columns) * h))
    save_lossless_webp(sheet, out / "trains.webp")
    (out / "trains.pack").write_bytes(pack_formations(poses, variants, len(frames)))
    platform_models, platform_ground = save_platform_models(fine_depth, platform, out)
    manifest = {
        "step": STEP,
        "cell": CELL,
        "columns": columns,
        "platformModels": platform_models,
        "platformGround": platform_ground,
        "models": [f"{kind}-{int(cab)}-{heading}" for kind, cab, heading in frames],
        "maskBytes": [math.ceil(len(x) / 8) for x, _ in coords],
        "density": DENSITY,
        "frame": {"left": int(l), "top": int(t), "width": int(w), "height": int(h)},
        # Open pages from the first station export read the service table here.
        "services": [
            {key: guide[key] for key in ("id", "stop", "coaches", "platformY")}
            for guide in guides
        ],
        "routes": routes,
        "decor": decor,
    }
    (out / "index.json").write_text(json.dumps(manifest, separators=(",", ":")) + "\n")

    return guides, bounds


if __name__ == "__main__":
    terrain = Terrain([(565, 5292)])
    terrain.add(565, 5292)
    objects = SpatialIndex()
    add_survey(terrain, objects, SpatialIndex(), [(565, 5292)])
    bake(terrain, objects)
