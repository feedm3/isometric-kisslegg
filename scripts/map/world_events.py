"""Work out who notices what, and when, on the 720-second world loop.

Run .venv/bin/python scripts/map/world_events.py after atlas_residents.py or
after any change to a timetable or route. It reads only shipped files.

Every train, aircraft, runner and walker is a pure function of the shared map
clock. Their passes by a stationary resident or animal are therefore known
before the page loads. Each pass becomes a reaction window, and the resident
renderer swaps in a reaction strip while the clock is inside one.
"""

import gzip
import hashlib
import json
import math
import subprocess
from dataclasses import dataclass

import numpy as np
from pose_stream import read_poses
from rail_crossings import train_distances
from resident_reactions import KINDS, PERIODS, REACTIONS, SHAPE, fitted_period
from sources import ROOT
from world_time import WORLD_LOOP_SECONDS

LOOP = WORLD_LOOP_SECONDS
STEP = 0.25  # seconds between samples of every moving actor
# Native pixels per ground metre along and into the screen (raster.SCALE and
# SCALE × sin 38°), and per metre of height. Neighbours within a few metres
# stand on almost the same ground, so their screen offset inverts as if level.
PX_EAST, PX_NORTH, PX_UP = 3.8, 3.8 * math.sin(math.radians(38)), 2.99


@dataclass(frozen=True)
class Event:
    """How one family of moving actors is noticed."""

    radius: float  # metres on the ground between resident and passer
    wild_radius: float  # animals notice sooner
    rank: int  # lower wins when two passes compete for the same moment
    per_loop: int  # the same passer greets one resident at most this often
    floor: float = -math.inf  # metres above ground, for aircraft
    ceiling: float = math.inf


EVENTS = {
    # 45 m still shares a phone screen with the train one zoom step out.
    "train": Event(radius=45, wild_radius=45, rank=0, per_loop=6),
    # A sailplane is noticed while its ground track comes close and it is low
    # enough to share a street-level view with the person looking up.
    "glider": Event(
        radius=70, wild_radius=70, rank=1, per_loop=3, floor=8, ceiling=130
    ),
    "runner": Event(radius=26, wild_radius=20, rank=2, per_loop=3),
    "walker": Event(radius=16, wild_radius=12, rank=3, per_loop=2),
    # A few gardens directly below the pilot. Keep existing greetings when
    # the flight coincides with a neighbour on foot or a passing train.
    "biplane": Event(radius=18, wild_radius=0, rank=4, per_loop=1),
}
# Seconds: the shortest reaction, how long after the moment of a pass the pose
# may at the latest be fully raised (negative: before it), and how long past
# that moment it must still be held.
SHORTEST = {"wave": 4.5, "lookup": 6.0, "startle": 4.5}
READY = {"wave": -0.3, "lookup": 0.0, "startle": 0.25}
LINGER = {"wave": 1.2, "lookup": 2.0, "startle": 1.5}
COOL_DOWN = 70  # seconds between two reactions of the same resident
MAX_PER_LOOP = 6


@dataclass(frozen=True)
class Passer:
    name: str
    event: str
    points: np.ndarray  # [samples, parts, 2] native pixels, one row per STEP
    height: np.ndarray | None = None  # [samples] metres above the ground


@dataclass(frozen=True)
class Pass:
    time: float  # first moment at closest range, seconds on the world loop
    distance: float  # ground metres
    side: int  # -1 the passer arrives from screen left, 1 from the right
    passer: str
    event: str


def metres(points):
    return np.asarray(points, float) / (PX_EAST, PX_NORTH)


