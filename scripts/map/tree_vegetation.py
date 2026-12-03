"""Prepare a compact mask of vegetation evidence from LGL DOP20 RGBI."""

import argparse
import base64
import gzip
import hashlib
import json
import re
import shutil
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from functools import cache

import cv2
import numpy as np
from sources import CACHE, ROOT

OUTPUT = ROOT / "data/tree-vegetation.json.gz"
LOCK = ROOT / "data/tree-vegetation-sources.json"
ARCHIVES = CACHE / "tree-rgbi"
SIZE = 1000
MEMBER = re.compile(r"dop20rgbi_32_(\d+)_(\d+)_1_bw(?:_[\d_]+)?\.tif$", re.I)


@cache
def vegetation_tiles():
    return json.loads(gzip.decompress(OUTPUT.read_bytes()))


def vegetation(east, north):
    """Return one survey tile in south-up order, with uncovered cells marked separately."""
    green = np.zeros((2 * SIZE, 2 * SIZE), dtype=bool)
    covered = np.zeros_like(green)
    encoded = vegetation_tiles()
    for i in range(2):
        for j in range(2):
            bits = encoded.get(f"{east + i}-{north + j}")
            if bits is None:
                continue
            area = np.s_[j * SIZE : (j + 1) * SIZE, i * SIZE : (i + 1) * SIZE]
            packed = np.frombuffer(base64.b64decode(bits), np.uint8)
            green[area] = np.unpackbits(packed).reshape(SIZE, SIZE)[::-1]
            covered[area] = True
    return green, covered


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def build(record=False):
    from orthophotos import coverage

    needed = set(coverage())
    parents = sorted({(e - (e - 1) % 2, n - n % 2) for e, n in needed})
    expected = {} if record else json.loads(LOCK.read_text())
    ARCHIVES.mkdir(parents=True, exist_ok=True)

    def sample(parent):
        e, n = parent
        name = f"dop20rgbi_32_{e}_{n}_2_bw.zip"
        path = ARCHIVES / name
        if not path.exists():
            partial = path.with_suffix(".part")
            url = f"https://opengeodata.lgl-bw.de/data/dop20/{name}"
            with urllib.request.urlopen(url, timeout=90) as response, partial.open("wb") as target:
                shutil.copyfileobj(response, target, 1024 * 1024)
            partial.replace(path)
        checksum = digest(path)
        if not record and expected.get(name) != checksum:
            raise ValueError(f"{name} changed. Review the imagery before recording a new edition.")
        tiles = {}
        with zipfile.ZipFile(path) as archive:
            for entry in archive.namelist():
                match = MEMBER.search(entry)
                if match is None or tuple(map(int, match.groups())) not in needed:
                    continue
                pixels = np.frombuffer(archive.read(entry), np.uint8)
                data = cv2.imdecode(pixels, cv2.IMREAD_UNCHANGED)
                if data is None or data.shape != (5000, 5000, 4) or data.dtype != np.uint8:
                    raise ValueError(f"Unexpected RGBI image in {entry}")
                # Sample the original RGB+infrared channels together over a 1 m
                # cell. Bright vegetation evidence supports nearby height data.
                average = data.reshape(SIZE, 5, SIZE, 5, 4).mean(axis=(1, 3))
                _, green, red, infrared = average.transpose(2, 0, 1)
                mask = (
                    (infrared - red > 24) & (infrared > 1.32 * red)
                    & (infrared > 1.24 * green)
                )
                tiles["-".join(match.groups())] = base64.b64encode(np.packbits(mask)).decode()
        return name, checksum, tiles

    tiles, checksums = {}, {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name, checksum, cells in pool.map(sample, parents):
            tiles.update(cells)
            checksums[name] = checksum
            print(f"{name}: {len(cells)} vegetation cells", flush=True)
    if set(tiles) != {f"{e}-{n}" for e, n in needed}:
        raise ValueError("RGBI coverage does not match the atlas footprint")
    if record:
        LOCK.write_text(json.dumps(checksums, sort_keys=True, indent=2) + "\n")
    compressed = gzip.compress(
        json.dumps(tiles, sort_keys=True, separators=(",", ":")).encode(), mtime=0
    )
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_bytes(compressed)
    temporary.replace(OUTPUT)
    print(f"Recorded vegetation evidence in {len(tiles)} CIR cells", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true", help="Record a reviewed RGBI edition")
    build(parser.parse_args().record)
