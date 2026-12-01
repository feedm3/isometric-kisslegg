"""Pinned 2 km LGL survey tiles covering the restaurant region."""

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import urllib.request

import numpy as np
from raster import HEIGHT, SCALE, WIDTH, A, B, C, D
from sources import CACHE, ROOT, SOURCES

# Native pixels in the original town camera. Aligned to the regional tile grid.
BOUNDS = (-10240, -11776, 19456, 16896)
LOCK = ROOT / "data/region-survey.json"
REGION_CACHE = CACHE / "region"


def inverse(x, y, z):
    side = (x - WIDTH / 2) / SCALE
    far = ((HEIGHT / 2 - y) / SCALE - D * z) / C
    return A * side + B * far, -B * side + A * far


def cells():
    l, t, r, b = BOUNDS
    vertices = [inverse(x, y, z) for x in (l, r) for y in (t, b) for z in (-70, 150)]
    west, south = np.min(vertices, axis=0)
    east, north = np.max(vertices, axis=0)

    def inside(ex, ny):
        # Expanded for survey objects with footprints crossing a tile boundary.
        px, py = project_centre(ex, ny)
        return l - 5500 < px < r + 5500 and t - 3850 < py < b + 3850

    return [
        (e, n)
        for e in range(
            int((566 + west / 1000 - 1) // 2 * 2 + 1), math.ceil(566 + east / 1000), 2
        )
        for n in range(
            int((5293 + south / 1000) // 2 * 2), math.ceil(5293 + north / 1000), 2
        )
        if inside(e, n)
    ]


def project_centre(e, n):
    x, y = (e - 566) * 1000 + 1000, (n - 5293) * 1000 + 1000
    return WIDTH / 2 + SCALE * (A * x - B * y), HEIGHT / 2 - SCALE * C * (B * x + A * y)


def filepath(product, e, n):
    if (e, n) == (565, 5292):
        return CACHE / f"{product}.zip"
    return REGION_CACHE / f"{product}-{e}-{n}.zip"


def prepare(record=False):
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    REGION_CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [(product, e, n) for e, n in cells() for product in SOURCES]

    def fetch(args):
        product, e, n = args
        key = f"{e}-{n}/{product}"
        path = filepath(product, e, n)
        if not record and key not in lock:
            raise ValueError(f"No recorded digest for {key}")
        if not path.exists():
            url = f"https://opengeodata.lgl-bw.de/data/{SOURCES[product][0]}_32_{e}_{n}_2_bw.zip"
            temp = path.with_suffix(".part")
            for attempt in range(3):
                try:
                    with (
                        urllib.request.urlopen(url, timeout=90) as res,
                        temp.open("wb") as out,
                    ):
                        while block := res.read(1024 * 1024):
                            out.write(block)
                    break
                except OSError:
                    if attempt == 2:
                        raise
            with temp.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            if key in lock and lock[key] != digest:
                raise ValueError(f"Survey changed for {key}")
            os.replace(temp, path)
        else:
            with path.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
        if key in lock and lock[key] != digest:
            raise ValueError(f"Unexpected digest for {key}")
        return key, digest

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results = {}
        for i, (key, value) in enumerate(pool.map(fetch, jobs), 1):
            results[key] = value
            if i % 12 == 0:
                print(f"{i}/{len(jobs)} source archives", flush=True)
    if record:
        LOCK.write_text(json.dumps(results, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--record",
        action="store_true",
        help="Record source digests for a new footprint",
    )
    prepare(parser.parse_args().record)
