"""Build closed right-hand drives, then reserve their world-time phases."""

import hashlib
import heapq
import itertools
import json
import math
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from ground_surfaces import surfaces
from road_lanes import SIDE_ROADS, permission, road_lanes
from roads import ROAD, main_road_ref
from shapely import LineString, Point, Polygon, STRtree, union_all
from shapely.ops import substring
from world_time import WORLD_LOOP_SECONDS

STEP = 0.8
FPS = 8
MAX_CRUISE_SPEED = 10.6
ROAD_ACCELERATION = 1.7
CAR_SWEEP = (3.15, 1.01)
TRUCK_SWEEP = (4.5, 1.32)
ROAD_CLASSES = {"primary", "secondary", "tertiary", "trunk", *SIDE_ROADS, "service"}
# The pinned OSM ways record asphalt and a 3 m carriageway on the named
# stretches. Keep one physical lane there and a cautious rural cruise.
SINGLE_LANE_PFAFFENWEILER = {33384753, 1264411023, 1352946017}
RURAL_CRUISE_PFAFFENWEILER = {*SINGLE_LANE_PFAFFENWEILER, 33384748}
PRIORITY_CONNECTORS = {"Pfaffenweiler", "Robert-Bosch-Straße", "Stolzenseeweg"}
# Preserve each direction of the intact L 265 carriageway across Herrenstraße
# and the two neighbouring Schloßstraße level crossings. The regular distant
# witnesses can miss the short stretches between junctions.
HERRENSTRASSE_THROUGH_WAY = 9702165
CORE_THROUGH_WAYS = {HERRENSTRASSE_THROUGH_WAY, 220038934, 1251530296}

# Distance from the surveyed approach, then shift forward/right into the
# paved swept area. Stolzenseeweg ends at mapped turning circle OSM 537019439.
COURT_TURNS = {
    42887687: (False, None, 4, 1),
    351949977: (True, 67, 0, 0),
}


def covered_span(tags):
    # The terrain baker can match the grade of every mapped, painted road
    # deck represented by a concrete way. Tunnels retain no projected lane.
    return tags.get("highway") in ROAD_CLASSES and tags.get("bridge", "no") != "no"


@dataclass
class Edge:
    start: tuple
    end: tuple
    name: str
    ref: str
    width: float
    speed: float
    truck: bool
    deck: int | None
    way: int | None

    @property
    def length(self):
        return math.dist(self.start, self.end)


def courtyard_turn(tags, points, spec):
    """Make a forward turn only inside the mapped road and DOP20 hardstanding."""
    reverse, distance, advance, right = spec
    approach = LineString(points[::-1] if reverse else points)
    distance = approach.length if distance is None else distance
    node = np.array(approach.interpolate(distance).coords[0])
    before = np.array(approach.interpolate(distance - 0.1).coords[0])
    forward = (node - before) / np.linalg.norm(node - before)
    left = np.array([-forward[1], forward[0]])
    start = node + advance * forward - right * left

    road = LineString(points)
    ribbon = road.buffer(ROAD[tags["highway"]] / 2)
    records, index = surfaces()
    neighbourhood = Point(*node).buffer(22)
    paved = [
        Polygon(records[i][1][0], records[i][1][1:])
        for i in index.query(neighbourhood, predicate="intersects")
    ]
    surface = union_all([ribbon, *paved])
    if tags.get("sidewalk") == "left":
        sidewalk = road.buffer(4.5, single_sided=True).difference(ribbon)
        surface = surface.difference(sidewalk)
    surface = surface.buffer(0.02)

    # Three forward arcs turn the vehicle around without reversing across a lane.
    radius = 4
    angles = [0, -math.pi / 3, 4 * math.pi / 3, math.pi]
    delta = np.zeros(2)
    samples = [node, start]
    for a, b in itertools.pairwise(angles):
        sign = 1 if b >= a else -1
        for t in np.linspace(a, b, math.ceil(abs(b - a) * radius / 0.35) + 1):
            shift = delta + sign * radius * np.array(
                [math.sin(t) - math.sin(a), math.cos(a) - math.cos(t)]
            )
            p = start + shift[0] * forward + shift[1] * left
            tangent = math.cos(t) * forward + math.sin(t) * left
            side = np.array([-tangent[1], tangent[0]])
            shape = Polygon(
                [
                    p + x * tangent + y * side
                    for x, y in (
                        (-2.24, -0.94),
                        (2.24, -0.94),
                        (2.24, 0.94),
                        (-2.24, 0.94),
                    )
                ]
            )
            if not surface.covers(shape):
                raise ValueError(
                    f"{tags['name']} turning area exceeds surveyed pavement"
                )
            samples.append(p)
        delta += (
            sign
            * radius
            * np.array([math.sin(b) - math.sin(a), math.cos(a) - math.cos(b)])
        )
    samples.extend([start, node])
    turn = np.round(np.array(samples), 6).tolist()
    split = road.length - distance if reverse else distance
    if 0 < split < road.length:
        a = list(substring(road, 0, split).coords)
        b = list(substring(road, split, road.length).coords)
        points = [*a[:-1], turn[0], *b[1:]]
    return points, turn


