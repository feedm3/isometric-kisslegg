"""Directed ambient traffic on classified corridors and selected settlement streets."""

import itertools
import json
import zlib
from collections import defaultdict

import numpy as np
from raster import HEIGHT, TOWN_MARGIN, WIDTH, project
from roads import ROAD, main_road_ref, official_corridors, right_hand_samples
from shapely import (
    LineString,
    MultiLineString,
    Point,
    STRtree,
    intersects_xy,
    line_merge,
    union_all,
)
from shapely.ops import substring
from sources import ORIGIN, OSM, ROOT, TRANSFORM
from traffic import CELL, path, street_graph

STEP = 0.8
SIDE_ROADS = {"residential", "living_street", "unclassified"}
PUBLIC = {"yes", "designated", "permissive", "official"}
STATION = (0, 750)


def permission(tags, reverse, truck=False):
    """Use the most specific access rule, including travel direction."""
    suffix = "backward" if reverse else "forward"
    if (
        tags.get("bridge", "no") != "no"
        or tags.get("tunnel", "no") != "no"
        or tags.get("ford", "no") != "no"
    ):
        return False
    if tags.get("area") == "yes" or tags.get("junction") in {"roundabout", "circular"}:
        return False
    categories = ["hgv" if truck else "motorcar", "motor_vehicle", "vehicle", "access"]
    for key in tags:
        parts = key.split(":")
        if "conditional" in parts and parts[0] in {*categories, "oneway"}:
            return False
        if truck and parts[0] in {
            "maxweight",
            "maxaxleload",
            "maxheight",
            "maxwidth",
            "maxlength",
        }:
            return False
    oneway = next(
        (
            tags[key]
            for key in (
                "oneway:" + categories[0],
                "oneway:motor_vehicle",
                "oneway:vehicle",
                "oneway",
            )
            if key in tags
        ),
        "no",
    )
    if oneway not in (
        {"no", "0", "false", "-1", "reverse"}
        if reverse
        else {"no", "0", "false", "yes", "1", "true"}
    ):
        return False
    return next(
        (
            tags[k] in PUBLIC
            for cat in categories
            for k in (cat + ":" + suffix, cat)
            if k in tags
        ),
        True,
    )


