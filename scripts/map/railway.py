"""Project station services along connected OSM railways to the atlas edges."""

import argparse
import gzip
import itertools
import json
import math

import numpy as np
from footprint import OUTLINE
from PIL import Image
from raster import AZIMUTH, C, project
from region_osm import OUTPUT
from region_scene import Terrain
from region_sources import BOUNDS, cells
from regional_traffic import road_surface
from shapely import LineString, Point, Polygon
from sources import CACHE, OSM, ROOT
from station import TRACKS, track_line
from vehicle_art import train_art
from world_time import WORLD_LOOP_SECONDS

# Signed OSM ways through the switches. Both through services approach from
# Wangen; the crossover after way 573574426 leads to Arverio's platform.
WANGEN = [-319179952, -847730114, -573574414, -573574426]
REUTE = [-436798487, -573574440, -573574450, -270181247]
LEUTKIRCH = [-847730112, -847730111, -972066814]
TURNAROUND_SECONDS = 8
# Signed metres along each service's track, seconds until the next platform
# call and seconds spent accelerating or braking. Two short returns fit into
# the time the opposite through train needs for the Wallmusried branch.
EAST = (1630, 180, 16)
REUTE_RETURN = (2490, 180, 16)
TIMETABLE = {
    "ice": (0, 14, (EAST, EAST, (-5140, 360, 27))),
    "arverio": (0, 16, ((-5152, 360, 27), EAST, EAST)),
    "bodo": (5, 18, (REUTE_RETURN,) * 4),
}
EXTENSIONS = {
    "ice": ([*WANGEN, -847730115], [-660915397, *LEUTKIRCH]),
    # Distance along the baked station track increases towards Reute. The
    # shuttle uses the same poses in reverse order when arriving at Kißlegg.
    "bodo": ([], REUTE),
    "arverio": ([*WANGEN, -138139878, 436798487], LEUTKIRCH),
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
        for extension in (right, left):
            while extension and not beyond(*project(*coords[-1], 0), 1000):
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


def rail_headings(route):
    """Include intermediate directions as a coach straddles a bend."""
    directions = {row[3] for row in route[:-1]}
    for first, last in itertools.pairwise(route[:-1]):
        delta = (last[3] - first[3] + 128) % 256 - 128
        for offset in range(2, abs(delta), 2):
            directions.add((first[3] + (offset if delta > 0 else -offset)) % 256)
    return directions


def overview_art(kind, cab, heading):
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
    return out / name


def bake_turnbacks(routes, station):
    terminals = {}
    for service in station["services"]:
        kind = service["id"]
        rows = routes[kind]
        arrival, dwell, order = TIMETABLE[kind]
        half = sum(c["length"] for c in service["coaches"]) / 2
        excursions = []
        end = 0
        for terminal, interval, ramp in order:
            if terminal - half < rows[0][0] or terminal + half > rows[-1][0]:
                raise ValueError(f"{kind}: turnback extends beyond the surveyed track")
            duration = (interval - dwell - TURNAROUND_SECONDS) / 2
            distance = abs(terminal - service["stop"])
            if duration < 2 * ramp or distance / (duration - ramp) > 160 / 3.6:
                raise ValueError(f"{kind}: insufficient travel time to {terminal}")
            end += interval
            excursions.append({"terminal": terminal, "end": end, "ramp": ramp})
        if end != WORLD_LOOP_SECONDS:
            raise ValueError(f"{kind}: timetable must fill one world loop")
        terminals[kind] = {"arrival": arrival, "dwell": dwell, "excursions": excursions}
    manifest = {
        "camera": {"azimuth": AZIMUTH, "foreshortening": C},
        "turnaroundSeconds": TURNAROUND_SECONDS,
        "period": WORLD_LOOP_SECONDS,
        "services": terminals,
    }
    (ROOT / "src/data/railway-turnbacks.json").write_text(
        json.dumps(manifest, separators=(",", ":")) + "\n"
    )


def bake(terrain):
    town = np.load(CACHE / "town-height.npy", mmap_mode="r")
    station_data = json.loads((ROOT / "src/data/station.json").read_text())
    shuttle = next(s for s in station_data["services"] if s["id"] == "bodo")
    artwork = set()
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
        # reversing. Outside survey coverage only the extrapolated invisible tail is used.
        x0, y0 = project(ex, ny, 0)
        x, y = np.where(np.isfinite(y), x, x0), np.where(np.isfinite(y), y, y0)
        # Clip on the same illustrated boundary as the browser. The invisible
        # run-out accommodates a complete ICE.
        screen = LineString(np.column_stack((x, y)))
        covered = screen.intersection(Polygon(OUTLINE).buffer(520))
        if covered.geom_type != "LineString" or covered.is_empty:
            raise ValueError(f"{kind}: expected a single through corridor")
        along = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
        limits = [screen.project(Point(covered.coords[i])) for i in (0, -1)]
        distance = np.interp(limits, along, d)
        if kind == "bodo":
            # Keep the bracketing OSM vertex for the full parked shuttle.
            half = sum(c["length"] for c in shuttle["coaches"]) / 2
            nose = start + shuttle["stop"] - half
            distance[0] = d[np.searchsorted(d, nose, side="right") - 1]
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
        # Regional zoom draws the full consist, including inside the station.
        for heading in rail_headings(result[kind]):
            artwork.add(overview_art(kind, True, heading))
            artwork.add(overview_art(kind, True, (heading + 128) % 256))
            if kind != "bodo":
                artwork.add(overview_art(kind, False, heading))
    (ROOT / "src/data/railway.json").write_text(
        json.dumps(result, separators=(",", ":")) + "\n"
    )
    bake_turnbacks(result, station_data)
    for old in (ROOT / "public/map/railway-art").glob("*.webp"):
        if old not in artwork:
            old.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--turnbacks-only", action="store_true", help="use committed railway geometry")
    if parser.parse_args().turnbacks_only:
        data = ROOT / "src/data"
        bake_turnbacks(
            json.loads((data / "railway.json").read_text()),
            json.loads((data / "station.json").read_text()),
        )
        raise SystemExit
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