def directed_edges(features):
    edges = {}
    roads = []
    for tags, ways in features:
        if tags.get("osm_id") in COURT_TURNS:
            points, turn = courtyard_turn(tags, ways[0], COURT_TURNS[tags["osm_id"]])
            roads.extend(
                [
                    (tags, [points]),
                    (
                        {
                            "highway": "service",
                            "name": tags["name"],
                            "oneway": "yes",
                            "hgv": "no",
                            "maxspeed": "10",
                        },
                        [turn],
                    ),
                ]
            )
        else:
            roads.append((tags, ways))
    for tags, ways in roads:
        kind = tags.get("highway")
        if kind not in ROAD_CLASSES:
            continue
        attributes = tags
        if covered_span(tags):
            # Their deck heights come from the same bank profiles as the tiles.
            attributes = {**tags, "bridge": "no"}
        if attributes.get("junction") == "roundabout":
            attributes = {**attributes, "junction": "no", "oneway": "yes"}
        points = ways[0]
        ref = main_road_ref(tags, points) or ""
        name = tags.get("name") or ref or "Ortsstraße"
        for reverse in (False, True):
            if not permission(attributes, reverse):
                continue
            width = ROAD[kind]
            way = tags.get("osm_id")
            if (
                tags.get("lanes") == "1"
                or way in SINGLE_LANE_PFAFFENWEILER
                or not permission(attributes, not reverse)
            ):
                width = 0
            speed = (
                MAX_CRUISE_SPEED
                if ref
                else 10.4
                if way in RURAL_CRUISE_PFAFFENWEILER
                else 6.4
            )
            max_speed = tags.get("maxspeed", "")
            if str(max_speed).isdigit():
                speed = min(speed, int(max_speed) / 3.6)
            if speed <= 0:
                continue
            for a, b in itertools.pairwise(points[::-1] if reverse else points):
                a, b = tuple(a), tuple(b)
                if math.dist(a, b) > 0.05:
                    edges[a, b] = Edge(
                        a,
                        b,
                        name,
                        ref,
                        width,
                        speed,
                        permission(attributes, reverse, truck=True),
                        way if covered_span(tags) else None,
                        way,
                    )
    return list(edges.values())


def coursed_edges(edges):
    start = defaultdict(list)
    for i, edge in enumerate(edges):
        start[edge.start].append(i)
    course = []
    for edge in edges:
        allowed = []
        ax, ay = np.subtract(edge.end, edge.start)
        for i in start[edge.end]:
            other = edges[i]
            bx, by = np.subtract(other.end, other.start)
            if ax * bx + ay * by > -0.91 * math.hypot(ax, ay) * math.hypot(bx, by):
                allowed.append(i)
        course.append(allowed)
    return course


