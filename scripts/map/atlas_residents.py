"""Place stable households throughout the illustrated footprint.

Run .venv/bin/python scripts/map/atlas_residents.py after the town scenery build.
Requires the pinned LoD2 archives (region_sources.py), town depth/height caches,
and published regional geometry cells. The static export needs none of these tools.
"""

import gzip
import hashlib
import json
import math
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict

import numpy as np
from countryside_sites import countryside_sites
from footprint import OUTLINE
from raster import HEIGHT, WIDTH, ground, project
from region_scene import Terrain
from region_sources import LOCK, cells, filepath
from roads import ROAD
from shapely import LineString, Point, Polygon, STRtree, box, points, union_all
from sources import CACHE, ORIGIN, ROOT, TRANSFORM
from venue_survey import SPAN, cell, depth_tile

DATA = ROOT / "src/data"
PUBLIC = ROOT / "public/map/atlas-residents/cells"
OUTLINE_SHAPE = Polygon(OUTLINE)
CELL_SIZE = 256
# GDI-DE AX_Gebaeudefunktion: permanent dwelling, residential institution,
# mixed residential use and agricultural dwellings (including farmhouses).
# https://registry.gdi-de.org/codelist/de.adv-online.gid/AX_Gebaeudefunktion
RESIDENTIAL = {
    1000,
    1010,
    1020,
    1021,
    1022,
    1023,
    1024,
    1100,
    1110,
    1120,
    1121,
    1122,
    1123,
    1130,
    1131,
    1210,
    1220,
    1221,
    1222,
    1223,
}
TOWN_STREETS = ("Im Schönblick", "Hegenauerstraße", "Max-Eyth-Straße", "Adlerstraße")


def seed(key):
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "little")


def cell_key(uv):
    return tuple(math.floor(i / CELL_SIZE) for i in uv)


def encoded(value):
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )


def surveyed_buildings():
    """Represent joined floor surfaces once per surveyed building identifier."""
    all_shapes, homes = [], {}
    seen = set()
    lock = json.loads(LOCK.read_text())
    for east, north in cells():
        source = filepath("buildings", east, north)
        with source.open("rb") as stream:
            if (
                hashlib.file_digest(stream, "sha256").hexdigest()
                != lock[f"{east}-{north}/buildings"]
            ):
                raise ValueError(f"Unexpected LoD2 edition: {source}")
        with zipfile.ZipFile(source) as archive:
            for filename in archive.namelist():
                if not filename.endswith(".gml"):
                    continue
                with archive.open(filename) as gml:
                    for _, node in ET.iterparse(gml):
                        if not node.tag.endswith("}Building"):
                            continue
                        ident = node.get("{http://www.opengis.net/gml}id")
                        if ident in seen:
                            node.clear()
                            continue
                        seen.add(ident)
                        floors = []
                        level = None
                        for face in node.iterfind(".//{*}GroundSurface//{*}Polygon"):
                            rings = [
                                np.fromstring(p.text, sep=" ").reshape(-1, 3) - ORIGIN
                                for p in face.iterfind(".//{*}posList")
                            ]
                            if rings and len(rings[0]) >= 4:
                                floors.append(
                                    Polygon(
                                        rings[0][:, :2], [r[:, :2] for r in rings[1:]]
                                    ).buffer(0)
                                )
                                level = float(np.median(rings[0][:, 2]))
                        if floors:
                            shape = union_all(floors)
                            if not shape.is_empty:
                                all_shapes.append(shape)
                                kind = node.findtext("{*}function", "")
                                if (
                                    kind.startswith("31001_")
                                    and int(kind[6:]) in RESIDENTIAL
                                ):
                                    home = shape.centroid
                                    uv = project(home.x, home.y, level)
                                    if OUTLINE_SHAPE.covers(Point(*uv)):
                                        homes[ident] = (shape, uv, int(kind[6:]))
                        node.clear()
    # ALKIS supplementary footprints have no retained use classification.
    for entry in json.loads((ROOT / "data/building-supplement.json").read_text())[
        "footprints"
    ]:
        rings = entry["rings"]
        all_shapes.append(Polygon(rings[0], rings[1:]))
    return homes, all_shapes


def surroundings(buildings):
    """Exclude road carriageways and their edges, protected land and shared facilities."""
    exclusions = list(buildings)
    streets = defaultdict(list)
    for tags, paths in json.loads(
        gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
    ):
        highway = tags.get("highway")
        if highway in ROAD or "waterway" in tags or tags.get("railway") == "rail":
            line = LineString(paths[0])
            exclusions.append(line.buffer(ROAD.get(highway, 6) / 2 + 0.9))
            if tags.get("name") in TOWN_STREETS:
                streets[tags["name"]].append(line)
        elif (
            tags.get("natural")
            in {"water", "wood", "wetland", "grassland", "scrub", "heath"}
            or tags.get("landuse")
            in {
                "forest",
                "farmland",
                "meadow",
                "orchard",
                "vineyard",
                "cemetery",
                "railway",
                "industrial",
                "quarry",
            }
            or tags.get("amenity") in {"parking", "grave_yard"}
            or "leisure" in tags
        ) and len(paths[0]) >= 3:
            exclusions.append(
                Polygon(paths[0], [r for r in paths[1:] if len(r) >= 3]).buffer(0)
            )
    return STRtree(exclusions), {k: union_all(v) for k, v in streets.items()}


