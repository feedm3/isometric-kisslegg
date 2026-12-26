"""Small lawns, planting, wooded margins and approaches from the open LGL survey."""

import argparse
import gzip
import hashlib
import json
import zipfile
from collections import Counter
from functools import cache

import cv2
import garden_borders
import ground_surfaces
import numpy as np
from raster import SCALE, A, B, C, D, project
from shapely import (
    Polygon,
    STRtree,
    box,
    get_parts,
    make_valid,
    set_precision,
    union_all,
)
from sources import ORIGIN, ROOT, canopy_grid

OUTPUT = ROOT / "data/garden-cover.json.gz"
TREE_HEIGHT = 3.6
MARGINS = {"wood-margin": "#99b277", "wood-floor": "#809e69"}
# Ground colours in paint order. Keep the more detailed garden borders and
# verified yards above these washes, and roads and paths above both.
COLORS = {
    "lawn": "#afc684",
    "lawn-light": "#bfd18e",
    "lawn-deep": "#9eb978",
    "court": "#c8bfaa",
    "planting": "#94af70",
    "shrub-base": "#66834e",
    "shrub": "#7d9d51",
    "shrub-light": "#94a957",
    "shrub-tip": "#afc46b",
    "shrub-gold": "#e8cb72",
    "shrub-coral": "#e88d72",
}


def crowns(shrubs):
    """Illustrate low planting as part of the ground, like the clipped hedges."""
    # Work in camera-aligned metres. Compress the rise on the ground so
    # that the far edge stays close to the observed cluster.
    axes = np.array([[A, -B], [B, A]])
    outline = np.array(
        [
            [-1, -0.15],
            [-0.8, 0.48],
            [-0.42, 0.86],
            [0.23, 0.95],
            [0.84, 0.53],
            [1, -0.1],
            [0.62, -0.76],
            [-0.12, -0.92],
            [-0.76, -0.61],
        ]
    )
    petals = np.array([[-0.14, 0], [0, 0.21], [0.18, 0.05], [0.03, -0.2]])
    for x, y, radius, height in shrubs:
        drift = min(height * 0.58, radius * 0.86)
        variation = int(x * 13 + y * 31)
        tone = "shrub-light" if variation % 3 == 0 else "shrub"

        def layer(points, centre=(x, y)):
            return [(points @ axes + centre).round(2).tolist()]

        base = outline * radius
        base[1:5, 1] += drift
        base[2:4, 0] += (variation % 5 - 2) * 0.08 * radius
        shoulder = base.copy()
        shoulder[5:] += [-radius * 0.18, drift * 0.67]
        shoulder[5, 0] -= radius * 0.18
        shoulder[7, 1] += 0.28 * radius
        tip = shoulder[[1, 2, 3, 4, 7]]
        tip[3] = (tip[3] + shoulder[7]) / 2 + [0, drift * 0.4]
        tip[4] = [-0.35 * radius, drift + 0.07 * radius]
        yield "shrub-base", layer(base)
        yield tone, layer(shoulder)
        yield "shrub-tip", layer(tip)
        # A few illustrative blossoms on the lower, spreading shrubs.
        if height < 1.8 and variation % 3 == 0:
            for dx, dy in [(-0.49, -0.27), (0.25, 0.16), (-0.08, -0.49)]:
                colour = "shrub-gold" if variation % 2 else "shrub-coral"
                yield colour, layer(petals + [radius * dx, drift + radius * dy])


def reserved_positions(plants, residents):
    """Keep the planting bed but leave room for existing household gestures."""
    if not residents:
        return []
    x, y = np.asarray(residents).T
    people = STRtree(box(x - 3, y - 1.8 * SCALE * D, x + 3, y + 1))
    reserved = []
    for i, (east, north, radius, height, elevation) in enumerate(plants):
        u, v = project(east, north, elevation)
        side = 1.1 * radius * SCALE
        top = (radius + min(height * 0.58, radius * 0.86)) * SCALE * C
        area = box(u - side, v - top, u + side, v + radius * SCALE * C)
        if people.query(area).size:
            reserved.append(i)
    return reserved


def garden_actors():
    rows = json.loads((ROOT / "public/map/atlas-residents/cells.json").read_text())
    scenes = json.loads((ROOT / "src/data/neighbourhood.json").read_text())
    return [r[:2] for cell in rows.values() for r in cell] + [
        s["point"] for s in scenes
    ]


