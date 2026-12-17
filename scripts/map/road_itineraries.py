"""Route measured through traffic between atlas boundaries on classified roads."""

import hashlib
import heapq
import itertools
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from functools import cache

import numpy as np
from footprint import OUTLINE
from raster import project
from road_lanes import permission
from roads import ROAD, main_road_ref
from scipy.spatial import cKDTree
from shapely import LineString, Point, Polygon
from sources import ROOT
from traffic_counts import OUTPUT as COUNTS
from world_time import WORLD_LOOP_SECONDS

TRAFFIC_DENSITY = 2.5
STEP = 0.8
FPS = 8
MAX_CRUISE_SPEED = 13.6
ROAD_ACCELERATION = 1.7
CAR_SWEEP = (3.15, 1.01)
TRUCK_SWEEP = (4.5, 1.32)
ROAD_CLASSES = {"primary", "secondary", "tertiary", "trunk", "motorway"}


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
    destination: str = ""

    @property
    def length(self):
        return math.dist(self.start, self.end)


LOCAL_STREETS = {"residential", "living_street", "unclassified"}


def directed_edges(features, *, local=False):
    edges = {}
    # SIB represents a roundabout by its junction. An unlabelled ring may
    # consequently miss the 15 m carriageway match. Use its connected arms.
    roads = [
        (
            t,
            rings[0],
            t.get("ref") if t["highway"] == "motorway" else main_road_ref(t, rings[0]),
        )
        for t, rings in features
        if t.get("highway") in (LOCAL_STREETS if local else ROAD_CLASSES)
    ]
    arms = defaultdict(set)
    for _, points, ref in roads:
        if ref:
            for endpoint in (points[0], points[-1]):
                arms[tuple(endpoint)].add(ref)
    for tags, points, ref in roads:
        kind = tags.get("highway")
        attributes = tags
        if covered_span(tags):
            # Their deck heights come from the same bank profiles as the tiles.
            attributes = {**tags, "bridge": "no"}
        if attributes.get("junction") == "roundabout":
            attributes = {**attributes, "junction": "no", "oneway": "yes"}
            if not ref:
                joined = [arms[tuple(p)] for p in points[:-1] if tuple(p) in arms]
                if len(joined) >= 2:
                    common = set.intersection(*joined)
                    ref = next(iter(common)) if len(common) == 1 else None
        if not ref and not local:
            continue
        ref = ref or ""
        name = tags.get("name") or ref or "Ortsstraße"
        for reverse in (False, True):
            if not permission(attributes, reverse):
                continue
            width = ROAD[kind]
            way = tags.get("osm_id")
            if tags.get("lanes") == "1" or not permission(attributes, not reverse):
                width = 0
            speed = (
                (2.0 if kind == "living_street" else 6.5) if local else MAX_CRUISE_SPEED
            )
            direction = "backward" if reverse else "forward"
            max_speed = tags.get("maxspeed:" + direction, tags.get("maxspeed", ""))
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


def course_samples(path):
    # Extrapolated end tangents let the existing round-corner lane construction
    # run to the true end of an open journey. No return link crosses the atlas.
    vertices = np.array([edge.start for edge in path] + [path[-1].end])
    delta = np.diff(vertices, axis=0)
    lengths = np.linalg.norm(delta, axis=1)
    directions = delta / lengths[:, None]
    offsets = (
        directions[:, ::-1] * [1, -1] * np.array([e.width for e in path])[:, None] / 4
    )
    tangent = np.vstack([directions, directions[-1]])
    incoming = np.vstack([directions[0], directions])
    normal = np.vstack([offsets, offsets[-1]])
    previous = np.vstack([offsets[0], offsets])
    trim = np.r_[0, np.minimum(4, np.minimum(lengths[:-1], lengths[1:]) * 0.48), 0][
        :, None
    ]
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
    edges[-1] = len(path) - 1
    return xy, at, edges


