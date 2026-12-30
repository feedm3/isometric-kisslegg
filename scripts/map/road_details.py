"""Ground paint at DOP20-confirmed crossings and the two large roundabouts."""

import math
from functools import cache

import ground_surfaces
import numpy as np
import side_streets
from roads import COLORS, ROAD

# OSM node, east, north, road bearing counterclockwise from east, atlas
# road class and length of the white bars. DOP20 confirms all ten zebra
# markings. Some road ribbons are narrower than the photographed asphalt.
CROSSINGS = (
    (76459932, 302.74, 61.56, 151.9, "secondary", 4.1),
    (76459936, 672.48, -294.82, 128, "secondary", 3.8),
    (286644263, 184.42, 658.06, 98.6, "residential", 3.2),
    (389498442, -42.23, 413.79, 99.1, "secondary", 3.6),
    (389498443, 21.45, 193.38, 109.4, "secondary", 3.8),
    (389498444, 139.89, 85.55, 7.2, "secondary", 4.1),
    (389498445, 215.75, 115.73, 43.5, "tertiary", 3.8),
    (12132092874, 52.2, 698.33, 175.6, "residential", 4.1),
    (12376182511, 431.52, -46.45, 133.5, "secondary", 3.6),
    (14170736513, -288.01, 656.81, 14.7, "service", 2.8),
)

# Centre, inner edge of the road, radius of the island, radius of the
# painted ring, ground cover. Both circles fit inside the OSM road ribbons.
ISLANDS = (
    (186.2, 686.4, 6.79, 5.2, 7.85, "dry-grass"),
    (699.4, -1699.6, 13.1, 12.1, 12.55, "island-grass"),
)


def zebra(node, x, y, bearing, kind, length):
    a = math.radians(bearing)
    along = np.array([math.cos(a), math.sin(a)])
    across = along[::-1] * [-1, 1]

    def band(width, low, high):
        half = along * (width / 2)
        p, q = (x, y) + across * low, (x, y) + across * high
        return np.array([p - half, p + half, q + half, q - half])

    width = ROAD[kind]
    arterial = kind in {"secondary", "tertiary"}
    # Knock out just the lane dash, including its ends between the bars.
    if arterial:
        yield "dash-gap", band(length + 0.7, -0.3, 0.3)
    # Two crossings have a central refuge. Break the paint there without
    # inventing a raised divider across either of the animated traffic lanes.
    split = node in (76459936, 12132092874)
    count = round(width - 0.3)
    if split and count % 2:
        count -= 1
    spacing = (width - (1.2 if split else 0.4)) / count
    for i in range(count):
        d = (i - (count - 1) / 2) * spacing
        if split:
            d += math.copysign(0.4, d)
        yield "zebra", band(length, d - spacing / 4, d + spacing / 4)


def island(x, y, edge, radius, line, cover):
    angles = np.linspace(0, math.tau, 64, endpoint=False)
    directions = np.column_stack([np.cos(angles), np.sin(angles)])

    def ring(r):
        return (x, y) + r * directions

    # The overrun strip, pale kerb and the two different planted centres.
    yield "apron", ring(edge)
    for i in range(0, len(directions), 2):
        pair = directions[i : i + 2]
        yield "apron-slab", (x, y) + np.vstack([edge * pair, radius * pair[::-1]])
    yield "kerb-light", ring(radius + 0.3)
    yield cover, ring(radius)
    # Two simple half-rings also fill correctly in the raster road pass.
    for start in (0, 32):
        half = np.roll(directions, -start, axis=0)[:33]
        yield (
            "ring-line",
            (x, y) + np.vstack([half * (line + 0.1), half[::-1] * (line - 0.1)]),
        )


def approaches():
    # DOP20 at Zaisenhofen. The divided mouths of the approaches are wider
    # than the atlas road strokes. Fill the space between them before drawing
    # the pale kerbs and their paved centres.
    # The east fork has an open wedge all the way to the ends of the two
    # strokes. The paved infill sits behind the ring and the splitter.
    yield (
        "local",
        np.array([(719.5, -1694.7), (728, -1698), (730.5, -1699.6), (719.5, -1702.4)]),
    )
    for outline, bearing in (
        ([(698, -1679), (702.6, -1679), (701.9, -1669.5), (700.2, -1669.5)], 87),
        ([(697.9, -1720.2), (703, -1720.2), (702.1, -1730.6), (700, -1730.6)], 273),
        ([(679, -1695), (678.6, -1700), (668.5, -1698.8), (668.5, -1697.1)], 176),
        ([(720.1, -1695.9), (720.1, -1701), (726.6, -1700.3), (727, -1698)], 4),
    ):
        slab = np.array(outline)
        yield "splitter", slab
        yield "splitter-inset", slab.mean(0) + (slab - slab.mean(0)) * [0.83, 0.82]
        yield from broken_ring(699.4, -1699.6, 20.25, bearing, 13)

    # Station splitter paint. The atlas has single two-way ribbons here,
    # so keep the lines narrow and centred between the two directions.
    for x, y, bearing, length in [(170.15, 689, 174, 9.0), (201.5, 681.3, -20, 7.5)]:
        angle = math.radians(bearing)
        along = np.array([math.cos(angle), math.sin(angle)])
        cross = along[::-1] * [-1, 1]
        p, q = (x, y) - along * length / 2, (x, y) + along * length / 2
        yield (
            "splitter",
            np.array(
                [p - cross * 0.54, p + cross * 0.54, q + cross * 0.28, q - cross * 0.28]
            ),
        )
    for bearing, count in [(170, 6), (-18, 6), (-111, 5), (74, 3)]:
        yield from broken_ring(186.2, 686.4, 11.35, bearing, count)


def broken_ring(x, y, radius, bearing, count):
    for i in range(count):
        middle = math.radians(bearing) + (i - (count - 1) / 2) * 0.94 / radius
        a = middle + np.array([-0.29, 0.29]) / radius
        pair = np.column_stack([np.cos(a), np.sin(a)])
        yield (
            "ring-line",
            (x, y)
            + np.vstack([(radius - 0.105) * pair, (radius + 0.105) * pair[::-1]]),
        )


@cache
def paint():
    pieces = [zebra(*row) for row in CROSSINGS] + [island(*row) for row in ISLANDS]
    pieces.insert(0, side_streets.paint())
    pieces.append(approaches())
    return ground_surfaces.indexed(
        [
            ("road-" + kind, [points.tolist()])
            for part in pieces
            for kind, points in part
        ]
    )


PALETTE = {"road-" + name: tone for name, tone in COLORS.items()}
