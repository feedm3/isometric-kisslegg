"""Reconcile mapped reed beds with the infrared survey before painting the lakes."""

import gzip
import json
from functools import cache
from math import ceil, floor

import cv2
import ground_surfaces
import numpy as np
from raster import A, B
from reed_survey import reed_beds
from shapely import Point, Polygon, box, contains_xy, get_parts, union_all
from sources import ORIGIN, ROOT
from tree_vegetation import vegetation

# Painter order, from the waterline inwards. These are illustrated reflected
# colours at increasing distances from shore, not surveyed depth contours.
COLORS = {
    "shallows": "#85bfaf",
    "lagoon": "#78bab7",
    "lake": "#6eb4bf",
    "open-water": "#68aebe",
    "reed-edge": "#849659",
    "reeds": "#a7ad61",
    "reed-light": "#b7b865",
}


def observed(bed):
    # Work in one south-up RGBI window across kilometre boundaries. A local
    # majority retains slender stands but leaves large stretches of water clear.
    w, s, e, n = bed.bounds
    west, south = floor(w) - 8, floor(s) - 8
    ex, ny = west // 1000, south // 1000
    mask, covered = vegetation(ex + ORIGIN[0] // 1000, ny + ORIGIN[1] // 1000)
    x, y = west % 1000, south % 1000
    crop = np.s_[y : y + ceil(n) - south + 8, x : x + ceil(e) - west + 8]
    if not covered[crop].all():
        raise ValueError(f"Missing RGBI imagery at {bed.bounds}")
    density = cv2.GaussianBlur(mask[crop].astype(np.float32), (0, 0), 2)
    contours, hierarchy = cv2.findContours(
        np.uint8(density > 0.48), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contours:
        return Polygon()
    rings = [ring[:, 0, :] + (west + 0.5, south + 0.5) for ring in contours]
    patches = []
    for i, ring in enumerate(rings):
        if len(ring) < 3 or hierarchy[0, i, 3] >= 0:
            continue
        holes = [
            hole
            for j, hole in enumerate(rings)
            if len(hole) >= 3 and hierarchy[0, j, 3] == i
        ]
        patches.append(Polygon(ring, holes).buffer(0))
    return bed.intersection(union_all(patches).simplify(1.3))


def broad_parts(shape):
    return [p for p in get_parts(shape) if p.geom_type == "Polygon" and p.area > 30]


@cache
def stands():
    # Around the Lautersee the LGL reed envelope extends far into mown
    # grass. A vegetation index alone cannot distinguish the two. Constrain
    # the outside edge here to the unmown fringe observed in DOP20.
    source = json.loads((ROOT / "data/lautersee-bank.json").read_text())
    fringe = Polygon(np.asarray(source["limit"]) - ORIGIN[:2])
    parts = []
    for bed in reed_beds():
        shape = observed(bed)
        if bed.intersects(fringe):
            shape = shape.intersection(fringe.buffer(-2).buffer(2).simplify(0.4))
        parts.extend(broad_parts(shape))
    return union_all(parts)


@cache
def lakes():
    # Identify the two large lakes by interior witnesses in the regional OSM
    # extract. Both editions of the atlas share the Zellersee shoreline.
    water = [
        Polygon(rings[0], rings[1:])
        for tags, rings in json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        if tags.get("natural") == "water" and len(rings[0]) >= 4
    ]
    return [
        next(p for p in water if p.contains(site))
        for site in (Point(-270, -170), Point(-90, 1450))
    ]


@cache
def surfaces():
    return ground_surfaces.indexed(list(layers()))


def layers():
    def records(key, shape):
        for part in broad_parts(shape):
            yield key, [list(r.coords) for r in (part.exterior, *part.interiors)]

    for lake in lakes():
        water = lake.difference(stands())
        yield from records("shallows", lake)
        for key, distance in [("lagoon", 3), ("lake", 10), ("open-water", 27)]:
            yield from records(key, water.buffer(-distance).simplify(1.1))
    for key, inset in [("reed-edge", 0), ("reeds", 1.3), ("reed-light", 5)]:
        yield from records(key, stands().buffer(-inset).simplify(0.65))


@cache
def accents():
    # Stable positions in survey metres. Draw only the town's tiny brush marks
    # in the pre-rendered tiers, keeping individual stems out of geometry packs.
    rng = np.random.default_rng(328)
    marks = []
    for shape, count, tuft in [
        (stands(), 9000, True),
        (lakes()[0].difference(stands()).buffer(-3), 590, False),
    ]:
        for part in broad_parts(shape.intersection(box(-1000, -1000, 1000, 1000))):
            w, s, e, n = part.bounds
            xy = rng.uniform(
                [w, s], [e, n], (round((e - w) * (n - s) * count / 100000), 2)
            )
            for x, y in xy[contains_xy(part, *xy.T)]:
                marks.append(
                    (x, y, tuft, rng.uniform(0.6, 1.35), rng.uniform(-0.25, 0.25))
                )
    return np.array(marks)


def paint_accents(draw, window):
    marks = accents()
    x, y = marks[:, :2].T
    visible = (
        (x >= window.west - 3)
        & (y >= window.south - 3)
        & (x <= window.east + 3)
        & (y <= window.north + 3)
    )
    for x, y, tuft, size, lean in marks[visible]:
        # A horizontal glint and an upright stem in the atlas camera.
        def point(dx, dy, x=x, y=y, size=size):
            return window.point(
                x + (A * dx + B * dy) * size, y + (-B * dx + A * dy) * size
            )

        if not tuft:
            draw.line(
                [point(-0.72, 0), point(0.72, 0)],
                fill="#a0cdc9",
                width=max(1, round(window.resolution * 0.095)),
            )
            if lean > 0.08:
                draw.line(
                    [point(0.1, 0.48), point(0.96, 0.48)],
                    fill="#c6dfd4",
                    width=max(1, round(window.resolution * 0.07)),
                )
            continue
        for dx, dy, color in [
            (-0.42, 0.82, "#818d4a"),
            (0.38, 1.06, "#939950"),
            (0.03, 1.43, "#d4c77c"),
        ]:
            draw.polygon(
                [point(-0.12, 0), point(dx + lean, dy), point(0.12, 0)], fill=color
            )
        if lean > 0.1:
            draw.line(
                [point(lean, 1.1), point(lean + 0.04, 1.46)],
                fill="#947044",
                width=max(1, round(window.resolution * 0.11)),
            )
