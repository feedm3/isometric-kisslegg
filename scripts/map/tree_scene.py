"""Reconcile tree measurements and vegetation evidence in the shared survey grid."""

import gzip
import json
import math
from functools import cache
from itertools import chain

import numpy as np
import nurseries
from PIL import Image, ImageDraw
from raster import HEIGHT, WIDTH
from schoolyard import CANOPY_EDGES
from scipy.ndimage import maximum_filter, minimum_filter, uniform_filter
from scipy.spatial import cKDTree
from shapely import Polygon, STRtree, box
from sources import ORIGIN, ROOT
from tree_inventory import read_inventory
from tree_mesh import Tree, model_variant, screen_bounds
from tree_vegetation import vegetation

TOWN_TILE = (565, 5292)
SIDE = 2000
REGION_OSM = ROOT / "data/osm/region.json.gz"
ANCHORS = ROOT / "data/tree-anchors.json"

# On these overhanging crowns the centre lies in the mapped stream.
# Illustrate the hidden roots on nearby high ground within the canopy.
# DGM025 and DGM1 checks and uncertainty are recorded in docs/rendering.md.
BANK_ROOTS = {
    (72.5, -19.1): (73.13, -17.20),  # HeiGIT 15766356
    (-242.6, 111.5): (-247.00, 111.60),  # HeiGIT 15692637
    (-237.5, 86.5): (-240.23, 85.26),  # nDOM1 peak
}


@cache
def land_cover():
    features = json.loads(gzip.decompress(REGION_OSM.read_bytes()))
    groups = {"forest": [], "water": [], "farmland": []}
    for tags, rings in features:
        if tags.get("natural") == "wood" or tags.get("landuse") == "forest":
            groups["forest"].append(Polygon(rings[0], rings[1:]))
        elif tags.get("natural") == "water" or tags.get("landuse") in (
            "reservoir",
            "basin",
        ):
            groups["water"].append(Polygon(rings[0], rings[1:]))
        elif tags.get("landuse") == "farmland":
            groups["farmland"].append(Polygon(rings[0], rings[1:]))
    return {key: STRtree(polygons) for key, polygons in groups.items()}


def cover_mask(cover, west, south):
    shapes = land_cover()[cover]
    extent = box(west, south, west + SIDE, south + SIDE)
    mask = Image.new("1", (SIDE, SIDE))
    draw = ImageDraw.Draw(mask)

    def pixels(ring):
        return [(math.floor(x - west), math.floor(y - south)) for x, y in ring]

    for index in shapes.query(extent):
        polygon = shapes.geometries[index]
        if not polygon.interiors:
            draw.polygon(pixels(polygon.exterior.coords), fill=1)
            continue
        part = Image.new("1", mask.size)
        part_draw = ImageDraw.Draw(part)
        part_draw.polygon(pixels(polygon.exterior.coords), fill=1)
        for hole in polygon.interiors:
            part_draw.polygon(pixels(hole.coords), fill=0)
        mask.paste(1, mask=part)
    return np.asarray(mask)


def building_mask(models, west, south, clearings=()):
    image = Image.new("1", (SIDE, SIDE))
    draw = ImageDraw.Draw(image)
    for ring in clearings:
        draw.polygon(
            [(math.floor(x - west), math.floor(y - south)) for x, y in ring], fill=1
        )
    for _, faces, _, _ in models:
        for kind, rings in faces:
            if kind != 2:
                continue
            shell, *holes = [
                [(math.floor(x - west), math.floor(y - south)) for x, y, _ in ring]
                for ring in rings
            ]
            if not holes:
                draw.polygon(shell, fill=1)
                continue
            # A hole removes only this face, preserving adjacent roof geometry.
            surface = Image.new("1", (SIDE, SIDE))
            local = ImageDraw.Draw(surface)
            local.polygon(shell, fill=1)
            for hole in holes:
                local.polygon(hole, fill=0)
            image.paste(1, mask=surface)
    return np.asarray(image)


def school_canopy_mask(west, south):
    image = Image.new("1", (SIDE, SIDE))
    west_edge, east_edge = zip(*CANOPY_EDGES, strict=True)
    if west < east_edge[2][0] < west + SIDE and south < east_edge[2][1] < south + SIDE:
        ring = [(math.floor(x - west), math.floor(y - south)) for x, y in (*west_edge, *east_edge[::-1])]
        ImageDraw.Draw(image).polygon(ring, fill=1)
    return np.asarray(image)


@cache
def anchor_records():
    return json.loads(ANCHORS.read_text()) if ANCHORS.is_file() else {}


