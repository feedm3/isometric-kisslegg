"""Fit static public furniture to the pinned OSM, building and ground survey."""

import gzip
import hashlib
import json
import math
from collections import Counter

import numpy as np
import osmium
import street_models
from footprint import OUTLINE
from garden_cover import garden_actors
from hardstanding import building_footprints
from hiking_trail import FURNITURE
from pose_stream import read_poses
from raster import AZIMUTH, A, B, C, D, project
from region_scene import Terrain, detailed_terrain
from region_sources import cells, inverse
from roads import ROAD
from shapely import LineString, MultiPoint, Point, Polygon, STRtree, box
from shapely.affinity import rotate, translate
from sources import CACHE, ORIGIN, OSM, ROOT, TRANSFORM
from tree_scene import sample_ground

OUTPUT = ROOT / "data/osm/street-furniture.json"
# Fixed-camera visibility review, 2026-12-26. These supports and signs
# are almost entirely behind surveyed trees or buildings. Recheck after
# changing either the crowns or the viewing angle.
HIDDEN = {
    529029179,
    3468264407,
    9141549293,
    10219714718,
    11407575255,
    11478328618,
    11478532095,
    11478532114,
    11947467545,
    8824612194,
    8824664732,
    8825595526,
    3468262162,
    3468264271,
    5673185149,
    11244336897,
    11244336987,
    11613557532,
    12382041309,
    12894350581,
    13703800624,
    13703800625,
    13703800628,
    13703800629,
    13703800632,
    13703800634,
    13703800636,
    12600435213,
    13765299901,
    322788574,
    330304734,
    330304746,
    4471616386,
    4475595622,
    4475595628,
    4475595644,
    4475595651,
    5673185156,
}


def role(tags):
    if "fixme" in tags or tags.get("access") in {"no", "private", "customers"}:
        return None
    amenity = tags.get("amenity")
    if amenity == "bench":
        if tags.get("backrest") == "no":
            return "seat"
        return "metal-bench" if tags.get("material") == "metal" else "bench"
    if amenity in {"post_box", "waste_basket"}:
        return amenity
    if tags.get("tourism") == "information":
        value = tags.get("information")
        if value in {"guidepost", "board", "map"}:
            return value
    highway = tags.get("highway")
    if highway == "bus_stop" and tags.get("public_transport") == "platform":
        return "stop"
    if highway == "street_lamp":
        return "lamp"
    if tags.get("historic") == "wayside_cross":
        return "cross"
    if tags.get("leisure") == "picnic_table":
        return "picnic"
    return None


def candidates():
    pbf = CACHE / "tuebingen.osm.pbf"
    expected = (ROOT / "data/osm/source.sha256").read_text().split()[0]
    with pbf.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != expected:
            raise ValueError("Unexpected Geofabrik snapshot")
    outline = Polygon(OUTLINE)
    limits = Polygon([inverse(u, v, 0) for u, v in OUTLINE]).buffer(350)
    west, south, east, north = TRANSFORM.transform_bounds(
        *np.add(limits.bounds, np.tile(ORIGIN[:2], 2)), direction="INVERSE"
    )
    nodes = osmium.FileProcessor(str(pbf), osmium.osm.NODE).with_filter(
        osmium.filter.KeyFilter("amenity", "tourism", "highway", "historic", "leisure")
    )
    for node in nodes:
        if not (west < node.lon < east and south < node.lat < north):
            continue
        kind = role(node.tags)
        if kind is None:
            continue
        x, y = np.round(TRANSFORM.transform(node.lon, node.lat) - ORIGIN[:2], 2)
        if not limits.contains(Point(x, y)):
            continue
        e, n = (
            565 + 2 * math.floor((x + 1000) / 2000),
            5292 + 2 * math.floor((y + 1000) / 2000),
        )
        z = sample_ground(
            detailed_terrain(e, n), x, y, (e - 566) * 1000, (n - 5293) * 1000
        )
        if outline.contains(Point(*project(x, y, z))):
            yield node.id, kind, float(x), float(y), round(float(z), 3)


def streets():
    with gzip.open(ROOT / "data/osm/region.json.gz") as source:
        region = [(tags, rings[0]) for tags, rings in json.load(source)]
    town = [(tags, pts) for tags, pts, _ in json.loads(OSM.read_text())]
    paths, obstacles, traffic = [], [], []
    for tags, points in region + town:
        if len(points) < 2:
            continue
        if (kind := tags.get("highway")) in ROAD:
            line = LineString(points)
            if line.length:
                paths.append(line)
                strip = line.buffer(ROAD[kind] / 2 + 0.1)
                obstacles.append(strip)
                if kind in {"primary", "secondary", "tertiary", "motorway", "trunk"}:
                    traffic.append(strip)
        elif "railway" in tags or "waterway" in tags:
            strip = LineString(points).buffer(3)
            obstacles.append(strip)
            if "railway" in tags:
                traffic.append(strip)
        elif len(points) > 2 and tags.get("natural") == "water":
            obstacles.append(Polygon(points))
    for path in sorted((ROOT / "data/road-reservations").glob("*.npz")):
        with np.load(path) as data:
            for xy, r in zip(data["xy"], data["radius"], strict=True):
                strip = LineString(xy).buffer(r + 0.15)
                obstacles.append(strip)
                traffic.append(strip)
    return STRtree(paths), STRtree(obstacles), STRtree(traffic)


