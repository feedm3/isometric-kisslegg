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
from gartenstrasse import PASTURE
from household_facilities import facilities
from household_ground import hardstanding, planted_ground
from raster import HEIGHT, WIDTH, ground, project
from region_scene import Terrain
from region_sources import LOCK, cells, filepath, inverse
from resident_spacing import PILOT_GESTURES, annotate_household_spacing
from roads import ROAD
from shapely import (
    LineString,
    Point,
    Polygon,
    STRtree,
    box,
    distance,
    points,
    shortest_line,
    union_all,
)
from sources import CACHE, ORIGIN, ROOT, TRANSFORM
from venue_survey import SPAN, cell, depth_tile

DATA = ROOT / "src/data"
PUBLIC = ROOT / "public/map/atlas-residents/cells.json"
OUTLINE_SHAPE = Polygon(OUTLINE)
CELL_SIZE = 256
REPEAT_SPACING = (
    140  # Native isometric pixels; account for apparent on-screen proximity.
)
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
# Current institutional uses at addresses still coded as homes in LoD2.
# The cited municipal/operator records are collected in docs/place-context.md.
CIVIC_BUILDINGS = {
    "DEBW_001000dhifS",  # Dr.-Franz-Reich-Haus, municipal administration
    "DEBW_001000dhitk",  # Kindergarten St. Hedwig
    "DEBW_001000dhidY",  # Waldorfkindergarten
    "DEBW_001000dhivI",  # Kindergarten Schellenberg
    "DEBW_001000dhig5",  # Historic Haus Walser and its garden
    "DEBW_001000dhidt",  # Klosterhof parish/community hall
    "DEBW_001000dhj6J",  # Address of the public Café Heimat Bärenweiler
    "DEBW_001000dhj1R",  # Shared farm setting, Unterhaid 4 and its nursery (4/1)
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


def occupancy(cells):
    """Conservative camera test before the browser fetches the household rows."""
    span = CELL_SIZE // 8
    columns = defaultdict(set)
    for people in cells:
        for u, v, *_ in people:
            columns[math.floor(v / span)].add(math.floor(u / span))
    return {
        "span": span,
        "rows": {str(y): sorted(xs) for y, xs in sorted(columns.items())},
    }


def surveyed_buildings():
    """Represent joined floor surfaces once per surveyed building identifier."""
    all_shapes, homes, civic = [], {}, []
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
                                    kind.startswith("31001_3")
                                    or ident in CIVIC_BUILDINGS
                                ):
                                    civic.append(shape.buffer(7))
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
    return homes, all_shapes, civic


def surroundings(buildings, civic, venues):
    """Keep private household activity outside public institutions and shared land."""
    reservations = [*civic, *venues]
    built = STRtree(buildings)
    for _, site in facilities():
        if isinstance(site[0], list):
            reservations.append(Polygon(site[0], site[1:]).buffer(4))
        else:
            pin = Point(site)
            closest = built.geometries[built.nearest(pin)]
            # A shop/office point inside a house can identify a mixed-use
            # building that LoD2 classes as residential. Reserve its frontage.
            if closest.distance(pin) <= 1:
                reservations.append(closest.buffer(8))
            reservations.append(pin.buffer(5))
    exclusions = [*buildings, *reservations, PASTURE]
    streets, approaches = defaultdict(list), []
    for tags, paths in json.loads(
        gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
    ):
        highway = tags.get("highway")
        if highway in ROAD or "waterway" in tags or tags.get("railway") == "rail":
            line = LineString(paths[0])
            exclusions.append(line.buffer(ROAD.get(highway, 6) / 2 + 0.9))
            if highway in ROAD and highway not in {
                "footway",
                "path",
                "steps",
                "cycleway",
                "track",
                "motorway",
                "trunk",
            }:
                approaches.append(line)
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
                "commercial",
                "retail",
                "quarry",
                "allotments",
                "recreation_ground",
                "basin",
            }
            or "amenity" in tags
            or "leisure" in tags
        ) and len(paths[0]) >= 3:
            exclusions.append(
                Polygon(paths[0], [r for r in paths[1:] if len(r) >= 3]).buffer(0)
            )
    return (
        STRtree(exclusions),
        {k: union_all(v) for k, v in streets.items()},
        STRtree(approaches),
        STRtree(reservations),
    )


