"""Project through services along connected OSM railways, past the atlas edges."""

import gzip
import json
import math
from functools import cache

import numpy as np
from footprint import OUTLINE
from PIL import Image
from raster import project
from region_osm import OUTPUT
from region_scene import Terrain
from region_sources import BOUNDS, cells
from regional_traffic import road_surface
from shapely import LineString, Point, Polygon
from sources import CACHE, OSM, ROOT
from station import TRACKS, track_line
from vehicle_art import train_art

# Signed ways connect each platform to the three lines leaving Kißlegg. Once
# clear of the switches, require exactly one continuation in the regional extract.
WEST = [270181247, 573574450, 573574440, 436798487]
SOUTH = [-319179952, -847730114, -573574414, -573574426, -847730115]
EAST = [-847730112, -847730111, -972066814]
EXTENSIONS = {
    "ice": (SOUTH, [-660915397, *EAST]),
    "bodo": ([972066814, 847730111], [-i for i in reversed(WEST)]),
    "arverio": (WEST, EAST),
}


def beyond(x, y, margin):
    l, t, r, b = BOUNDS
    return x < l - margin or y < t - margin or x > r + margin or y > b + margin


def lines():
    town = {
        t["osm_id"]: p
        for t, p, _ in json.loads(OSM.read_text())
        if t.get("railway") == "rail"
    }
    regional = [
        p[0]
        for t, p in json.loads(gzip.decompress(OUTPUT.read_bytes()))
        if t.get("railway") == "rail"
    ]
    for kind, core, _ in TRACKS:
        left, right = EXTENSIONS[kind]
        coords = []
        for i in [*left, *core, *right]:
            way = town[abs(i)][:: 1 if i > 0 else -1]
            if coords and coords[-1] != way[0]:
                raise ValueError(f"{kind}: disconnected OSM way {i}")
            coords.extend(way[1:] if coords else way)
        for _ in range(2):
            while not beyond(*project(*coords[-1], 0), 1000):
                branches = [
                    segment
                    for way in regional
                    for segment in (way, way[::-1])
                    if segment[0] == coords[-1] and segment[1] != coords[-2]
                ]
                if len(branches) != 1:
                    raise ValueError(
                        f"{kind}: ambiguous or disconnected track at {coords[-1]}"
                    )
                coords.extend(branches[0][1:])
            coords.reverse()
        yield kind, LineString(coords), track_line(town, core, kind)


@cache
def exterior_art(kind, cab, heading):
    train_art(kind, cab, heading)
    name = f"{kind}-{int(cab)}-{heading}.webp"
    root = ROOT / "public/map"
    out = root / "railway-art"
    out.mkdir(exist_ok=True)
    with Image.open(root / "vehicle-art" / name) as full:
        # Keep the symmetric crop centred when reducing 16 samples to two.
        w, h = [2 * math.ceil(axis / 16) for axis in full.size]
        art = Image.new("RGBA", (w * 8, h * 8))
        art.paste(
            full, ((art.width - full.width) // 2, (art.height - full.height) // 2)
        )
        art.resize((w, h), Image.Resampling.LANCZOS).save(out / name, lossless=True)


def bake(terrain):
    town = np.load(CACHE / "town-height.npy", mmap_mode="r")
    result = {}
    for kind, path, station in lines():
        xy = np.array(path.coords)
        dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
        # Include the exact handoff positions even if the station clips an OSM segment.
        start = path.project(Point(station.coords[0]))
        end = start + math.floor(station.length * 4) / 4
        d = np.unique(np.r_[dist, start, end])
        ex, ny = (np.interp(d, dist, a) for a in xy.T)
        x, y, _, _ = road_surface(terrain, town, np.column_stack((ex, ny)))
        # Retain enough real track for the longest train to clear each edge before
        # wrapping. Outside survey coverage only the extrapolated invisible tail is used.
        x0, y0 = project(ex, ny, 0)
        x, y = np.where(np.isfinite(y), x, x0), np.where(np.isfinite(y), y, y0)
        # Clip on the same illustrated boundary as the browser. The invisible
        # run-out accommodates a complete ICE and its zoomed-out cartographic symbol.
        screen = LineString(np.column_stack((x, y)))
        covered = screen.intersection(Polygon(OUTLINE).buffer(260))
        if covered.geom_type != "LineString" or covered.is_empty:
            raise ValueError(f"{kind}: expected a single through corridor")
        along = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        limits = [screen.project(Point(covered.coords[i])) for i in (0, -1)]
        distance = np.interp(limits, along, d)
        subset = np.r_[
            distance[0], d[(d > distance[0]) & (d < distance[1])], distance[1]
        ]
        px, py = np.interp(subset, d, x), np.interp(subset, d, y)
        seg = np.clip(np.searchsorted(d, subset, side="right") - 1, 0, len(d) - 2)
        headings = (
            np.rint(np.arctan2(np.diff(ny), np.diff(ex)) * 128 / math.tau).astype(int)
            * 2
        ) % 256
        result[kind] = [
            [
                round(float(m - start), 2),
                round(float(a) * 4) / 4,
                round(float(b) * 4) / 4,
                int(headings[i]),
            ]
            for m, a, b, i in zip(subset, px, py, seg)
        ]
        for j, (m, _, _, heading) in enumerate(result[kind][:-1]):
            if 0 <= m and result[kind][j + 1][0] <= end - start:
                continue
            exterior_art(kind, True, heading)
            exterior_art(kind, True, (heading + 128) % 256)
            if kind != "bodo":
                exterior_art(kind, False, heading)
    (ROOT / "src/data/railway.json").write_text(
        json.dumps(result, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    tiles = cells()
    terrain = Terrain(tiles)
    # Only the railway corridor needs survey heights for an independent bake.
    relevant = set()
    for _, line, _ in lines():
        for d in np.arange(0, line.length, 20):
            x, y = line.interpolate(d).coords[0]
            for dx in (-15, 15):
                for dy in (-15, 15):
                    relevant.add(
                        (
                            math.floor((565000 + x + dx) / 2000) * 2 + 1,
                            math.floor((5293000 + y + dy) / 2000) * 2,
                        )
                    )
    for e, n in sorted(relevant.intersection(tiles)):
        terrain.add(e, n)
    bake(terrain)