def passes(anchor, passer, radius):
    """Every separate visit of a passer within `radius` metres of an anchor."""
    event = EVENTS[passer.event]
    offsets = metres(passer.points) - metres(anchor)
    distances = np.hypot(offsets[..., 0], offsets[..., 1])
    distance = distances.min(axis=1)
    near = distance <= radius
    if passer.height is not None:
        near &= (passer.height >= event.floor) & (passer.height <= event.ceiling)
    if not near.any():
        return []
    count = len(near)
    if near.all():
        return []  # a permanent neighbour is no event
    # Walk each run of consecutive samples once, starting after a gap so that
    # a visit spanning the seam of the loop stays in one piece.
    start = int(np.flatnonzero(~near)[0])
    found = []
    i = 0
    while i < count:
        index = (start + i) % count
        if not near[index]:
            i += 1
            continue
        run = []
        while i < count and near[(start + i) % count]:
            run.append((start + i) % count)
            i += 1
        run = np.array(run)
        closest = distance[run].min()
        # A train is abreast from the first cab onwards, and one that stops
        # beside the platform arrives only once: react to the arrival.
        first = int(run[np.flatnonzero(distance[run] <= closest + 1.5)[0]])
        before = (first - round(2 / STEP)) % count
        dx = passer.points[before, :, 0].mean() - anchor[0]
        if abs(dx) < 2:  # straight down the screen: use the way it leaves
            dx = (
                anchor[0]
                - passer.points[(first + round(2 / STEP)) % count, :, 0].mean()
            )
        found.append(
            Pass(
                time=first * STEP,
                distance=float(closest),
                side=-1 if dx < 0 else 1,
                passer=passer.name,
                event=passer.event,
            )
        )
    return found


def window(moment, kind, period, phase):
    """Fit a reaction around a moment, entering and leaving on the rest pose.

    The resident's own gesture returns to its first pose once per `period`.
    A window starts on such an instant and lasts whole periods, so the
    reaction strip, which begins and ends on that same pose, never pops.
    The shortest such window is chosen whose raised pose is ready for the
    moment and outlasts it. Among its possible starts the latest wins.
    """
    rise, relax = SHAPE[kind]
    for cycles in range(1, 64):
        duration = cycles * period
        if duration < SHORTEST[kind]:
            continue
        latest = moment + READY[kind] - rise * duration
        # Rest instants satisfy t / period + phase = n.
        start = (math.floor(latest / period + phase + 1e-9) - phase) * period
        if start + relax * duration >= moment + LINGER[kind]:
            return start % LOOP, duration
    raise ValueError("No window fits")


def attentive(key, found):
    """Whether a resident notices this particular pass.

    The nearest third of each radius always does. Beyond it attention thins
    out to a third at the rim, decided once per resident and pass, so a row
    of gardens along the line does not rise as one.
    """
    event = EVENTS[found.event]
    reach = max(event.radius, event.wild_radius)
    share = min(1.0, 1.3 - found.distance / reach)
    token = f"{key}/{found.passer}/{found.time:.2f}".encode()
    draw = int.from_bytes(hashlib.blake2s(token, digest_size=4).digest(), "big")
    return draw / 2**32 < share


def separation(a, b):
    """Shortest gap in seconds between two instants on the loop."""
    gap = abs(a - b) % LOOP
    return min(gap, LOOP - gap)


def clear(start, duration, taken):
    """Whether a window keeps the cool-down from every accepted one."""
    for other, length in taken:
        ahead = (other - start) % LOOP  # from our start to the other's start
        behind = (start - other) % LOOP
        if ahead < duration + COOL_DOWN or behind < length + COOL_DOWN:
            return False
    return True


def schedule(found, style, phase_byte, periods, key=None):
    """Choose a calm subset of passes and turn it into windows.

    With a resident's `key`, distant passes are noticed only now and then.

    Returns [(start, duration, kind, side)] sorted by start, never overlapping
    and at least COOL_DOWN apart, also across the seam of the loop.
    """
    reactions = REACTIONS.get(style, {})
    period = fitted_period(periods[style], phase_byte)
    phase = phase_byte / 256
    ranked = sorted(
        (
            p
            for p in found
            if p.event in reactions and (key is None or attentive(key, p))
        ),
        key=lambda p: (EVENTS[p.event].rank, round(p.distance, 1), p.time, p.passer),
    )
    taken, chosen, per_passer = [], [], {}
    for item in ranked:
        if len(chosen) == MAX_PER_LOOP:
            break
        if per_passer.get(item.passer, 0) >= EVENTS[item.event].per_loop:
            continue
        kind = reactions[item.event]
        start, duration = window(item.time, kind, period, phase)
        if not clear(start, duration, taken):
            continue
        taken.append((start, duration))
        per_passer[item.passer] = per_passer.get(item.passer, 0) + 1
        chosen.append((start, duration, kind, item.side))
    return sorted(chosen)


def active(windows, time):
    """Reference lookup, mirrored by `activeCue` in the browser."""
    for start, duration, kind, side in windows:
        elapsed = (time - start) % LOOP
        if elapsed < duration:
            return kind, side, elapsed / duration
    return None


