"""Bake the Wallmusried circuit against the regional terrain and atlas camera."""

import gzip
import json

import numpy as np
from footprint import OUTLINE
from glider_models import fleet
from raster import SCALE, A, B, C, D, project
from region_scene import Terrain
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from sources import ORIGIN, ROOT
from world_time import WORLD_LOOP_SECONDS

# Seconds, east and north relative to (564000, 5289000), height above grass.
# Launch NW on the mown 30 strip. Return across the railway from ENE to 25.
# The large northern circuit and the short ground retrieve are illustrative.
CIRCUIT_SECONDS = WORLD_LOOP_SECONDS // 3
COURSE = [
    (0, 770, 186, 0),
    (3, 759, 193, 0),
    (6, 711, 225, 5),
    (12, 585, 309, 90),
    (20, 408, 427, 196),
    (26, 271, 520, 240),
    (34, 157, 669, 237),
    (42, 166, 845, 231),
    (53, 341, 1030, 220),
    (68, 686, 1115, 202),
    (85, 1095, 1055, 176),
    (98, 1380, 917, 151),
    (110, 1557, 710, 125),
    (121, 1600, 473, 97),
    (129, 1491, 470, 77),
    (139, 1268, 386, 48),
    (149, 1040, 291, 9),
    (153, 959, 257, 1),
    (155, 924, 243, 0),
    (160, 859, 216, 0),
    (165, 833, 205, 0),
    (170, 821, 200, 0),
    (180, 799, 191, 0),
    (189, 782, 182, 0),
    (193, 776, 182, 0),
    (198, 770, 186, 0),
    (CIRCUIT_SECONDS, 770, 186, 0),
]
STEP = 0.5


def mowing(terrain):
    # The northwest strip is visible on the DOP20. The landing strip follows
    # OSM way 865115894. Leave the surveyed lane through the field exposed.
    offset = np.array([564000, 5289000]) - ORIGIN[:2]
    ways = json.loads(gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes()))
    lanes = []
    strips = [((477, 388), (785, 185)), ((716, 156), (980, 266))]
    area = LineString([strips[0][0], strips[0][1], strips[1][1]]).envelope.buffer(100)
    for tags, parts in ways:
        if "highway" not in tags:
            continue
        for part in parts:
            points = np.asarray(part) - offset
            if (
                len(points) < 2
                or points[:, 0].min() > 1100
                or points[:, 0].max() < 350
                or points[:, 1].min() > 500
                or points[:, 1].max() < 0
            ):
                continue
            lane = LineString(points)
            if area.intersects(lane):
                lanes.append(lane.buffer(3.5))
    roads = unary_union(lanes)
    swaths = []
    for start, end in strips:
        start, end = np.array(start), np.array(end)
        vector = end - start
        side = np.array([-vector[1], vector[0]]) / np.linalg.norm(vector)
        for i in range(6):
            a, b = (i - 3) * 4.5, (i - 2) * 4.5
            patch = Polygon(
                [start + a * side, end + a * side, end + b * side, start + b * side]
            ).difference(roads)
            for polygon in getattr(patch, "geoms", [patch]):
                if polygon.area < 1:
                    continue
                xy = np.array(polygon.segmentize(18).exterior.coords) + offset
                e, n = xy.T
                pixels = np.column_stack(project(e, n, terrain.at(e, n)))
                swaths.append((i % 2, pixels))
    vertices = np.vstack([p for _, p in swaths])
    left, top = np.floor(vertices.min(axis=0)).astype(int)
    width, height = np.ceil(vertices.max(axis=0) - [left, top]).astype(int)
    paths = []
    for color, points in swaths:
        coords = " ".join(f"{x - left:.1f},{y - top:.1f}" for x, y in points)
        paths.append(
            f'<polygon fill="{["#90a467", "#99ad70"][color]}" points="{coords}"/>'
        )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">'
        + "".join(paths)
        + "</svg>"
    )
    (ROOT / "public/map/gliders/grass.svg").write_text(svg)
    return list(map(int, (left, top, width, height)))


