"""Find new ALKIS footprints without replacing existing surveyed roofs."""

import argparse
import hashlib
import json
import shutil
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import shapefile
from building_supplement import building_survey_digest
from raster import project
from region_sources import BOUNDS, cells, filepath, prepare
from shapely import STRtree
from shapely.geometry import Polygon, shape
from shapely.geometry.polygon import orient
from sources import CACHE, ORIGIN, ROOT

URL = "https://opengeodata.lgl-bw.de/data/hu/hu_bw.zip"
SHA256 = "1018b7486008d886ae849f96a9f42708c99fddbcc098381505b96e64bffe2ae3"
LAST_MODIFIED = "Mon, 12 Oct 2026 11:35:01 GMT"
OUTPUT = ROOT / "data/building-supplement.json"


def reference(tiles):
    ids, footprints = set(), []
    for e, n in tiles:
        with zipfile.ZipFile(filepath("buildings", e, n)) as source:
            for name in sorted(source.namelist()):
                if not name.endswith(".gml"):
                    continue
                with source.open(name) as gml:
                    for _, node in ET.iterparse(gml, events=("end",)):
                        if not node.tag.endswith("}Building"):
                            continue
                        for ident in node.findall(".//{*}externalObject/{*}name"):
                            ids.add(ident.text)
                        for surface in node.iterfind(".//{*}GroundSurface//{*}Polygon"):
                            rings = [
                                np.fromstring(r.text, sep=" ").reshape(-1, 3)[:, :2]
                                for r in surface.iterfind(".//{*}posList")
                            ]
                            if rings and len(rings[0]) >= 4:
                                footprints.append(Polygon(rings[0], rings[1:]))
                        node.clear()
    if not footprints:
        raise ValueError("Missing LoD2 reference geometry")
    return ids, STRtree(footprints)


def qualifies(ident, polygon, known_ids, reference_index):
    # A renamed, split or shifted survey object must not gain a second roof.
    return (
        ident not in known_ids
        and polygon.is_valid
        and polygon.area >= 12
        and not reference_index.query(polygon, predicate="dwithin", distance=1.5).size
    )


def check_upstream():
    request = urllib.request.Request(URL, headers={"If-Modified-Since": LAST_MODIFIED})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            unchanged = hashlib.file_digest(response, "sha256").hexdigest() == SHA256
    except urllib.error.HTTPError as error:
        if error.code != 304:
            raise
        unchanged = True
    if not unchanged:
        raise SystemExit(
            "A new ALKIS archive is available. Review its edition and footprint differences."
        )
    print("The pinned ALKIS edition is current at the provider.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-upstream",
        action="store_true",
        help="Check for a newer cadastral archive without changing the map",
    )
    if parser.parse_args().check_upstream:
        check_upstream()
        return
    prepare()
    tiles = set(cells())
    known, index = reference(sorted(tiles))
    path = CACHE / "hu_bw.zip"
    if not path.exists():
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(URL, part)
        if hashlib.file_digest(part.open("rb"), "sha256").hexdigest() != SHA256:
            raise ValueError("Review the new ALKIS edition before updating its digest")
        part.replace(path)
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA256:
            raise ValueError("Unexpected ALKIS edition")
    with zipfile.ZipFile(path) as archive:
        for ext in ("dbf", "shp", "shx"):
            with (
                archive.open(f"Gebaeude-BW.{ext}") as src,
                (CACHE / f"hu.{ext}").open("wb") as out,
            ):
                shutil.copyfileobj(src, out)
    lo, hi = np.min(list(tiles), axis=0), np.max(list(tiles), axis=0) + 2
    bbox = (*map(float, lo * 1000), *map(float, hi * 1000))
    extras = []
    with shapefile.Reader(CACHE / "hu.shp") as reader:
        for obj in reader.iterShapeRecords(bbox=bbox):
            ident, function = obj.record["OI"], obj.record["GFK"]
            if ident in known or not function.startswith("31001_"):
                continue
            geom = shape(obj.shape.__geo_interface__)
            polygons = list(geom.geoms) if geom.geom_type == "MultiPolygon" else [geom]
            for part, polygon in enumerate(polygons):
                if not qualifies(ident, polygon, known, index):
                    continue
                center = polygon.representative_point()
                tile = (
                    int((center.x / 1000 - 1) // 2 * 2 + 1),
                    int(center.y / 2000) * 2,
                )
                if tile not in tiles:
                    continue
                # Survey tiles also contain settlements beyond the illustrated rectangle.
                xy = np.array(polygon.exterior.coords) - ORIGIN[:2]
                px, low_y = project(*xy.T, -70)
                _, high_y = project(*xy.T, 150)
                if (
                    px.max() < BOUNDS[0]
                    or px.min() > BOUNDS[2]
                    or low_y.max() < BOUNDS[1]
                    or high_y.min() > BOUNDS[3]
                ):
                    continue
                polygon = orient(polygon, sign=1)
                rings = [
                    np.round(np.array(r.coords)[:-1, :2] - ORIGIN[:2], 2).tolist()
                    for r in (polygon.exterior, *polygon.interiors)
                ]
                extras.append(
                    {
                        "id": f"{ident}/{part}",
                        "tile": tile,
                        "rings": rings,
                        "anchor": [
                            round(center.x - ORIGIN[0], 2),
                            round(center.y - ORIGIN[1], 2),
                        ],
                        "height": 3
                        if function == "31001_2463" or polygon.area < 30
                        else 6,
                    }
                )
    data = {
        "source": URL,
        "edition": "2026-10",
        "sha256": SHA256,
        "lod2Digest": building_survey_digest(),
        "footprints": sorted(extras, key=lambda row: row["id"]),
    }
    OUTPUT.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(f"{len(known)} referenced objects, {len(extras)} supplementary footprints")


if __name__ == "__main__":
    main()
