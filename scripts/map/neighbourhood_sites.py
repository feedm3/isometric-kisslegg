"""Find visible garden patches beside the surveyed homes on two residential streets."""

import gzip
import json
import math
import xml.etree.ElementTree as ET

import numpy as np
from raster import WIDTH, ground, project
from roads import ROAD
from shapely import LineString, Point, Polygon, STRtree, union_all
from sources import CACHE, ORIGIN, OSM, ROOT, archive

STREETS = ("Blumenstraße", "Gartenstraße")
RADIUS = 24  # Distance from a house centroid to the street centreline, in metres.


def garden_sites():
    roads = json.loads(OSM.read_text())
    streets = {
        name: union_all(
            [
                LineString(points)
                for tags, points, _ in roads
                if tags.get("name") == name
            ]
        )
        for name in STREETS
    }
    district = union_all(list(streets.values())).buffer(RADIUS)
    area = district.buffer(40)
    obstacles = []
    for tags, points, _ in roads:
        road = tags.get("highway")
        if road in ROAD or "railway" in tags or "waterway" in tags:
            geometry = LineString(points).buffer(ROAD.get(road, 6) / 2 + 1.1)
        elif tags.get("natural") == "water" or tags.get("amenity") in (
            "parking",
            "grave_yard",
        ):
            if len(points) < 3:
                continue
            geometry = Polygon(points).buffer(0)
        else:
            continue
        if area.intersects(geometry):
            obstacles.append(geometry)
    for _, rings in json.loads(
        gzip.decompress((ROOT / "data/hardstanding.json.gz").read_bytes())
    ):
        polygon = Polygon(rings[0], rings[1:])
        if area.intersects(polygon):
            obstacles.append(polygon)
    for footprint in json.loads((ROOT / "data/building-supplement.json").read_text())[
        "footprints"
    ]:
        rings = footprint["rings"]
        polygon = Polygon(rings[0], rings[1:])
        if area.intersects(polygon):
            obstacles.append(polygon)
    homes = {}
    with archive("buildings") as survey:
        for path in survey.namelist():
            if not path.endswith(".gml"):
                continue
            for _, element in ET.iterparse(survey.open(path)):
                if element.tag.rsplit("}", 1)[-1] != "Building":
                    continue
                rings = element.findall(".//{*}GroundSurface//{*}exterior//{*}posList")
                floors = []
                for item in rings:
                    xyz = np.fromstring(item.text, sep=" ").reshape(-1, 3)
                    floors.append(Polygon(xyz[:, :2] - ORIGIN[:2]).buffer(0))
                shape = union_all(floors)
                if not shape.is_empty and area.intersects(shape):
                    obstacles.append(shape)
                    if element.findtext(
                        "{*}function"
                    ) == "31001_1010" and district.covers(shape.centroid):
                        key = next(
                            value
                            for tag, value in element.attrib.items()
                            if tag.endswith("}id")
                        )
                        homes[key] = shape
                element.clear()
    height = np.load(CACHE / "town-height.npy", mmap_mode="r")
    depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    density = depth.shape[1] / WIDTH
    surroundings = STRtree(obstacles)
    choices = []
    for key, shape in sorted(homes.items()):
        centre = shape.centroid
        street = min(streets, key=lambda name: streets[name].distance(centre))
        best = None
        for radius in range(8, 21, 2):
            for heading in range(0, 360, 6):
                a = math.radians(heading)
                x, y = centre.x + radius * math.cos(a), centre.y + radius * math.sin(a)
                p = Point(x, y)
                if any(
                    other.distance(p) + 1 < shape.distance(p)
                    for other in homes.values()
                ):
                    continue
                clearance = p.distance(surroundings.geometries[surroundings.nearest(p)])
                if clearance < 1.65 or shape.distance(p) > 11:
                    continue
                z = ground(height, x, y)
                u, v = project(x, y, z)
                # Full illustrated footprint including the overhead string of flags.
                visible = depth[
                    math.floor((v - 16) * density) : math.ceil((v + 6) * density),
                    math.floor((u - 14) * density) : math.ceil((u + 14) * density),
                ]
                visible_fraction = np.mean(visible <= z + 0.6)
                if (
                    visible_fraction < 0.50
                    or depth[int(v * density), int(u * density)] > z + 0.45
                ):
                    continue
                core = depth[
                    math.floor((v - 6) * density) : math.ceil((v + 1) * density),
                    math.floor((u - 3) * density) : math.ceil((u + 3) * density),
                ]
                clear_core = np.mean(core < z + 0.6)
                score = (
                    7 * clear_core
                    + min(clearance, 6.5)
                    - 0.12 * shape.distance(p)
                    + 8 * visible_fraction
                )
                if best is None or score > best[0]:
                    best = (
                        score,
                        (round(x, 2), round(y, 2)),
                        (round(u, 2), round(float(v), 2)),
                    )
        choices.append(
            {
                "house": key,
                "street": street,
                "home": [round(centre.x, 2), round(centre.y, 2)],
                "garden": best[1] if best else None,
                "point": best[2] if best else None,
                "score": round(best[0], 3) if best else None,
            }
        )
    return choices


if __name__ == "__main__":
    for site in garden_sites():
        print(site)
