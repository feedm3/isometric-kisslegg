"""Place half barriers and warning lights at the surveyed level crossings."""

import gzip
import json
import math
from itertools import pairwise
from pathlib import Path

from roads import ROAD

ROOT = Path(__file__).resolve().parents[2]
SURVEY = ROOT / "data/osm/rail-crossings.json"
REGION = ROOT / "data/osm/region.json.gz"
OUTPUT = ROOT / "src/data/level-crossings.json"
# Two tracks on one road share a pair of barriers.
SHARED_ROAD_METRES = 12


def road_at(point, ways):
    """The carriageway through a crossing node: tags and bearing in degrees."""
    px, py = point
    best = None
    for tags, lines in ways:
        if "highway" not in tags:
            continue
        for (ax, ay), (bx, by) in pairwise(lines):
            dx, dy = bx - ax, by - ay
            length = dx * dx + dy * dy
            if not length:
                continue
            t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / length))
            distance = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if distance < 0.5 and (best is None or length > best[0]):
                best = (length, tags, math.degrees(math.atan2(dy, dx)))
    if best is None:
        raise ValueError(f"No road through the level crossing at {point}")
    return best[1], best[2]


def crossing_groups(crossings):
    """Tracks behind the same pair of gates share one road reservation."""
    groups = []
    for crossing in crossings:
        for group in groups:
            if math.dist(crossing["point"], group[0]["point"]) <= SHARED_ROAD_METRES:
                group.append(crossing)
                break
        else:
            groups.append([crossing])
    return groups


def level_crossings():
    with gzip.open(REGION) as source:
        ways = [
            (tags, line)
            for tags, geometry in json.load(source)
            for line in (geometry if isinstance(geometry[0][0], list) else [geometry])
        ]
    roads = []
    for group in crossing_groups(json.loads(SURVEY.read_text())):
        origin = group[0]["point"]
        tags, bearing = road_at(origin, ways)
        angle = math.radians(bearing)
        tracks = []
        for crossing in group:
            dx, dy = (b - a for a, b in zip(origin, crossing["point"], strict=True))
            along = dx * math.cos(angle) + dy * math.sin(angle)
            tracks.append(
                {
                    "osm": crossing["osm"],
                    "along": round(along, 2) if tracks else 0,
                    "distances": crossing["distances"],
                }
            )
        roads.append(
            {
                "road": " · ".join(filter(None, (tags.get("name"), tags.get("ref")))),
                "bearing": round(bearing, 1),
                "width": ROAD[tags["highway"]],
                "tracks": tracks,
            }
        )
    return roads


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(level_crossings(), indent=2, ensure_ascii=False) + "\n")