def pieces(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type == "LineString":
        yield geometry
    elif hasattr(geometry, "geoms"):
        for member in geometry.geoms:
            yield from pieces(member)


def central_traffic(height):
    # Reuse the same graph as the moving town cars. Only omit the section that
    # actually has town poses; immediately beyond the tile transition cars return.
    features = json.loads(OSM.read_text())
    corridors = []
    for network, start, end in [
        ("L 265", (-201.3, 763.5), (688.9, -313.7)),
        ("K 8043", (-749.3, -1313.5), (65.1, 79.8)),
        ("residential", (130.1, 164.3), (263.6, -0.5)),
    ]:
        road = LineString(path(street_graph(features, network), start, end))
        d = np.arange(0, road.length, 2)
        xy = np.array([road.interpolate(s).coords[0] for s in d])
        x, y = xy.T
        z = (
            height[
                np.clip((y + 1000).astype(int), 0, 1999),
                np.clip((x + 1000).astype(int), 0, 1999),
            ]
            if height is not None
            else 8
        )
        u, v = project(x, y, z)
        margin = TOWN_MARGIN + CELL / 2
        ok = (
            (u >= margin - 6)
            & (u <= WIDTH - margin + 6)
            & (v >= margin - 6)
            & (v <= HEIGHT - margin + 6)
        )
        for group in np.split(
            np.flatnonzero(ok), np.flatnonzero(np.diff(np.flatnonzero(ok)) != 1) + 1
        ):
            if len(group) >= 2:
                corridors.append(LineString(xy[group]).buffer(5))
    return union_all(corridors)


def settlements(outline):
    source = json.loads((ROOT / "data/osm/settlements.json").read_text())
    landmarks = {
        r["name"]
        for r in json.loads((ROOT / "src/data/region.json").read_text())["villages"]
    }
    result = {}
    for place in source:
        if place["kind"] not in {"town", "village"} and place["name"] not in landmarks:
            continue
        p = Point(TRANSFORM.transform(*place["position"]) - ORIGIN[:2])
        if outline.covers(p):
            result[place["name"]] = p
    return result


def continuous_roads(features, outline, occupied):
    # Keeping directed one-way ways separate prevents line_merge from silently
    # joining a legal one-way entrance to an opposing exit. Unlabelled branches
    # terminate at nodes shared by three or more lines.
    groups = defaultdict(list)
    for tags, rings in features:
        kind = tags.get("highway")
        if kind not in {"primary", "secondary", "tertiary", "trunk"} | SIDE_ROADS:
            continue
        points = rings[0]
        if len(points) < 2:
            continue
        forward = permission(tags, False)
        backward = permission(tags, True)
        if not (forward or backward):
            continue
        ref = main_road_ref(tags, points)
        if not ref and kind not in SIDE_ROADS:
            continue
        directions = (
            [(False, True)]
            if forward
            and backward
            and permission(tags, False, True) == permission(tags, True, True)
            else [
                (reverse, False)
                for reverse, can in ((False, forward), (True, backward))
                if can
            ]
        )
        # An empty label stays empty until selection, allowing a continuous
        # unnamed rural road to span OSM way boundaries.
        name = tags.get("name", "")
        for reverse, both in directions:
            line = LineString(points[::-1] if reverse else points).intersection(outline)
            if ref in {"L 265", "K 8043"} or name in {"Schützengasse", "Jägerstraße"}:
                line = line.difference(occupied)
            width = ROAD[kind]
            if tags.get("lanes") == "1":
                width = 0
            key = (
                "" if ref else name,
                ref or "",
                both,
                width,
                permission(tags, reverse, True),
            )
            groups[key].extend(
                (p, name or ref or "Ortsstraße") for p in pieces(line) if p.length > 0.5
            )
    # Different lane widths and access rules are merged separately. Retain the
    # shared junctions so an incoming island arm cannot turn back up its sibling.
    endpoint_groups = defaultdict(set)
    for key, source in groups.items():
        for way, _ in source:
            endpoint_groups[way.coords[0]].add(key)
            endpoint_groups[way.coords[-1]].add(key)
    for key, source in sorted(groups.items()):
        # GEOS line_merge retains the input vertices. Carry the original street
        # name on each undirected edge, including the unnamed rural sections.
        edge_names = {}
        for way, label in source:
            for a, b in itertools.pairwise(way.coords):
                edge_names[a, b] = edge_names[b, a] = label
        merged = line_merge(
            MultiLineString([way for way, _ in source]), directed=not key[2]
        )
        for line in pieces(merged):
            if line.is_ring or line.length <= 24:
                continue
            coords = list(line.coords)
            cuts = [0]
            for i, (a, b, c) in enumerate(zip(coords, coords[1:], coords[2:]), 1):
                if len(endpoint_groups.get(b, ())) > 1:
                    incoming = np.subtract(b, a)
                    outgoing = np.subtract(c, b)
                    if np.dot(incoming, outgoing) < 0:
                        cuts.append(i)
            cuts.append(len(coords) - 1)
            for first, last in itertools.pairwise(cuts):
                section = coords[first : last + 1]
                road = LineString(section)
                if road.length > 24:
                    labels = [edge_names[a, b] for a, b in itertools.pairwise(section)]
                    yield key, road, labels


def road_lanes(features, terrain=None, town_height=None):
    """Yield street names per pose, official reference, vehicle kind and metric poses."""
    outline, _ = official_corridors()
    areas = settlements(outline)
    mains = []
    sides = defaultdict(list)
    station = Point(STATION)
    for key, line, labels in continuous_roads(
        features, outline, central_traffic(town_height)
    ):
        name, ref, *_ = key
        if ref:
            mains.append((key, line, labels))
            continue
        village = min(areas, key=lambda n: areas[n].distance(line))
        distance = areas[village].distance(line)
        depot = (
            name in {"Stolzenseeweg", "Bahnhofstraße"} and line.distance(station) < 500
        )
        if depot or distance < 550:
            # Prefer a recognisable and reasonably long street by each settlement.
            score = distance + (0 if name else 30) + max(0, 130 - line.length) * 1.5
            sides[village].append((-1000 + score if depot else score, key, line))
    selected = mains.copy()
    for village, group in sorted(sides.items()):
        chosen = set()
        for _, key, line in sorted(group, key=lambda item: item[0]):
            name = key[0]
            if name and name in chosen:
                continue
            if len(chosen) >= (8 if village == "Kißlegg" else 3):
                break
            chosen.add(name or line.wkb_hex)
            selected.append((key, line, [name or "Ortsstraße"]))
    directed = []
    for road_id, ((name, ref, both, width, allows_truck), line, labels) in enumerate(
        selected
    ):
        # Keep side traffic local to its settlement, even for long connecting
        # roads that continue across the next fields.
        if not ref and line.length > 360:
            near = min(areas.values(), key=line.distance)
            if (
                name in {"Stolzenseeweg", "Bahnhofstraße"}
                and station.distance(line) < 500
            ):
                near = station
            start = float(np.clip(line.project(near) - 180, 0, line.length - 360))
            line = substring(line, start, start + 360)
        # Offset and sample the entire connected road before dividing its poses
        # among download patches. All pieces share a heading family and speed.
        show_mixer = bool({"Emmelhofer Straße", "Hauptstraße"}.intersection(labels))
        depot = name == "Stolzenseeweg" and station.distance(line) < 550
        for direction in range(2 if ref and both and width else 1):
            physical = line.reverse() if direction else line
            seed = zlib.crc32(physical.wkb)
            truck = allows_truck and (
                depot or ref and (direction == 0 if show_mixer else seed % 11 == 0)
            )
            kind = "truck" if truck else "wagon" if seed % 3 == 0 else "car"
            for xy in right_hand_samples(physical, width / 4, STEP):
                directed_labels = labels[::-1] if direction else labels
                names = np.full(len(xy), directed_labels[0], dtype=object)
                for edge in range(1, len(directed_labels)):
                    if directed_labels[edge] != directed_labels[edge - 1]:
                        vertex = physical.coords[edge]
                        at = np.argmin(np.sum((xy - vertex) ** 2, axis=1))
                        names[at:] = directed_labels[edge]
                directed.append((ref, name, road_id, kind, xy, names))
    yield from protect_junctions(directed)


def aligned_ends(a, b):
    # Compare inward-pointing tangents, independent of lane travel direction.
    for left in (a, a[::-1]):
        for right in (b, b[::-1]):
            if np.linalg.norm(left[0] - right[0]) > 4:
                continue
            u, v = left[7] - left[0], right[7] - right[0]
            if np.dot(u, v) < -0.87 * np.linalg.norm(u) * np.linalg.norm(v):
                yield (left[0] + right[0]) / 2


def protect_junctions(directed):
    """Stop secondary flows before an actual crossing or close merge.

    A pair of opposing lanes derived from the same road shares a cross-section.
    Elsewhere keep the higher-class through movement, with a stable tie break.
    """
    directed = sorted(
        directed,
        key=lambda lane: (
            {"B": 0, "L": 1, "K": 2}.get(lane[0][:1], 3),
            lane[0],
            lane[1],
            lane[2],
        ),
    )
    lines = [LineString(lane[4]) for lane in directed]
    tree = STRtree(lines)
    for i, (ref, _, road_id, kind, xy, names) in enumerate(directed):
        # Nearby parallel lanes are legitimate separate carriageways. A crossing
        # or merge approaches within the combined vehicle widths.
        near = tree.query(lines[i], predicate="dwithin", distance=2.7)
        protected = []
        for j in near:
            if j >= i or road_id == directed[j][2]:
                continue
            guard = lines[j].buffer(8.5)
            if ref and ref == directed[j][0]:
                # Width/access can legitimately split a corridor. Preserve its
                # aligned continuation at this endpoint only; a crossing with
                # the same road farther along still needs its own setback.
                for join in aligned_ends(xy, directed[j][4]):
                    guard = guard.difference(Point(join).buffer(14))
            protected.append(guard)
        keep = np.ones(len(xy), bool)
        if protected:
            # 8.5 m separates two 7 m mixer bodies with margin for interpolation.
            outside = union_all(protected)
            keep = ~intersects_xy(outside, xy[:, 0], xy[:, 1])
        for start, end in np.flatnonzero(np.diff(np.r_[False, keep, False])).reshape(
            -1, 2
        ):
            if end - start >= 25:
                yield names[start:end], ref or None, kind, xy[start:end]
