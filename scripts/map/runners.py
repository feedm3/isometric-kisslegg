"""Bake footpath runs and a shared warm-up lap on the atlas clock."""

import gzip
import json
import math

import numpy as np
from driver_journeys import simplify
from shapely import LineString, Polygon
from shapely.ops import substring
from sources import OSM, ROOT
from venue_bake import Scene
from venue_survey import pixel
from walkers import public_walk, walking_obstacles, walking_routes
from world_time import WORLD_LOOP_SECONDS

# Strava Year in Sport 2024, p. 12. Individual training speeds are illustrative.
METRES_PER_SECOND = 1000 / 382
FPS = 16
# OSM way, distance from its first vertex, repetitions per world, pace factor,
# start time on the local circuit. Avoid carriageways and rail crossings.
RUNS = {
    "parklauf": (1218931120, 12, 8, 1.04, 7),
    # Finish before the walking party farther south on this same path.
    "lauf-zellersee": (42378358, 25, 12, 1.0, 9),
    "lauf-ach": (41731412, 79, 10, 0.94, 43),
}
RAMP = 1.2
TURN = 0.75


def footpaths(features):
    ways = {
        tags["osm_id"]: (tags, paths[0])
        for tags, paths in json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        if tags.get("highway") == "footway"
    }
    walks = walking_routes(features, json.loads((ROOT / "data/walks.json").read_text()))
    obstacles = walking_obstacles(features, None)
    others = [line for _, line in walks]
    for name, (way, start, repeats, factor, offset) in RUNS.items():
        tags, points = ways[way]
        # Check the dated regional way against the pavement actually painted in town.
        (town,) = [
            t for t, p, _ in features if p == points and t.get("highway") == "footway"
        ]
        if not public_walk(tags) or not public_walk(town):
            raise ValueError(f"{name}: check foot access")
        period = WORLD_LOOP_SECONDS / repeats
        length = METRES_PER_SECOND * factor * (period / 2 - RAMP - TURN)
        line = LineString(points)
        path = substring(line, start, start + length)
        # Reserve the walking section and a turn buffer on the lake approach.
        if way == 42378358 and path.distance(substring(line, 114, 195)) < 5:
            raise ValueError(f"{name}: leave room for the Zellersee walking group")
        if (
            abs(path.length - length) > 0.01
            or path.intersects(obstacles)
            or any(path.distance(other) < 1 for other in others)
        ):
            raise ValueError(
                f"{name}: check path length, junctions and pedestrian clearance"
            )
        others.append(path)
        yield name, path, period, offset


def warmup(features):
    # Local metre coordinates from DOP20. The north straight is a sprint strip.
    # Round the four corners inside the grass, without assuming a 400 m track.
    pitch = Polygon([(643, 17), (750, 22), (753, -43), (646, -48)])
    lap = pitch.buffer(-14).buffer(12).exterior
    if not any(
        t.get("leisure") == "pitch" and Polygon(p).contains(lap) for t, p, _ in features
    ):
        raise ValueError("Warm-up must stay on the playing field")
    return lap


def leg(time, period, length):
    """Accelerate from a planted turn and brake over the same distance."""
    half = period / 2
    travel = half - TURN
    speed = length / (travel - RAMP)
    t = time % half
    if t < RAMP:
        distance = speed * t**2 / (2 * RAMP)
    elif t < travel - RAMP:
        distance = speed * (t - RAMP / 2)
    else:
        distance = length - speed * max(0, travel - t) ** 2 / (2 * RAMP)
    turn = max(0, t - travel) / TURN
    if time >= half:
        return length - distance, 1 + turn
    return distance, turn


def run(path, period, offset, shade):
    count = round(period * FPS)
    strides = round(path.length / 1.92)
    for i in range(count):
        time = (i / FPS + offset) % period
        if path.is_ring:
            distance, turn = time / period * path.length, 0
        else:
            distance, turn = leg(time, period, path.length)
        point = path.interpolate(distance)
        before = path.interpolate(max(0, distance - 1))
        after = path.interpolate(min(path.length, distance + 1))
        angle = math.atan2(after.y - before.y, after.x - before.x)
        heading = 2 * round(16 * angle / math.tau + 8 * turn)
        # One full gait per stride, including at the seam of a closed circuit.
        steps = distance / path.length * strides
        phase = round(12 * (-steps if turn == 1 else steps)) % 12
        if not path.is_ring and min(distance, path.length - distance) < 0.10:
            phase = 12
        yield (*pixel((point.x, point.y)), "runner", shade, heading, phase, 0)


def main():
    features = json.loads(OSM.read_text())
    views = {}
    courses = [
        *footpaths(features),
        ("sportplatzrunde", warmup(features), WORLD_LOOP_SECONDS / 6, 11),
    ]
    for shade, (key, path, period, offset) in enumerate(courses):
        scene = Scene(key)
        poses = list(run(path, period, offset, shade))
        scene.track(key, period, poses)
        if path.is_ring:
            scene.track("laufpartner", period, run(path, period, offset - 1, shade + 1))
        anchors = np.array([p[:2] for p in [*poses, poses[0]]])
        anchors = np.rint(anchors * scene.position_scale) / scene.position_scale
        camera = [
            [i / FPS, *anchors[i].round(3).tolist()]
            for i in simplify(anchors, 0, len(poses))
        ]
        views[key] = dict(
            **scene.save(camera[0][1:], sheet_name="actors.rgba.webp"), camera=camera
        )
    (ROOT / "src/data/runs.json").write_text(
        json.dumps(views, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
