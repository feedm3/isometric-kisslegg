"""Extract regional road, rail, water and land polygons from the dated Geofabrik PBF."""

import gzip
import hashlib
import json
import urllib.request

import numpy as np
import osmium
from landscape import material
from region_sources import BOUNDS, inverse
from roads import ROAD, ROAD_TAGS
from sources import CACHE, ORIGIN, ROOT, TRANSFORM

OUTPUT = ROOT / "data/osm/region.json.gz"
PBF_URL = "https://download.geofabrik.de/europe/germany/baden-wuerttemberg/tuebingen-regbez/tuebingen-regbez-261130.osm.pbf"


def extract():
    pbf = CACHE / "tuebingen.osm.pbf"
    CACHE.mkdir(parents=True, exist_ok=True)
    if not pbf.exists():
        urllib.request.urlretrieve(PBF_URL, pbf)
    with pbf.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    lock = ROOT / "data/osm/source.sha256"
    if lock.exists() and digest != lock.read_text().split()[0]:
        raise ValueError("Unexpected Geofabrik snapshot")
    bounds = np.array(
        [
            inverse(x, y, z)
            for x in BOUNDS[::2]
            for y in BOUNDS[1::2]
            for z in (-70, 150)
        ]
    )
    low = bounds.min(axis=0) - 700
    high = bounds.max(axis=0) + 700
    west, south, east, north = TRANSFORM.transform_bounds(
        *(low + ORIGIN[:2]), *(high + ORIGIN[:2]), direction="INVERSE"
    )

    def coords(nodes):
        lon = [n.lon for n in nodes]
        lat = [n.lat for n in nodes]
        # Long ways and enclosing areas can enter the atlas far from their first node.
        if max(lon) < west or min(lon) > east or max(lat) < south or min(lat) > north:
            return None
        x, y = TRANSFORM.transform(lon, lat)
        p = np.column_stack([x, y]) - ORIGIN[:2]
        if (p.max(axis=0) < low).any() or (p.min(axis=0) > high).any():
            return None
        return p.round(1).tolist()

    settlements = []
    for node in osmium.FileProcessor(str(pbf), osmium.osm.NODE).with_filter(
        osmium.filter.KeyFilter("place")
    ):
        name = node.tags.get("name")
        kind = node.tags.get("place")
        if (
            name
            and kind
            in (
                "town",
                "village",
                "hamlet",
                "isolated_dwelling",
                "suburb",
                "neighbourhood",
            )
            and west <= node.lon <= east
            and south <= node.lat <= north
        ):
            settlements.append(
                {
                    "name": name,
                    "kind": kind,
                    "id": node.id,
                    "position": [node.lon, node.lat],
                }
            )
    (ROOT / "data/osm/settlements.json").write_text(
        json.dumps(settlements, ensure_ascii=False, indent=2) + "\n"
    )
    result = []
    filt = osmium.filter.EntityFilter(osmium.osm.WAY | osmium.osm.AREA)
    keys = osmium.filter.KeyFilter(
        "landuse", "leisure", "amenity", "highway", "waterway", "natural", "railway"
    )
    way_keys = sorted(
        ROAD_TAGS | {"highway", "waterway", "railway", "bridge", "oneway", "junction"}
    )
    for obj in (
        osmium.FileProcessor(str(pbf))
        .with_locations()
        .with_areas()
        .with_filter(filt)
        .with_filter(keys)
    ):
        if obj.is_way():
            tags = {key: obj.tags[key] for key in way_keys if key in obj.tags}
            if not (
                tags.get("highway") in ROAD
                or tags.get("waterway") in ("river", "stream", "ditch", "canal")
                or tags.get("railway") == "rail"
            ):
                continue
            if len(obj.nodes) < 2:
                continue
            pts = coords(obj.nodes)
            if pts:
                if "highway" in tags:
                    tags["osm_id"] = obj.id
                    if tags["highway"] in {"track", "path", "footway", "cycleway"}:
                        for key in ("surface", "tracktype"):
                            if key in obj.tags:
                                tags[key] = obj.tags[key]
                    if tags["highway"] in {
                        "primary",
                        "secondary",
                        "tertiary",
                        "trunk",
                        "motorway",
                    }:
                        for key in (
                            "maxspeed",
                            "maxspeed:forward",
                            "maxspeed:backward",
                        ):
                            if key in obj.tags:
                                tags[key] = obj.tags[key]
                    for tag in obj.tags:
                        if tag.k in {"name", "area", "ford"} or tag.k.split(":")[0] in {
                            "access",
                            "vehicle",
                            "motor_vehicle",
                            "motorcar",
                            "hgv",
                            "oneway",
                            "bridge",
                            "tunnel",
                            "maxheight",
                            "maxweight",
                            "maxwidth",
                            "maxlength",
                            "maxaxleload",
                        }:
                            tags[tag.k] = tag.v
                result.append([tags, [pts]])
        elif obj.is_area():
            tags = {
                k: obj.tags[k]
                for k in ("landuse", "leisure", "amenity", "natural")
                if k in obj.tags
            }
            if not material(tags):
                continue
            if tags.get("leisure") == "pitch":
                tags["osm_id"] = obj.orig_id()
                for key in ("surface", "sport"):
                    if key in obj.tags:
                        tags[key] = obj.tags[key]
            for outer in obj.outer_rings():
                ring = coords(outer)
                if ring:
                    holes = [coords(h) for h in obj.inner_rings(outer)]
                    result.append([tags, [ring, *[h for h in holes if h]]])
    OUTPUT.write_bytes(
        gzip.compress(json.dumps(result, separators=(",", ":")).encode(), mtime=0)
    )
    print(len(result), "features")


if __name__ == "__main__":
    extract()
