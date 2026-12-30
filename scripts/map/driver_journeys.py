"""Build small follow tracks from the published, synchronized car/driver poses."""

import json
from itertools import groupby
from pathlib import Path

import numpy as np
from pose_stream import read_poses
from world_time import WORLD_LOOP_SECONDS

ROOT = Path(__file__).resolve().parents[2]


def longest_stop(points):
    runs = groupby(range(len(points)), key=lambda i: tuple(points[i]))
    indices = max((list(group) for _, group in runs), key=len)
    return indices[0], indices[-1]


def simplify(points, start, end):
    """Preserve stops as well as bends, within half a native map pixel."""
    if end - start <= 1:
        return [start, end]
    line = np.linspace(points[start], points[end], end - start + 1)
    errors = np.linalg.norm(points[start : end + 1] - line, axis=1)
    peak = int(np.argmax(errors))
    if errors[peak] <= 0.4:
        return [start, end]
    split = start + peak
    return simplify(points, start, split)[:-1] + simplify(points, split, end)


def journey(name, manifest, driver):
    # The independently circulating shopper and pizza recipient never drive.
    car = next(
        r for r in manifest["routes"] if r["id"].endswith("-car") or r["id"] == "punto"
    )
    for key in ("phase", "length", "samplePeriod", "period"):
        assert driver[key] == car[key], (name, key)
    period = car["period"]
    assert WORLD_LOOP_SECONDS % period == 0
    poses = read_poses(ROOT / "public/map" / name / "actors.bin")
    length = car["length"]
    fps = round(length / car["samplePeriod"])
    assert length == fps * car["samplePeriod"]
    ticks = period * fps

    def track(route):
        return poses[route["offset"] : route["offset"] + length]

    vehicle = track(car)[:, :2] / manifest["positionScale"]
    person = track(driver)
    walking = person[:, :2] / manifest["positionScale"]
    visible = np.flatnonzero(person[:, 2] != person[-1, 2])
    camera = np.vstack((vehicle, np.tile(vehicle[0], (ticks + 1 - length, 1))))

    def follow_walk(start, end):
        camera[start : end + 1] = walking[start : end + 1]
        # Ease between the door, the driver's side and the car centre during
        # braking and parking. Approach the first doorstep across the clock seam.
        for at, direction in ((start, -1), (end, 1)):
            gap = np.linalg.norm(walking[at] - vehicle[at])
            count = max(2, round(fps * gap / 15))
            for step in range(1, count):
                i = (at + step * direction) % ticks
                t = step / count
                camera[i] = walking[at] + (camera[i] - walking[at]) * t * t * (
                    3 - 2 * t
                )

    # Group by the parked car, not by the driver's visibility. A tree can
    # briefly hide the driver on either side of the door.
    visits = []
    for bay, group in groupby(visible, key=lambda i: tuple(vehicle[i])):
        if np.array_equal(bay, vehicle[0]):
            continue
        visit = np.array(list(group))
        first, last = int(visit[0]), int(visit[-1])
        enter, leave = longest_stop(walking[first : last + 1])
        enter, leave = enter + first, leave + first
        if name != "pizza-express":
            # The stop includes both end poses. A shopper can already be
            # visible at either one before the quantized anchor moves.
            enter = int(visit[visit <= enter][-1]) + 1
            leave = int(visit[visit >= leave][0])
            walking[enter:leave] = walking[enter - 1]
        assert first < enter < leave < last, name
        follow_walk(first, last)
        visits.append(
            {
                "walk": first / fps,
                "enter": enter / fps,
                "back": leave / fps,
                "depart": (last + 1) / fps,
            }
        )

    outbound, home, parked = 0, length - 1, length - 1
    at_home = visible[np.all(vehicle[visible] == vehicle[0], axis=1)]
    if len(at_home):
        outward = int(at_home[at_home < visits[0]["walk"] * fps][-1])
        home = int(at_home[at_home >= visits[-1]["depart"] * fps][0])
        finish = int(at_home[-1])
        follow_walk(0, outward)
        follow_walk(home, finish)
        outbound, parked = outward + 1, finish + 1
    camera[-1] = camera[0]
    assert np.linalg.norm(np.diff(camera, axis=0), axis=1).max() < 7, name
    # Keep the existing 0.001 px precision. Integer differences avoid
    # accumulating rounding errors on a long route such as the pizza run.
    frames = simplify(camera, 0, ticks)
    samples = np.column_stack((frames, np.rint(camera[frames] * 1000))).astype(np.int64)
    deltas = np.diff(samples, axis=0, prepend=0)
    return {
        "car": car["id"],
        "driver": driver["id"],
        "period": period,
        "phase": round(car["phase"] * period, 6),
        "outbound": outbound / fps,
        "visits": visits,
        "home": home / fps,
        "parked": parked / fps,
        "fps": fps,
        "cameraDeltas": deltas.ravel().tolist(),
    }


def write_journeys():
    data = ROOT / "src/data"
    paths = [*data.glob("shopping-*.json"), *(data / "venues").glob("*.json")]
    journeys = {}
    for path in sorted(paths):
        manifest = json.loads(path.read_text())
        for route in manifest.get("routes", []):
            if route["id"].endswith("-driver"):
                journeys[path.stem] = journey(path.stem, manifest, route)
    (data / "driver-journeys.json").write_text(
        json.dumps(journeys, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    write_journeys()