@cache
def surfaces():
    records, shrubs, _ = survey()
    records = list(records)
    order = list(COLORS)
    records.extend(sorted(crowns(shrubs), key=lambda r: order.index(r[0])))
    return ground_surfaces.indexed(records)


def source_editions():
    """Track both imagery and the exclusions used to keep planting off paths."""
    return {
        name: hashlib.sha256((ROOT / "data" / name).read_bytes()).hexdigest()
        for name in (
            "region-survey.json",
            "orthophoto-sources.json",
            "countryside.json.gz",
            "tree-vegetation.json.gz",
            "building-supplement.json",
            "garden-borders.json.gz",
            "hardstanding.json.gz",
            "forecourts.json",
            "osm/centre.json",
            "osm/region.json.gz",
        )
    }


def read_survey():
    data = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    if data["sources"] != source_editions():
        raise ValueError(
            "Survey or exclusions changed. Run scripts/map/garden_cover.py"
        )
    return data


@cache
def survey():
    data = read_survey()
    plants = data["shrubs"]
    # All zoom levels must paint the same crowns, even if an actor has moved
    # between bakes. A change to a gesture or timing alone needs no redraw.
    if reserved_positions(plants, garden_actors()) != data["reserved"]:
        raise ValueError(
            "Recheck shrub clearance with garden_cover.py --refresh-residents "
            "and repaint the map"
        )
    reserved = set(data["reserved"])
    visible = [p[:4] for i, p in enumerate(plants) if i not in reserved]
    return data["gardens"], visible, data["woods"]


@cache
def margins():
    return ground_surfaces.indexed(survey()[2])


