"""Extract the state's 2024 traffic stations relevant to the atlas road network."""

import csv
import hashlib
import io
import json
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from shapely import Point, Polygon
from sources import CACHE, ORIGIN, ROOT, TRANSFORM

STATIONS = "https://mobidata-bw.de/vm/Karte_Strassenverkehrszaehlung_BW/SVZ-Zaehlstellen_2026-06-26_augmented_SVZ2024.csv"
RESULTS = "https://mobidata-bw.de/vm/Endergebnisse_Strassenverkehrszaehlung_BW/Ergebnisse_2024_Excel.zip"
OUTPUT = ROOT / "data/traffic-counts.json"


def download(url, digest):
    cached = CACHE / url.rsplit("/", 1)[-1]
    if cached.is_file():
        content = cached.read_bytes()
        if hashlib.sha256(content).hexdigest() == digest:
            return content
    with urllib.request.urlopen(url, timeout=60) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f"Unexpected traffic census edition: {url}")
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CACHE, delete=False) as pending:
        pending.write(content)
    Path(pending.name).replace(cached)
    return content


def extract():
    network = json.loads((ROOT / "data/classified-roads.json").read_text())
    outline = Polygon(network["outline"])
    sections = {(s["ref"], *sorted(s["nodes"])) for s in network["sections"]}
    points = {}
    raw = download(
        STATIONS, "1cc5c1d0fb0fabd0033257cbf7da9021cfca6c20be544be21281d90662b25a22"
    )
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        if row["gpsx1"] and row["gpsy1"]:
            x, y = TRANSFORM.transform(float(row["gpsx1"]), float(row["gpsy1"]))
            points[row["svznr"]] = [round(x - ORIGIN[0], 1), round(y - ORIGIN[1], 1)]
    stations = []
    archive = download(
        RESULTS, "fc4467e8ff335eb27aa49c89c0244841249534176c1e5bd5cedbe1d6cb7039f9"
    )
    with zipfile.ZipFile(io.BytesIO(archive)) as files:
        for name in sorted(files.namelist()):
            if not name.endswith(".csv"):
                continue
            rows = csv.DictReader(
                io.StringIO(files.read(name).decode("utf-8-sig")), delimiter=";"
            )
            for row in rows:
                station = row["TKZST"]
                # SVZ uses O for the main node (the SIB geometry omits that suffix).
                nodes = [row[k].removesuffix("O") for k in ("VonNK", "NachNK")]
                point = points.get(station)
                ref = row["Str"]
                if not point or not (
                    (ref, *sorted(nodes)) in sections or outline.covers(Point(point))
                ):
                    continue
                stations.append(
                    {
                        "station": station,
                        "ref": ref,
                        "nodes": nodes,
                        "point": point,
                        "daily": int(row["DTV2024"]),
                        "heavy": int(row["DTVSV"]),
                    }
                )
    OUTPUT.write_text(json.dumps({"year": 2024, "stations": stations}, indent=2) + "\n")


if __name__ == "__main__":
    extract()
