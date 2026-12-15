"""Place half barriers and warning lights at the surveyed level crossings."""

import gzip
import json
import math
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
        for (ax, ay), (bx, by) in zip(lines, lines[1:], strict=False):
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


def level_crossings():
    with gzip.open(REGION) as source:
        ways = [
            (tags, line)
            for tags, geometry in json.load(source)
            for line in (geometry if isinstance(geometry[0][0], list) else [geometry])
        ]
    groups = []
    for crossing in json.loads(SURVEY.read_text()):
        tags, bearing = road_at(crossing["point"], ways)
        angle = math.radians(bearing)
        for group in groups:
            x, y = group["point"]
            dx, dy = crossing["point"][0] - x, crossing["point"][1] - y
            if math.hypot(dx, dy) > SHARED_ROAD_METRES:
                continue
            along = dx * math.cos(group["angle"]) + dy * math.sin(group["angle"])
            group["tracks"].append({"osm": crossing["osm"], "along": round(along, 2), **crossing})
            break
        else:
            groups.append(
                {
                    "point": crossing["point"],
                    "angle": angle,
                    "bearing": round(bearing, 1),
                    "road": " · ".join(
                        filter(None, (tags.get("name"), tags.get("ref")))
                    ),
                    "width": ROAD[tags["highway"]],
                    "tracks": [{"osm": crossing["osm"], "along": 0, **crossing}],
                }
            )
    return [
        {
            "road": group["road"],
            "bearing": group["bearing"],
            "width": group["width"],
            "tracks": [
                {"osm": track["osm"], "along": track["along"], "distances": track["distances"]}
                for track in group["tracks"]
            ],
        }
        for group in groups
    ]


if __name__ == "__main__":
    OUTPUT.write_text(json.dumps(level_crossings(), indent=2, ensure_ascii=False) + "\n")