def return_route(edges, course, first, limit):
    """Find a legal return through other roads without a mid-street U-turn."""
    origin = edges[first]
    seconds = origin.length / origin.speed
    remaining = WORLD_LOOP_SECONDS - 5
    queue = [(seconds, first)]
    came_from = {first: None}
    best = {first: seconds}
    while queue:
        seconds, at = heapq.heappop(queue)
        if seconds != best[at]:
            continue
        for other in course[at]:
            if other == first:
                path = []
                while at is not None:
                    path.append(at)
                    at = came_from[at]
                return path[::-1]
            edge = edges[other]
            cost = seconds + edge.length / edge.speed
            if cost < min(remaining, best.get(other, math.inf)):
                if math.dist(edge.end, origin.start) > limit:
                    continue
                best[other] = cost
                came_from[other] = at
                heapq.heappush(queue, (cost, other))
    return []


def course_samples(path):
    vertices = np.array([edge.start for edge in path])
    delta = np.roll(vertices, -1, axis=0) - vertices
    lengths = np.linalg.norm(delta, axis=1)
    tangent = delta / lengths[:, None]
    right = tangent[:, ::-1] * [1, -1]
    normal = right * np.array([edge.width for edge in path])[:, None] / 4
    incoming = np.roll(tangent, 1, axis=0)
    previous = np.roll(normal, 1, axis=0)
    trim = np.minimum(4, np.minimum(lengths, np.roll(lengths, 1)) * 0.48)[:, None]
    before = vertices - trim * incoming + previous
    after = vertices + trim * tangent + normal
    control = vertices + (previous + normal) / 2
    t = np.linspace(0, 1, 13)[None, :, None]
    curves = (
        (1 - t) ** 2 * before[:, None]
        + 2 * t * (1 - t) * control[:, None]
        + t**2 * after[:, None]
    )
    curve = curves.reshape(-1, 2)
    curve = np.vstack([curve, curve[0]])
    keep = np.r_[True, np.linalg.norm(np.diff(curve, axis=0), axis=1) > 1e-5]
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve[keep], axis=0), axis=1))]
    step_count = math.ceil(distance[-1] / STEP)
    at = np.linspace(0, distance[-1], step_count + 1)
    xy = np.column_stack([np.interp(at, distance, axis) for axis in curve[keep].T])
    edges = (
        np.searchsorted(
            distance[np.searchsorted(np.flatnonzero(keep), np.arange(len(path)) * 13)],
            at,
            side="right",
        )
        - 1
    )
    edges[-1] = edges[0]
    return xy, at, edges


def schedule_path(path):
    xy, distance, edges = course_samples(path)
    if distance[-1] < 100:
        return None
    diff = np.diff(xy, axis=0)
    angles = np.arctan2(diff[:, 1], diff[:, 0])
    turn = np.abs((angles - np.roll(angles, 1) + math.pi) % math.tau - math.pi)
    increment = distance[1]
    limits = np.array([edge.speed for edge in path])[edges[:-1]]
    # Shared sample nodes satisfy both adjoining sections. Propagate a braking
    # constraint far enough for the fastest route speed and across the seam.
    speed = np.minimum(
        np.minimum(limits, np.roll(limits, 1)),
        np.sqrt(2.9 * increment / np.maximum(turn, 1e-5)),
    )
    squared = speed**2
    change = 2 * ROAD_ACCELERATION * increment
    for _ in range(math.ceil(squared.max() / change)):
        np.minimum(
            squared,
            np.minimum(np.roll(squared, 1), np.roll(squared, -1)) + change,
            out=squared,
        )
    if np.max(np.abs(squared - np.roll(squared, 1))) > change + 1e-8:
        raise ValueError("A road speed limit exceeds the cyclic braking envelope")
    speed = np.sqrt(squared)
    times = np.r_[0, np.cumsum(2 * increment / (speed + np.roll(speed, -1)))]
    # The full Herrenstraße circuit shares the junction with the K 8043
    # bridge circuit. Match their 144 s laps so a free headway survives
    # the whole world period. The reservation solver still checks each phase.
    through_herrenstrasse = (
        sum(edge.way == HERRENSTRASSE_THROUGH_WAY for edge in path) > 1
    )
    laps = min(5 if through_herrenstrasse else 6, int(WORLD_LOOP_SECONDS / times[-1]))
    if laps < 1:
        return None
    scale = WORLD_LOOP_SECONDS / laps / times[-1]
    times *= scale
    pace = pace_profile(
        times, np.r_[speed, speed[0]] / (scale * increment), limits, increment
    )
    return xy, distance, edges, pace, laps