def bake():
    key = np.array(COURSE, float)
    time = key[:, 0]
    xy = key[:, 1:3]
    slopes = np.gradient(xy, time, axis=0)
    slopes[[0, -2, -1]] = 0
    track = CubicHermiteSpline(time, xy, slopes)
    height = PchipInterpolator(time, key[:, 3])
    t = np.arange(0, time[-1], STEP)
    east, north = track(t).T
    east += 564000 - ORIGIN[0]
    north += 5289000 - ORIGIN[1]
    terrain = Terrain([(563, 5288), (565, 5290)])
    for e in (563, 565):
        for n in (5288, 5290):
            terrain.add(e, n)
    ground = terrain.at(east, north)
    lift = height(t)
    models = fleet()
    slot_seconds = CIRCUIT_SECONDS // len(models)
    ground_track = np.column_stack((east, north))
    # The whole wingspan clears the other airframes during launch, landing and
    # retrieval. Vertical separation is deliberately unnecessary on this course.
    for slot in range(1, len(models)):
        offset = round(slot * slot_seconds / STEP)
        relative = ground_track - np.roll(ground_track, offset, axis=0)
        movement = np.roll(relative, -1, axis=0) - relative
        movement_squared = np.sum(movement * movement, axis=1)
        closest = np.divide(
            -np.sum(relative * movement, axis=1),
            movement_squared,
            out=np.zeros(len(relative)),
            where=movement_squared > 0,
        ).clip(0, 1)
        separation = np.linalg.norm(relative + closest[:, None] * movement, axis=1)
        if separation.min() < 24:
            raise ValueError("Two gliders occupy the same part of the course")
    # Aloft the glide is independent of small hollows in the ground below.
    blend = np.minimum(lift / 65, 1)
    z = ground + lift + blend * (ground[0] - ground)
    x, y = project(east, north, z)
    _, shadow_y = project(east, north, ground)
    velocity = track(t, 1)
    speed = np.linalg.norm(velocity, axis=1)
    heading = np.arctan2(velocity[:, 1], velocity[:, 0])
    heading[speed < 0.01] = np.arctan2(7, -11)
    heading = np.unwrap(heading)
    pitch = np.arctan2(np.gradient(z, STEP), np.maximum(speed, 1))
    pitch[speed < 0.01] = 0
    roll = np.clip(np.arctan(speed * np.gradient(heading, STEP) / 9.81), -0.65, 0.65)
    roll *= np.minimum(lift / 16, 1)
    poses = np.column_stack(
        (x, y, shadow_y, np.degrees(heading), np.degrees(pitch), np.degrees(roll))
    )
    footprint = Polygon(OUTLINE)
    if not np.isfinite(poses).all() or not all(
        footprint.contains(Point(a, b)) for a, b in zip(x, y)
    ):
        raise ValueError("Flight outside the surveyed atlas")
    # Local camera vectors for east, north and up. The third component points
    # towards the viewer for sorting opaque model surfaces.
    camera = [
        [SCALE * A, -SCALE * C * B, -D * B],
        [-SCALE * B, -SCALE * C * A, -D * A],
        [0, -SCALE * D, C],
    ]
    directory = ROOT / "public/map/gliders"
    directory.mkdir(exist_ok=True)
    pack = {
        "attitudes": poses[:, 2:].round(2).tolist(),
        "camera": camera,
        "models": models,
        "grass": mowing(terrain),
    }
    (directory / "flight.bin").write_bytes(
        gzip.compress(json.dumps(pack, separators=(",", ":")).encode(), mtime=0)
    )
    # Section bounds include every wingtip and the near-ground shadow.
    bounds = []
    for section in np.array_split(np.vstack([poses, poses[0]]), 24):
        bounds.append(
            [
                int(np.floor(section[:, 0].min() - 95)),
                int(np.floor(section[:, 1].min() - 95)),
                int(np.ceil(section[:, 0].max() + 95)),
                int(np.ceil(section[:, 1].max() + 180)),
            ]
        )
    manifest = {
        "step": STEP,
        "track": poses[:, :2].round(2).tolist(),
        "fleet": [
            {
                "id": "segelflug-" + m["name"].lower().replace(" ", "-"),
                "name": m["name"],
                "launch": slot * slot_seconds,
            }
            for slot, m in enumerate(models)
        ],
        "point": poses[0, :2].round().astype(int).tolist(),
        "bounds": bounds,
    }
    (ROOT / "src/data/gliders.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    bake()
