"""OSM road ribbons in metres, with pavements on the tagged side of each way."""

import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely import union_all
from shapely.geometry import LineString, Polygon

ROAD = {
    "motorway": 10,
    "trunk": 9,
    "motorway_link": 6,
    "primary_link": 5,
    "secondary_link": 5,
    "primary": 8,
    "secondary": 7.5,
    "tertiary": 7,
    "unclassified": 5,
    "residential": 5.3,
    "living_street": 4.3,
    "service": 3.2,
    "track": 2.5,
    "cycleway": 2.2,
    "footway": 1.6,
    "path": 1.5,
    "pedestrian": 4,
    "steps": 1.5,
}
ROAD_TAGS = {
    "ref",
    "sidewalk",
    "sidewalk:left",
    "sidewalk:right",
    "sidewalk:both",
    "footway",
    "lane_markings",
    "lanes",
    "junction",
    "motorcar",
    "vehicle",
    "foot",
}
COLORS = {
    "curb": "#979689",
    "sidewalk": "#e2dac7",
    "path": "#d6c6a5",
    "shared": "#c7bcaa",
    "local": "#c2beb0",
    "arterial": "#a2a3a0",
    "mark": "#eeeae0",
}
ORDER = list(COLORS)


@lru_cache(maxsize=1)
def official_corridors():
    source = Path(__file__).resolve().parents[2] / "data/classified-roads.json"
    catalogue = json.loads(source.read_text())
    lines = defaultdict(list)
    for section in catalogue["sections"]:
        lines[section["ref"]].append(LineString(section["points"]))
    return Polygon(catalogue["outline"]), {
        ref: union_all(segments).buffer(15) for ref, segments in lines.items()
    }


def main_road_ref(tags, points):
    """Match an OSM carriageway against the SIB-BW network within the atlas."""
    if tags.get("highway") not in {"primary", "secondary", "tertiary", "trunk"}:
        return None
    outline, corridors = official_corridors()
    road = LineString(points).intersection(outline)
    length = road.length
    if length < 1:
        return None
    matches = [
        ref
        for ref, corridor in corridors.items()
        if road.intersection(corridor).length >= 0.8 * length
    ]
    for ref in tags.get("ref", "").split(";"):
        if ref.strip() in matches:
            return ref.strip()
    return matches[0] if len(matches) == 1 else None


def right_hand_samples(line, offset, step):
    """Round the corners of the offset lane, then sample its own arc in metres."""
    side = (
        line.offset_curve(-offset, quad_segs=8, join_style="round") if offset else line
    )
    for lane in getattr(side, "geoms", (side,)):
        if lane.length < 20:
            continue
        coords = np.asarray(lane.coords)
        coords = coords[np.r_[True, np.any(np.diff(coords, axis=0) != 0, axis=1)]]
        delta = np.diff(coords, axis=0)
        lengths = np.linalg.norm(delta, axis=1)
        tangent = delta / lengths[:, None]
        # A quadratic joins the two straight tangents within 2 m of each corner.
        # Short neighbouring edges share the available turning distance.
        trim = np.minimum(2, np.minimum(lengths[:-1], lengths[1:]) / 2)[:, None]
        vertex = coords[1:-1]
        before = vertex - trim * tangent[:-1]
        after = vertex + trim * tangent[1:]
        t = np.linspace(0, 1, 9)[None, :, None]
        curves = (
            (1 - t) ** 2 * before[:, None]
            + 2 * t * (1 - t) * vertex[:, None]
            + t**2 * after[:, None]
        )
        path = np.vstack((coords[0], curves.reshape(-1, 2), coords[-1]))
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        samples = np.arange(0, arc[-1], step)
        yield np.column_stack([np.interp(samples, arc, axis) for axis in path.T])


def sidewalk_sides(tags):
    sides = []
    for side in ("left", "right"):
        value = tags.get(
            "sidewalk:" + side, tags.get("sidewalk:both", tags.get("sidewalk"))
        )
        if value in ("yes", "both", side) and (
            value != "yes"
            or any(k in tags for k in ("sidewalk:" + side, "sidewalk:both"))
        ):
            sides.append(side)
    return sides


def ribbon_axes(points):
    """Centreline, edge normals and miter joins for metre-based road strips."""
    p = np.asarray(points, dtype=float)
    p = p[np.r_[True, np.any(np.diff(p, axis=0) != 0, axis=1)]]
    if len(p) < 2:
        return None
    delta = np.diff(p, axis=0)
    length = np.linalg.norm(delta, axis=1)
    normal = delta[:, ::-1] * [-1, 1] / length[:, None]
    joins = np.vstack((normal[0], normal[:-1] + normal[1:], normal[-1]))
    miter = (
        joins
        / np.maximum(np.sum(joins * np.vstack((normal, normal[-1])), axis=1), 0.5)[
            :, None
        ]
    )

    return p, length, normal, miter


def surfaces(tags, points):
    """Joined strips retain surveyed bends. OSM left/right follows the way direction."""
    axes = ribbon_axes(points)
    if axes is None:
        return
    p, length, normal, miter = axes

    def strip(a, b):
        return np.vstack((p + miter * a, (p + miter * b)[::-1]))

    kind = tags["highway"]
    half = ROAD[kind] / 2
    if tags.get("footway") == "sidewalk":
        surface = "sidewalk"
    elif kind in ("footway", "path", "track", "cycleway", "steps"):
        surface = "path"
    elif kind in ("living_street", "pedestrian"):
        surface = "shared"
    elif kind in ("secondary", "primary", "trunk", "motorway", "tertiary"):
        surface = "arterial"
    else:
        surface = "local"
    yield "curb", strip(-half - 0.20, half + 0.20)
    for side in sidewalk_sides(tags):
        sign = 1 if side == "left" else -1
        yield "sidewalk", strip(sign * (half + 0.18), sign * (half + 1.85))
    yield surface, strip(-half, half)
    # Dashes identify classified two-way carriageways, including sections where
    # the OSM extract records missing paint. The official network excludes motorways.
    if (
        surface == "arterial"
        and tags.get("oneway", "no") in {"no", "0", "false"}
        and tags.get("junction") not in {"roundabout", "circular"}
        and tags.get("lanes") != "1"
        and main_road_ref(tags, p)
    ):
        arc = np.r_[0, np.cumsum(length)]
        for start in np.arange(2, arc[-1] - 2, 9):
            distances = [start, min(start + 3, arc[-1])]
            ends = np.column_stack([np.interp(distances, arc, col) for col in p.T])
            n = normal[np.searchsorted(arc[1:], start)] * 0.09
            yield "mark", np.vstack((ends + n, (ends - n)[::-1]))