# --- Shipped timetables and routes -----------------------------------------


def sample_times():
    return np.arange(0, LOOP, STEP)


def train_passers():
    data = ROOT / "src/data"
    railway = json.loads((data / "railway.json").read_text())
    timetable = json.loads((data / "railway-turnbacks.json").read_text())
    station = json.loads((data / "station.json").read_text())
    times = sample_times()
    for service in station["services"]:
        name = service["id"]
        route = np.array(railway[name])[:, :3]
        length = sum(coach["length"] for coach in service["coaches"])
        parts = np.linspace(-length / 2, length / 2, math.ceil(length / 4) + 1)
        centre = train_distances(
            times,
            service["stop"],
            timetable["services"][name],
            timetable["period"],
            timetable["turnaroundSeconds"],
        )
        along = centre[:, None] + parts[None, :]
        points = np.stack(
            [np.interp(along, route[:, 0], route[:, axis]) for axis in (1, 2)], axis=-1
        )
        yield Passer(name, "train", points)


def glider_passers():
    course = json.loads((ROOT / "src/data/gliders.json").read_text())
    flight = json.loads(
        gzip.decompress((ROOT / "public/map/gliders/flight.bin").read_bytes())
    )
    track = np.array(course["track"])
    below = np.array(flight["attitudes"])[:, 0]  # screen row of the ground
    count = len(track)
    times = sample_times()
    for craft in course["fleet"]:
        sample = ((times - craft["launch"]) / course["step"]) % count
        index = np.floor(sample).astype(int)
        mix = sample - index
        following = (index + 1) % count
        x = track[index, 0] + (track[following, 0] - track[index, 0]) * mix
        y = track[index, 1] + (track[following, 1] - track[index, 1]) * mix
        ground = below[index] + (below[following] - below[index]) * mix
        yield Passer(
            craft["id"],
            "glider",
            np.stack([x, ground], axis=-1)[:, None, :],
            (ground - y) / PX_UP,
        )


def sightseeing_passer():
    """Run the camera's distance-based spline once, using the project's Node."""
    script = ROOT / "scripts/map/sightseeing-ground.mjs"
    command = [
        "node",
        "--disable-warning=MODULE_TYPELESS_PACKAGE_JSON",
        script,
        str(STEP),
    ]
    try:
        samples = json.loads(subprocess.check_output(command, timeout=30))
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Could not sample the TypeScript flight path. Check that Node.js 26 "
            f"is on PATH and run node scripts/map/sightseeing-ground.mjs {STEP}."
        ) from error
    points = np.asarray(samples, float)
    if points.shape != (len(sample_times()), 2) or not np.isfinite(points).all():
        raise ValueError("Invalid sightseeing ground track")
    return Passer("rundflug", "biplane", points[:, None, :])


def flight_greetings(visits):
    """Keep the closest onlooker when the plane passes several gardens at once."""
    chosen = []
    for resident, visit in sorted(visits, key=lambda pair: pair[1].distance):
        # 1.5 seconds along the course is about 32 metres. Let one neighbour
        # wave, then another down the street, including across the loop seam.
        if all(separation(visit.time, other.time) >= 1.5 for _, other in chosen):
            chosen.append((resident, visit))
    return chosen


def loop_track(poses, scale, route, times):
    """Ground anchors of a looping-scene route: loopPosition in the browser."""
    period = LOOP / max(1, math.floor(LOOP / route["period"] + 0.5))
    position = ((times / period + route["phase"]) % 1) * route["length"]
    pose = np.floor(position).astype(int)
    mix = (position - pose)[:, None]
    here = poses[route["offset"] + pose, :2].astype(float)
    there = poses[route["offset"] + (pose + 1) % route["length"], :2].astype(float)
    return (here + (there - here) * mix) / scale


def runner_passers():
    times = sample_times()
    runs = json.loads((ROOT / "src/data/runs.json").read_text())
    for scene in runs:
        manifest = json.loads((ROOT / f"src/data/venues/{scene}.json").read_text())
        poses = read_poses(ROOT / f"public/map/{scene}/actors.bin")
        for route in manifest["routes"]:
            points = loop_track(poses, manifest["positionScale"], route, times)
            yield Passer(f"{scene}/{route['id']}", "runner", points[:, None, :])