def placement_candidates(shape, household, fine=False):
    """Offset real footprint edges, including long and nonrectangular farmhouses."""
    coords = []
    gaps = np.arange(2.5, 14, 1) if fine else (4.5, 7, 3, 10, 13)
    for gap in gaps:
        boundary = shape.buffer(gap).exterior
        n = max(20, math.ceil(boundary.length / (0.65 if fine else 3)))
        start = seed(household + str(gap)) % n
        for i in range(n):
            p = boundary.interpolate((start + i) % n / n, normalized=True)
            coords.append((p.x, p.y))
    return np.array(coords)


# Ground contact envelopes in native artwork pixels. Include the lateral
# travel of the broom and the full plan of both beds, not the airborne hands.
WORK_AREAS = {
    1: ((-0.2, 0.94), (3.02, 0.1), (4.65, 1.31), (1.15, 2.2)),
    2: ((-2.25, -0.15), (2.85, -0.15), (2.85, 1.5), (-2.25, 1.5)),
    3: ((-2.1, 1.96), (1.66, 1), (3.1, 1.62), (-0.75, 2.7)),
    6: ((-3.98, -0.62), (4.43, 0.03), (4.43, 0.42), (-3.98, -0.22)),
    7: ((2.13, 0.36), (2.59, 0.36), (2.59, 0.74), (2.13, 0.74)),
    8: ((3.34, 0.12), (4.58, 0.12), (4.58, 0.51), (3.34, 0.51)),
}
# Convert the contact points once. Buffer by the maximum shift from rounding
# the published anchor to quarter pixels (at most 6.3 cm on level ground).
WORK_OFFSETS = {
    style: np.array([inverse(u, v, 0) for u, v in corners]) - inverse(0, 0, 0)
    for style, corners in WORK_AREAS.items()
}


def fits_surface(xy, style):
    """Fit the entire working area within a court or clear of its paving."""
    if style not in WORK_OFFSETS:
        return True
    patch = Polygon(xy + WORK_OFFSETS[style]).buffer(0.065)
    paving = hardstanding()
    if style == 2:
        return len(paving.query(patch, predicate="covered_by")) > 0
    return len(paving.query(patch, predicate="intersects")) == 0


def adjustments(xy):
    # A broom near a kerb may need only a small step into the court. Try
    # neighbouring positions before jumping to the next footprint edge.
    offsets = np.mgrid[-12:13, -12:13].reshape(2, -1).T * 0.2
    order = np.argsort(np.linalg.norm(offsets, axis=1), kind="stable")
    return xy + offsets[order[1:]]


