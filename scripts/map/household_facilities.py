"""Extract public and commercial contexts omitted from the scenery-only OSM extract."""

import gzip
import hashlib
import json
from functools import cache

import numpy as np
import osmium
from footprint import OUTLINE
from region_sources import inverse
from shapely import Point, Polygon
from sources import CACHE, ORIGIN, ROOT, TRANSFORM

OUTPUT = ROOT / "data/osm/household-facilities.json.gz"


def site_use(tags):
    for tag in ("amenity", "shop", "healthcare", "office", "craft", "tourism", "club"):
        value = tags.get(tag)
        if value and value not in {
            "no",
            "bench",
            "waste_basket",
            "recycling",
            "parking_space",
            "sacred_object",
            "information",
            "artwork",
            "picnic_site",
            "vending_machine",
            "bbq",
            "picnic_table",
            "loading_dock",
            "drinking_water",
            "waste_disposal",
            "bicycle_parking",
            "hunting_stand",
            "charging_station",
            "telephone",
            "letter_box",
            "post_box",
            "grit_bin",
            "clock",
            "waste_transfer_station",
            "parcel_locker",
            "bicycle_repair_station",
        }:
            return f"{tag}={value}"
    building = tags.get("building")
    if building in {
        "civic",
        "public",
        "commercial",
        "office",
        "retail",
        "industrial",
        "school",
        "kindergarten",
        "hospital",
        "train_station",
        "church",
        "chapel",
        "sports_hall",
        "fire_station",
        "supermarket",
        "hotel",
    }:
        return f"building={building}"
    if tags.get("public_transport") in {"station", "platform"} or tags.get(
        "railway"
    ) in {"station", "platform"}:
        return "transport"
    return None


@cache
def facilities():
    return json.loads(gzip.decompress(OUTPUT.read_bytes()))


def main():
    pbf = CACHE / "tuebingen.osm.pbf"
    with pbf.open("rb") as stream:
        if (
            hashlib.file_digest(stream, "sha256").hexdigest()
            != (ROOT / "data/osm/source.sha256").read_text().split()[0]
        ):
            raise ValueError(
                "Missing or mismatched regional OSM edition; see region_osm.py"
            )
    extent = Polygon([inverse(u, v, 0) for u, v in OUTLINE]).buffer(300)
    west, south, east, north = TRANSFORM.transform_bounds(
        *np.add(extent.bounds, np.tile(ORIGIN[:2], 2)), direction="INVERSE"
    )

    def ring(nodes):
        lon, lat = zip(*[(n.lon, n.lat) for n in nodes])
        if max(lon) < west or min(lon) > east or max(lat) < south or min(lat) > north:
            return None
        return (
            (np.column_stack(TRANSFORM.transform(lon, lat)) - ORIGIN[:2])
            .round(1)
            .tolist()
        )

    records = []
    keys = osmium.filter.KeyFilter(
        "amenity",
        "shop",
        "craft",
        "office",
        "club",
        "tourism",
        "building",
        "railway",
        "public_transport",
        "healthcare",
    )
    for obj in (
        osmium.FileProcessor(str(pbf)).with_locations().with_areas().with_filter(keys)
    ):
        if obj.is_node():
            if not (west <= obj.lon <= east and south <= obj.lat <= north):
                continue
            use = site_use(obj.tags)
            if use:
                xy = (
                    (np.array(TRANSFORM.transform(obj.lon, obj.lat)) - ORIGIN[:2])
                    .round(1)
                    .tolist()
                )
                if extent.covers(Point(xy)):
                    records.append([use, xy])
        elif obj.is_area():
            use = site_use(obj.tags)
            if not use:
                continue
            for outer in obj.outer_rings():
                shell = ring(outer)
                if shell and extent.intersects(Polygon(shell).buffer(0)):
                    holes = [ring(inner) for inner in obj.inner_rings(outer)]
                    records.append([use, [shell, *[h for h in holes if h]]])
    OUTPUT.write_bytes(
        gzip.compress(json.dumps(records, separators=(",", ":")).encode(), mtime=0)
    )
    print(f"Extracted {len(records)} mapped non-household uses")


if __name__ == "__main__":
    main()