def pace_terms(start, finish):
    duration = finish[..., 0] - start[..., 0]
    distance = finish[..., 1] - start[..., 1]
    initial = start[..., 2] * duration
    final = finish[..., 2] * duration
    return (
        duration,
        initial,
        3 * distance - 2 * initial - final,
        initial + final - 2 * distance,
    )


def pace_limits(duration, initial, quadratic, cubic):
    # Speed is quadratic and acceleration linear. Test the speed extremum and
    # both ends to bound the complete interval, including sub-frame playback.
    peak = np.clip(
        np.divide(-quadratic, 3 * cubic, out=np.zeros_like(cubic), where=cubic != 0),
        0,
        1,
    )
    speeds = (
        np.stack(
            [
                initial,
                initial + 2 * quadratic + 3 * cubic,
                initial + peak * (2 * quadratic + 3 * cubic * peak),
            ]
        )
        / duration
    )
    acceleration = (
        np.maximum(np.abs(2 * quadratic), np.abs(2 * quadratic + 6 * cubic))
        / duration**2
    )
    return speeds.min(axis=0), speeds.max(axis=0), acceleration


def pace_profile(times, rates, limits, step):
    points = np.column_stack([times, np.arange(len(times)), rates])
    indexes = {0, len(points) - 1}
    remaining = [(0, len(points) - 1)]
    while remaining:
        a, b = remaining.pop()
        if b - a <= 1:
            continue
        duration, initial, quadratic, cubic = pace_terms(points[a], points[b])
        u = (times[a + 1 : b] - times[a]) / duration
        position = a + u * (initial + u * (quadratic + u * cubic))
        errors = np.abs(position - np.arange(a + 1, b))
        worst = int(np.argmax(errors))
        minimum, maximum, acceleration = pace_limits(
            duration, initial, quadratic, cubic
        )
        legal = (
            minimum >= 0
            and maximum * step <= limits[a:b].min() + 1e-8
            and acceleration * step <= ROAD_ACCELERATION + 1e-8
        )
        if errors[worst] > 0.05 or not legal:
            middle = a + 1 + worst if errors[worst] > 0.05 else (a + b) // 2
            indexes.add(middle)
            remaining.extend(((a, middle), (middle, b)))

    paced = points[sorted(indexes)].round(7)
    minimum, maximum, acceleration = pace_limits(*pace_terms(paced[:-1], paced[1:]))
    section_limits = [
        limits[int(a[1]) : int(b[1])].min() for a, b in itertools.pairwise(paced)
    ]
    if (
        np.min(minimum) < 0
        or np.any(maximum * step > np.array(section_limits) + 1e-4)
        or np.max(acceleration * step) > ROAD_ACCELERATION + 1e-3
    ):
        raise ValueError(
            "Exported road timing exceeds the final acceleration or speed limit"
        )
    return paced


def travel_positions(pace, times):
    i = np.minimum(np.searchsorted(pace[:, 0], times, side="right") - 1, len(pace) - 2)
    start, finish = pace[i], pace[i + 1]
    duration, initial, quadratic, cubic = pace_terms(start, finish)
    u = (times - start[:, 0]) / duration
    return start[:, 1] + u * (initial + u * (quadratic + u * cubic))


