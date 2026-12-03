"""Prepare the pinned HeiGIT tree crowns for all 2 km atlas survey tiles."""

import gzip
import hashlib
import json
import math
import shutil
import sqlite3
import struct
import tempfile
import urllib.request
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from sources import CACHE, ORIGIN, ROOT

OUTPUT = ROOT / "data/tree-inventory.json.gz"
SURVEY_LOCK = ROOT / "data/region-survey.json"
ARCHIVE = CACHE / "trees_bw.gpkg"
SOURCE = {
    "doi": "10.11588/DATA/MKZPUY",
    "version": "2.0",
    "file": "trees_bw.gpkg",
    "url": "https://heidata.uni-heidelberg.de/api/access/datafile/31156",
    "bytes": 4925419520,
    "md5": "b3f9c0feb81f532cc404b20f9ed0c9bd",
    "licence": "CC BY 4.0",
}
SCHEMA_VERSION = 1
CLASSES = (
    "Acer",
    "Aesculus",
    "Carpinus",
    "Coniferous",
    "Fagus",
    "Other Deciduous",
    "Platanus",
    "Prunus",
    "Quercus",
    "Tilia",
)

# Restrict the GeoPackage R-tree first, then assign by the unrounded centroid.
CLIP = """
SELECT t.fid, t.centroid_x, t.centroid_y, t.canopy_height_m,
       t.geom, t.class_id_det, t.class_name_det, t.confidence_det
FROM rtree_trees_geom AS r
CROSS JOIN trees AS t ON t.fid = r.id
WHERE r.maxx >= :west AND r.minx < :east
  AND r.maxy >= :south AND r.miny < :north
  AND t.centroid_x >= :west AND t.centroid_x < :east
  AND t.centroid_y >= :south AND t.centroid_y < :north
ORDER BY t.fid
"""


class TreeRecord(NamedTuple):
    fid: int
    x: float
    y: float
    height: float
    width: float
    length: float
    kind: str
    confidence: float


def verify_archive(path):
    if path.stat().st_size != SOURCE["bytes"]:
        raise ValueError(f"{path} has the wrong size for the pinned HeiGIT edition")
    with path.open("rb") as source:
        digest = hashlib.file_digest(
            source, lambda: hashlib.md5(usedforsecurity=False)
        ).hexdigest()
    if digest != SOURCE["md5"]:
        raise ValueError(f"{path} does not match the heiDATA checksum")


def prepare_archive():
    if ARCHIVE.exists():
        verify_archive(ARCHIVE)
        return ARCHIVE
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE, prefix="tree-source-") as directory:
        temporary = Path(directory) / ARCHIVE.name
        print(
            f"Downloading pinned HeiGIT GeoPackage ({SOURCE['bytes']:,} bytes)",
            flush=True,
        )
        with (
            urllib.request.urlopen(SOURCE["url"], timeout=90) as response,
            temporary.open("wb") as target,
        ):
            shutil.copyfileobj(response, target, length=1024 * 1024)
        verify_archive(temporary)
        temporary.replace(ARCHIVE)
    return ARCHIVE


def survey_tiles():
    return sorted(
        name.removesuffix("/canopy")
        for name in json.loads(SURVEY_LOCK.read_text())
        if name.endswith("/canopy")
    )


def crown_dimensions(geometry):
    # GeoPackageBinary XY envelope: min x, max x, min y, max y.
    # Read the original doubles because the R-tree rounds the bounds outwards.
    if len(geometry) < 40 or geometry[:2] != b"GP" or geometry[3] & 0b1110 != 0b0010:
        raise ValueError("A HeiGIT crown has no GeoPackage XY envelope")
    byte_order = "<" if geometry[3] & 1 else ">"
    west, east, south, north = struct.unpack_from(f"{byte_order}4d", geometry, 8)
    return east - west, north - south


def clip_trees(database, tile):
    east_km, north_km = map(int, tile.split("-"))
    west, south = east_km * 1000, north_km * 1000
    bounds = {"west": west, "east": west + 2000, "south": south, "north": south + 2000}
    origin_x, origin_y = map(int, ORIGIN[:2])
    trees = []
    rows = database.execute(CLIP, bounds)
    for fid, x, y, height, geometry, kind, name, confidence in rows:
        width, length = crown_dimensions(geometry)
        if not (
            0 <= kind < len(CLASSES)
            and name == CLASSES[kind]
            and math.isfinite(height)
            and math.isfinite(width)
            and width > 0
            and math.isfinite(length)
            and length > 0
            and 0 <= confidence <= 1
        ):
            raise ValueError(f"Unexpected data in HeiGIT crown {fid}")
        # Keep a sample that rounds up to the next tile in its original tile.
        trees.append(
            (
                fid,
                min(round(x - origin_x, 1), bounds["east"] - origin_x - 0.1),
                min(round(y - origin_y, 1), bounds["north"] - origin_y - 0.1),
                round(height, 1),
                round(width, 1),
                round(length, 1),
                kind,
                round(confidence, 3),
            )
        )
    return trees


def extract_inventory(database):
    layer = database.execute(
        "SELECT srs_id, geometry_type_name FROM gpkg_geometry_columns WHERE table_name = 'trees'"
    ).fetchone()
    if layer != (25832, "POLYGON"):
        raise ValueError("Expected the HeiGIT crown layer in EPSG:25832")
    tiles = {}
    for tile in survey_tiles():
        tiles[tile] = clip_trees(database, tile)
        print(f"{tile}: {len(tiles[tile]):,} crowns", flush=True)
    return {
        "schemaVersion": SCHEMA_VERSION,
        "source": SOURCE,
        "origin": list(map(int, ORIGIN[:2])),
        "classes": CLASSES,
        "tiles": tiles,
    }


def write_inventory(inventory):
    encoded = json.dumps(inventory, separators=(",", ":"), allow_nan=False).encode()
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent, prefix="tree-extract-") as directory:
        temporary = Path(directory) / OUTPUT.name
        temporary.write_bytes(gzip.compress(encoded, mtime=0))
        temporary.replace(OUTPUT)
    amount = sum(map(len, inventory["tiles"].values()))
    print(f"{amount:,} HeiGIT crowns in {OUTPUT.relative_to(ROOT)}")


@lru_cache(maxsize=1)
def read_inventory():
    with gzip.open(OUTPUT, "rt", encoding="utf-8") as packed:
        data = json.load(packed)
    if (
        data["schemaVersion"] != SCHEMA_VERSION
        or data["source"] != SOURCE
        or data["origin"] != list(map(int, ORIGIN[:2]))
        or sorted(data["tiles"]) != survey_tiles()
    ):
        raise ValueError("Refresh the HeiGIT extract for the current atlas survey")
    classes = data["classes"]
    return {
        tuple(map(int, tile.split("-"))): tuple(
            TreeRecord(fid, x, y, height, width, length, classes[kind], confidence)
            for fid, x, y, height, width, length, kind, confidence in rows
        )
        for tile, rows in data["tiles"].items()
    }


def main():
    archive = prepare_archive()
    uri = f"{archive.as_uri()}?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as database:
        inventory = extract_inventory(database)
    write_inventory(inventory)


if __name__ == "__main__":
    main()