def schedule_path(path):
    xy, distance, edges = course_samples(path)
    if distance[-1] < 100:
        return None
    diff = np.diff(xy, axis=0)
    angles = np.arctan2(diff[:, 1], diff[:, 0])
    turn = np.abs((np.diff(angles) + math.pi) % math.tau - math.pi)
    increment = distance[1]
    limits = np.array([edge.speed for edge in path])[edges[:-1]]
    # Match the adjoining limits and turn curvature at each interior node.
    interior = np.minimum(
        np.minimum(limits[:-1], limits[1:]),
        np.sqrt(2.9 * increment / np.maximum(turn, 1e-5)),
    )
    squared = np.r_[0.0, interior**2, 0.0]
    stop = next(
        (np.flatnonzero(edges == i)[0] for i, e in enumerate(path) if e.destination),
        None,
    )
    if stop is not None:
        squared[stop] = 0
    change = 2 * ROAD_ACCELERATION * increment
    for _ in range(math.ceil(squared.max() / change)):
        squared[1:] = np.minimum(squared[1:], squared[:-1] + change)
        squared[:-1] = np.minimum(squared[:-1], squared[1:] + change)
    speed = np.sqrt(squared)
    times = np.r_[0, np.cumsum(2 * increment / (speed[:-1] + speed[1:]))]
    if times[-1] > WORLD_LOOP_SECONDS - (65 if stop is not None else 1):
        return None
    pace = pace_profile(times, speed / increment, limits, increment, stop)
    if stop is not None:
        row = np.searchsorted(pace[:, 1], stop)
        dwell = min(180, WORLD_LOOP_SECONDS - times[-1] - 1)
        parked = pace[row].copy()
        pace[row:, 0] += dwell
        pace = np.insert(pace, row, parked, axis=0)
    # Vehicles wait offstage between journeys. A sparse rural service can
    # now have a single departure without forcing six laps of a short road.
    pace = np.vstack([pace, [WORLD_LOOP_SECONDS, len(xy) - 1, 0]])
    return xy, distance, edges, pace, 1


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


def pace_profile(times, rates, limits, step, stop=None):
    points = np.column_stack([times, np.arange(len(times)), rates])
    indexes = {0, len(points) - 1}
    if stop is not None:
        indexes.add(stop)
    remaining = list(itertools.pairwise(sorted(indexes)))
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

    paced = points[sorted(indexes)].round(10)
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
            f"Invalid exported timing: speed {minimum.min()}..{(maximum * step).max()}, acceleration {(acceleration * step).max()}"
        )
    return paced


def travel_positions(pace, times):
    i = np.minimum(np.searchsorted(pace[:, 0], times, side="right") - 1, len(pace) - 2)
    start, finish = pace[i], pace[i + 1]
    duration, initial, quadratic, cubic = pace_terms(start, finish)
    u = (times - start[:, 0]) / duration
    return start[:, 1] + u * (initial + u * (quadratic + u * cubic))


def boundary_paths(edges, terrain):
    """Shortest directed trips between different exits. Both ends are behind clouds."""
    outline = Polygon(OUTLINE).buffer(95)

    def inside(p):
        return outline.covers(Point(project(*p, terrain.at(*np.array(p)))))

    in_view = {p: inside(p) for e in edges for p in (e.start, e.end)}
    edges = [e for e in edges if in_view[e.start] or in_view[e.end]]
    turns = coursed_edges(edges)
    for first, origin in enumerate(edges):
        if in_view[origin.start]:
            continue
        queue = [(0, first)]
        best = {first: 0}
        parent = {first: None}
        while queue:
            cost, at = heapq.heappop(queue)
            if cost != best[at]:
                continue
            edge = edges[at]
            if not in_view[edge.end]:
                if math.dist(edge.end, origin.start) > 40:
                    chain = []
                    while at is not None:
                        chain.append(edges[at])
                        at = parent[at]
                    yield chain[::-1]
                continue
            for other in turns[at]:
                candidate = edges[other]
                seconds = cost + candidate.length / candidate.speed
                if seconds < min(WORLD_LOOP_SECONDS, best.get(other, math.inf)):
                    best[other] = seconds
                    parent[other] = at
                    heapq.heappush(queue, (seconds, other))