def existing_targets(features):
    for names, ref, kind, xy in road_lanes(features):
        # A long corridor needs witnesses in its centre and near both ends.
        count = max(1, math.ceil(len(xy) * STEP / 420))
        for fraction in (np.arange(count) + 0.5) / count:
            at = round(fraction * (len(xy) - 1))
            yield (
                xy[at],
                xy[min(at + 3, len(xy) - 1)] - xy[max(0, at - 3)],
                ref,
                names[at],
                kind,
            )
    # road_lanes intentionally omitted the separately drawn town core.
    from sources import OSM
    from traffic import path, street_graph

    features = json.loads(OSM.read_text())
    for name, a, b, count in [
        ("L 265", (-201.3, 763.5), (688.9, -313.7), 8),
        ("K 8043", (-749.3, -1313.5), (65.1, 79.8), 6),
        ("residential", (130.1, 164.3), (263.6, -0.5), 1),
    ]:
        graph = street_graph(features, name)
        for start, end in [(a, b)] if name == "residential" else [(a, b), (b, a)]:
            line = LineString(path(graph, start, end))
            for fraction in (np.arange(count) + 0.5) / count:
                p = np.asarray(line.interpolate(fraction, normalized=True).coords[0])
                ahead = np.asarray(
                    line.interpolate(fraction + 0.01, normalized=True).coords[0]
                )
                yield p, ahead - p, "" if name == "residential" else name, name, "car"


def plan_courses(features):
    edges = directed_edges(features)
    course = coursed_edges(edges)
    lines = STRtree([LineString([edge.start, edge.end]) for edge in edges])
    targets = []

    for p, heading, ref, _, kind in existing_targets(features):
        choice = []
        point = Point(p)
        for i in lines.query(point, predicate="dwithin", distance=9):
            edge = edges[i]
            direction = np.subtract(edge.end, edge.start)
            align = np.dot(heading, direction) / np.linalg.norm(heading) / edge.length
            if align > 0.5 and (not ref or edges[i].ref == ref):
                choice.append(
                    (point.distance(lines.geometries[i]) + 3 * (1 - align), int(i))
                )
        if choice:
            targets.append((min(choice)[1], kind))
    targets.extend(
        (i, "car") for i, edge in enumerate(edges) if edge.way in CORE_THROUGH_WAYS
    )
    covered = set()
    routes = []
    for i, kind in targets:
        if i in covered:
            continue
        indices = return_route(edges, course, i, 4200)
        if not indices:
            continue
        path = [edges[j] for j in indices]
        schedule = schedule_path(path)
        if schedule is None:
            continue
        covered.update(indices)
        kind = kind if kind != "truck" or all(e.truck for e in path) else "wagon"
        key = hashlib.sha256(
            repr(sorted((e.start, e.end) for e in path)).encode()
        ).hexdigest()[:10]
        routes.append((key, path, kind, schedule))
    print(
        f"Road cycles: {len(routes)}, cover {sum(i in covered for i, _ in targets)}/{len(targets)} "
        "mapped directional witnesses",
        flush=True,
    )
    return routes


