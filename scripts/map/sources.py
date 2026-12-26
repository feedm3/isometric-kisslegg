"""Read the pinned BW survey and prepare the small, redistributable OSM extract."""

import hashlib
import io
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer
from roads import ROAD_TAGS

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache/sources"
OSM = ROOT / "data/osm/centre.json"
TRANSFORM = Transformer.from_crs(4326, 25832, always_xy=True)
ORIGIN = np.array([566000, 5293000, 640])
SOURCES = {
    "buildings": (
        "lod2/LoD2",
        "d31619f7aa851ec67a104ec54086fc8e74b63490e7acac75413a271b917db5b2",
    ),
    "terrain": (
        "dgm/dgm1",
        "ce9e021e2ddba09b46a1c42489d067adeb01308ae19c8fdbc6fad2e6f19536f4",
    ),
    "canopy": (
        "ndom1/ndom1",
        "538d32b93d2fe5e718722ffc2a9d0b5556d80c9674c45122817c5cb4d4862b3e",
    ),
}


def archive(name):
    prefix, fingerprint = SOURCES[name]
    path = CACHE / f"{name}.zip"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        url = f"https://opengeodata.lgl-bw.de/data/{prefix}_32_565_5292_2_bw.zip"
        data = urllib.request.urlopen(url, timeout=90).read()
        if hashlib.sha256(data).hexdigest() != fingerprint:
            raise ValueError(
                f"{name} survey changed upstream. Review the new release before updating its checksum."
            )
        path.write_bytes(data)
    if hashlib.file_digest(path.open("rb"), "sha256").hexdigest() != fingerprint:
        raise ValueError(f"Unexpected checksum for {path}")
    return zipfile.ZipFile(path)


def terrain_grid(source, e, n):
    height = np.full((2000, 2000), np.nan, dtype=np.float32)
    for name in source.namelist():
        if not name.endswith(".xyz"):
            continue
        with source.open(name) as text:
            xyz = np.loadtxt(text, dtype=np.float64)
        i = (xyz[:, 0] - e * 1000).astype(int)
        j = (xyz[:, 1] - n * 1000).astype(int)
        height[j, i] = xyz[:, 2] - ORIGIN[2]
    return height


def canopy_grid(source, e, n):
    canopy = np.zeros((2000, 2000), np.float32)
    for name in source.namelist():
        if not name.endswith(".tif"):
            continue
        ex, ny = map(int, re.search(r"_32_(\d+)_(\d+)_1_bw.tif", name).groups())
        i, j = (ex - e) * 1000, (ny - n) * 1000
        with Image.open(io.BytesIO(source.read(name))) as data:
            canopy[j : j + 1000, i : i + 1000] = np.asarray(data)[::-1]
    return canopy


def rasters():
    with archive("terrain") as source:
        height = terrain_grid(source, 565, 5292)
    if not np.isfinite(height).all():
        raise ValueError("Incomplete town terrain grid")
    with archive("canopy") as source:
        canopy = canopy_grid(source, 565, 5292)
    return height, canopy


def cemetery_paths():
    """Main paths visible in the LGL DOP20 at St. Anna, in local metres."""
    return [
        np.asarray(path) - ORIGIN[:2]
        for path in json.loads((ROOT / "data/cemetery-paths.json").read_text())
    ]


def prepare_osm():
    url = "https://api.openstreetmap.org/api/0.6/map?bbox=9.863,47.777,9.898,47.798"
    CACHE.mkdir(parents=True, exist_ok=True)
    file = CACHE / "osm.xml"
    if not file.exists():
        file.write_bytes(urllib.request.urlopen(url, timeout=90).read())
    root = ET.parse(file).getroot()
    walking_ways = {
        str(route["way"])
        for route in json.loads((ROOT / "data/walks.json").read_text())
    }
    walking_stops = set()
    rail_stops = set()
    nodes = {}
    for node in root.findall("node"):
        x, y = TRANSFORM.transform(float(node.get("lon")), float(node.get("lat")))
        node_tags = {t.get("k"): t.get("v") for t in node.findall("tag")}
        if node_tags.get("railway") == "stop" and node_tags.get("train") == "yes":
            rail_stops.add(node.get("id"))
        if (
            "barrier" in node_tags
            or node_tags.get("highway") == "crossing"
            or node_tags.get("railway") in {"crossing", "level_crossing"}
            or node_tags.get("foot", node_tags.get("access", "yes"))
            in {"no", "private"}
        ):
            walking_stops.add(node.get("id"))
        nodes[node.get("id")] = [round(x - ORIGIN[0], 1), round(y - ORIGIN[1], 1)]
    ways = {
        w.get("id"): [n.get("ref") for n in w.findall("nd")]
        for w in root.findall("way")
    }
    keys = {
        "highway",
        "waterway",
        "natural",
        "landuse",
        "leisure",
        "railway",
        "amenity",
        "surface",
        "oneway",
        "access",
        "motor_vehicle",
        "area",
        "bridge",
    } | ROAD_TAGS
    result = []

    def add(tags, rings, role="outer", way_id=None):
        if not (tags.keys() & keys) or not rings or any(i not in nodes for i in rings):
            return
        attrs = {k: v for k, v in tags.items() if k in keys}
        if attrs.get("highway") in {"track", "path", "footway", "cycleway"} and "tracktype" in tags:
            attrs["tracktype"] = tags["tracktype"]
        if "highway" in attrs and "name" in tags:
            attrs["name"] = tags["name"]
        if way_id in walking_ways:
            for key in ("access:conditional", "foot:conditional", "indoor", "tunnel"):
                if key in tags:
                    attrs[key] = tags[key]
            stops = [
                [index, int(node)]
                for index, node in enumerate(rings)
                if node in walking_stops
            ]
            if stops:
                attrs["walk_stops"] = stops
        if way_id and attrs.get("railway") in {"rail", "platform"}:
            attrs["osm_id"] = int(way_id)
            stops = [
                [index, int(node)]
                for index, node in enumerate(rings)
                if node in rail_stops
            ]
            if stops:
                attrs["rail_stops"] = stops
        if way_id and (attrs.get("ref") == "K 8043" or way_id in walking_ways):
            attrs["osm_id"] = int(way_id)
        result.append([attrs, [nodes[i] for i in rings], role])

    def tags(el):
        return {t.get("k"): t.get("v") for t in el.findall("tag")}

    for w in root.findall("way"):
        add(tags(w), ways[w.get("id")], way_id=w.get("id"))
    for rel in root.findall("relation"):
        t = tags(rel)
        if t.get("type") != "multipolygon" or not (t.keys() & keys):
            continue
        for role in ["outer", "inner"]:
            pieces = [
                ways[m.get("ref")][:]
                for m in rel.findall("member")
                if m.get("type") == "way"
                and m.get("role") == role
                and m.get("ref") in ways
            ]
            while pieces:
                chain = pieces.pop()
                while chain[0] != chain[-1]:
                    for i, p in enumerate(pieces):
                        if chain[-1] in (p[0], p[-1]):
                            chain.extend((p if chain[-1] == p[0] else p[::-1])[1:])
                            pieces.pop(i)
                            break
                        if chain[0] in (p[0], p[-1]):
                            chain = (p if chain[0] == p[-1] else p[::-1])[:-1] + chain
                            pieces.pop(i)
                            break
                    else:
                        break
                if chain[0] == chain[-1]:
                    add(t, chain, role)
    OSM.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    prepare_osm()