def link_demands(edges):
    """Match the counted SIB section, using same-road estimates in the gaps."""
    stations = json.loads(COUNTS.read_text())["stations"]
    network = json.loads((ROOT / "data/classified-roads.json").read_text())
    sections = defaultdict(list)
    for section in network["sections"]:
        sections[section["ref"]].append(
            (LineString(section["points"]), set(section["nodes"]))
        )
    by_ref = defaultdict(list)
    for station in stations:
        by_ref[station["ref"]].append(station)
    result = {}
    for e in edges:
        midpoint = Point(np.mean([e.start, e.end], axis=0))
        choices = by_ref[e.ref]
        exact = []
        neighbours = []
        if choices and sections[e.ref]:
            _, nodes = min(sections[e.ref], key=lambda part: part[0].distance(midpoint))
            exact = [s for s in choices if set(s["nodes"]) == nodes]
            neighbours = [s for s in choices if nodes.intersection(s["nodes"])]
        if exact:
            source = min(exact, key=lambda s: midpoint.distance(Point(s["point"])))
            daily, heavy, group = source["daily"], source["heavy"], source["station"]
        else:
            # At junctions use the adjoining sections for a weak prior. Let
            # feasible journeys between measured sections determine local flow.
            observations = neighbours or choices
            daily, heavy = (
                np.mean([(s["daily"], s["heavy"]) for s in observations], axis=0)
                if observations
                else (800, 35)
            )
            group = e.ref
        result[e.start, e.end] = (daily, heavy, group, bool(exact))
    return result


def plan_courses(edges, terrain):
    from scipy.optimize import nnls

    paths = list(boundary_paths(edges, terrain))
    # Fit the passages at every directed link jointly. For a two-way DTV, one
    # direction's target over the twelve-minute clock is DTV / 240.
    feasible = [(p, timing) for p in paths if (timing := schedule_path(p)) is not None]
    paths = [p for p, _ in feasible]
    used = {(e.start, e.end): e for path in paths for e in path}
    demand = link_demands(used.values())
    links = {key: i for i, key in enumerate(used)}
    incidence = np.zeros((len(links), len(paths)))
    for j, path in enumerate(paths):
        for e in path:
            incidence[links[e.start, e.end], j] = 1
    daily = np.array([demand[key][0] for key in links])
    lengths = defaultdict(float)
    for key, e in used.items():
        lengths[demand[key][2]] += e.length
    # Give each station a vote independent of its section length. A census
    # section carries more weight than an estimate on an uncounted connector.
    weights = np.array(
        [
            math.sqrt(e.length / lengths[group]) * (1 if exact else 0.25) / count
            for key, e in used.items()
            for count, _, group, exact in [demand[key]]
        ]
    )
    # Anchor the fit at each physical counter reached by a feasible route.
    # At the nearest point of an outlying counter's SIB section, give its
    # reading only the weight of an estimate. Traffic can turn off between
    # the atlas boundary and the counter, especially on L 330.
    stations = json.loads(COUNTS.read_text())["stations"]
    for station in stations:
        best = {}
        for key, e in used.items():
            if demand[key][2] != station["station"]:
                continue
            distance = LineString(key).distance(Point(station["point"]))
            # Pair directions of an undirected segment at the counter.
            segment = tuple(sorted(key))
            best[segment] = distance
        if best:
            segment = min(best, key=best.get)
            weight = 2 if best[segment] < 45 else 0.25
            for key in (segment, segment[::-1]):
                if key in links:
                    weights[links[key]] = math.hypot(
                        weights[links[key]], weight / station["daily"]
                    )
    flows, _ = nnls(
        incidence * weights[:, None], daily * weights / (2 * 86400 / WORLD_LOOP_SECONDS)
    )
    routes = []
    for (path, schedule), passages in zip(feasible, flows * TRAFFIC_DENSITY):
        if passages < 0.5:
            continue
        key = hashlib.sha256(
            repr([(e.start, e.end) for e in path]).encode()
        ).hexdigest()[:10]
        # All slots on a course use the same sprite book; apportion heavy
        # vehicles separately so a low truck share cannot turn a whole road into lorries.
        total = max(1, round(passages / schedule[-1]))
        share = np.average(
            [demand[e.start, e.end][1] / demand[e.start, e.end][0] for e in path],
            weights=[e.length for e in path],
        )
        trucks = round(total * share) if all(e.truck for e in path) else 0
        passenger = "wagon" if int(key, 16) % 3 == 0 else "car"
        for kind, count in ((passenger, total - trucks), ("truck", trucks)):
            if count:
                routes.append(
                    (
                        key + ("b" if kind == "truck" else "a"),
                        path,
                        kind,
                        schedule,
                        count,
                    )
                )
    return routes


