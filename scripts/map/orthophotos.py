"""Fetch the LGL DOP20 colour reference in kilometre cells, north up (EPSG:25832)."""

import argparse
import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from time import sleep

import requests
from footprint import OUTLINE
from PIL import Image
from region_sources import inverse
from shapely.geometry import Polygon, box
from sources import CACHE, ORIGIN, ROOT

SERVER = "https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C"
DIRECTORY = CACHE / "orthophotos"
LOCK = ROOT / "data/orthophoto-sources.json"
SIDE = 2000  # 0.5 m per sample


def coverage():
    # Allow for local elevation in the inverse camera projection and for objects
    # crossing the illustrated boundary.
    footprint = Polygon([inverse(x, y, 0) for x, y in OUTLINE]).buffer(300)
    west, south, east, north = footprint.bounds
    ex, ny = ORIGIN[:2] // 1000
    return sorted(
        (
            (int(ex + e), int(ny + n))
            for e in range(int(west // 1000), int(east // 1000) + 1)
            for n in range(int(south // 1000), int(north // 1000) + 1)
            if footprint.intersects(
                box(e * 1000, n * 1000, (e + 1) * 1000, (n + 1) * 1000)
            )
        ),
        key=lambda p: (p[0] - ex + 0.5) ** 2 + (p[1] - ny + 0.5) ** 2,
    )


def filepath(e, n, *, infrared=False):
    directory = CACHE / "orthophotos-cir" if infrared else DIRECTORY
    return directory / f"{e}-{n}.jpg"


def prepare(record=False, *, infrared=False):
    lock_path = ROOT / "data/orthophoto-cir-sources.json" if infrared else LOCK
    lock = {} if record else json.loads(lock_path.read_text())
    side = 1000 if infrared else SIDE
    server = SERVER + "IR" if infrared else SERVER
    layer = "IMAGES_DOP_20_CIR" if infrared else "IMAGES_DOP_20_RGB"
    filepath(0, 0, infrared=infrared).parent.mkdir(parents=True, exist_ok=True)

    def fetch(cell):
        e, n = cell
        path = filepath(e, n, infrared=infrared)
        if not record and path.name not in lock:
            raise ValueError(
                f"Unrecorded DOP20 cell {path.name}. Review the imagery, then run with --record."
            )
        if path.exists():
            data = path.read_bytes()
        else:
            params = {
                "SERVICE": "WMS",
                "REQUEST": "GetMap",
                "VERSION": "1.1.1",
                "LAYERS": layer,
                "STYLES": "",
                "SRS": "EPSG:25832",
                "BBOX": f"{e * 1000},{n * 1000},{(e + 1) * 1000},{(n + 1) * 1000}",
                "WIDTH": side,
                "HEIGHT": side,
                "FORMAT": "image/jpeg",
            }
            for attempt in range(3):
                try:
                    response = requests.get(server, params=params, timeout=60)
                    response.raise_for_status()
                    data = response.content
                    with Image.open(io.BytesIO(data)) as im:
                        if im.mode != "RGB" or im.size != (side, side):
                            raise ValueError(f"Unexpected DOP20 response for {cell}")
                        im.verify()
                    break
                except (requests.RequestException, OSError):
                    if attempt == 2:
                        raise
                    sleep(2**attempt)
        digest = hashlib.sha256(data).hexdigest()
        if not record and digest != lock[path.name]:
            raise ValueError(
                f"DOP20 edition changed for {path.name}. Review the imagery, then run with --record."
            )
        if not path.exists():
            temporary = path.with_suffix(".part")
            temporary.write_bytes(data)
            temporary.replace(path)
        return path.name, digest

    with ThreadPoolExecutor(max_workers=3) as pool:
        result = dict(pool.map(fetch, coverage()))
    if record:
        lock_path.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(f"Verified {len(result)} DOP20 cells", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record", action="store_true", help="Record a reviewed edition"
    )
    parser.add_argument(
        "--infrared",
        action="store_true",
        help="Use colour-infrared DOP20 at 1 m for vegetation checks",
    )
    args = parser.parse_args()
    prepare(args.record, infrared=args.infrared)
