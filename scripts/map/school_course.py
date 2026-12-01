"""North-up survey drawing and the connected riding itinerary of the traffic school."""

import itertools
import json
import math

import numpy as np
from PIL import Image, ImageDraw
from shapely import LineString
from shapely.ops import substring
from sources import ORIGIN, ROOT

PLAN = json.loads((ROOT / "data/cycling-school.json").read_text())
SCALE = PLAN["pixelsPerMetre"]
ORIGIN_XY = np.array(PLAN["northwest"]) - ORIGIN[:2]
STREETS = {
    (a, b): [PLAN["nodes"][a], *middle, PLAN["nodes"][b]]
    for a, b, middle in PLAN["streets"]
}


def world(points):
    return ORIGIN_XY + np.asarray(points) / [SCALE, -SCALE]


def itinerary():
    sequence = PLAN["itinerary"].split()
    if sequence[0] != sequence[-1]:
        raise ValueError("The school lesson must return to its starting junction")
    visited, points = set(), []
    for a, b in itertools.pairwise(sequence):
        edge = (a, b) if (a, b) in STREETS else (b, a)
        ordered = STREETS[edge]
        if edge != (a, b):
            ordered = ordered[::-1]
        visited.add(edge)
        points.extend(ordered[:-1])
    if visited != STREETS.keys():
        raise ValueError(f"Unvisited training streets: {STREETS.keys() - visited}")
    # Offset locally. Offsetting a self-intersecting LineString as one GEOS
    # operation would discard repeated traversals through the same junction.
    corners = world(points)
    forward = np.roll(corners, -1, axis=0) - corners
    lengths = np.linalg.norm(forward, axis=1)
    forward /= lengths[:, None]
    right = forward[:, [1, 0]] * [1, -1]
    incoming = np.roll(right, 1, axis=0)
    corners += (
        0.66
        * (right + incoming)
        / np.maximum(0.55, 1 + (right * incoming).sum(axis=1))[:, None]
    )
    rounded = []
    for i, vertex in enumerate(corners):
        before = corners[i - 1] - vertex
        after = corners[(i + 1) % len(corners)] - vertex
        a = vertex + before * min(0.42, 1.45 / np.linalg.norm(before))
        b = vertex + after * min(0.42, 1.45 / np.linalg.norm(after))
        for t in np.linspace(0, 1, 7):
            rounded.append((1 - t) ** 2 * a + 2 * t * (1 - t) * vertex + t * t * b)
    lane = LineString([*rounded, rounded[0]])
    return lane


# Centres of the four approach bars in the north-up drawing.
STOP_LINES = {
    "east": [547, 504],
    "west": [442, 539],
    "north": [482, 458],
    "south": [504, 563],
}
FRONT_CLEARANCE = 1.15  # Bike anchor to the line, including the front wheel.


def approach(name):
    line = world(STOP_LINES[name])
    forward = world(PLAN["nodes"]["cross"]) - line
    forward /= np.linalg.norm(forward)
    return line, forward, np.array([forward[1], -forward[0]])


def stop_visits(lane):
    # Intersect every directed pass separately, including repeated street links.
    xy = np.asarray(lane.coords)
    lengths = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    cumulative = np.r_[0, np.cumsum(lengths)]
    visits = []
    for name in STOP_LINES:
        line, forward, right = approach(name)
        along = (xy - line) @ forward
        for i in np.flatnonzero((along[:-1] < 0) & (along[1:] >= 0)):
            fraction = -along[i] / (along[i + 1] - along[i])
            point = xy[i] + fraction * (xy[i + 1] - xy[i])
            if 0 < (point - line) @ right < 2.4:
                visits.append(
                    (
                        (cumulative[i] + fraction * lengths[i] - FRONT_CLEARANCE)
                        % lane.length,
                        name,
                    )
                )
    return sorted(visits)