def fleet(routes, external):
    """Reserve one safe phase per course before filling its remaining demand."""
    samples = WORLD_LOOP_SECONDS * FPS
    ticks = np.arange(samples)
    prepared = []

    # Reserve both directions and less frequent connections before adding
    # further phases. Larger demand gets first choice of remaining headways.
    for key, path, kind, (xy, distance, edge, pace, laps), count in sorted(
        routes, key=lambda route: (-route[-1], route[0])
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
        # Derive heading along the actual lane, away from the hidden
        # discontinuity between the trip's two ends.
        along = np.gradient(xy, axis=0)
        heading = np.column_stack([np.interp(poses, at, column) for column in along.T])
        heading /= np.maximum(1e-9, np.linalg.norm(heading, axis=1, keepdims=True))
        points[ticks % period / FPS >= pace[-2, 0]] = np.nan
        bounds = np.vstack([xy.min(axis=0) - 12, xy.max(axis=0) + 12])
        reserved = [
            (p, direction, size)
            for p, direction, size in external
            if np.any(np.all((bounds[0] <= p) & (p <= bounds[1]), axis=1))
        ]
        prepared.append(
            (
                (key, path, kind, xy, edge, pace, distance[1], laps),
                (period, points, heading, bounds, reserved, count),
                [],
            )
        )

    # For two periodic trajectories, a collision depends only on the
    # difference of their phases. Compute all forbidden offsets together
    # from spatially adjacent tick pairs, once per pair of courses.
    trees = []
    for _, (_, points, _, _, _, _), _ in prepared:
        active = np.flatnonzero(np.isfinite(points[:, 0]))
        trees.append((cKDTree(points[active]), active))

    @cache
    def clashes(i, j):
        a, b = prepared[i], prepared[j]
        pa, ha, ba = a[1][1:4]
        pb, hb, bb = b[1][1:4]
        if np.any(ba[0] > bb[1]) or np.any(bb[0] > ba[1]):
            return None
        ta, ia = trees[i]
        tb, ib = trees[j]
        pairs = ta.sparse_distance_matrix(tb, 11, output_type="coo_matrix")
        x, y = ia[pairs.row], ib[pairs.col]
        collide = touching(pb[y] - pa[x], ha[x], a[0][2], hb[y], b[0][2])
        return np.unique((x[collide] - y[collide]) % samples)

    # Reserve one phase for each connection, then fill courses in proportion
    # to their fitted demand. Sparse roads cannot consume every early slot.
    requests = sorted(
        (slot / data[-1], i, slot)
        for i, (_, data, _) in enumerate(prepared)
        for slot in range(data[-1])
    )
    # Different starts can leave isolated gaps in the twelve-minute clock.
    # Retry offsets and maximize the fraction placed on the least-served
    # course before comparing fleet totals. The swept geometry is shared across attempts.
    best_score = (0.0, 0)
    if not prepared:
        raise ValueError("No feasible traffic courses in the illustrated region")
    # The fixed journeys have phase zero. Compute their forbidden starts
    # once too, so retries can spend the gaps left by the gate closures.
    available = [np.ones(samples, bool) for _ in prepared]
    for i, (route, data, _) in enumerate(prepared):
        _, points, heading, _, reserved, _ = data
        tree, active = trees[i]
        for other, direction, size in reserved:
            visible = np.flatnonzero(np.isfinite(other[:, 0]))
            # A gate reserves the road behind the boom plus one tick of travel.
            nose = 3.6 if route[2] == "truck" else 2.2
            radius = size + nose + 3 + MAX_CRUISE_SPEED / FPS if direction is None else 11
            pairs = tree.sparse_distance_matrix(
                cKDTree(other[visible]), radius, output_type="coo_matrix"
            )
            x, y = active[pairs.row], visible[pairs.col]
            if direction is not None:
                hit = touching(other[y] - points[x], heading[x], route[2], direction[y], size)
                x, y = x[hit], y[hit]
            available[i][(x - y) % samples] = False

    priority = np.ones(len(prepared))
    for attempt in range(48):
        valid = [mask.copy() for mask in available]
        placements = [[] for _ in prepared]
        # Give routes that lost slots at busy crossings an earlier choice
        # on the next pass. Still place one of each before any repeats.
        for _, i, slot in sorted(requests, key=lambda row: row[0] / priority[row[1]]):
            route, data, _ = prepared[i]
            offsets = placements[i]
            key, count = route[0], data[-1]
            # Space requested passages evenly but let blocked crossings and
            # occupied junctions move a departure anywhere in the period.
            step = samples / count
            preferred = round(
                (int(key[:8], 16) + attempt * 97) % step + slot * step + attempt * 127
            )
            choices = np.flatnonzero(valid[i])
            gap = np.abs((choices - preferred + samples // 2) % samples - samples // 2)
            if not len(choices):
                continue
            phase = choices[np.argmin(gap)]
            offsets.append((slot + 1, int(phase)))
            for j, (_, other, _) in enumerate(prepared):
                if len(placements[j]) >= other[-1]:
                    continue
                invalid = clashes(j, i)
                if invalid is not None:
                    valid[j][(invalid + phase) % samples] = False
        score = (
            min(len(p) / data[-1] for p, (_, data, _) in zip(placements, prepared)),
            sum(map(len, placements)),
        )
        if score > best_score:
            best_score = score
            for (_, _, offsets), chosen in zip(prepared, placements):
                offsets[:] = chosen
        for i, (_, data, _) in enumerate(prepared):
            priority[i] *= 1 + (1 - len(placements[i]) / data[-1])
        if best_score[0] >= 0.90:
            break
    if best_score[0] < 0.85:
        short = [
            f"{route[0]} {len(offsets)}/{data[-1]}"
            for route, data, offsets in prepared
            if len(offsets) < 0.85 * data[-1]
        ]
        raise ValueError(f"Unable to reserve 85% of demand on: {', '.join(short)}")
    for route, data, offsets in prepared:
        if len(offsets) < data[-1]:
            print(
                f"{route[0]} ({route[1][0].ref} to {route[1][-1].ref}): placed {len(offsets)}/{data[-1]}"
            )
        if not offsets:
            continue
        key, path, kind, *motion = route
        if key.endswith("a") and len(offsets) >= 3:
            # Compact cars and estates have the same swept reservation. Bake
            # both silhouettes so roofs and trees clip each body correctly.
            estates = offsets[1::3]
            estate_slots = {slot for slot, _ in estates}
            compact = [pair for pair in offsets if pair[0] not in estate_slots]
            yield (key, path, "car", *motion, compact)
            yield (key[:-1] + "w", path, "wagon", *motion, estates)
        else:
            yield (*route, offsets)
    requested = sum(data[-1] for _, data, _ in prepared)
    print(
        f"Road fleet: {sum(len(v) for _, _, v in prepared)}/{requested} requested vehicles placed",
        flush=True,
    )


def touching(d, ha, ka, hb, kb):
    # Swept boxes extend in the direction of travel by the distance a vehicle
    # can cover between reservation samples. Adjacent opposing lanes remain usable.
    a_length, a_width = TRUCK_SWEEP if ka == "truck" else CAR_SWEEP
    b_length, b_width = TRUCK_SWEEP if kb == "truck" else CAR_SWEEP
    same = np.abs(np.sum(ha * hb, axis=1))
    cross = np.abs(ha[:, 0] * hb[:, 1] - ha[:, 1] * hb[:, 0])
    return (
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
