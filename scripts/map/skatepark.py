"""Small skate plaza by Gebrazhofer Straße in Kißlegg.

The DOP20 cell 566-5292 shows a small northern ramp, a wider obstacle in
the south and two low strips. The profiles, guards and colours are artwork.
"""

import math
from itertools import pairwise

import numpy as np
import sun
from raster import project
from regional_scenery import bake, foot
from shapely import LineString, Polygon, constrained_delaunay_triangles, get_parts

# Retain the planted island around the tree on the west side.
PAD = Polygon(
    [
        (787.6, -111.5),
        (787.6, -106.5),
        (791.4, -105.1),
        (791.4, -96.8),
        (789.1, -95.6),
        (786.1, -94.45),  # access from the service lane
        (787.7, -92.45),
        (790.2, -93.8),
        (793.3, -93.1),
        (797.4, -93.4),
        (798.4, -92.1),
        (803.4, -92.1),
        (805.8, -96.3),
        (807.3, -104.3),
        (807.3, -115.2),
        (806.2, -117.8),
        (803.5, -118.4),
    ]
)
FLOOR = (174, 170, 161)
METAL = (75, 84, 86)
TRIM = (228, 224, 205)
TEAL = (56, 125, 133)
SLATE = (64, 85, 97)


def point(x, y, h=0):
    # The paved plane meets the terrain at the scene's ground anchor.
    z = foot(798, -100)[2] + 0.029 * (x - 798) + 0.006 * (y + 100) + h
    return (*project(x, y, z), z, 0)


def surface(polygon, tone, h=0):
    for tri in get_parts(constrained_delaunay_triangles(polygon)):
        yield [point(x, y, h) for x, y in tri.exterior.coords], tone


def paving():
    yield from surface(PAD, (143, 141, 132), -0.045)
    yield from surface(PAD.buffer(-0.15, join_style="mitre"), FLOOR)
    for y in range(-115, -91, 5):
        cut = LineString([(787, y), (808, y)]).buffer(0.018)
        yield from surface(cut.intersection(PAD.buffer(-0.2)), (157, 153, 146), 0.008)


def face(corners, tone):
    # The same projection and cast direction as the surrounding buildings.
    cast = [point(x + h * sun.EAST, y + h * sun.NORTH, 0.015) for x, y, h in corners]
    yield cast, (128, 126, 120)
    yield [point(*corner) for corner in corners], tone


def box(x, y, z, w, d, h, colour, top):
    corners = [(x, y), (x + w, y), (x + w, y + d), (x, y + d)]
    for (a, b), (c, e) in pairwise(corners + [corners[0]]):
        yield from face([(a, b, z), (c, e, z), (c, e, z + h), (a, b, z + h)], colour)
    yield from face([(a, b, z + h) for a, b in corners], top)


def ramp(x, w, profile):
    """Fold a silver riding surface over two coloured cheek plates."""
    for y, h in (profile[0], profile[-1]):
        if h:
            yield from face([(x, y, 0), (x + w, y, 0), (x + w, y, h), (x, y, h)], SLATE)
    for (a, h), (b, k) in pairwise(profile):
        light = (k - h) / math.hypot(b - a, k - h)
        tone = np.array([184, 189, 184]) + light * 35
        for edge in (x, x + w):
            yield from face(
                [(edge, a, 0), (edge, b, 0), (edge, b, k), (edge, a, h)], TEAL
            )
        yield from face([(x, a, h), (x + w, a, h), (x + w, b, k), (x, b, k)], tone)
        # Painted edge stripes and steel side bands.
        strips = [(0, 0.08, METAL)]
        if w > 3:
            strips.extend([(0.12, 0.29, TEAL), (0.33, 0.395, TRIM)])
        for start, end, colour in strips:
            for edge in (x + start, x + w - end):
                width = end - start
                yield from face(
                    [
                        (edge, a, h + 0.02),
                        (edge + width, a, h + 0.02),
                        (edge + width, b, k + 0.02),
                        (edge, b, k + 0.02),
                    ],
                    colour,
                )


def north():
    # A bent transition, coping and access deck with a steel guard.
    profile = [
        (-96.4 + 2.55 * math.sin(t), 0.035 + 1.50 * (1 - math.cos(t)))
        for t in np.linspace(0, math.pi / 2, 13)
    ]
    profile += [(-92.65, 1.535), (-92.65, 0)]
    yield from ramp(799, 4.2, profile)
    yield from box(799, -93.91, 1.49, 4.2, 0.13, 0.11, METAL, TRIM)
    for x in (799.06, 801.06, 803.06):
        yield from box(x, -92.88, 1.535, 0.09, 0.09, 1.02, SLATE, METAL)
    for h in (2.03, 2.52):
        yield from box(799.02, -92.88, h, 4.18, 0.09, 0.09, SLATE, TRIM)
        for x in (799.06, 803.06):
            yield from box(x, -93.6, h, 0.09, 0.72, 0.09, SLATE, TRIM)
    for x in (799.06, 803.06):
        yield from box(x, -93.62, 1.535, 0.09, 0.09, 1.02, SLATE, METAL)


def sections():
    yield from paving()
    yield from north()
    # Double-ended funbox and a narrow raised ledge following its profile.
    yield from ramp(
        797.45,
        5.7,
        [(-110.9, 0.025), (-108.55, 0.88), (-106.95, 0.88), (-104.6, 0.025)],
    )
    yield from ramp(
        800.8,
        0.52,
        [(-110.9, 0.25), (-108.55, 1.105), (-106.95, 1.105), (-104.6, 0.25)],
    )
    # Low grind boxes flank the run. The central rail belongs to the skater.
    for x, y, length in [(792.05, -103.7, 3.8), (805.1, -109, 4.6)]:
        yield from box(x, y, 0, 0.76, length, 0.38, SLATE, TEAL)
        yield from box(x - 0.04, y, 0.38, 0.84, length, 0.10, TEAL, TRIM)


if __name__ == "__main__":
    bake("skatepark", sections())