def placement_candidates(shape, household):
    """Offset real footprint edges, including long and nonrectangular farmhouses."""
    coords = []
    for gap in (4.5, 7, 3, 10, 13):
        boundary = shape.buffer(gap).exterior
        n = max(20, math.ceil(boundary.length / 3))
        start = seed(household + str(gap)) % n
        for i in range(n):
            p = boundary.interpolate((start + i) % n / n, normalized=True)
            coords.append((p.x, p.y))
    return np.array(coords)


class Placement:
    def __init__(self, obstacles, houses, pilot):
        self.obstacles = obstacles
        self.houses = STRtree([shape for shape, _, _ in houses.values()])
        self.house_keys = list(houses)
        self.terrain = Terrain(cells())
        for tile in cells():
            self.terrain.add(*tile)
        self.depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
        self.height = np.load(CACHE / "town-height.npy", mmap_mode="r")
        self.pilot = union_all(
            [box(*b).buffer(5) for view in pilot for b in view["bounds"]]
        )
        self.occupied = defaultdict(list)

    def neighbour_overlap(self, u, v):
        key = cell_key((u, v))
        return any(
            abs(u - x) < 15 and abs(v - y) < 16
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
            for x, y in self.occupied[(key[0] + dx, key[1] + dy)]
        )

    def open_view(self, u, v, z):
        # The complete art envelope remains clear of buildings and trees in
        # both scenery editions. Include the peeking props and task shadows.
        l, t, r, b = (
            math.floor(u) - 8,
            math.floor(v) - 12,
            math.ceil(u) + 8,
            math.ceil(v) + 5,
        )
        if not OUTLINE_SHAPE.covers(box(l, t, r, b)) or self.pilot.intersects(
            box(l, t, r, b)
        ):
            return False
        if l >= 0 and t >= 0 and r < WIDTH and b < HEIGHT:
            d = self.depth.shape[1] // WIDTH
            if np.max(self.depth[d * t : d * b, d * l : d * r]) > z + 0.45:
                return False
        for col in range(l // SPAN, (r - 1) // SPAN + 1):
            for row in range(t // SPAN, (b - 1) // SPAN + 1):
                tile = depth_tile(col, row)
                left = max(0, l - col * SPAN) * 2
                top = max(0, t - row * SPAN) * 2
                right = min(SPAN, r - col * SPAN) * 2
                bottom = min(SPAN, b - row * SPAN) * 2
                # Regional depth contains obstacles only. Reject any foreground
                # silhouette, including one closer than the ground depth tolerance.
                if (tile[top:bottom, left:right] > -9999).any():
                    return False
        return not self.neighbour_overlap(u, v)

    def find(self, ident, shape):
        xy = placement_candidates(shape, ident)
        pts = points(xy)
        clear = np.ones(len(pts), bool)
        bad = self.obstacles.query(pts, predicate="dwithin", distance=1.8)
        clear[bad[0]] = False
        # Prefer an actual patch beside this household over a neighbour's land.
        idx = self.houses.nearest(pts)
        clear &= np.fromiter((self.house_keys[i] == ident for i in idx), bool, len(idx))
        for x, y in xy[clear]:
            z = self.terrain.at(x, y)
            u, v = project(x, y, z)
            if 0 <= u < WIDTH and 0 <= v < HEIGHT and -999 < x < 999 and -999 < y < 999:
                z = ground(self.height, x, y)
                u, v = project(x, y, z)
            u, v = round(float(u) * 4) / 4, round(float(v) * 4) / 4
            if self.open_view(u, v, z):
                return u, v
        return None


def allocate(homes, placements, pilot):
    """Give single-house hamlets representation and distribute whole-house rounding."""
    districts = defaultdict(list)
    for ident, (_, uv, _) in homes.items():
        districts[cell_key(uv)].append(ident)
    # First reserve one place in every inhabited exact cell that can show it.
    quota = {}
    maximum = {}
    selected = set()
    for k, ids in districts.items():
        fixed = sum(h in pilot and pilot[h] for h in ids)
        fit = fixed + sum(h in placements for h in ids)
        maximum[k] = fit
        quota[k] = min(fit, max(fixed, 1, math.floor(len(ids) * 0.7)))
    target = math.floor(len(homes) * 0.7 + 0.5)
    while sum(quota.values()) < target:
        capable = [k for k in quota if quota[k] < maximum[k]]
        if not capable:
            break
        k = max(
            capable,
            key=lambda k: (len(districts[k]) * 0.7 - quota[k], tuple(-v for v in k)),
        )
        quota[k] += 1
    for k, ids in districts.items():
        available = sorted((h for h in ids if h in placements), key=seed)
        required = quota[k] - sum(h in pilot and pilot[h] for h in ids)
        selected.update(available[:required])
    return selected


def main():
    houses, footprints = surveyed_buildings()
    print(
        f"Surveyed {len(houses)} residential buildings inside the footprint", flush=True
    )
    exclusions, streets = surroundings(footprints)
    garden_list = json.loads((DATA / "neighbourhood-houses.json").read_text())["houses"]
    pilot = {h["house"]: bool(h.get("activity")) for h in garden_list}
    assert set(pilot) <= houses.keys()
    solver = Placement(
        exclusions, houses, json.loads((DATA / "neighbourhood.json").read_text())
    )
    places = {}
    for ident, (shape, uv, _) in sorted(
        houses.items(), key=lambda item: (cell_key(item[1][1]), seed(item[0]))
    ):
        if ident in pilot:
            continue
        point = solver.find(ident, shape)
        if point:
            solver.occupied[cell_key(point)].append(point)
            places[ident] = point
        if cell.cache_info().currsize > 70:
            cell.cache_clear()
    selected = allocate(houses, places, pilot)
    rows = defaultdict(list)
    actors = {}
    for h in sorted(selected):
        u, v = places[h]
        value = seed(h)
        actors[h] = [u, v, value % 12, (value >> 16) % 256]
        rows[cell_key((u, v))].append(actors[h])
    settlements = [
        s
        for s in json.loads((DATA / "settlements.json").read_text())
        if OUTLINE_SHAPE.covers(Point(s["point"]))
    ]

    # Assign homes to the closest mapped locality in surveyed east/north metres.
    # This inventories label neighbourhoods, not municipal or parcel boundaries.
    osm_places = json.loads((ROOT / "data/osm/settlements.json").read_text())
    named_points = defaultdict(list)
    for place in osm_places:
        xy = np.subtract(TRANSFORM.transform(*place["position"]), ORIGIN[:2])
        named_points[place["name"]].append(Point(xy))
    # The source contains two hamlets called Pfaffenweiler. Match the label on
    # this map before computing distances between homes and settlement centres.
    centres = {
        s["name"]: min(
            named_points[s["name"]],
            key=lambda p: math.dist(project(p.x, p.y, 0), s["point"]),
        )
        for s in settlements
    }
    labels = list(centres)
    index = STRtree(list(centres.values()))
    localities = defaultdict(list)
    for h, (shape, _, _) in houses.items():
        localities[labels[index.nearest(shape.centroid)]].append(h)
    witnesses = []

    def add_witness(name, h):
        u, v, style, _ = actors[h]
        witnesses.append(
            {
                "id": f"gartenmoment-{seed(h):016x}",
                "location": name,
                "point": [u, v],
                "styleIndex": style,
            }
        )

    for s in settlements:
        name = s["name"]
        nearby = localities[name]
        visible = [h for h in nearby if h in actors]
        if visible:
            nearest = min(
                visible,
                key=lambda h: (houses[h][0].centroid.distance(centres[name]), h),
            )
            add_witness(name, nearest)
        print(
            name, len(nearby), len(visible) + sum(pilot.get(h, False) for h in nearby)
        )
    for name in TOWN_STREETS:
        nearby = sorted(
            (streets[name].distance(shape.centroid), h)
            for h, (shape, _, _) in houses.items()
            if h in selected
        )
        if nearby and nearby[0][0] < 35:
            add_witness("Kißlegg · " + name, nearby[0][1])
    wild = countryside_sites()
    for site in wild:
        u, v = site["point"]
        rows[cell_key((u, v))].append([u, v, site["styleIndex"], site["phaseByte"]])
    discoveries = [*witnesses, *wild]
    if len({s["id"].lower() for s in discoveries}) != len(discoveries):
        raise ValueError("A garden or countryside discovery has a duplicate link")
    if len({tuple(s["point"]) for s in discoveries}) != len(discoveries):
        raise ValueError("Two discoveries share an actor")
    keys = []
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for key, entries in sorted(rows.items()):
        token = f"{key[0]}_{key[1]}"
        keys.append(token)
        (PUBLIC / f"{token}.json").write_text(encoded(entries))
    meta = {
        "cellSize": CELL_SIZE,
        "cells": keys,
        "houseCount": len(houses),
        "activeHouseCount": len(selected) + sum(pilot.values()),
        "newResidents": len(selected),
        "witnesses": witnesses,
        "countrysideCount": len(wild),
    }
    (DATA / "atlas-residents.json").write_text(encoded(meta))
    (DATA / "resident-discoveries.json").write_text(encoded(discoveries))
    print(
        "Selected",
        meta["activeHouseCount"],
        "of",
        len(houses),
        "; eligible sites",
        len(places),
        "; cells",
        len(keys),
        "; witnesses",
        len(witnesses),
    )
    print(
        "Building classifications:",
        dict(sorted(Counter(v[2] for v in houses.values()).items())),
    )


if __name__ == "__main__":
    main()