def neighbouring_roofs(tile):
    # LoD2 files hold complete buildings. A face on the far side of the
    # 2 km boundary can be absent from this tile's roof mask. Include only
    # checked faces here, preserving overhanging trees elsewhere.
    for record in anchor_records().get("roofClearings", ()):
        if tuple(record["tile"]) == tile:
            yield from record["rings"]


def local_removals(west, south):
    excluded = np.zeros((SIDE, SIDE), dtype=bool)
    for record in anchor_records().get("removals", ()):
        x, y, radius = record["x"] - west, record["y"] - south, record["radius"]
        left, right = max(0, math.floor(x - radius)), min(SIDE, math.ceil(x + radius))
        low, high = max(0, math.floor(y - radius)), min(SIDE, math.ceil(y + radius))
        if left < right and low < high:
            u, v = np.meshgrid(np.arange(left, right) + 0.5, np.arange(low, high) + 0.5)
            excluded[low:high, left:right] |= (u - x) ** 2 + (v - y) ** 2 <= radius**2
    return excluded


def render_tree(x, y, elevation, height, width, length, kind, seed):
    # Quantisation keeps the reusable regional sprites bounded and preserves
    # the original centre. The same dimensions enter the close view and masks.
    height = max(1.0, round(height * 2) / 2)
    rx = max(0.5, min(20.0, round(width) / 2))
    ry = max(0.5, min(20.0, round(length) / 2))
    return Tree(x, y, elevation, height, rx, ry, model_variant(kind, seed))


def crown_extent(profile, center, minimum, limit):
    """Measure a continuous height shoulder on both sides of a canopy peak."""
    low, high = center, center
    while low > max(0, center - limit) and profile[low - 1] >= minimum:
        low -= 1
    while high < min(len(profile) - 1, center + limit) and profile[high + 1] >= minimum:
        high += 1
    return max(1.5, high - low + 1)


def fallback_trees(canopy, forest, farmland, blocked, green, covered, existing, west, south):
    # A wider peak window makes a connected woodland read as canopy mass.
    # Outside the wood polygons, use individual supported height peaks.
    clustered = uniform_filter((green & (canopy >= 2.35)).astype(np.float32), size=3) >= 0.30
    observed_crown = green & clustered
    open_height = np.where(~forest & ~blocked & (~covered | observed_crown), canopy, 0)
    forest_height = np.where(forest & ~blocked, canopy, 0)
    # Row crops give dense green height returns across fields. Keep this
    # stricter threshold within mapped farmland, leaving field edges open.
    halo = 5
    padded = np.pad(canopy, halo, mode="edge")
    surrounding = np.maximum.reduce(
        [
            padded[halo:-halo, :SIDE],
            padded[halo:-halo, 2 * halo :],
            padded[:SIDE, halo:-halo],
            padded[2 * halo :, halo:-halo],
        ]
    )
    prominent = canopy - surrounding >= 1.0
    minimum = np.where(farmland, 4.5, np.where(covered & prominent, 2.6, 3.5))
    peaks = (
        (open_height >= minimum) & (open_height == maximum_filter(open_height, size=5))
    ) | (
        (forest_height > 4.5) & (forest_height == maximum_filter(forest_height, size=13))
    )
    rows, cols = np.where(peaks & (canopy < 48))
    xy = np.column_stack((west + cols + 0.5, south + rows + 0.5))
    if existing and len(xy):
        coverage = cKDTree([(tree.x, tree.y) for tree in existing])
        _, indices = coverage.query(xy, k=min(4, len(existing)))
        indices = indices.reshape(len(xy), -1)
        # Distinct surveyed crowns may touch. Only suppress inferred peaks
        # within the footprint of an existing crown.
        centres = coverage.data[indices]
        radii = np.array([(tree.radius_x, tree.radius_y) for tree in existing])
        delta = (xy[:, None, :] - centres) / (radii[indices] + 0.5)
        separate = ~(np.square(delta).sum(axis=2) < 1).any(axis=1)
        rows, cols, xy = rows[separate], cols[separate], xy[separate]
    occupied = np.zeros((SIDE, SIDE), dtype=bool)
    for index in np.argsort(-canopy[rows, cols], kind="stable"):
        i, j = cols[index], rows[index]
        if occupied[j, i]:
            continue
        h = float(canopy[j, i])
        woodland = forest[j, i]
        gap = 6 if woodland else 2
        occupied[max(0, j - gap) : j + gap + 1, max(0, i - gap) : i + gap + 1] = True
        radius = min(9.0, max(1.7, h * (0.32 if woodland else 0.28)))
        width, length = 2 * radius, 2 * radius
        if not woodland:
            limit = math.ceil(radius)
            width = crown_extent(open_height[j], i, h * 0.5, limit)
            length = crown_extent(open_height[:, i], j, h * 0.5, limit)
        x, y = xy[index]
        yield x, y, h, width, length, "woodland" if woodland else "OtherDeciduous"