def hiker_passers():
    times = sample_times()
    hikers = json.loads((ROOT / "src/data/hikers.json").read_text())
    for scene, manifest in hikers.items():
        poses = read_poses(ROOT / f"public/map/{scene}/actors.bin")
        for route in manifest["routes"]:
            points = loop_track(poses, manifest["positionScale"], route, times)
            yield Passer(f"{scene}/{route['id']}", "walker", points[:, None, :])


def walker_passers():
    """The fifteen town walkers: walkerTrack in walkers.ts."""
    walks = json.loads((ROOT / "src/data/walks.json").read_text())
    poses = read_poses(ROOT / "public/map/walkers.bin")
    times = sample_times()
    for index, route in enumerate(walks["routes"]):
        last = route["length"] - 1
        preferred = [1.12, 1.36, 1.23, 1.42, 1.05][index % 5] / walks["step"]
        rest = 1.4 + (index % 4) * 0.55
        leg = fitted_period(2 * (last / preferred + rest)) / 2
        pace = last / (leg - rest)
        if index % 2:
            start = leg + (last - route["startPose"]) / pace
        else:
            start = route["startPose"] / pace
        time = (start + route.get("phaseAdvance", 0) + times) % (2 * leg)
        inward = time >= leg
        position = np.minimum(last, np.where(inward, time - leg, time) * pace)
        pose = np.floor(position).astype(int)
        offset = np.where(inward, route["returnOffset"], route["offset"])
        here = poses[offset + pose, :2].astype(float)
        there = poses[offset + np.minimum(pose + 1, last), :2].astype(float)
        points = (here + (there - here) * (position - pose)[:, None]) / walks[
            "positionScale"
        ]
        yield Passer(route["id"], "walker", points[:, None, :])


def passers():
    yield from train_passers()
    yield from glider_passers()
    yield sightseeing_passer()
    yield from runner_passers()
    yield from walker_passers()
    yield from hiker_passers()


def residents():
    """Published rows: x, y, style, phase byte and an optional spacing."""
    cells = json.loads((ROOT / "public/map/atlas-residents/cells.json").read_text())
    return [row for rows in cells.values() for row in rows]


def number(value):
    """Print a quarter-pixel coordinate as JavaScript does."""
    return str(int(value)) if value == int(value) else repr(float(value))


def actor_key(x, y):
    return f"{number(x)},{number(y)}"


def cues(rows, movers, periods):
    """Reaction windows for every resident that some mover passes."""
    from scipy.spatial import cKDTree

    anchors = np.array([row[:2] for row in rows], float)
    tree = cKDTree(metres(anchors))
    reach = max(max(e.radius, e.wild_radius) for e in EVENTS.values())
    found = {}
    for passer in movers:
        flat = metres(passer.points).reshape(-1, 2)
        nearby = {i for group in tree.query_ball_point(flat, reach) for i in group}
        visits = []
        for i in sorted(nearby):
            style = rows[i][2]
            if passer.event not in REACTIONS.get(style, {}):
                continue
            event = EVENTS[passer.event]
            wild = REACTIONS[style][passer.event] == "startle"
            radius = event.wild_radius if wild else event.radius
            for visit in passes(anchors[i], passer, radius):
                visits.append((i, visit))
        if passer.event == "biplane":
            visits = flight_greetings(visits)
        for i, visit in visits:
            found.setdefault(i, []).append(visit)
    result = {}
    for i, items in sorted(found.items()):
        x, y, style, phase = rows[i][:4]
        key = actor_key(x, y)
        windows = schedule(items, style, phase, periods, key)
        if windows:
            result[key] = (style, windows)
    return result


def encoded(result):
    actors = {}
    for key, (_, windows) in result.items():
        flat = []
        for start, duration, kind, side in windows:
            flat += [
                round(start, 3),
                round(duration, 3),
                2 * KINDS.index(kind) + (side > 0),
            ]
        actors[key] = flat
    return json.dumps({"kinds": KINDS, "actors": actors}, separators=(",", ":")) + "\n"


def main():
    rows = residents()
    result = cues(rows, list(passers()), PERIODS)
    (ROOT / "public/map/atlas-residents/cues.json").write_text(encoded(result))
    tally = {}
    for style, windows in result.values():
        for _, _, kind, _ in windows:
            tally[kind] = tally.get(kind, 0) + 1
    print(f"{len(result)} of {len(rows)} residents react;", tally)


if __name__ == "__main__":
    main()
