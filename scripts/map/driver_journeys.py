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
    assert car["period"] == WORLD_LOOP_SECONDS
    poses = read_poses(ROOT / "public/map" / name / "actors.bin")
    length = car["length"]
    fps = round(length / car["samplePeriod"])
    assert length == fps * car["samplePeriod"]
    ticks = WORLD_LOOP_SECONDS * fps

    def track(route):
        return poses[route["offset"] : route["offset"] + length]

    vehicle = track(car)[:, :2] / manifest["positionScale"]
    person = track(driver)
    walking = person[:, :2] / manifest["positionScale"]
    visible = np.flatnonzero(person[:, 2] != person[-1, 2])
    # Each trip has one long parking stop away from its starting bay. A
    # foreground tree can briefly hide a walker between that bay and the door.
    a, b = longest_stop(vehicle)
    assert not np.array_equal(vehicle[a], vehicle[0])
    visit = visible[(visible >= a) & (visible <= b)]
    first, last = int(visit[0]), int(visit[-1])
    enter, leave = longest_stop(walking[first : last + 1])
    enter, leave = enter + first, leave + first
    pizza = name == "pizza-express"
    if not pizza:
        # Keep the camera at the visible entrance, never inside the building.
        enter = int(visit[visit < enter][-1]) + 1
        leave = int(visit[visit > leave][0])
        walking[enter:leave] = walking[enter - 1]
    assert first < enter < leave < last
    camera = np.vstack((vehicle, np.tile(vehicle[0], (ticks + 1 - length, 1))))
    changes = {
        0: "outbound",
        first: "walk",
        enter: "delivery" if pizza else "inside",
        leave: "back",
        last + 1: "return",
        length - 1: "parked",
    }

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

    follow_walk(first, last)
    if visible[0] < a:
        outward = int(visible[visible < a][-1])
        home = int(visible[visible > b][0])
        finish = int(visible[-1])
        follow_walk(0, outward)
        follow_walk(home, finish)
        changes.update({0: "approach", outward + 1: "outbound", home: "home"})
        del changes[length - 1]
        changes[finish + 1] = "parked"
    camera[-1] = camera[0]
    assert np.linalg.norm(np.diff(camera, axis=0), axis=1).max() < 7, name
    return {
        "car": car["id"],
        "driver": driver["id"],
        "phase": round(car["phase"] * WORLD_LOOP_SECONDS, 6),
        "stages": {stage: index / fps for index, stage in sorted(changes.items())},
        "camera": [
            [i / fps, *camera[i].round(3).tolist()] for i in simplify(camera, 0, ticks)
        ],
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
