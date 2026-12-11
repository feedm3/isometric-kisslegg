"""Extract ATKIS reed beds in local metres for offline use by atlas painters."""

import argparse
import hashlib
import json
import math
import xml.etree.ElementTree as ET

import numpy as np
import requests
from footprint import OUTLINE
from region_sources import inverse
from shapely import (
    Polygon,
    coverage_is_valid,
    coverage_simplify,
    get_parts,
    set_precision,
)
from sources import ORIGIN, ROOT

SURVEY = ROOT / "data/reed-survey.json"
SERVICE = "https://owsproxy.lgl-bw.de/owsproxy/wfs/WFS_LGL-BW_ATKIS_Basis-DLM"
REED_CLASS = "Röhricht, Schilf"


def reed_beds() -> list[Polygon]:
    """Use only the committed extract. One source feature may have several parts."""
    data = json.loads(SURVEY.read_text())
    return [Polygon(b["rings"][0], b["rings"][1:]) for b in data["beds"]]


def source_polygons(collection):
    members = collection.findall("{*}member")
    if collection.get("numberMatched") != str(len(members)):
        raise ValueError("Incomplete ATKIS vegetation survey")
    polygons = {}
    for member in members:
        feature = member[0]
        if feature.findtext("{*}klasse") != REED_CLASS:
            continue
        key = feature.findtext("{*}id")
        shape = feature.find("{*}geom/{*}Polygon")
        if (
            not key
            or key in polygons
            or shape is None
            or not shape.get("srsName", "").endswith("#25832")
            or shape.get("srsDimension") != "2"
        ):
            raise ValueError(f"Unexpected ATKIS reed geometry for {key}")
        rings = [
            np.fromstring(ring.findtext(".//{*}posList"), sep=" ").reshape(-1, 2)
            for ring in shape
        ]
        polygon = Polygon(rings[0], rings[1:])
        if not polygon.is_valid:
            raise ValueError(f"Invalid ATKIS reed polygon {key}")
        polygons[key] = polygon
    if not polygons:
        raise ValueError("No ATKIS reed beds in the survey area")
    return polygons


def clipped_beds(polygons, outline):
    ids, parts = [], []
    for key, polygon in sorted(polygons.items()):
        for part in get_parts(polygon.intersection(outline)):
            if part.geom_type == "Polygon" and not part.is_empty:
                ids.append(key)
                parts.append(set_precision(part, 0.1))
    # Simplify shared edges together. Independent simplification creates
    # overlapping strips between adjacent sections on the Obersee.
    if not parts or not coverage_is_valid(parts):
        raise ValueError("Expected a non-overlapping reed cover")
    beds = []
    for key, part in zip(ids, coverage_simplify(parts, 1.5), strict=True):
        rings = [
            (np.asarray(r.coords) - ORIGIN[:2]).round(1).tolist()
            for r in (part.exterior, *part.interiors)
        ]
        beds.append({"id": key, "rings": rings})
    return beds


def extract(record=False):
    # Allow for local elevation in the inverse projection at the cloud fringe.
    outline = Polygon([inverse(x, y, 0) + ORIGIN[:2] for x, y in OUTLINE]).buffer(100)
    w, s, e, n = outline.bounds
    bbox = f"{math.floor(w)},{math.floor(s)},{math.ceil(e)},{math.ceil(n)}"
    url = (
        f"{SERVICE}?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature"
        f"&TYPENAMES=nora:v_vegetationsflaeche&SRSNAME=EPSG:25832&BBOX={bbox},EPSG:25832"
    )
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    collection = ET.fromstring(response.content)
    polygons = source_polygons(collection)
    # The WFS generates a new timestamp and random GML IDs on every request.
    # Pin only the official object IDs and their unmodified survey geometry.
    digest = hashlib.sha256()
    for key, polygon in sorted(polygons.items()):
        digest.update(key.encode())
        digest.update(polygon.wkb)
    if record:
        accessed = collection.attrib["timeStamp"][:10]
    else:
        previous = json.loads(SURVEY.read_text())
        if previous["sourceSHA256"] != digest.hexdigest():
            raise ValueError("ATKIS reeds changed. Review before running --record.")
        accessed = previous["accessed"]
    result = {
        "source": url,
        "accessed": accessed,
        "sourceSHA256": digest.hexdigest(),
        "class": REED_CLASS,
        "credit": f"Datenquelle: LGL-BW ({accessed[:4]}), www.lgl-bw.de, dl-de/by-2-0 (verändert)",
        "originEPSG25832": ORIGIN[:2].tolist(),
        "beds": clipped_beds(polygons, outline),
    }
    SURVEY.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    print(
        len(result["beds"]), "reed bed polygons from", len(polygons), "ATKIS features"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", action="store_true", help="Pin a new ATKIS edition")
    extract(parser.parse_args().record)