def fleet(routes, external):
    """Cover every feasible course before filling buses and cars into free slots."""
    samples = WORLD_LOOP_SECONDS * FPS
    ticks = np.arange(samples)
    committed = []
    prepared = []

    def priority(route):
        key, path, *_ = route
        if any(edge.deck == 215456212 for edge in path):
            return 0, key
        if any(edge.name in PRIORITY_CONNECTORS for edge in path):
            return 1, key
        if any(edge.way in CORE_THROUGH_WAYS for edge in path):
            return 2, key
        if any(edge.ref in {"L 265", "K 8043"} for edge in path):
            return 3, key
        return 4, key

    for key, path, kind, (xy, distance, edge, pace, laps) in sorted(
        routes, key=priority
    ):
        period = round(samples / laps)
        poses = travel_positions(pace, ticks % period / FPS)
        tick_step = ((np.roll(poses, -1) - poses) % (len(xy) - 1)) * distance[1]
        # An arbitrary instant is at most half a tick from a reservation.
        # The available length padding is 0.9 m on the larger vehicle.
        sweep = TRUCK_SWEEP[0] - 3.6 if kind == "truck" else CAR_SWEEP[0] - 2.2
        if (
            tick_step.max() > (MAX_CRUISE_SPEED + 1e-4) / FPS
            or tick_step.max() / 2 >= sweep
        ):
            raise ValueError(
                f"{key}: a road tick exceeds the swept vehicle length padding"
            )
        at = np.arange(len(xy))
        points = np.column_stack([np.interp(poses, at, column) for column in xy.T])
        heading = np.roll(points, -1, axis=0) - np.roll(points, 1, axis=0)
        heading /= np.maximum(1e-9, np.linalg.norm(heading, axis=1, keepdims=True))
        bounds = np.vstack([xy.min(axis=0) - 12, xy.max(axis=0) + 12])
        reserved = [
            (p, direction, size)
            for p, direction, size in external
            if np.any(np.all((bounds[0] <= p) & (p <= bounds[1]), axis=1))
        ]
        interval = 73 if any(e.ref in {"L 265", "K 8043"} for e in path) else 120
        count = min(20, max(1, round(distance[-1] / interval)))
        if any(e.name == "Pfaffenweiler" and e.width == 0 for e in path):
            count = 1
        prepared.append(
            (
                (key, path, kind, xy, edge, pace, distance[1], laps),
                (period, points, heading, bounds, reserved, count),
                [],
            )
        )

    for first_pass in (True, False):
        for route, data, offsets in prepared:
            key, _, kind, *_ = route
            period, points, heading, bounds, reserved, count = data
            neighbours = reserved + [
                (p, h, k)
                for area, p, h, k in committed
                if np.all(area[0] <= bounds[1]) and np.all(area[1] >= bounds[0])
            ]
            step = max(1, round(period / count))
            for slot in range(1) if first_pass else range(1, count):
                preferred = (
                    offsets[0][1] if offsets else int(key[:8], 16) % step
                ) + slot * step
                radius = (period if first_pass else step) // (2 * FPS)
                interval = 2 if first_pass else 1
                deltas = [
                    0,
                    *(
                        k
                        for i in range(interval, radius + 1, interval)
                        for k in (i * FPS, -i * FPS)
                    ),
                ]
                for delta in deltas:
                    phase = (preferred + delta) % period
                    index = (ticks + phase) % samples
                    locations = points[index]
                    direction = heading[index]
                    if not any(
                        conflict(locations, direction, kind, p, h, k)
                        for p, h, k in neighbours
                    ):
                        offsets.append((slot + 1, phase))
                        neighbours.append((locations, direction, kind))
                        committed.append((bounds, locations, direction, kind))
                        break
    for route, _, offsets in prepared:
        if offsets:
            yield (*route, offsets)
    print(f"Road fleet: {len(committed)} persistent vehicles", flush=True)


def conflict(a, ha, ka, b, hb, kb):
    displacement = b - a
    near = np.sum(displacement * displacement, axis=1) < 11**2
    if not near.any():
        return False
    d = displacement[near]
    if hb is None:
        return np.any(np.linalg.norm(d, axis=1) <= (4.7 if ka == "truck" else 3.1) + kb)
    ha, hb = ha[near], hb[near]
    # Swept boxes extend in the direction of travel by the distance a vehicle
    # can cover between reservation samples. Adjacent opposing lanes remain usable.
    a_length, a_width = TRUCK_SWEEP if ka == "truck" else CAR_SWEEP
    b_length, b_width = TRUCK_SWEEP if kb == "truck" else CAR_SWEEP
    same = np.abs(np.sum(ha * hb, axis=1))
    cross = np.abs(ha[:, 0] * hb[:, 1] - ha[:, 1] * hb[:, 0])
    return np.any(
        (np.abs(np.sum(d * ha, axis=1)) <= a_length + b_length * same + b_width * cross)
        & (
            np.abs(d[:, 0] * ha[:, 1] - d[:, 1] * ha[:, 0])
            <= a_width + b_length * cross + b_width * same
        )
        & (
            np.abs(np.sum(d * hb, axis=1))
            <= b_length + a_length * same + a_width * cross
        )
        & (
            np.abs(d[:, 0] * hb[:, 1] - d[:, 1] * hb[:, 0])
            <= b_width + a_length * cross + a_width * same
        )
    )