def survey_trees(tile, canopy, elevation, models, *, clearings=()):
    """Build one non-overlapping set of surveyed and inferred tree placements."""
    e, n = tile
    west, south = int(e * 1000 - ORIGIN[0]), int(n * 1000 - ORIGIN[1])
    forest = cover_mask("forest", west, south)
    forest_core = minimum_filter(forest, size=7)
    water = cover_mask("water", west, south)
    farmland = minimum_filter(cover_mask("farmland", west, south), size=5)
    clearings = chain(clearings, neighbouring_roofs(tile))
    roof = building_mask(models, west, south, clearings) | school_canopy_mask(west, south)
    removed = local_removals(west, south)
    excluded = roof | water | removed
    green, observed = vegetation(e, n)
    nearby_green = maximum_filter(green, size=5)
    canopy = np.where(np.isfinite(canopy), canopy, 0)
    open_canopy = np.where(excluded, 0, canopy)
    local_peak = maximum_filter(open_canopy, size=5)
    green_peak = maximum_filter(np.where(green, open_canopy, 0), size=5)
    near_roof = maximum_filter(roof, size=11)
    records = read_inventory()[tile]

    def index(x, y):
        return math.floor(y - south), math.floor(x - west)

    def tree(x, y, height, width, length, kind, seed):
        crown = render_tree(x, y, float(elevation(x, y)), height, width, length, kind, seed)
        bank = BANK_ROOTS.get((x, y))
        if bank is None:
            return crown
        # Seat the far corner of the trunk on the sloping bank too.
        foot = float(elevation(*bank)) - 0.5
        return crown._replace(root_offset=(bank[0] - x, bank[1] - y, foot - crown.z))

    accepted = []
    anchored = set()
    if records:
        positions = cKDTree([(item.x, item.y) for item in records])
    for anchor in anchor_records().get("points", ()):
        x, y = anchor["x"], anchor["y"]
        j, i = index(x, y)
        if not (0 <= i < SIDE and 0 <= j < SIDE):
            continue
        if excluded[j, i]:
            continue
        match = None
        if records:
            _, k = positions.query([x, y])
            candidate = records[k]
            # A surveyed trunk can sit well off the overhead centre of a
            # mature crown. Match against both observed horizontal extents.
            dx = (candidate.x - x) / min(10, max(1.5, candidate.width / 2 + 0.6))
            dy = (candidate.y - y) / min(10, max(1.5, candidate.length / 2 + 0.6))
            if dx * dx + dy * dy <= 1 and candidate.fid not in anchored:
                match = candidate
                anchored.add(match.fid)
        h = anchor.get("height", match.height if match else float(local_peak[j, i]))
        if h < 1:
            h = 3.5 if nearby_green[j, i] else 5.0
        width = anchor.get("width", match.width if match else max(2, 0.6 * h))
        length = anchor.get("length", match.length if match else max(2, 0.6 * h))
        kind = anchor.get("kind")
        if kind is None:
            kind = (
                "Coniferous"
                if match and match.kind == "Coniferous" and match.confidence >= 0.58
                else "OtherDeciduous"
            )
        accepted.append(tree(x, y, h, width, length, kind, int(x * 13 + y * 31)))
    measured = []
    for item in records:
        j, i = index(item.x, item.y)
        if not (0 <= i < SIDE and 0 <= j < SIDE) or excluded[j, i] or forest_core[j, i]:
            continue
        if item.fid in anchored or not 1.3 <= item.height <= 50:
            continue
        recent_peak = local_peak[j, i]
        # All published nDOM source tiles use 2025 imagery. A flat 1 m
        # lawn can be bright in infrared and still contradict an old tree.
        if item.height >= 3 and recent_peak < max(1.6, min(4.0, item.height * 0.28)):
            continue
        # A nearby lawn and a high roof edge are independent signals. Seek
        # overlapping canopy and vegetation support for these ambiguous sites.
        if (
            observed[j, i]
            and green_peak[j, i] < min(4, max(1.6, item.height * 0.25))
            and (near_roof[j, i] or item.height < 6)
        ):
            continue
        if item.height < 3 and recent_peak < 1.5 and not nearby_green[j, i]:
            continue
        if farmland[j, i] and item.height < 3.5 and recent_peak < 4.5:
            continue
        # Genus labels add visual variation. Only independently identified
        # anchors carry a named genus into the illustration.
        kind = "Coniferous" if item.kind == "Coniferous" and item.confidence >= 0.58 else "OtherDeciduous"
        height = min(item.height, max(recent_peak, item.height * 0.72) + 1.0)
        measured.append(tree(item.x, item.y, height, item.width, item.length, kind, item.fid))
    if accepted and measured:
        anchor_index = cKDTree([(item.x, item.y) for item in accepted])
        measured = [
            item
            for item in measured
            if anchor_index.query((item.x, item.y))[0]
            > min(1.75, max(1.0, min(item.radius_x, item.radius_y) * 0.55))
        ]
    accepted.extend(measured)

    inferred = fallback_trees(
        canopy,
        forest,
        farmland,
        maximum_filter(roof, size=5) | water | removed,
        green,
        observed,
        accepted,
        west,
        south,
    )
    fallback = (
        tree(x, y, h, width, length, kind, int(x * 73 + y * 59))
        for x, y, h, width, length, kind in inferred
    )
    if tile == nurseries.TILE:
        fallback = nurseries.plant_rows(accepted, list(fallback), elevation)
    return [tree for tree in chain(accepted, fallback) if math.isfinite(tree.z)]


