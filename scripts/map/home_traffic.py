"""Occasional arrivals and departures at paved frontages beside surveyed homes."""

import hashlib
import heapq
import itertools
from collections import defaultdict
from dataclasses import replace

import numpy as np
from atlas_residents import CIVIC_BUILDINGS, surveyed_buildings
from footprint import OUTLINE
from ground_surfaces import surfaces
from raster import project
from road_itineraries import (
    LOCAL_STREETS,
    course_samples,
    coursed_edges,
    directed_edges,
    schedule_path,
)
from roads import ROAD, sidewalk_sides
from shapely import LineString, Point, Polygon, STRtree, union_all


def frontages(features, local, terrain):
    homes, buildings, civic = surveyed_buildings()
    residential = STRtree([v[0] for k, v in homes.items() if k not in CIVIC_BUILDINGS])
    structures, public = STRtree(buildings), STRtree(civic)
    records, surface_index = surfaces()
    outline = Polygon(OUTLINE).buffer(-100)
    footpaths = STRtree(
        [
            LineString(r[0]).buffer(ROAD[t["highway"]] / 2)
            for t, r in features
            if t.get("highway")
            in {"footway", "path", "cycleway", "steps", "pedestrian"}
        ]
    )
    sidewalks = set()
    for tags, rings in features:
        if tags.get("highway") not in LOCAL_STREETS:
            continue
        coords = list(map(tuple, rings[0]))
        sides = (
            ("left", "right") if tags.get("sidewalk") == "yes" else sidewalk_sides(tags)
        )
        for a, b in itertools.pairwise(coords):
            if "right" in sides:
                sidewalks.add((a, b))
            if "left" in sides:
                sidewalks.add((b, a))
    # Fit a parallel bay on a surveyed paved apron. The two tapers and
    # parking space must clear buildings, public grounds and walking paths.
    for e in local:
        if e.length < 20 or not e.width or (e.start, e.end) in sidewalks:
            continue
        start = np.array(e.start)
        forward = (np.array(e.end) - start) / e.length
        right = forward[::-1] * [1, -1]
        for distance in np.linspace(10, e.length - 10, 1 + int((e.length - 20) / 4)):
            centre = start + distance * forward
            bay = centre + right * (e.width / 2 + 1.65)
            point = Point(bay)
            if not outline.covers(Point(project(*bay, terrain.at(*bay)))):
                continue
            home = residential.geometries[residential.nearest(point)]
            if (
                home.distance(point) > 18
                or np.dot(np.array(home.centroid.coords[0]) - centre, right) <= 0
            ):
                continue
            pocket = LineString([bay - forward * 2.45, bay + forward * 2.45]).buffer(
                1.05, cap_style="flat"
            )
            neighbourhood = point.buffer(19)
            hard = [
                Polygon(records[i][1][0], records[i][1][1:])
                for i in surface_index.query(neighbourhood)
            ]
            if not hard:
                continue
            paved = union_all(hard).buffer(0.25)
            if not paved.covers(pocket):
                continue
            shifted = right * (e.width / 4 + 1.65)
            coords = [
                e.start,
                tuple(centre - 9 * forward),
                tuple(centre - 3 * forward + shifted),
                tuple(centre + shifted),
                tuple(centre + 3 * forward + shifted),
                tuple(centre + 9 * forward),
                e.end,
            ]
            ramp = [
                replace(
                    e,
                    start=a,
                    end=b,
                    speed=min(3, e.speed),
                    destination="home" if i == 3 else "",
                )
                for i, (a, b) in enumerate(itertools.pairwise(coords))
            ]
            xy, _, _ = course_samples(ramp)
            near = xy[np.linalg.norm(xy - bay, axis=1) < 13]
            swept = LineString(near).buffer(1.15)
            lane = LineString([e.start, e.end]).buffer(e.width / 2)
            if not lane.union(paved).covers(swept) or any(
                len(tree.query(swept, predicate="intersects"))
                for tree in (structures, public, footpaths)
            ):
                continue
            yield e, bay, ramp
            break


def access_to_boundary(edges, turns, first, gates, *, incoming):
    """Use local streets only between the home and its first classified road."""
    queue = [(0, first, 0.0)]
    parent, best = {first: None}, {first: 0.0}
    while queue:
        seconds, at, local_distance = heapq.heappop(queue)
        if seconds != best[at]:
            continue
        if at in gates:
            path = []
            while at is not None:
                path.append(at)
                at = parent[at]
            return path if incoming else path[::-1]
        for j in turns[at]:
            other = edges[j]
            if edges[at].ref and not other.ref:
                continue
            local_metres = local_distance + (0 if other.ref else other.length)
            cost = seconds + other.length / other.speed
            if local_metres <= 1050 and cost < min(325, best.get(j, float("inf"))):
                parent[j] = at
                best[j] = cost
                heapq.heappush(queue, (cost, j, local_metres))
    return []


def home_courses(features, terrain, main):
    local = directed_edges(features, local=True)
    outline = Polygon(OUTLINE).buffer(95)
    edges = [*main, *local]
    points = {p for e in edges for p in (e.start, e.end)}
    inside = {
        p
        for p in points
        if outline.covers(Point(project(*p, terrain.at(*np.array(p)))))
    }
    edges = [e for e in edges if e.start in inside or e.end in inside]
    index = {(e.start, e.end): i for i, e in enumerate(edges)}
    turns = coursed_edges(edges)
    backwards = defaultdict(list)
    for i, successors in enumerate(turns):
        for j in successors:
            backwards[j].append(i)
    arrivals = {i for i, e in enumerate(edges) if e.ref and e.start not in inside}
    exits = {i for i, e in enumerate(edges) if e.ref and e.end not in inside}
    selected = []
    candidates = sorted(
        frontages(features, local, terrain),
        key=lambda c: hashlib.sha256(repr(c[0].start).encode()).digest(),
    )
    for e, bay, ramp in candidates:
        if any(np.linalg.norm(bay - other) < 320 for other in selected):
            continue
        i = index[e.start, e.end]
        incoming = access_to_boundary(edges, backwards, i, arrivals, incoming=True)
        outgoing = access_to_boundary(edges, turns, i, exits, incoming=False)
        if not incoming or not outgoing:
            continue
        path = [
            *(edges[j] for j in incoming[:-1]),
            *ramp,
            *(edges[j] for j in outgoing[1:]),
        ]
        if min(sum(edges[j].length for j in leg) for leg in (incoming, outgoing)) < 800:
            continue
        timing = schedule_path(path)
        if timing is None:
            continue
        key = hashlib.sha256(repr((e.start, e.end)).encode()).hexdigest()[:10]
        selected.append(bay)
        yield key + "h", path, "wagon" if len(selected) % 3 == 0 else "car", timing, 1
