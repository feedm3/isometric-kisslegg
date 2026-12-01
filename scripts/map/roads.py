"""OSM road ribbons in metres, with pavements on the tagged side of each way."""

import numpy as np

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


def surfaces(tags, points):
    """Joined strips retain surveyed bends. OSM left/right follows the way direction."""
    p = np.asarray(points, dtype=float)
    p = p[np.r_[True, np.any(np.diff(p, axis=0) != 0, axis=1)]]
    if len(p) < 2:
        return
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
    # For the two-way county road through the centre, continue the mapped markings
    # across splits with no marking tag. Explicit absence always wins.
    markings = tags.get("lane_markings")
    county_road = tags.get("ref") == "K 8043" and kind == "tertiary"
    if (
        surface == "arterial"
        and tags.get("oneway") not in {"yes", "1", "true", "-1"}
        and tags.get("junction") != "roundabout"
        and (
            markings == "yes"
            or (
                markings is None
                and county_road
                and (
                    tags.get("name") == "Fürst-Maximilian-Straße"
                    or tags.get("osm_id") == 33736242
                )
            )
        )
    ):
        arc = np.r_[0, np.cumsum(length)]
        for start in np.arange(2, arc[-1] - 2, 9):
            distances = [start, min(start + 3, arc[-1])]
            ends = np.column_stack([np.interp(distances, arc, col) for col in p.T])
            n = normal[np.searchsorted(arc[1:], start)] * 0.09
            yield "mark", np.vstack((ends + n, (ends - n)[::-1]))
