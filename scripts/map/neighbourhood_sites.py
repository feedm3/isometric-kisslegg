"""Find visible garden patches beside the surveyed homes on two residential streets."""

import json
import math
import xml.etree.ElementTree as ET

import numpy as np
from gartenstrasse import PASTURE
from household_ground import hardstanding, planted_ground
from neighbourhood_art import flower_roots
from raster import WIDTH, ground, project
from region_sources import inverse
from roads import ROAD
from shapely import LineString, Point, Polygon, STRtree, union_all
from shapely.ops import nearest_points
from sources import CACHE, ORIGIN, OSM, ROOT, archive

STREETS = ("Blumenstraße", "Gartenstraße")
RADIUS = 24  # Distance from a house centroid to the street centreline, in metres.


def flower_bed_side(garden):
    """Keep the anchor but turn the gardener towards the better-supported lawn."""

    def support(side):
        samples = np.array([inverse(x, y, 0) for x, y in flower_roots(side)])
        return planted_ground(garden + samples - inverse(0, 0, 0)).sum()

    return max((1, -1), key=support)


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
    obstacles = [PASTURE]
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
    paving = hardstanding()
    # Corner lots may front a different street from the two used to name the district.
    frontage = union_all(
        [
            LineString(points)
            for tags, points, _ in roads
            if tags.get("highway")
            in {"residential", "living_street", "tertiary", "secondary", "unclassified"}
            and area.intersects(LineString(points))
        ]
    )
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
        best = {}
        near_street = nearest_points(centre, frontage)[1]
        street_vector = np.array([near_street.x - centre.x, near_street.y - centre.y])
        street_vector /= max(1, np.linalg.norm(street_vector))
        samples = [
            (centre.x + r * math.cos(a), centre.y + r * math.sin(a))
            for r in range(8, 21, 2)
            for a in np.radians(range(0, 360, 6))
        ]
        for (x, y), planted in zip(samples, planted_ground(samples), strict=True):
            p = Point(x, y)
            hard = paving.geometries[paving.nearest(p)]
            paved = hard.covers(p.buffer(0.7))
            grass = planted and hard.distance(p) > 1
            street_distance = frontage.distance(p)
            direction = np.array([x - centre.x, y - centre.y])
            front = np.dot(direction / np.linalg.norm(direction), street_vector)
            settings = []
            if grass and front < 0.52 and street_distance >= 8:
                settings.append("garden")
            if grass and street_distance >= 7:
                settings.append("planting")
            if (paved or grass) and street_distance >= 7:
                settings.append("play")
            if paved and front > -0.5:
                settings.append("court")
            if not settings:
                continue
            if any(
                other.distance(p) + 1 < shape.distance(p) for other in homes.values()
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
            for setting in settings:
                fit = score
                if setting == "garden":
                    fit -= 2 * front
                elif setting in {"court", "play"}:
                    fit += front + int(paved)
                if setting not in best or fit > best[setting]["score"]:
                    best[setting] = {
                        "score": round(float(fit), 3),
                        "garden": (round(x, 2), round(y, 2)),
                        "point": (round(u, 2), round(float(v), 2)),
                    }
        choices.append(
            {
                "house": key,
                "street": street,
                "home": [round(centre.x, 2), round(centre.y, 2)],
                "sites": best,
            }
        )
    return choices


if __name__ == "__main__":
    for site in garden_sites():
        print(site)
