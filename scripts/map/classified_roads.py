"""Clip the official BW classified road network to the atlas, in local metres."""

import hashlib
import json
import urllib.request
import zipfile

import numpy as np
from region_sources import BOUNDS, inverse
from shapely import MultiPoint, get_parts
from shapely.geometry import LineString
from sources import CACHE, ORIGIN, ROOT

URL = "https://mobidata-bw.de/vm/Strassennetz_Netzknoten_BW/Netzdaten_260101.zip"
DIGEST = "13dc985384c1af4786ca606bf1110d91bd580cf6941f401e3c2984b5fb831ce7"
SOURCE = "https://mobidata-bw.de/dataset/strassennetz-netzknoten-baden-wuerttemberg"


def extract():
    archive = CACHE / "Netzdaten_260101.zip"
    CACHE.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        urllib.request.urlretrieve(URL, archive)
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError("Unexpected SIB-BW road network edition")
    with zipfile.ZipFile(archive) as z:
        network = json.loads(z.read("Netz_BLK_2025_Mobi.json"))
    if network["crs"]["properties"]["name"] != "EPSG:25832":
        raise ValueError("Expected official BW road coordinates in EPSG:25832")
    # Allow for local elevation extremes and a short corridor outside the tile seam.
    outline = MultiPoint(
        [
            inverse(x, y, z)
            for x in BOUNDS[::2]
            for y in BOUNDS[1::2]
            for z in (-70, 150)
        ]
    ).convex_hull.buffer(32, join_style="mitre")
    sections = []
    for feature in network["features"]:
        geometry = feature["geometry"]
        props = feature["properties"]
        if geometry["type"] != "LineString" or props["KLASSE"] not in ("B", "L", "K"):
            continue
        coords = np.array(geometry["coordinates"])[:, :2] - ORIGIN[:2]
        route = LineString(coords)
        for part in get_parts(outline.intersection(route)):
            if part.geom_type != "LineString" or part.length < 1:
                continue
            sections.append(
                {
                    "ref": props["STRASSENBE"].strip(),
                    "nodes": [props["VNK"], props["NNK"]],
                    "points": np.array(part.simplify(1).coords).round(1).tolist(),
                }
            )
    if not sections:
        raise ValueError("SIB-BW network misses the atlas footprint")
    result = {
        "source": SOURCE,
        "edition": "2026-01-01",
        "credit": "Straßendaten: Straßeninformationsbank Baden-Württemberg",
        "license": "dl-de/by-2-0",
        "archiveSHA256": DIGEST,
        "outline": np.array(outline.exterior.coords).round(1).tolist(),
        "sections": sections,
    }
    (ROOT / "data/classified-roads.json").write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    print(
        len(sections), "sections on", sorted({section["ref"] for section in sections})
    )


if __name__ == "__main__":
    extract()
