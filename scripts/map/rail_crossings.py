"""Reserve roads while a scheduled train occupies a surveyed level crossing."""

import argparse
import hashlib
import json

import numpy as np
from level_crossings import crossing_groups
from sources import ROOT
from world_time import WORLD_LOOP_SECONDS

SURVEY = ROOT / "data/osm/rail-crossings.json"
WITNESS = ROOT / "tests/fixtures/rail-crossing-windows.json"
GATE_MARGIN_SECONDS = 3
HOLD_SECONDS = 10
TRACK_MARGIN_METRES = 8
CROSSING_RADIUS_METRES = 3.6


def surveyed_crossings():
    import osmium
    from railway import lines
    from shapely import Point
    from sources import CACHE, ORIGIN, TRANSFORM

    pbf = CACHE / "tuebingen.osm.pbf"
    with pbf.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != (SURVEY.parent / "source.sha256").read_text().split()[0]:
        raise ValueError("Unexpected Geofabrik snapshot")
    routes = [
        (name, line, line.project(Point(station.coords[0]))) for name, line, station in lines()
    ]
    left, bottom, right, top = np.asarray([line.bounds for _, line, _ in routes]).T
    x, y = ORIGIN[:2]
    west, south, east, north = TRANSFORM.transform_bounds(
        left.min() + x - 2,
        bottom.min() + y - 2,
        right.max() + x + 2,
        top.max() + y + 2,
        direction="INVERSE",
    )
    result = []
    processor = osmium.FileProcessor(str(pbf), osmium.osm.NODE)
    for node in processor.with_filter(osmium.filter.KeyFilter("railway")):
        if node.tags.get("railway") != "level_crossing":
            continue
        if not (west <= node.lon <= east and south <= node.lat <= north):
            continue
        xy = np.array(TRANSFORM.transform(node.lon, node.lat)) - ORIGIN[:2]
        point = Point(xy)
        distances = {
            name: round(line.project(point) - start, 2)
            for name, line, start in routes
            if line.distance(point) < 1.5
        }
        if distances:
            result.append(
                {"osm": node.id, "point": xy.round(2).tolist(), "distances": distances}
            )
    return sorted(result, key=lambda row: row["osm"])


def train_distances(times, stop, service, period, turnaround):
    loop = (times - service["arrival"]) % period
    positions = np.full(times.shape, stop, dtype=float)
    start = 0
    for excursion in service["excursions"]:
        end = excursion["end"]
        dwell = service["dwell"]
        duration = (end - start - dwell - turnaround) / 2
        mask = (loop >= start) & (loop < end)
        time = loop[mask]
        travel = np.clip(np.minimum(time - start - dwell, end - time), 0, duration)
        start = end
        ramp = excursion["ramp"]
        progress = np.where(
            travel < ramp,
            travel**2 / (2 * ramp),
            np.where(
                travel <= duration - ramp,
                travel - ramp / 2,
                duration - ramp - (duration - travel) ** 2 / (2 * ramp),
            ),
        ) / (duration - ramp)
        positions[mask] += (excursion["terminal"] - stop) * progress
    return positions


def crossing_windows(fps):
    data = ROOT / "src/data"
    timetable = json.loads((data / "railway-turnbacks.json").read_text())
    if timetable["period"] != WORLD_LOOP_SECONDS:
        raise ValueError("Rail and road reservations use different world periods")
    times = np.arange(WORLD_LOOP_SECONDS * fps) / fps
    services = {}
    for route in json.loads((data / "station.json").read_text())["services"]:
        name = route["id"]
        service = timetable["services"][name]
        positions = train_distances(
            times, route["stop"], service, timetable["period"], timetable["turnaroundSeconds"]
        )
        half = sum(c["length"] for c in route["coaches"]) / 2
        services[name] = (positions, half + TRACK_MARGIN_METRES)
    margin = GATE_MARGIN_SECONDS * fps
    for crossing in json.loads(SURVEY.read_text()):
        occupied = np.zeros(times.size, dtype=bool)
        for name, distance in crossing["distances"].items():
            positions, clearance = services[name]
            occupied |= np.abs(positions - distance) <= clearance
        closed = np.logical_or.reduce(
            [np.roll(occupied, offset) for offset in range(-margin, margin + 1)]
        )
        yield crossing, closed


def barrier_windows(fps):
    # All tracks behind the same pair of gates block the entire road.
    # Mirror barrierSpans in level-crossing-state.ts, including the seam.
    windows = list(crossing_windows(fps))
    by_track = {record["osm"]: occupied for record, occupied in windows}
    for group in crossing_groups(record for record, _ in windows):
        tracks = [by_track[track["osm"]] for track in group]
        closed = np.logical_or.reduce(tracks)
        ticks = np.flatnonzero(closed)
        for last, first in zip(ticks, np.roll(ticks, -1)):
            gap = (first - last - 1) % len(closed)
            if 0 < gap < HOLD_SECONDS * fps:
                closed[(last + 1 + np.arange(gap)) % len(closed)] = True
        for track in tracks:
            track[:] = closed
    return windows


def rail_reservations(fps):
    for crossing, occupied in barrier_windows(fps):
        if occupied.any():
            xy = np.full((len(occupied), 2), np.nan)
            xy[occupied] = crossing["point"]
            yield xy, CROSSING_RADIUS_METRES


def validate_authored_crossings(name, xy, radius, fps):
    # Each authored stream is interpolated between its bake ticks. Enlarge the
    # sampled footprint by half its longest step, including the world seam.
    steps = np.linalg.norm(xy - np.roll(xy, 1, axis=1), axis=2)
    padding = np.max(np.where(np.isfinite(steps), steps, 0), axis=1) / 2
    clearance = radius[:, None] + padding[:, None] + CROSSING_RADIUS_METRES
    for crossing, occupied in barrier_windows(fps):
        distances = np.linalg.norm(xy[:, occupied] - crossing["point"], axis=2)
        conflicts = np.argwhere(distances <= clearance)
        if conflicts.size:
            vehicle, sample = conflicts[0]
            time = np.flatnonzero(occupied)[sample] / fps
            raise ValueError(
                f"{name} vehicle {vehicle + 1} reaches closed railway crossing "
                f"{crossing['osm']} at world second {time:.3f}"
            )


def crossing_witness(fps):
    result = []
    for crossing, occupied in crossing_windows(fps):
        ranges = np.flatnonzero(np.diff(np.r_[False, occupied, False])).reshape(-1, 2)
        result.append({"osm": crossing["osm"], "closedTicks": ranges.tolist()})
    return {"fps": fps, "windows": result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument(
        "--survey", action="store_true", help="extract from the pinned OSM snapshot"
    )
    options.add_argument(
        "--witness", action="store_true", help="record the 8 Hz gate windows for playback parity"
    )
    args = parser.parse_args()
    if args.survey:
        SURVEY.write_text(json.dumps(surveyed_crossings(), indent=2) + "\n")
    else:
        WITNESS.parent.mkdir(exist_ok=True)
        WITNESS.write_text(json.dumps(crossing_witness(8), indent=2) + "\n")
