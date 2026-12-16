"""Round trips on directed public streets with synchronized off-car errands."""

import gzip
import json
import math
from functools import cache
from itertools import pairwise

import numpy as np
from authored_traffic import FPS, schedule_phase
from road_lanes import permission
from shapely import LineString, Point
from shopping import rounded
from sources import ROOT
from venue_models import BOX_REACH, cast
from venue_survey import pixel, world
from world_time import WORLD_LOOP_SECONDS


@cache
def streets():
    return [
        (tags, LineString(points[0]))
        for tags, points in json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        if tags.get("highway")
        in ("unclassified", "residential", "service", "tertiary", "secondary")
    ]


def directed_road(start, end):
    from traffic import path

    # Split the closest ways at the actual driveway, even when the OSM
    # segment has no junction for several hundred metres.
    stops = [Point(world(p)) for p in (start, end)]
    ways = streets()
    nearest = [
        min(range(len(ways)), key=lambda i: ways[i][1].distance(p)) for p in stops
    ]
    graph, nodes = {}, [None, None]
    # Include both ends even for a trip between villages.
    corridor = LineString(stops)
    for i, (tags, line) in enumerate(ways):
        if line.distance(corridor) > 1100:
            continue
        coords = list(line.coords)
        insertions = {}
        for j, index in enumerate(nearest):
            if index != i:
                continue
            d = line.project(stops[j])
            pos = tuple(line.interpolate(d).coords[0])
            nodes[j] = pos
            segment = min(
                range(len(coords) - 1),
                key=lambda k: LineString(coords[k : k + 2]).distance(Point(pos)),
            )
            insertions.setdefault(segment, []).append((d, pos))
        vertices = [coords[0]]
        for k, b in enumerate(coords[1:]):
            vertices.extend(pos for _, pos in sorted(insertions.get(k, [])))
            vertices.append(b)
        for reverse in (False, True):
            if permission(tags, reverse):
                pts = vertices[::-1] if reverse else vertices
                for a, b in pairwise(pts):
                    if a != b:
                        graph.setdefault(a, []).append(b)
    centre = LineString(path(graph, *nodes))
    lane = centre.offset_curve(-1.25, join_style="round")
    return list(lane.coords)


def back_out(points):
    bay, aisle, next_point = np.asarray(points[:3], dtype=float)
    direction = next_point - aisle
    behind = aisle - 4.2 * direction / np.linalg.norm(direction)
    return rounded([bay, aisle, behind], 2.4)


def leg(start, end, speed, heading_span):
    road = directed_road(start[-1], end[-1])
    reverse = back_out([world(p) for p in start[:3]])
    behind = reverse.coords[-1]
    points = [
        behind,
        *(world(p) for p in start[1:-1]),
        *road,
        *(world(p) for p in reversed(end[:-1])),
    ]
    forward = rounded(points, 2.4)
    backing = reverse.length / 1.65
    # Accelerate and brake for two seconds at each end of the forward leg.
    driving = forward.length / speed + 2
    duration = backing + 1 + driving

    def pose(fraction):
        time = fraction * duration
        if time <= backing + 1:
            u, v, heading = sample(reverse, min(time / backing, 1))
            return u, v, heading + 16
        t = time - backing - 1
        if t < 2:
            distance = speed * t**2 / 4
        elif driving - t < 2:
            distance = forward.length - speed * (driving - t) ** 2 / 4
        else:
            distance = speed * (t - 1)
        return sample(forward, distance / forward.length, heading_span)

    return duration, pose


def sample(line, fraction, span=0.1):
    d = np.clip(fraction, 0, 1) * line.length
    xy = line.interpolate(d).coords[0]
    a = line.interpolate(max(0, d - span))
    b = line.interpolate(min(line.length, d + span))
    h = round(math.atan2(b.y - a.y, b.x - a.x) * 32 / math.tau)
    return *pixel(xy), h