def merge_boundary_trees(trees):
    """Resolve nearby fallback peaks that are independently found across a tile join."""
    if not trees:
        return trees
    points = np.array([(tree.x, tree.y) for tree in trees])
    cells = np.floor((points + 1000) / SIDE)
    offsets = (points + 1000) % SIDE
    radius_limit = max(max(tree.radius_x, tree.radius_y) for tree in trees) + 0.5
    border = np.flatnonzero((np.minimum(offsets, SIDE - offsets) < radius_limit).any(axis=1))
    if len(border) < 2:
        return trees
    pairs = cKDTree(points[border]).query_pairs(radius_limit, output_type="ndarray")
    if not len(pairs):
        return trees
    anchor_positions = {
        (point["x"], point["y"]) for point in anchor_records().get("points", ())
    }
    measured_positions = {
        (item.x, item.y) for tile in read_inventory().values() for item in tile
    }

    def priority(index):
        item = trees[index]
        position = item.x, item.y
        return 2 if position in anchor_positions else int(position in measured_positions)

    neighbors = {}
    for i, j in border[pairs]:
        if np.array_equal(cells[i], cells[j]):
            continue
        first, second = priority(i), priority(j)
        if first and second:
            continue
        if first or second:
            # Use the same observed crown footprint as the within-tile test.
            # An inferred crown clipped at the join can be much narrower.
            measured = trees[i if first else j]
            dx, dy = points[i] - points[j]
            overlap = (dx / (measured.radius_x + 0.5)) ** 2 + (
                dy / (measured.radius_y + 0.5)
            ) ** 2 < 1
        else:
            radius = min(
                trees[i].radius_x, trees[i].radius_y, trees[j].radius_x, trees[j].radius_y
            )
            overlap = math.dist(points[i], points[j]) < min(4.0, max(1.5, radius * 0.85))
        if overlap:
            neighbors.setdefault(i, []).append(j)
            neighbors.setdefault(j, []).append(i)
    rejected = set()
    for i in sorted(neighbors, key=lambda index: (-priority(index), -trees[index].height, index)):
        if i not in rejected:
            rejected.update(neighbors[i])
    return [tree for i, tree in enumerate(trees) if i not in rejected]


def sample_ground(height, x, y, west=-1000, south=-1000):
    """Bilinear DGM sampling at the survey's half-metre pixel centres."""
    east = min(SIDE - 1.001, max(0, x - west - 0.5))
    north = min(SIDE - 1.001, max(0, y - south - 0.5))
    i, j = int(east), int(north)
    u, v = east - i, north - j
    return (1 - v) * ((1 - u) * height[j, i] + u * height[j, i + 1]) + v * (
        (1 - u) * height[j + 1, i] + u * height[j + 1, i + 1]
    )


def town_trees(canopy, height, models):
    trees = survey_trees(TOWN_TILE, canopy, lambda x, y: sample_ground(height, x, y), models)
    result = []
    for tree in trees:
        l, t, r, b = screen_bounds(tree)
        # Include trees whose crowns or displaced shadows enter the town canvas.
        if l < WIDTH + 180 and t < HEIGHT + 180 and r >= -180 and b >= -180:
            result.append(tree)
    return result