def outlines(mask, origin, minimum, tolerance):
    """Trace metre-cell centres. Keep half a cell clear at paths and walls."""
    contours, links = cv2.findContours(
        np.uint8(mask), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    if links is None:
        return

    def ring(i):
        points = cv2.approxPolyDP(contours[i], tolerance, True).reshape(-1, 2)
        if tolerance >= 1 and len(points) > 2:
            # Cut sharp corners without rounding the edges of a driveway.
            edges = np.roll(points, -1, axis=0) - points
            scale = np.minimum(0.27, 1.45 / np.linalg.norm(edges, axis=1))
            inset = scale[:, None] * edges
            points = np.stack(
                [points - np.roll(inset, 1, axis=0), points + inset], axis=1
            ).reshape(-1, 2)
        return points + origin + 0.5

    for i, (_, _, child, parent) in enumerate(links[0]):
        if parent >= 0 or cv2.contourArea(contours[i]) < minimum:
            continue
        shell = ring(i)
        if len(shell) < 3:
            continue
        holes = []
        while child >= 0:
            if cv2.contourArea(contours[child]) >= 6:
                hole = ring(child)
                if len(hole) > 2:
                    holes.append(hole)
            child = links[0][child][0]
        fixed = make_valid(Polygon(shell, holes))
        for shape in get_parts(set_precision(fixed, 0.2)):
            if shape.geom_type == "Polygon" and shape.area >= minimum:
                yield shape


def height_samples(size, origin):
    """Align the south-up nDOM with the centre of each vegetation sample."""
    from region_sources import cells, filepath

    height = np.full(size, np.nan, np.float32)
    for e, n in cells():
        x, y = (np.array([e, n]) * 1000 - ORIGIN[:2]) - origin
        left, top = max(x, 0), max(y, 0)
        right, bottom = min(x + 2000, size[1]), min(y + 2000, size[0])
        if right <= left or bottom <= top:
            continue
        with zipfile.ZipFile(filepath("canopy", e, n)) as source:
            grid = canopy_grid(source, e, n)
        height[top:bottom, left:right] = grid[
            top - y : bottom - y, left - x : right - x
        ]
    return height


def woodland(green, heights, roofs, region):
    """Cluster elevated vegetation, keeping isolated garden trees separate."""
    raised = green & (heights > 2.4)
    crowns = cv2.boxFilter(np.uint8(raised), cv2.CV_16U, (9, 9), normalize=False)
    clear = (cv2.dilate(roofs, np.ones((17, 17), np.uint8)) == 0) & region
    for kind, density in (("wood-margin", 23), ("wood-floor", 54)):
        cover = np.uint8((crowns >= density) & clear)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        yield kind, cv2.morphologyEx(cover, cv2.MORPH_OPEN, kernel)


def field_gaps(survey, green, heights, origin):
    """Clear the measured stand and the four-metre shoulder of the density filter."""
    for i, _, rings in survey["stands"]:
        boundary = survey["fields"][i][3]
        field = Polygon(boundary[0], boundary[1:]).buffer(0)
        stand = Polygon(rings[0], rings[1:])
        gap = stand.buffer(4, quad_segs=2).intersection(field)
        # Leave space for taller crowns, including ones across a field boundary.
        corner = np.floor(gap.bounds[:2]).astype(int) - 6
        x, y = corner - origin
        w, h = np.ceil(gap.bounds[2:]).astype(int) + 6 - corner
        area = np.s_[y : y + h, x : x + w]
        trees = green[area] & (heights[area] >= TREE_HEIGHT)
        shade = cv2.dilate(np.uint8(trees), np.ones((9, 9), np.uint8))
        keep = list(outlines(shade, corner, 8, 1))
        yield gap.difference(union_all(keep)) if keep else gap


def woodland_parts(shapes, gaps):
    """Clip finished outlines locally so a change cannot retrace a distant wood."""
    for shape in shapes:
        hits = gaps.query(shape, predicate="intersects")
        if not len(hits):
            yield shape
            continue
        for part in get_parts(shape.difference(union_all(gaps.geometries[hits]))):
            # The input clusters span at least 145 m². A cut at a field edge
            # can leave detached flecks smaller than one illustrated crown.
            if part.geom_type == "Polygon" and part.area >= 5:
                yield part


def masks(rgb, green, heights, roofs, streets, protected, yards):
    """Accept coherent groups of observed samples, including shaded plants."""

    def smooth(signal, side):
        return cv2.boxFilter(
            np.uint8(signal), cv2.CV_16U, (side, side), normalize=False
        )

    def close(signal, size):
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
        return cv2.morphologyEx(np.uint8(signal), cv2.MORPH_CLOSE, kernel) > 0

    distance = cv2.distanceTransform(1 - roofs, cv2.DIST_L2, 5)
    free = (roofs == 0) & (streets == 0) & (protected == 0) & (yards == 0)
    near = (distance < 23) & free
    low = (heights > -1.5) & (heights < 1.65)
    plant = green & low
    # Grass, low vegetation and small courts leave the mapped land use
    # visible wherever the photographs are ambiguous.
    grass = close(smooth(plant, 3) >= 5, 5) & near
    value = rgb[:, :, 1]
    light = (smooth(plant & (value > 131), 5) >= 14) & grass
    deep = (smooth(plant & (value < 93), 5) >= 14) & grass
    # Small driveways often fall under the 48 m² threshold of hardstanding.
    # Require a neutral colour, a low surface and proximity to a roof.
    red, g, blue = (channel.astype(np.int16) for channel in rgb.transpose(2, 0, 1))
    neutral = (red > 61) & (red < 223) & (g - red < 6) & (g - blue < 22)
    stone = low & ~green & neutral & (2 * g - red - blue < 14) & (red - blue < 35)
    court = close(smooth(stone, 3) >= 5, 3) & ~green & free & (distance < 12)
    # A stand of low foliage has an elevated return *and* infrared evidence.
    # Suppress the steep shoulders of tree crowns and roofs.
    leaf = green & (heights > 0.85) & (heights < 2.85)
    mixed = close(leaf & (smooth(leaf, 3) >= 4), 3)
    bed = mixed & (smooth(heights >= 3.7, 3) == 0) & free & (distance < 34)
    # Keep the centre on a measured, raised plant and leave a buffer at paths.
    inner = bed & leaf & (smooth(free, 3) == 9) & (smooth(bed, 3) >= 6)
    return {
        "lawn": grass,
        "lawn-light": light,
        "lawn-deep": deep,
        "court": court,
        "planting": bed,
    }, inner


def shrubs(centres, bed, heights, origin):
    """Spaced peaks in low vegetation, with spread limited by the actual bed."""
    radius = cv2.distanceTransform(np.uint8(bed), cv2.DIST_L2, 5)
    score = np.where(centres, np.minimum(radius, 2.5) + heights, 0)
    peaks = score == cv2.dilate(score, np.ones((7, 7), np.uint8))
    for j, i in zip(*np.where(centres & peaks)):
        if not peaks[j, i]:
            continue
        # Plateaus of equal height can otherwise produce several coincident tops.
        peaks[max(j - 3, 0) : j + 4, max(i - 3, 0) : i + 4] = False
        r = min(1.95, 0.35 + radius[j, i] * 0.56)
        yield [
            float(i + origin[0] + 0.5),
            float(j + origin[1] + 0.5),
            round(float(r), 1),
            round(float(heights[j, i]), 1),
        ]


def extract():
    from countryside import survey as countryside
    from countryside_survey import imagery
    from footprint import OUTLINE
    from hardstanding import building_footprints, mapped_ground
    from region_scene import Terrain, detailed_terrain
    from region_sources import cells, inverse, prepare

    cv2.setNumThreads(1)
    prepare()
    rgb, green, origin = imagery()
    size = green.shape
    extent = Polygon([inverse(x, y, 0) for x, y in OUTLINE]).buffer(140)

    def raster(shapes):
        image = np.zeros(size, np.uint8)
        for shape in shapes:
            for part in get_parts(shape):
                if part.geom_type != "Polygon" or part.is_empty:
                    continue
                rings = [
                    np.int32(np.rint(np.asarray(r.coords) - origin - 0.5))
                    for r in [part.exterior, *part.interiors]
                ]
                cv2.fillPoly(image, rings, 1)
        return image

    roofs, _, slabs = building_footprints()
    _, _, excluded, *_ = mapped_ground(slabs)
    blocked = garden_borders.obstacles(slabs)
    hedges = [Polygon(r[0], r[1:]) for _, r in garden_borders.surfaces()[0]]
    region = raster([extent])
    protected = raster(excluded) | (1 - region)
    height = height_samples(size, origin)
    buildings = raster(roofs)
    groups, centres = masks(
        rgb,
        green,
        height,
        buildings,
        raster(blocked.geometries),
        protected,
        raster(hedges),
    )

    def store(kind, shape):
        return [
            kind,
            [
                np.asarray(r.coords)[:-1].tolist()
                for r in [shape.exterior, *shape.interiors]
            ],
        ]

    records = []
    for kind, samples in groups.items():
        minimum, tolerance = {
            "lawn": (14, 1.35),
            "lawn-deep": (16, 1.5),
            "lawn-light": (16, 1.5),
            "court": (8, 0.85),
            "planting": (8, 1.05),
        }[kind]
        for shape in outlines(samples, origin, minimum, tolerance):
            records.append(store(kind, shape))
    gaps = STRtree(list(field_gaps(countryside(), green, height, origin)))
    edges = [
        store(kind, shape)
        for kind, samples in woodland(green, height, buildings, region)
        for shape in woodland_parts(outlines(samples, origin, 145, 2.4), gaps)
    ]
    # Store ground elevation, independent of the current actors. Repainting
    # after a household move only needs the published anchors and this survey.
    terrain = Terrain(cells())
    for tile in cells():
        terrain.add(*tile)
    town = detailed_terrain(565, 5292)
    plants = []
    for x, y, radius, rise in shrubs(centres, groups["planting"], height, origin):
        if -1000 <= x < 1000 and -1000 <= y < 1000:
            elevation = town[int(y + 1000), int(x + 1000)]
        else:
            elevation = terrain.at(x, y)
        plants.append([x, y, radius, rise, round(float(elevation), 2)])
    return records, plants, edges


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh-residents",
        action="store_true",
        help="Update household clearance without reading the raw rasters",
    )
    if parser.parse_args().refresh_residents:
        release = read_survey()
    else:
        gardens, plants, woods = extract()
        print(Counter(name for name, _ in gardens), len(plants), "shrubs")
        print(Counter(name for name, _ in woods))
        release = {
            "sources": source_editions(),
            "gardens": gardens,
            "shrubs": plants,
            "woods": woods,
        }
    release["reserved"] = reserved_positions(release["shrubs"], garden_actors())
    print(len(release["reserved"]), "positions left clear")
    OUTPUT.write_bytes(
        gzip.compress(json.dumps(release, separators=(",", ":")).encode(), mtime=0)
    )