def tour(
    scene,
    car_role,
    colour,
    start,
    walk_start,
    stops,
    *,
    reservations,
    speed,
    period=WORLD_LOOP_SECONDS,
    start_seconds=None,
    reservations_only=False,
):
    pizza = car_role == "punto"
    bays = [start, *(bay for bay, _ in stops)]
    # Index incoming legs by destination, including the return to bay zero.
    # Follow the chord between the axles of the estate car. A short
    # tangent can swing sideways for one frame at a tight driveway bend.
    heading_span = 1.25 if cast(car_role, colour, 0, 0)[0] == "wagon" else 0.1
    legs = [leg(bays[i - 1], bay, speed, heading_span) for i, bay in enumerate(bays)]
    walks = [
        rounded([world(p) for p in points], 0.4)
        for points in [walk_start, *(walk for _, walk in stops)]
    ]
    doorsteps = {}
    if pizza:
        # Stand opposite the driver, one arm's reach either side of the
        # cartons. Swapping the carrier must leave the stack in place.
        for i, line in enumerate(walks[1:], 1):
            _, _, approach = sample(line, 1)
            angle = approach * math.tau / 32
            offset = 2 * BOX_REACH * np.array([math.cos(angle), math.sin(angle)])
            doorsteps[i] = pixel(line.coords[-1] + offset), approach

    # Each drive ends at the next bay. The last leg returns to the kitchen
    # or the shopper's home. Keep all actors on the same sub-second timeline.
    home_walk = walks[0].length / 1.35
    stages = [("load", home_walk, 0), ("board", 2 if pizza else 1, 0)]
    for i, line in enumerate(walks[1:], 1):
        walk = line.length / 1.35
        stages.extend(
            [
                ("drive", legs[i][0], i),
                ("walk", walk, i),
                ("visit", 5 if pizza else 20, i),
                ("back", walk, i),
                ("board", 2, i),
            ]
        )
    stages.extend([("drive", legs[0][0], 0), ("home", home_walk, 0), ("park", 6, 0)])
    times = np.cumsum([0, *(duration for _, duration, _ in stages)])
    if times[-1] + 1 / FPS >= period:
        raise ValueError(f"Venue tour {scene.key} exceeds its {period}s slot")
    cars, people, receivers = [], [], []
    for tick in range(math.ceil(times[-1] * FPS) + 1):
        elapsed = min(tick / FPS, times[-1] - 1e-6)
        index = np.searchsorted(times[1:], elapsed, side="right")
        stage, duration, stop = stages[index]
        f = (elapsed - times[index]) / duration
        if stage == "drive":
            u, v, heading = legs[stop][1](f)
        elif stop:
            u, v, heading = legs[stop][1](1)
        else:
            u, v, heading = legs[1][1](0)
        hatch = int(
            pizza
            and (
                (stage == "load" and f > 0)
                or (stage == "board" and not stop and f < 0.6)
                or (stage == "walk" and f < 0.25)
            )
        )
        cars.append((u, v, car_role, colour, heading, hatch, 0))
        who = None
        line = walks[stop]
        if stage in ("load", "walk"):
            progress = f
            who = "boxes" if pizza else "shopper" if stop else "courier"
        elif stage in ("back", "home"):
            progress = 1 - f
            who = "courier" if pizza else "basket"
        elif stage == "visit":
            progress = 1
            if pizza:
                who = "handover" if f < 0.5 else "accept" if f < 0.65 else "wait"
        else:
            line = walks[0] if stage == "drive" else line
            progress = int(stage == "board" and not stop)
        px, py, h = sample(line, progress)
        if stage in ("back", "home"):
            h += 16
        travel = f * line.length
        gait = 0 if stage == "visit" else round(travel * 12 / 1.4) % 12
        people.append((px, py, who, 3, h, gait, 0))
        if pizza:
            doorstep, approach = doorsteps[stop or 1]
            receiver = None
            if stage == "walk" or (stage == "visit" and f < 0.35):
                receiver = "wait"
            elif stage == "visit":
                receiver = "accept" if f < 0.5 else "handover"
            elif stage == "back" and f < 0.5:
                receiver = "handover"
            receivers.append((*doorstep, receiver, stop, approach + 16, 0, 0))
    car_id = car_role if start_seconds is None else scene.key + "-car"
    if cars[0][:2] != cars[-1][:2] or cars[0][4] != cars[-1][4]:
        raise ValueError(f"Disconnected wrap for {scene.key}")
    poses = np.array(
        [
            (*world((u, v)), heading * math.tau / 32)
            for u, v, _, _, heading, _, _ in cars
        ]
    )
    jump = np.max(np.linalg.norm(np.diff(poses[:, :2], axis=0), axis=1))
    if jump > speed / FPS + 0.3:
        raise ValueError(f"Disconnected path for {scene.key}: {jump:.2f} m")
    phase, stream = schedule_phase(poses, start_seconds or 0, reservations, scene.key, period)
    reservations.append(stream)
    print(
        scene.key, "returns home at", round(times[-1], 1), "s; phase", phase, flush=True
    )
    if reservations_only:
        return
    for name, samples in (
        (car_id, cars),
        (scene.key + "-driver", people),
        ("pizza-recipient", receivers),
    ):
        if not samples:
            continue
        scene.track(name, period, samples, sample_period=len(samples) / FPS)
        scene.routes[-1]["phase"] = phase / period