def active_scenes():
    """Keep the entire painted silhouette clear of authored scenes and walkers."""
    data = ROOT / "src/data"
    areas = [
        box(*(scene.get("sceneryBounds") or scene["bounds"]))
        for scene in json.loads((data / "encounters.json").read_text())
    ]
    for scene in json.loads((data / "neighbourhood.json").read_text()):
        areas.extend(box(*bounds) for bounds in scene["bounds"])
    for site in json.loads((data / "shopping.json").read_text()).values():
        areas.append(box(*site["bounds"]))
    # Standalone venues like the park stage and cycling school also paint
    # above the terrain. Their artwork lives beside the other scene indices.
    for path in [*data.glob("*.json"), *(data / "venues").glob("*.json")]:
        scene = json.loads(path.read_text())
        decor = scene.get("decor") if isinstance(scene, dict) else None
        if decor:
            x, y = decor["left"], decor["top"]
            areas.append(box(x, y, x + decor["width"], y + decor["height"]))
    scale = json.loads((data / "walks.json").read_text())["positionScale"]
    poses = read_poses(ROOT / "public/map/walkers.bin")
    for u, v in np.unique(poses[:, :2], axis=0) / scale:
        areas.append(box(u - 2, v - 5.8, u + 2, v + 0.5))
    return STRtree(areas)


def silhouettes(kind, x, y, z, angle):
    """Map all visible points back to the local ground plane along the view ray."""
    model = street_models.furniture(kind, math.radians(angle))
    vertices = np.vstack([v for v, _, _ in model.faces])
    vertices[:, 2] = np.maximum(0, vertices[:, 2])
    east, north, up = vertices.T
    along = up * D / C
    swept = MultiPoint(np.column_stack([x + east + B * along, y + north + A * along]))
    screen = np.column_stack(project(x + east, y + north, z + up))
    return swept.convex_hull, MultiPoint(screen).convex_hull


def bearing(point, path):
    """Run seats along the path and turn the open side toward the path."""
    at = path.project(point)
    a = path.interpolate(max(0, at - 2))
    b = path.interpolate(at + 2)
    dx, dy = b.x - a.x, b.y - a.y
    if dx * (point.y - a.y) < dy * (point.x - a.x):
        dx, dy = -dx, -dy
    return round(math.degrees(math.atan2(dy, dx)), 1)


def base(kind, x, y, angle):
    if kind in {"seat", "bench", "metal-bench", "picnic"}:
        w, d = 0.96, 0.85 if kind == "picnic" else 0.32
    elif kind in {"board", "map"}:
        w, d = 0.78, 0.17
    elif kind in {"cross", "waste_basket", "post_box"}:
        w, d = 0.29, 0.27
    else:
        w, d = 0.13, 0.13
    return translate(rotate(box(-w, -d, w, d), angle, origin=(0, 0)), x, y)


def select(nodes):
    paths, obstacles, traffic = streets()
    activity = active_scenes()
    tiles = cells()
    terrain = Terrain(tiles)
    for e, n in tiles:
        terrain.add(e, n)
    _, roofs, _ = building_footprints()
    people = STRtree([Point(x, y) for x, y in garden_actors()])
    occupied = [Point(x, y).buffer(2) for x, y, _ in FURNITURE]
    for node, kind, x, y, z in sorted(nodes):
        if node in HIDDEN:
            continue
        point = Point(x, y)
        path = paths.geometries[paths.nearest(point)]
        angle = bearing(point, path)
        if kind == "stop":
            angle += 90
        if kind in {"stop", "guidepost", "map", "board", "cross"}:
            # The extract positions signs but has no board headings. Give
            # edge-on panels at most a quarter of a right angle of turn.
            side = (angle + math.degrees(AZIMUTH)) % 180 - 90
            if abs(side) < 22.5:
                angle += math.copysign(22.5, side) - side
        body = base(kind, x, y, angle)
        if obstacles.query(body, predicate="intersects").size:
            continue
        if roofs.query(body.buffer(0.35), predicate="intersects").size:
            continue
        if any(body.intersects(other) for other in occupied):
            continue
        # The two ground samplers can differ by several pixels on a slope.
        # Protect the full vertical interval, including the town blend.
        coarse = terrain.at(x, y)
        if not np.isfinite(coarse):
            continue
        u, bottom = project(x, y, min(coarse, z))
        _, top = project(x, y, max(coarse, z))
        if people.query(box(u - 8, top - 16, u + 8, bottom + 8)).size:
            continue
        swept, visual = silhouettes(kind, x, y, min(coarse, z), angle)
        if traffic.query(swept, predicate="intersects").size:
            continue
        extent = visual.union(translate(visual, yoff=top - bottom)).convex_hull
        if activity.query(extent.buffer(1), predicate="intersects").size:
            continue
        occupied.append(body.buffer(0.25))
        yield [node, kind, x, y, round(angle, 1)]


if __name__ == "__main__":
    records = list(select(candidates()))
    print(Counter(r[1] for r in records))
    OUTPUT.write_text(
        "[\n" + ",\n".join("  " + json.dumps(r) for r in records) + "\n]\n"
    )