def plan_texture(features):
    # Three samples per reference pixel = 24 samples per metre. The export
    # contains our vector drawing only. The aerial photograph stays in cache.
    factor = 3
    im = Image.new("RGBA", (880 * factor, 960 * factor))
    draw = ImageDraw.Draw(im)

    def xy(points):
        return [
            tuple(p) for p in (np.array(points) * factor).round().astype(int).tolist()
        ]

    def stroke(points, width, colour):
        draw.line(
            xy(points), fill=colour, width=max(1, round(width * factor)), joint="curve"
        )

    def poly(points, colour):
        draw.polygon(xy(points), fill=colour)

    def oval(cx, cy, r, colour, rim=None, thickness=1):
        draw.ellipse(
            xy([[cx - r, cy - r], [cx + r, cy + r]]),
            fill=colour,
            outline=rim,
            width=round(thickness * factor),
        )

    def dashes(points, on, off, width, start=0):
        line = LineString(points)
        for d in np.arange(start, line.length, on + off):
            offsets = np.linspace(
                d, min(d + on, line.length), max(2, math.ceil(on / 3))
            )
            stroke([line.interpolate(s).coords[0] for s in offsets], width, ivory)

    curb, grass, asphalt, ivory = "#c5c0af", "#bdcc95", "#a9a69d", "#faf5df"
    # Restore the narrow bits of lawn formerly occupied by the schematic
    # 3.2-m OSM roads, keeping the surrounding survey texture transparent.
    for tags, line, _ in features:
        p = (np.array(line) - ORIGIN_XY) * [SCALE, -SCALE]
        if tags.get("highway") == "service" and np.all(
            (p[:, 0] > 105) & (p[:, 0] < 765) & (p[:, 1] > 330) & (p[:, 1] < 890)
        ):
            stroke(p, 28, grass)
    verge = im.copy()

    def kerb(ring):
        # Short quadratic fillets soften the digitised polygon corners without
        # cutting across the wider grass islands or straight junction approaches.
        vertices = np.array(ring)
        result = []
        for i, vertex in enumerate(vertices):
            prior = vertices[i - 1] - vertex
            following = vertices[(i + 1) % len(vertices)] - vertex
            a = vertex + prior * min(0.35, 6 / np.linalg.norm(prior))
            b = vertex + following * min(0.35, 6 / np.linalg.norm(following))
            for t in (0, 0.25, 0.5, 0.75, 1):
                result.append((1 - t) ** 2 * a + 2 * t * (1 - t) * vertex + t * t * b)
        return result

    pavement = [kerb(ring) for ring in PLAN["pavement"]]
    poly(kerb(PLAN["apron"]), "#bbb8a9")
    poly(PLAN["apronIsland"], grass)
    stroke([*PLAN["apronIsland"], PLAN["apronIsland"][0]], 1.8, curb)
    # Parking bays along the schoolyard edge of the turning apron.
    for x in range(182, 350, 18):
        y = 340 - (x - 182) * 0.07
        stroke([[x, y], [x - 3, y - 17]], 1.1, "#ddd9c9")
    # Outer silhouette and planted islands give the roads their observed
    # changing widths, especially the flared approaches at the central junction.
    poly(pavement[0], asphalt)
    for ring in pavement[1:]:
        # Preserve the lawn, shadows and any existing trees in the island.
        mask = Image.new("1", im.size)
        ImageDraw.Draw(mask).polygon(xy(ring), fill=1)
        # Clear the new asphalt inside the island; reinstate displaced OSM road separately below.
        im.paste((0, 0, 0, 0), (0, 0, *im.size), mask)
    for ring in pavement:
        stroke([*ring, ring[0]], 1.5, curb)
    # The separate paved footway runs inside the waterside bend.
    stroke(
        [
            [213, 639],
            [223, 673],
            [236, 717],
            [251, 756],
            [274, 789],
            [302, 809],
            [339, 820],
            [373, 819],
        ],
        8.5,
        "#cec7b6",
    )
    verge.alpha_composite(im)
    im = verge
    draw = ImageDraw.Draw(im)
    # Narrow kerbed waiting area on the school-side approach to the lights.
    waiting = [
        [493, 397],
        [502, 401],
        [507, 426],
        [514, 456],
        [512, 470],
        [486, 474],
        [483, 465],
        [503, 461],
        [501, 444],
    ]
    poly(waiting, "#c8c3b4")
    stroke([*waiting, waiting[0]], 1.2, "#a6a395")
    for x, y in [(499, 410), (503, 433), (507, 453)]:
        stroke([[x, y], [x + 5, y - 1]], 0.75, "#b6b2a7")
    # Dashes follow the bends; gaps leave the mini-roundabout, crossing and
    # actual intersection mouths clear.
    for a, b, on, off, start, trim in [
        ("gate", "northEntry", 28, 16, 6, 9),
        ("eastT", "school", 23, 14, 12, 56),
        ("southEntry", "southT", 24, 18, 18, 19),
        ("southT", "southBend", 24, 18, 10, 15),
        ("southBend", "eastLow", 24, 18, 18, 18),
        ("eastLow", "eastFork", 18, 16, 8, 7),
        ("eastFork", "eastT", 22, 15, 12, 15),
        ("westT", "southT", 20, 24, 30, 17),
    ]:
        path = LineString(STREETS[a, b])
        dashes(substring(path, start, path.length - trim).coords, on, off, 1.8)
    dashes([[212, 596], [235, 589]], 30, 4, 1.8)
    dashes([[271, 581], [321, 568], [371, 552], [431, 533]], 21, 12, 1.8)
    for mark in PLAN["brokenLines"]:
        dashes(mark, 8, 6, 2.4)
    for mark in PLAN["paint"]:
        stroke(mark, 2.1, ivory)
    for name, centre in STOP_LINES.items():
        _, _, right = approach(name)
        stroke([centre, centre + right * [SCALE, -SCALE] * 2.15], 2.8, ivory)
    for x, y, dx, dy in PLAN["arrows"]:
        along = np.array([dx, dy])
        along /= np.linalg.norm(along)
        side = np.array([-along[1], along[0]])
        tip = np.array([x, y]) + along * 6
        stroke([tip - along * 15, tip], 2.1, ivory)
        poly(
            [
                tip,
                tip - along * 6 + side * 2.9,
                tip - along * 4,
                tip - along * 6 - side * 2.9,
            ],
            ivory,
        )
    # Seven zebra stripes between the western T junction and the roundabout.
    tangent = np.array([0.966, -0.259])
    across = np.array([0.259, 0.966])
    for offset in range(-18, 20, 6):
        c = [254, 585] + across * offset
        poly(
            [
                c + tangent * a + across * b
                for a, b in [(-11, -1.7), (11, -1.7), (11, 1.7), (-11, 1.7)]
            ],
            ivory,
        )
    oval(179, 604, 34, asphalt, curb, 1.4)
    oval(179, 604, 14, "#b5afa0", ivory, 2.4)
    # Broken outer ring across the three entries.
    for start, end in [
        (18, 57),
        (71, 106),
        (122, 170),
        (185, 228),
        (245, 280),
        (296, 340),
    ]:
        angles = np.radians(np.linspace(start, end, 10))
        stroke(
            np.column_stack((179 + 35 * np.cos(angles), 604 + 35 * np.sin(angles))),
            1.8,
            ivory,
        )
    return np.asarray(im), factor
