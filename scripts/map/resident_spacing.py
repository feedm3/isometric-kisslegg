"""Measure repeat distances once at bake time, across all residential map cells."""

import math
from collections import defaultdict

# These authored scenes have the same recognizable gesture as an atlas style.
PILOT_GESTURES = {
    "lesestunde": 0,
    "blumenpflege": 1,
    "blumendusche": 1,
    "hofkehren": 2,
    "gartenmusik": 9,
}


def annotate_household_spacing(rows, witnesses, pilot):
    styles = defaultdict(list)
    for entries in rows.values():
        for row in entries:
            if row[2] < 12:
                styles[row[2]].append(row)
    anchors = {tuple(w["point"]) for w in witnesses}
    for style, group in styles.items():
        fixed = [
            h["point"] for h in pilot if PILOT_GESTURES.get(h.get("activity")) == style
        ]
        # Named gardens take priority. Within each set, introduce the most
        # isolated garden first, so zooming out leaves a spread across the map.
        distance = {
            tuple(row[:2]): min(
                (math.dist(row[:2], p) for p in fixed), default=math.inf
            )
            for row in group
        }
        by_point = {tuple(row[:2]): row for row in group}
        while distance:
            point = max(distance, key=lambda p: (p in anchors, distance[p], p))
            gap = distance.pop(point)
            if math.isfinite(gap):
                by_point[point].append(math.floor(gap))
            for other, previous in distance.items():
                distance[other] = min(previous, math.dist(point, other))
