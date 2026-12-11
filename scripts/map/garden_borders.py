"""Fit short garden hedges to low LGL height returns corroborated by DOP20 RGBI."""

import gzip
import hashlib
import json
import zipfile
from functools import cache

import cv2
import ground_surfaces
import numpy as np
from raster import A, B, project
from roads import ROAD, sidewalk_sides
from shapely import LineString, MultiPoint, Polygon, STRtree, contains_xy, make_valid
from sources import ORIGIN, OSM, ROOT, canopy_grid
from tree_vegetation import vegetation

OUTPUT = ROOT / "data/garden-borders.json.gz"
REVIEW = ROOT / "data/garden-borders-review.json"
COLORS = {"hedge-side": "#5c8053", "hedge-top": "#88a95d"}


def layers(row):
    """Chamfer the ends and show a low, camera-facing side on the ground."""
    x, y, X, Y, width, height = row
    axis = np.array([X - x, Y - y])
    length = np.linalg.norm(axis)
    axis /= length
    normal = np.array([-axis[1], axis[0]])
    r = width / 2
    cut = min(0.35, r * 0.6)
    outline = np.array(
        [
            [0, r - cut],
            [cut, r],
            [length - cut, r],
            [length, r - cut],
            [length, cut - r],
            [length - cut, -r],
            [cut, -r],
            [0, cut - r],
        ]
    ) @ np.stack((axis, normal)) + [x, y]
    # Compress the apparent rise so a narrow shrub remains inside its garden.
    top = outline + np.array([B, A]) * height * 0.52
    side = MultiPoint(np.vstack((outline, top))).convex_hull
    return np.asarray(side.exterior.coords).round(2), np.vstack((top, top[0])).round(2)


@cache
def surfaces():
    rows = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    shapes = [layers(row) for row in rows]
    return ground_surfaces.indexed(
        [(key, [pair[i].tolist()]) for i, key in enumerate(COLORS) for pair in shapes]
    )


def obstacles(slabs):
    """Include paths from both map editions and the hardstanding under driveways."""
    blocked = list(slabs)
    for _, rings in ground_surfaces.surfaces()[0]:
        blocked.append(Polygon(rings[0], rings[1:]))
    region = json.loads(
        gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
    )
    town = [(tags, [points]) for tags, points, _ in json.loads(OSM.read_text())]
    for tags, rings in region + town:
        points = rings[0]
        if len(points) < 2:
            continue
        if "highway" in tags:
            half = ROAD.get(tags["highway"], 2) / 2
            blocked.append(
                LineString(points).buffer(half + (1.9 if sidewalk_sides(tags) else 0.3))
            )
        elif "railway" in tags or "waterway" in tags:
            blocked.append(LineString(points).buffer(3))
        elif len(points) >= 3 and (
            tags.get("natural") in {"water", "wood", "wetland"}
            or tags.get("landuse")
            in {"forest", "farmland", "cemetery", "reservoir", "orchard"}
            or tags.get("amenity") in {"parking", "grave_yard"}
            or tags.get("leisure") in {"pitch", "park"}
        ):
            blocked.append(make_valid(Polygon(points, rings[1:])))
    return STRtree(blocked)


def distinct_strip(heights, green, start, end, width, height):
    """Check that the fitted axis still follows a green crest between lower verges."""
    direction = end - start
    length = np.linalg.norm(direction)
    normal = np.array([-direction[1], direction[0]]) / length
    line = np.linspace(start, end, int(length * 2))
    lower = []
    for offset in (0, -1, 1):
        x, y = np.rint(line + normal * offset * (width / 2 + 1.6)).astype(int).T
        if (
            x.min() < 0
            or y.min() < 0
            or x.max() >= heights.shape[1]
            or y.max() >= heights.shape[0]
        ):
            return False
        z = heights[y, x]
        if offset:
            if np.mean(z > 3) > 0.3:
                return False
            lower.append(np.mean(z < height * 0.75))
        elif np.mean(green[y, x] & (z >= 0.65) & (z <= 2.9)) < 0.8:
            return False
    return max(lower) > 0.63 and min(lower) > 0.24


def candidates(heights, green, west, south):
    # Ignore the shoulder of a taller tree and the gradual fall at the eaves.
    high = cv2.dilate(np.uint8(heights > 3.4), np.ones((3, 3), np.uint8))
    low = green & (heights >= 0.85) & (heights <= 2.45) & (high == 0)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(low.astype(np.uint8))
    for index, (x, y, w, h, area) in enumerate(stats[1:], 1):
        if not 6 <= area <= 170 or max(w, h) < 5:
            continue
        crop = np.s_[y : y + h, x : x + w]
        rows, cols = np.where(labels[crop] == index)
        xy = np.column_stack((cols, rows))
        centre = xy.mean(axis=0)
        axis = np.linalg.eigh(np.cov(xy.T))[1][:, 1]
        along = (xy - centre) @ axis
        across = (xy - centre) @ [-axis[1], axis[0]]
        length = np.ptp(along) + 1
        width = area / length
        # A continuous narrow strip, not a row of isolated crown fragments.
        if (
            not 5.25 <= length <= 48
            or not 0.83 <= width <= 3.6
            or length < 2.65 * width
            or np.ptp(across) > width * 1.65
            or np.diff(np.sort(along)).max() > 1.5
        ):
            continue
        height = np.median(heights[crop][rows, cols])
        a = centre + axis * along.min() + [x, y]
        b = centre + axis * along.max() + [x, y]
        if not 0.86 <= height <= 2.55 or not distinct_strip(
            heights, green, a, b, width, height
        ):
            continue
        origin = np.array([west + 0.5, south + 0.5])
        yield np.round(
            [*(a + origin), *(b + origin), np.clip(width * 0.85, 1, 2.5), height], 1
        ).tolist()


def extract():
    from footprint import OUTLINE
    from hardstanding import building_footprints
    from region_sources import cells, filepath, prepare

    prepare()
    _, roofs, slabs = building_footprints()
    blocked = obstacles(slabs)
    outline = Polygon(OUTLINE)
    rows = []
    for e, n in cells():
        green, covered = vegetation(e, n)
        if not covered.any():
            continue
        west, south = np.array([e, n]) * 1000 - ORIGIN[:2]
        with zipfile.ZipFile(filepath("canopy", e, n)) as source:
            heights = canopy_grid(source, e, n)
        for row in candidates(heights, green, west, south):
            x, y, X, Y = row[:4]
            if not contains_xy(outline, *project((x + X) / 2, (y + Y) / 2, 0)):
                continue
            shape = Polygon(layers(row)[0])
            if not len(roofs.query(shape, predicate="dwithin", distance=22)):
                continue
            if len(roofs.query(shape, predicate="dwithin", distance=1.5)):
                continue
            if not len(blocked.query(shape, predicate="dwithin", distance=0.25)):
                rows.append(row)
    review = json.loads(REVIEW.read_text())
    digest = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode())
    if digest.hexdigest() != review["candidateSHA256"]:
        raise ValueError(
            f"Garden candidates changed ({digest.hexdigest()}). Review DOP20."
        )
    rows = [rows[i] for i, _, _ in review["checks"]]
    print(len(rows), "garden borders")
    OUTPUT.write_bytes(
        gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), mtime=0)
    )


if __name__ == "__main__":
    extract()