class Placement:
    def __init__(self, obstacles, buildings, approaches, pilot):
        self.obstacles = obstacles
        self.buildings = STRtree(buildings)
        self.approaches = approaches
        self.terrain = Terrain(cells())
        for tile in cells():
            self.terrain.add(*tile)
        self.depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
        self.height = np.load(CACHE / "town-height.npy", mmap_mode="r")
        self.pilot = union_all(
            [box(*b).buffer(5) for view in pilot for b in view["bounds"]]
        )
        self.occupied = defaultdict(list)

    def nearby_styles(self, u, v):
        col, row = cell_key((u, v))
        return [
            actor
            for i in range(col - 2, col + 3)
            for j in range(row - 2, row + 3)
            for actor in self.occupied.get((i, j), ())
        ]

    def neighbour_overlap(self, u, v):
        key = cell_key((u, v))
        return any(
            abs(u - x) < 15 and abs(v - y) < 16
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
            for x, y, _ in self.occupied.get((key[0] + dx, key[1] + dy), ())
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

    def find(self, ident, shape, function, preferred, fine=False):
        xy = placement_candidates(shape, ident, fine)
        return self.choose(ident, shape, function, preferred, xy)

    def choose(self, ident, shape, function, preferred, xy, *, adjusting=False):
        pts = points(xy)
        bad = self.obstacles.query(pts, predicate="dwithin", distance=1.8)
        wall_dist = distance(shape, pts)
        own = (
            wall_dist
            <= distance(pts, self.buildings.geometries[self.buildings.nearest(pts)])
            + 0.02
        )
        own[bad[0]] = False
        xy, pts, wall_dist = xy[own], pts[own], wall_dist[own]
        if not len(pts):
            return None
        green = planted_ground(xy)
        paved = np.zeros(len(pts), bool)
        paved[hardstanding().query(pts, predicate="within")[0]] = True
        lawn = green & ~paved
        court = paved & ~green
        centre = shape.centroid
        street = self.approaches.geometries[self.approaches.nearest(centre)]
        approach = shortest_line(centre, street)
        direction = np.subtract(approach.coords[-1], approach.coords[0])
        offsets = xy - np.array(centre.coords[0])
        cos_angle = (offsets @ direction) / np.maximum(
            0.001, np.linalg.norm(offsets, axis=1) * np.linalg.norm(direction)
        )
        # Compare with *all* nearby streets as well: the back of a corner house
        # may itself face traffic. These are frontage proxies, not surveyed doors.
        to_street = distance(
            pts, self.approaches.geometries[self.approaches.nearest(pts)]
        )
        front = (
            (cos_angle >= 0.20)
            & (to_street <= 25)
            & (to_street < street.distance(centre))
        )
        quiet = (cos_angle <= 0.15) & (to_street >= 9)
        behind = quiet & (cos_angle < -0.22) & (to_street >= 12)
        # Mixed residential/business footprints can have a public frontage.
        # Keep their private scenes on the sheltered side only.
        mixed = 1100 <= function < 1200
        garden = lawn & (quiet if mixed else True)
        choices = (
            garden & quiet,  # reading on a bench
            garden,  # watering flowers
            court & (behind if mixed else ~quiet),  # sweeping paved court
            garden & front,  # greeting at a raised bed
            garden & quiet,
            garden & behind,  # knitting, setting tea
            garden & behind,
            garden & quiet,  # laundry line, bird feeder
            garden & quiet,
            garden & behind,  # butterflies, ukulele
            garden & quiet,
            garden & (wall_dist <= 7.5),  # cat, potting a plant
        )
        cu, cv = project(centre.x, centre.y, self.terrain.at(centre.x, centre.y))
        neighbours = self.nearby_styles(cu, cv)
        distances = [
            min(
                (math.hypot(u - cu, v - cv) for u, v, k in neighbours if k == style),
                default=500,
            )
            for style in range(12)
        ]
        # Prefer an underrepresented motion in this block before breaking ties
        # between equally suitable styles by the stable household seed.
        styles = sorted(
            range(12),
            key=lambda k: (
                k != preferred,
                -min(distances[k], 320),
                seed(f"{ident}/{k}"),
            ),
        )
        inspected = {}
        for style in [preferred] if adjusting else styles:
            matches = np.flatnonzero(choices[style])
            if not adjusting:
                matches = matches[
                    np.argsort(abs(wall_dist[matches] - 4.5), kind="stable")
                ]
            for i in matches:
                if i not in inspected:
                    x, y = xy[i]
                    z = self.terrain.at(x, y)
                    u, v = project(x, y, z)
                    if (
                        0 <= u < WIDTH
                        and 0 <= v < HEIGHT
                        and -999 < x < 999
                        and -999 < y < 999
                    ):
                        z = ground(self.height, x, y)
                        u, v = project(x, y, z)
                    u, v = round(float(u) * 4) / 4, round(float(v) * 4) / 4
                    inspected[i] = (u, v) if self.open_view(u, v, z) else None
                point = inspected[i]
                if point and all(
                    k != style or math.dist(point, (u, v)) >= REPEAT_SPACING
                    for u, v, k in neighbours
                ):
                    if fits_surface(xy[i], style):
                        return *point, style
                    if not adjusting:
                        nearby = self.choose(
                            ident,
                            shape,
                            function,
                            style,
                            adjustments(xy[i]),
                            adjusting=True,
                        )
                        if nearby:
                            return nearby
        return None


def allocate(homes, placements, pilot, anchors):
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
        available = sorted(
            (h for h in ids if h in placements),
            key=lambda h: (h not in anchors, seed(h)),
        )
        required = quota[k] - sum(h in pilot and pilot[h] for h in ids)
        selected.update(available[:required])
    return selected


def main():
    from venue_context import venue_discoveries, venue_exclusions

    houses, footprints, civic = surveyed_buildings()
    print(
        f"Surveyed {len(houses)} residential buildings inside the footprint", flush=True
    )
    exclusions, streets, approaches, reservations = surroundings(
        footprints, civic, venue_exclusions()
    )
    garden_list = json.loads((DATA / "neighbourhood-houses.json").read_text())["houses"]
    pilot = {h["house"]: bool(h.get("activity")) for h in garden_list}
    assert set(pilot) <= houses.keys()
    solver = Placement(
        exclusions,
        footprints,
        approaches,
        json.loads((DATA / "neighbourhood.json").read_text()),
    )
    # Initial published links are kept even when a better garden in the same
    # locality becomes the witness. Prefer the original building and gesture.
    links = json.loads((ROOT / "data/household-discovery-links.json").read_text())
    by_hash = {f"gartenmoment-{seed(h):016x}": h for h in houses}
    anchors = {by_hash[v[0]]: v[1] for v in links.values() if v[0] in by_hash}
    for h in garden_list:
        style = PILOT_GESTURES.get(h.get("activity"))
        if style is not None:
            point = h["point"]
            solver.occupied[cell_key(point)].append((*point, style))
    places = {}
    for ident, (shape, uv, function) in sorted(
        houses.items(),
        # Give an already shared story first choice of a valid position.
        key=lambda item: (item[0] not in anchors, cell_key(item[1][1]), seed(item[0])),
    ):
        # Care homes and other institutional residences are illustrated by their
        # venue. An address inside a mapped facility likewise gets no private yard.
        if (
            ident in pilot
            or 1020 <= function <= 1024
            or len(
                reservations.query(shape.representative_point(), predicate="intersects")
            )
        ):
            continue
        point = solver.find(ident, shape, function, anchors.get(ident))
        # A narrow, real strip of lawn or paving can lie between the coarse
        # samples. Refine the geometry without relaxing any siting condition.
        if point is None:
            point = solver.find(ident, shape, function, anchors.get(ident), fine=True)
        if point:
            solver.occupied[cell_key(point[:2])].append(point)
            places[ident] = point
        if cell.cache_info().currsize > 70:
            cell.cache_clear()
    selected = allocate(houses, places, pilot, anchors)
    rows = defaultdict(list)
    actors = {}
    for h in sorted(selected):
        u, v, style = places[h]
        value = seed(h)
        actors[h] = [u, v, style, (value >> 16) % 256]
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
                "id": links.get(name, [f"gartenmoment-{seed(h):016x}"])[0],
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
            original = by_hash.get(links.get(name, [None])[0])
            add_witness(name, original if original in visible else nearest)
        print(
            name, len(nearby), len(visible) + sum(pilot.get(h, False) for h in nearby)
        )
    for name in TOWN_STREETS:
        nearby = sorted(
            (streets[name].distance(shape.centroid), h)
            for h, (shape, _, _) in houses.items()
            if h in selected
        )
        label = "Kißlegg · " + name
        original = by_hash.get(links.get(label, [None])[0])
        used = {tuple(w["point"]) for w in witnesses}
        eligible = [
            h for dist, h in nearby if dist < 35 and tuple(actors[h][:2]) not in used
        ]
        if eligible:
            add_witness(label, original if original in eligible else eligible[0])
    wild = countryside_sites()
    venues = venue_discoveries()
    for site in [*wild, *venues]:
        u, v = site["point"]
        rows[cell_key((u, v))].append([u, v, site["styleIndex"], site["phaseByte"]])
    discoveries = [*witnesses, *wild, *venues]
    if len({s["id"].lower() for s in discoveries}) != len(discoveries):
        raise ValueError("A garden or countryside discovery has a duplicate link")
    if len({tuple(s["point"]) for s in discoveries}) != len(discoveries):
        raise ValueError("Two discoveries share an actor")
    annotate_household_spacing(rows, witnesses, garden_list)
    # One file for the whole atlas: the browser culls by cell after one request.
    keys = [f"{key[0]}_{key[1]}" for key in sorted(rows)]
    PUBLIC.write_text(encoded(dict(zip(keys, (rows[k] for k in sorted(rows))))))
    meta = {
        "cellSize": CELL_SIZE,
        "houseCount": len(houses),
        "activeHouseCount": len(selected) + sum(pilot.values()),
        "newResidents": len(selected),
        "witnesses": witnesses,
        "countrysideCount": len(wild),
        "venueCount": len(venues),
        "occupancy": occupancy(rows.values()),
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
