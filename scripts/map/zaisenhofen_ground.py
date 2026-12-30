"""Continuous work yards, their few painted bay ends and the grass helipad."""

import json
from functools import cache

import ground_surfaces
import numpy as np
from shapely import LineString, Point, Polygon, box, union_all
from shapely.affinity import affine_transform, rotate, translate
from sources import ROOT

# LoD2 assigns 6 m to both the helipad and a parking surface. Neither
# volume appears in DOP20 or nDOM1. Keep the cadastral records intact.
OPEN_GROUND = frozenset({3034884235, 2711901948})
COLORS = {
    "works-asphalt": ground_surfaces.COLORS["hardstanding"],
    "loading-yard": "#bbb6a9",
    "recycling-yard": "#b2aa9d",
    "yard-verge": "#a7b882",
    "loading-mark": "#e6e1d3",
    "landing-edge": "#c5c49e",
    "landing-pad": "#a5ac85",
    "landing-mark": "#f6f1da",
}


@cache
def courts():
    return json.loads((ROOT / "data/zaisenhofen-ground.json").read_text())


# These OSM centre lines cross the paved surfaces themselves. Keep them in
# the road graph, but omit the duplicate raised kerbs in the ground pass.
AISLES = frozenset(way for site in courts() for way in site["aisles"])


def helipad():
    x, y = 843.2, -1998.6
    centre = Point(x, y)
    yield "landing-edge", centre.buffer(7.6, quad_segs=12)
    yield "landing-pad", centre.buffer(7.35, quad_segs=12)
    # The long strokes run almost east-west. The crossbar faces the path.
    h = union_all(
        [box(-3.2, -1.6, 3.2, -1), box(-3.2, 1, 3.2, 1.6), box(-0.3, -1, 0.3, 1)]
    )
    yield "landing-mark", translate(rotate(h, -6), x, y)


def bay_ends():
    # Only the small T marks at the heads of these rows are visible in
    # DOP20. Do not extend them into full stripes across the loading apron.
    tip = box(-0.59, -0.08, 0.59, 0.08).union(box(-0.08, 0, 0.08, 0.71))
    for x, y, dx, dy, count, side in (
        (1029.13, -1841.37, 2.515, -0.10, 6, 1),
        (1046.49, -1897.68, 2.38, -0.14, 3, 1),
        # Local contrast reveals the last marks under the building shadow.
        (1071.04, -1900.72, 2.34, 0.84, 7, 1),
        (1072.77, -1916.20, 2.77, 0.22, 6, -1),
        (1077.85, -1931.32, 2.55, 0.20, 6, 1),
        (1112.98, -1961.95, 2.71, 0.22, 11, 1),
        (1146.86, -1959.22, 2.87, 0.245, 7, 1),
    ):
        length = np.hypot(dx, dy)
        a, b = dx / length, dy / length
        for i in range(count):
            yield affine_transform(
                tip, [a, -side * b, b, side * a, x + dx * i, y + dy * i]
            )

    # The yard south of the junction has full, one-sided stalls. Keep
    # the crossing between the two runs open.
    for x, y, dx, dy, count in (
        (937.2, -1780.4, -0.10, -2.47, 17),
        (947.2, -1775.2, 2.55, -0.11, 4),
    ):
        start = np.array([x, y])
        step = np.array([dx, dy])
        across = np.array([dy, -dx]) * (5 / np.hypot(dx, dy))
        yield LineString([start, start + count * step]).buffer(0.08, cap_style="flat")
        for i in range(count + 1):
            point = start + i * step
            yield LineString([point, point + across]).buffer(0.08, cap_style="flat")


def surfaces():
    for site in courts():
        for kind, outline in site["areas"]:
            yield kind, Polygon(outline)
    for mark in bay_ends():
        yield "loading-mark", mark
    yield from helipad()
