"""Planting beds, silver nursery stock and a covered growing tunnel."""

import itertools
import json
import math
from functools import cache

import numpy as np
from countryside import rings
from farm_bays import Yard, axes, rgb
from raster import project
from region_sources import LOCK
from scipy.spatial import cKDTree
from shapely import LineString, MultiPoint, Polygon, box, contains_xy
from sources import ORIGIN, ROOT
from sun import EAST, NORTH
from tree_mesh import SILVER, Tree

SOURCE = ROOT / "data/osm/nurseries.json"
TILE = (567, 5290)
COLORS = {
    "nursery-soil": "#a9b376",
    "growing-bed": "#ae9c70",
    "nursery-leaves": "#819c60",
    "nursery-sprigs": "#95ad65",
    "nursery-track": "#c7b688",
}


def world(site, points):
    return np.asarray(points) @ axes(site) + site["centre"]


def clearings(site):
    if "shelter" in site:
        for start, end, y, width, *_ in [site["shelter"], *site["frames"]]:
            floor = box(start, y - width / 2, end, y + width / 2)
            yield world(site, floor.exterior.coords)


def survey_sources():
    lock = json.loads(LOCK.read_text())
    return {
        product: lock[f"{TILE[0]}-{TILE[1]}/{product}"]
        for product in ("buildings", "canopy", "terrain")
    }


@cache
def register():
    record = json.loads(SOURCE.read_text())
    if record["survey"] != survey_sources():
        raise ValueError(
            "Recheck nursery tips and clearances against the updated survey"
        )
    for site in record["sites"]:
        bounds, _ = site["image"]
        footprint = Polygon(site["boundary"])
        stock = np.asarray(site["stock"])
        positions = world(site, stock[:, :2])
        if not box(*bounds).contains(
            Polygon(np.asarray(site["boundary"]) + ORIGIN[:2])
        ):
            raise ValueError("Unverified nursery boundary")
        if not contains_xy(footprint.buffer(-1.25), *positions.T).all():
            raise ValueError("Nursery tips outside the planting area")
        for outline in clearings(site):
            if contains_xy(Polygon(outline).buffer(1), *positions.T).any():
                raise ValueError("Nursery stock inside a growing tunnel or hoop frame")
        if np.any((stock[:, 2] < 1) | (stock[:, 2] > 8.5)):
            raise ValueError("Check growing stock against canopy heights")
    return record["sites"]


def replacements(measured, inferred, xy, radii):
    """Only refine a crown when the surviving tips explain its footprint."""
    index = cKDTree(xy)
    keep = np.ones(len(xy), bool)
    candidates = {}
    for tree in measured:
        radius = max(tree.radius_x, tree.radius_y) + 0.6
        keep[index.query_ball_point((tree.x, tree.y), radius)] = False
    for i, tree in enumerate(inferred):
        centre = (tree.x, tree.y)
        axes = (tree.radius_x, tree.radius_y)
        nearby = index.query_ball_point(centre, max(axes) + 0.6)
        if not nearby:
            continue
        # Heights are rounded to the nearest half metre. Reserve the entire
        # 8 m class so that a slightly taller peak cannot lose its crown.
        if tree.woodland or tree.height >= 8:
            keep[nearby] = False
            continue
        distance = np.square((xy[nearby] - centre) / axes).sum(axis=1)
        inside = np.asarray(nearby)[distance < 1]
        candidates[i] = nearby, inside

    # Keeping one old crown can remove the only evidence for replacing
    # its neighbour. Each pass either settles the set or shrinks it.
    while True:
        retained = []
        for i, (_, inside) in candidates.items():
            tree = inferred[i]
            tips = inside[keep[inside]]
            area = tree.radius_x * tree.radius_y
            if not len(tips) or np.square(radii[tips]).sum() < area / 4:
                retained.append(i)
        if not retained:
            return set(candidates), keep
        for i in retained:
            nearby, _ = candidates.pop(i)
            keep[nearby] = False


def plant_rows(measured, inferred, elevation):
    """Refine low inferred crowns while keeping inventoried trees and mature canopy."""
    positions, heights = [], []
    for site in register():
        values = np.asarray(site["stock"])
        positions.extend(world(site, values[:, :2]))
        heights.extend(values[:, 2])
    xy = np.asarray(positions)
    z = np.asarray(heights)
    radii = np.where(z < 4, 0.75, 1.0)
    removed, keep = replacements(measured, inferred, xy, radii)
    for i, tree in enumerate(inferred):
        if i not in removed:
            yield tree
    for (x, y), height, radius in zip(xy[keep], z[keep], radii[keep], strict=True):
        variant = SILVER + round(x * 13 + y * 31) % 2
        yield Tree(x, y, float(elevation(x, y)), height, radius, radius, variant)


