"""Read the pinned LGL 25 cm bare-earth survey in atlas-local metres."""

import csv
import hashlib
import io
import json
import re
import shutil
import tempfile
import urllib.request
import zipfile
from dataclasses import dataclass
from functools import lru_cache
from itertools import batched
from pathlib import Path

import numpy as np
from PIL import Image
from sources import CACHE, ORIGIN, ROOT

DIRECTORY = CACHE / "dgm025"
LOCK = ROOT / "data/dgm025-sources.json"
SERVER = "https://opengeodata.lgl-bw.de/data/dgm025/"
SPACING = 0.25
SIDE = 4000
MEMBER = re.compile(r"dgm025_32_(\d+)_(\d+)_1_bw_\d+\.tif$")


@dataclass(frozen=True)
class Dgm025Grid:
    heights: np.ndarray
    west: float
    south: float
    spacing: float = SPACING

    @property
    def east(self):
        return self.west + self.heights.shape[1] * self.spacing

    @property
    def north(self):
        return self.south + self.heights.shape[0] * self.spacing

    def at(self, x, y):
        """Bilinear local height at broadcastable local east/north coordinates."""
        columns = (np.asarray(x) - self.west) / self.spacing - 0.5
        rows = (np.asarray(y) - self.south) / self.spacing - 0.5
        max_row, max_column = (side - 1 for side in self.heights.shape)
        inside = (
            (columns >= 0)
            & (columns <= max_column)
            & (rows >= 0)
            & (rows <= max_row)
        )
        columns = np.where(inside, columns, 0)
        rows = np.where(inside, rows, 0)
        i, j = columns.astype(np.intp), rows.astype(np.intp)
        i1, j1 = np.minimum(i + 1, max_column), np.minimum(j + 1, max_row)
        dx, dy = columns - i, rows - j
        low = interpolate(self.heights[j, i], self.heights[j, i1], dx)
        high = interpolate(self.heights[j1, i], self.heights[j1, i1], dx)
        samples = np.where(inside, interpolate(low, high, dy), np.nan)
        return samples.item() if samples.ndim == 0 else samples


def interpolate(a, b, fraction):
    # A missing neighbour with zero weight does not mask an observed node.
    return np.where(fraction == 0, a, a * (1 - fraction) + b * fraction)


def verify_digest(path, expected):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != expected:
        raise ValueError(f"{path.name} does not match the pinned LGL DGM025 archive")


def verified_archive(east, north, checksum):
    archive = DIRECTORY / f"dgm025_32_{east}_{north}_2_bw.zip"
    if archive.is_file():
        verify_digest(archive, checksum)
        return archive
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIRECTORY, prefix="source-") as directory:
        temporary = Path(directory) / archive.name
        with (
            urllib.request.urlopen(SERVER + archive.name, timeout=90) as response,
            temporary.open("wb") as target,
        ):
            shutil.copyfileobj(response, target, length=1024 * 1024)
        verify_digest(temporary, checksum)
        temporary.replace(archive)
    return archive


def read_member(archive, name, east, north, revision, target):
    stem = name.removesuffix(".tif")
    text = archive.read(stem + ".csv").decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text), delimiter=";"))
    if len(rows) != 1:
        raise ValueError(f"Expected one DGM025 survey metadata row for {name}")
    survey = rows[0]
    if (
        survey["Kachelname"] != Path(stem).name
        or (survey["Fortfuehrung"] or survey["Aktualitaet"]) != revision
        or survey["Koordinatenreferenzsystem_Lage"] != "ETRS89_UTM32"
        or survey["Koordinatenreferenzsystem_Hoehe"] != "DE_DHHN2016_NH"
    ):
        raise ValueError(f"Unexpected DGM025 survey edition or coordinate reference for {name}")

    # The world file and RasterPixelIsPoint tiepoint identify the centre of
    # the northwestern 25 cm sample.
    x0 = east * 1000 + SPACING / 2
    y0 = (north + 1) * 1000 - SPACING / 2
    world = tuple(map(float, archive.read(stem + ".tfw").splitlines()))
    if world != (SPACING, 0, 0, -SPACING, x0, y0):
        raise ValueError(f"Unexpected DGM025 world file for {name}")

    with Image.open(io.BytesIO(archive.read(name))) as image:
        tags = image.tag_v2
        keys = {
            key: value
            for key, location, count, value in batched(tags[34735][4:], 4, strict=True)
            if location == 0 and count == 1
        }
        scale = tags[33550]
        if (
            image.mode != "F"
            or image.size != (SIDE, SIDE)
            or keys.get(1025) != 2
            or keys.get(3072) != 25832
            or not np.allclose(scale, (SPACING, SPACING, 0), rtol=0, atol=1e-8)
            or tags[33922] != (0, 0, 0, x0, y0, 0)
        ):
            raise ValueError(f"Unexpected DGM025 pixel-centre registration for {name}")
        nodata = float(tags[42113])
        values = np.asarray(image)[::-1]
        np.subtract(values, ORIGIN[2], out=target)
        target[~np.isfinite(values) | (values == nodata)] = np.nan


def fill_grid(archive, east, north, revisions, grid):
    cells = {f"{x}-{y}" for x in (east, east + 1) for y in (north, north + 1)}
    if set(revisions) != cells:
        raise ValueError(f"DGM025 archive requires four pinned revisions for {east}-{north}")
    with zipfile.ZipFile(archive) as source:
        seen = set()
        for name in source.namelist():
            match = MEMBER.fullmatch(Path(name).name)
            if match is None:
                continue
            key = "-".join(match.groups())
            if key not in cells or key in seen:
                raise ValueError(f"Unexpected DGM025 member {name}")
            x, y = map(int, match.groups())
            i, j = (x - east) * SIDE, (y - north) * SIDE
            read_member(source, name, x, y, revisions[key], grid[j : j + SIDE, i : i + SIDE])
            seen.add(key)
        if seen != cells:
            raise ValueError(f"Incomplete DGM025 archive {archive.name}")


@lru_cache(maxsize=1)
def load(east=565, north=5292):
    """Load a pinned 2 km archive as a read-only, south-up local grid."""
    records = json.loads(LOCK.read_text())
    key = f"{east}-{north}"
    if key not in records:
        raise ValueError(f"No reviewed DGM025 source for {key}")
    record = records[key]
    checksum = record["sha256"]
    archive = verified_archive(east, north, checksum)
    path = DIRECTORY / f"{key}-{checksum}-v1.npy"
    shape = (2 * SIDE, 2 * SIDE)
    if not path.is_file():
        with tempfile.TemporaryDirectory(dir=DIRECTORY, prefix="grid-") as directory:
            temporary = Path(directory) / path.name
            grid = np.lib.format.open_memmap(
                temporary, mode="w+", dtype=np.float32, shape=shape
            )
            fill_grid(archive, east, north, record["revisions"], grid)
            grid.flush()
            del grid
            temporary.replace(path)
    heights = np.load(path, mmap_mode="r")
    if heights.shape != shape or heights.dtype != np.float32:
        raise ValueError(f"Invalid decoded DGM025 cache {path.name}")
    return Dgm025Grid(
        heights, int(east * 1000 - ORIGIN[0]), int(north * 1000 - ORIGIN[1])
    )
