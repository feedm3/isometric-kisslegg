"""Place illustrated wildlife in mapped habitats across the painted atlas."""

import gzip
import hashlib
import json
import math
from collections import defaultdict
from functools import cache

import numpy as np
from raster import HEIGHT, WIDTH, project
from shapely import LineString, Point, Polygon, STRtree
from shapely.ops import nearest_points
from sources import CACHE, ROOT
from venue_survey import elevation, foreground, pixel
from wetlands import lakes, stands

WILDLIFE = {12: "feldhase", 13: "falter", 14: "haubentaucher", 15: "fuchs"}
# Beside Eggen's surveyed farm buildings there is an open meadow. Keep its
# encounter close to the hamlet without assigning residents to farm outbuildings.
EGGEN_MEADOW = (1222.33, -3406.75)


def habitats(tags):
    if tags.get("natural") == "water":
        return (14,)
    if tags.get("landuse") == "forest" or tags.get("natural") in ("wood", "scrub"):
        return (15,)
    if tags.get("landuse") in ("meadow", "orchard") or tags.get("leisure") == "park":
        return (12, 13)
    return ()


def seeded(x, y):
    return int.from_bytes(
        hashlib.blake2s(f"{x:.1f},{y:.1f}".encode(), digest_size=4).digest(), "big"
    )


@cache
def countryside_sites():
    outline = Polygon(
        json.loads((ROOT / "src/data/footprint.json").read_text())["outline"]
    ).buffer(-60)
    search_area = outline.buffer(900)
    places = json.loads((ROOT / "src/data/settlements.json").read_text())
    places.append({"name": "Kißlegg", "point": [1900, 1300]})
    ways = json.loads(gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes()))
    obstacles, candidates = [], defaultdict(list)
    for tags, rings in ways:
        if "highway" in tags or "railway" in tags or "waterway" in tags:
            if len(rings[0]) >= 2:
                obstacles.append(
                    LineString(rings[0]).buffer(8 if "railway" in tags else 5)
                )
            continue
        if len(rings[0]) < 4:
            continue
        area = Polygon(rings[0], rings[1:]).buffer(0)
        styles = habitats(tags)
        if not styles:
            if (
                tags.get("landuse")
                in ("industrial", "commercial", "residential", "railway", "cemetery")
                or "amenity" in tags
            ):
                obstacles.append(area)
            continue
        if area.area < (240 if styles == (14,) else 70):
            continue
        # Retain a margin from the shore or field edge for the entire miniature.
        inside = area.buffer(-3)
        if inside.is_empty:
            continue
        centre = inside.representative_point()
        samples = [centre]
        if tags.get("landuse") == "meadow" and inside.contains(Point(EGGEN_MEADOW)):
            samples.append(Point(EGGEN_MEADOW))
        # Woodland gaps and the margins of meadows often have the clearest foreground.
        for f in (0.10, 0.33, 0.58, 0.83):
            edge = inside.boundary.interpolate(f, normalized=True)
            if inside.covers(edge):
                samples.append(edge)
        for point in samples:
            x, y = point.x, point.y
            u, v = project(x, y, 0)
            if not search_area.covers(Point(u, v)):
                continue
            seed = seeded(x, y)
            style = 12 if (x, y) == EGGEN_MEADOW else styles[seed % len(styles)]
            # Preserve the sector and gesture phase of shared grebe links.
            # If a reed stand occupies the old bay, find nearby open water
            # in the same lake before checking visibility and separation.
            if style == 14 and stands().distance(point) < 4:
                clear = area.difference(stands()).buffer(-5)
                if clear.is_empty:
                    continue
                x, y = nearest_points(clear, point)[0].coords[0]
            # Space encounters by projected landscape sector. Lakes get their
            # own encounter even in a sector that also contains a woodland.
            key = math.floor(u / 2100), math.floor(v / 2100), style == 14
            candidates[key].append((seed, style, x, y))
    blocked = STRtree(obstacles)
    results = []
    town_depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    d = town_depth.shape[1] // WIDTH
    xs, ys = np.arange(-5, 7, 0.5), np.arange(-8, 4, 0.5)
    for (col, row, _), options in sorted(candidates.items()):
        for seed, style, x, y in sorted(options, key=lambda o: (o[2:] != EGGEN_MEADOW, o[0])):
            if len(blocked.query(Point(x, y), predicate="intersects")):
                continue
            try:
                u, v = (round(n * 8) / 8 for n in pixel((x, y)))
                if not outline.contains(Point(u, v)):
                    continue
                if any(math.dist(item["point"], (u, v)) < 420 for item in results):
                    continue
                z = elevation(u, v)
                if np.any(foreground(u, v, xs, ys) > z + 0.12):
                    continue
                if 5 <= u < WIDTH - 7 and 8 <= v < HEIGHT - 4:
                    patch = town_depth[
                        math.floor((v - 8) * d) : math.ceil((v + 4) * d),
                        math.floor((u - 5) * d) : math.ceil((u + 7) * d),
                    ]
                    if np.any(patch > z + 0.12):
                        continue
            except FileNotFoundError:
                # The source extract extends beyond the atlas survey packs.
                continue
            near = min(places, key=lambda p: math.dist(p["point"], (u, v)))
            location = near["name"]
            if style == 14:
                for lake, name in zip(lakes(), ("Zellersee", "Obersee"), strict=True):
                    if lake.contains(Point(x, y)):
                        location = name
                        break
            results.append(
                {
                    "id": f"{WILDLIFE[style]}-{col}-{row}",
                    "location": location,
                    "point": [u, v],
                    "styleIndex": style,
                    "phaseByte": seed % 256,
                }
            )
            break
    return results


if __name__ == "__main__":
    from collections import Counter

    print(Counter(site["styleIndex"] for site in countryside_sites()))
