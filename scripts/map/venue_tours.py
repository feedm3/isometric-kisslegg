"""Round trips on directed public streets with synchronized off-car errands."""

import gzip
import json
import math
from functools import cache
from itertools import pairwise

import numpy as np
from authored_traffic import FPS, reserve, schedule_phase
from road_lanes import permission
from shapely import LineString, Point
from shopping import rounded
from sources import ROOT
from venue_models import BOX_REACH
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
    for i, (tags, line) in enumerate(ways):
        if line.distance(stops[0]) > 1100:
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


def leg(start, end, speed):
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
        return sample(forward, distance / forward.length)

    return duration, pose


def sample(line, fraction):
    d = np.clip(fraction, 0, 1) * line.length
    xy = line.interpolate(d).coords[0]
    a = line.interpolate(max(0, d - 0.1))
    b = line.interpolate(min(line.length, d + 0.1))
    h = round(math.atan2(b.y - a.y, b.x - a.x) * 32 / math.tau)
    return *pixel(xy), h


def tour(
    scene,
    car_role,
    colour,
    start,
    end,
    walk_start,
    walk_end,
    *,
    reservations,
    start_seconds=None,
    visit_seconds=None,
    reservations_only=False,
):
    pizza = car_role == "punto"
    speed = 7.8 if pizza else 30 / 3.6
    out_time, outbound = leg(start, end, speed)
    in_time, inbound = leg(end, start, speed)
    walk = [
        rounded([world(p) for p in points], 0.4) for points in (walk_start, walk_end)
    ]
    if pizza:
        # Stand opposite the driver, one arm's reach either side of the
        # cartons. Swapping the carrier must leave the stack in place.
        _, _, approach = sample(walk[1], 1)
        angle = approach * math.tau / 32
        offset = 2 * BOX_REACH * np.array([math.cos(angle), math.sin(angle)])
        doorstep = pixel(world(walk_end[-1]) + offset)
    # At home the driver walks from the doorway to the car. At the destination
    # they walk from the car to the doorway, stay, and walk back.
    walk_a, walk_b = (p.length / 1.35 for p in walk)
    inside = 5 if pizza else 20
    if visit_seconds is not None:
        inside = visit_seconds - 2 * walk_b
        if inside <= 0:
            raise ValueError(f"{scene.key}: walk exceeds the parking stop")
    durations = [
        walk_a,
        2 if pizza else 1,
        out_time,
        walk_b,
        inside,
        walk_b,
        2,
        in_time,
        walk_a,
        6,
    ]
    times = np.cumsum([0, *durations])
    if times[-1] + 1 / FPS >= WORLD_LOOP_SECONDS:
        raise ValueError(f"Venue tour {scene.key} exceeds the world loop")
    cars, people, receivers = [], [], []
    for tick in range(math.ceil(times[-1] * FPS) + 1):
        elapsed = min(tick / FPS, times[-1] - 1e-6)
        stage = np.searchsorted(times[1:], elapsed, side="right")
        f = (elapsed - times[stage]) / durations[stage]
        if stage in (2, 7):
            u, v, heading = (outbound if stage == 2 else inbound)(f)
        elif stage in (3, 4, 5, 6):
            u, v, heading = outbound(1)
        else:
            u, v, heading = outbound(0)
        hatch = int(
            pizza
            and (
                (stage == 0 and f > 0)
                or (stage == 1 and f < 0.6)
                or (stage == 3 and f < 0.25)
            )
        )
        cars.append((u, v, car_role, colour, heading, hatch, 0))
        who = None
        if stage in (0, 8):
            line = walk[0]
            progress = f if stage == 0 else 1 - f
            who = (
                "boxes"
                if pizza and stage == 0
                else "basket"
                if not pizza and stage == 8
                else "courier"
            )
        elif stage in (3, 5):
            line = walk[1]
            progress = f if stage == 3 else 1 - f
            who = (
                ("boxes" if stage == 3 else "courier")
                if pizza
                else ("shopper" if stage == 3 else "basket")
            )
        else:
            line = walk[0] if stage in (1, 2, 7, 9) else walk[1]
            progress = 1 if stage in (1, 4) else 0
            if pizza and stage == 4:
                who = "handover" if f < 0.5 else "accept" if f < 0.65 else "wait"
        px, py, h = sample(line, progress)
        if stage in (5, 8):
            h += 16
        travel = f * line.length
        gait = 0 if stage == 4 else round(travel * 12 / 1.4) % 12
        people.append((px, py, who, 3, h, gait, 0))
        if pizza:
            receiver = None
            if stage == 3 or (stage == 4 and f < 0.35):
                receiver = "wait"
            elif stage == 4:
                receiver = "accept" if f < 0.5 else "handover"
            elif stage == 5 and f < 0.5:
                receiver = "handover"
            receivers.append((*doorstep, receiver, 1, approach + 16, 0, 0))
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
    phase, stream = schedule_phase(poses, start_seconds or 0, reservations, scene.key)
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
        scene.track(name, WORLD_LOOP_SECONDS, samples, sample_period=len(samples) / FPS)
        scene.routes[-1]["phase"] = phase / WORLD_LOOP_SECONDS
    if start_seconds is not None:
        return
    projected = np.array([(u, v, 0) for u, v, *_ in cars])
    positions = reserve(projected, phase)
    camera = [(i / FPS, u, v) for i, (u, v, _) in enumerate(positions)]

    # Simplify in time rather than just distance: both driveway waits survive.
    def simplify(first, last):
        a, b = np.array(camera[first]), np.array(camera[last])
        pts = np.array(camera[first : last + 1])
        ratio = (pts[:, 0] - a[0]) / (b[0] - a[0])
        error = np.linalg.norm(
            pts[:, 1:] - (a[1:] + ratio[:, None] * (b - a)[1:]), axis=1
        )
        i = int(np.argmax(error))
        if error[i] <= 0.6:
            return [first, last]
        return simplify(first, first + i)[:-1] + simplify(first + i, last)

    camera.append((WORLD_LOOP_SECONDS, *camera[0][1:]))
    return [[round(n, 3) for n in camera[i]] for i in simplify(0, len(camera) - 1)]