def floor_marks():
    """Grow low rows between access tracks, clipped to their own parcel."""
    for site in register():
        inside = Polygon(site["boundary"]).buffer(-1.6, join_style="mitre")
        yield from rings("nursery-soil", inside.segmentize(8))
        for x, y, x1, y1, width in site["beds"]:
            axis = LineString(world(site, [[x, y], [x1, y1]]))
            for tone, weight in (
                ("growing-bed", 0.62),
                ("nursery-leaves", 0.42),
                ("nursery-sprigs", 0.17),
            ):
                area = axis.buffer(weight * width, cap_style="flat").intersection(
                    inside
                )
                yield from rings(tone, area.segmentize(6), 0.4)
        for points in site["lanes"]:
            path = LineString(world(site, points)).buffer(0.24, join_style="mitre")
            yield from rings(
                "nursery-track", path.intersection(inside).segmentize(6), 1
            )


def arch(centre, width, height):
    # Seven points describe the cross section of the fabric and the hoops.
    for side, rise in (
        (-1, 0),
        (-0.94, 0.5),
        (-0.58, 0.86),
        (0, 1),
        (0.58, 0.86),
        (0.94, 0.5),
        (1, 0),
    ):
        yield centre + side * width / 2, rise * height


def arch_shadow(yard, profile, x):
    outline = np.array([[x, y] for y, _ in profile]) @ yard.basis + yard.centre
    outline += np.array([z for _, z in profile])[:, None] * [EAST, NORTH]
    return np.column_stack(project(*outline.T, yard.elevation(*outline.T)))


def shelter(yard, run, covered):
    start, end, centre, width, height, count = run
    profile = list(arch(centre, width, height))
    posts = np.linspace(start, end, count + 1)
    if covered:
        # Longitudinal facets follow the slope at intervals of at most 6 m.
        knots = np.linspace(start, end, math.ceil((end - start) / 6) + 1)
        tones = ("8a999b", "adbaba", "d2d7cf", "f2f1e4", "e6e5d7", "c6cdbf")
        for (lower, upper), tone in zip(
            itertools.pairwise(profile), tones, strict=True
        ):
            yard.ribbon([[(x, *lower), (x, *upper)] for x in knots], rgb(tone))
        # The camera looks along the tunnel. Close the exposed end and
        # inset a two-panel doorway inside the arch.
        x = start if yard.view[0] < 0 else end
        rim = yard.place([(x, y, z) for y, z in profile])
        fan = np.array([[0, i, i + 1] for i in range(1, len(rim) - 1)])
        yard.faces.append((rim, fan, rgb("a1aca2")))
        front = x + math.copysign(0.08, yard.view[0])
        for a, b, tone in [(-1.11, -0.05, "739394"), (0.05, 1.11, "89a5a1")]:
            yard.ribbon(
                [[(front, centre + u, 0), (front, centre + u, 1.98)] for u in (a, b)],
                rgb(tone),
            )
        # Only the ridge reaches full height. Project the whole curved
        # profile along the same sloping sections as the roof.
        sections = (arch_shadow(yard, profile, x) for x in knots)
        for a, b in itertools.pairwise(sections):
            shadow = MultiPoint(np.vstack((a, b))).convex_hull
            yard.shadows.append(
                (shadow.bounds, np.asarray(shadow.exterior.coords)[:-1])
            )
    else:
        yard.ribbon(
            [[(x, centre - 0.05, height), (x, centre + 0.05, height)] for x in posts],
            rgb("e0dfd0"),
        )
    for x in posts:
        # A small offset keeps the ribs above the illustrated covering.
        rib = [(y, z + 0.045) for y, z in profile] if covered else profile
        yard.ribbon(
            [[(x - 0.065, y, z), (x + 0.065, y, z)] for y, z in rib],
            rgb("f9f8ed" if covered else "d3d5ca"),
        )
        if not covered:
            # Bare hoops cast thin curved shadows. A solid slab would
            # fill the open beds beneath them.
            line = LineString(arch_shadow(yard, profile, x))
            shadow = line.buffer(0.20, cap_style="flat", join_style="bevel")
            yard.shadows.append(
                (shadow.bounds, np.asarray(shadow.exterior.coords)[:-1])
            )


def shelters(elevation, shadows):
    for site in register():
        if "shelter" not in site:
            continue
        yard = Yard(site, elevation)
        shelter(yard, site["shelter"], True)
        for frame in site["frames"]:
            shelter(yard, frame, False)
        for bounds, points in yard.shadows:
            shadows.add(bounds, points)
        points = np.vstack([p for p, _, _ in yard.faces])
        if not np.isfinite(points).all():
            raise ValueError("Missing growing tunnel terrain")
        yield -site["way"], yard, points[:, 2].min(), points[:, 2].max()
