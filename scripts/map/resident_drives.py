"""Four continuous, scheduled journeys from the gardens west of Schlosspark."""

import gzip
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from itertools import pairwise

import numpy as np
from bridges import Deck
from raster import SCALE, C, D
from road_lanes import permission
from shapely import LineString, MultiPoint, Point
from shopping import rounded
from sources import ROOT
from traffic import path
from venue_bake import Scene
from venue_survey import elevation, pixel

FPS = 8
DATA = ROOT / "src/data"
CAR_LENGTH, CAR_WIDTH = 4.7, 2.1  # padded footprint of the 4.4 × 1.8 m models
# Each projected anchor rounds to quarter pixels. Undo the projection at its
# interpolated height to bound the ground-plane error of the two car centres.
RELATIVE_ANCHOR_ERROR = 2 * 0.125 / SCALE * math.hypot(1, 1 / C)


@dataclass(frozen=True)
class Yard:
    bay: tuple
    # Gate points lie on the appropriate OSM centreline; the baker snaps them
    # to the matching edge. Bay to gate is a short driveway or parking aisle.
    gate: tuple
    walk: tuple = ()
    apron: tuple = ()

    @property
    def approach(self):
        return self.apron or tuple((np.array(self.bay) + self.gate) / 2)


PARTY = Yard(
    (-205.0, 375.5),
    (-209.6, 373.8),
    (
        (-205.3, 374.1),
        (-212.1, 371.4),
        (-211.1, 366.0),
        (-212.6, 362.2),
        (-217.8, 357.2),
    ),
)
SHOP = Yard(
    (-30.6, 148.2),
    (-33.0, 146.0),
    (
        (-30.8, 145.3),
        # Follow the connector from the bay and the paved Kirchplatz footway
        # before joining the pedestrian-priority streets in the old centre.
        (-30.6, 146.9),
        (-25.9, 148.7),
        (-23.6, 148.3),
        (-21.0, 149.5),
        (-13.8, 151.3),
        (-11.6, 147.2),
        (-8.6, 143.1),
        (-4.2, 139.3),
        (2.2, 135.4),
        (-7.5, 127.4),
        (-24.2, 119.4),
        (-31.9, 114.2),
        (-30.3, 110.1),
        (-24.6, 102.2),
        (-17.9, 96.0),
        (-12.7, 88.6),
        (-11.6, 74.2),
        (-21.9, 73.1),
        (-22.05, 75.1),
    ),
    (-29.45, 144.15),
)


@dataclass(frozen=True)
class Trip:
    id: str
    title: str
    location: str
    home: Yard
    shade: int
    speed: float
    period: int
    via: tuple = ()
    destination: Yard | None = None
    stop: str = ""
    dwell: int = 0


TRIPS = (
    Trip(
        "kleine-feierabendrunde",
        "Kleine Feierabendrunde",
        "Gartenstraße · Fontanellato Straße",
        Yard((-115.8, 334.8), (-119.5, 342.3)),
        3,
        5.3,
        180,
        via=((-183.2, 195.8), (-101.4, 158.9)),
    ),
    Trip(
        "grosse-landpartie",
        "Sonntagsrunde am Zellersee",
        "Gartenstraße · St. Anna · Seestraße",
        Yard((-187.0, 331.0), (-193.3, 328.7)),
        1,
        7.1,
        360,
        via=(
            (-590.0, 383.0),
            (-601.0, 271.2),
            (-627.8, 94.7),
            (-711.3, 111.1),
            (-647.1, 252.2),
            (-601.0, 271.2),
            (-590.0, 383.0),
            (-484.4, 321.7),
            (-498.0, 159.8),
            (-531.0, 83.3),
            (-563.2, 136.0),
            (-531.0, 199.0),
            (-528.9, 319.4),
        ),
    ),
    Trip(
        "einkauf-im-viertel",
        "Ein Mitbringsel vom Einkauf",
        "Gartenstraße · Herrenstraße 7",
        Yard((-99.0, 346.0), (-101.4, 351.0)),
        5,
        6.1,
        450,
        via=((-64.0, 67.0), (-13.8, 88.0)),
        destination=SHOP,
        stop="Einkauf in der Herrenstraße",
        dwell=16,
    ),
    Trip(
        "besuch-beim-gartenfest",
        "Zu Besuch beim Gartenfest",
        "Gartenstraße · Blumenstraße",
        Yard((-131.0, 398.0), (-128.3, 391.5)),
        0,
        4.7,
        180,
        destination=PARTY,
        stop="Zu Besuch beim Gartenfest",
        dwell=28,
    ),
)


class Roads:
    """Connect all requested gates to directed, permitted neighbourhood streets."""

    def __init__(self):
        features = json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        ways = []
        for tags, rings in features:
            if tags.get("highway") not in {
                "residential",
                "living_street",
                "unclassified",
            }:
                continue
            line = LineString(rings[0])
            if line.distance(Point(-210, 280)) > 850:
                continue
            if tags.get("osm_id") == 215456209:
                # The road atlas already carries this St. Anna span. Sample its
                # surveyed landing heights below before enabling crossing.
                tags = {**tags, "bridge": "no"}
            directions = [
                reverse for reverse in (False, True) if permission(tags, reverse)
            ]
            if directions:
                ways.append((line, directions, tags.get("osm_id")))
        self.anchors = {}
        splits = defaultdict(lambda: defaultdict(list))
        anchors = {p for t in TRIPS for p in (t.home.gate, *t.via)}
        anchors.update(t.destination.gate for t in TRIPS if t.destination)
        for anchor in sorted(anchors):
            p = Point(anchor)
            i = min(range(len(ways)), key=lambda k: ways[k][0].distance(p))
            line = ways[i][0]
            xy = tuple(line.interpolate(line.project(p)).coords[0])
            if math.dist(anchor, xy) > 2:
                raise ValueError(f"No public street at {anchor}: {xy}")
            pts = list(line.coords)
            j = min(
                range(len(pts) - 1),
                key=lambda k: LineString(pts[k : k + 2]).distance(Point(xy)),
            )
            # Use the original node when a via already coincides with it.
            for endpoint in pts[j : j + 2]:
                if math.dist(endpoint, xy) < 0.01:
                    xy = endpoint
            self.anchors[anchor] = xy
            splits[i][j].append(xy)
        self.graph = defaultdict(set)
        self.narrow = set()
        for i, (line, directions, way_id) in enumerate(ways):
            pts = list(line.coords)
            for k, (a, b) in enumerate(pairwise(pts)):
                sequence = [
                    a,
                    *sorted(splits[i][k], key=lambda xy: math.dist(a, xy)),
                    b,
                ]
                for left, right in pairwise(sequence):
                    if left != right:
                        for reverse in directions:
                            origin, end = (right, left) if reverse else (left, right)
                            self.graph[origin].add(end)
                            # The west-side carports project into the narrow
                            # Gartenstraße spur; cars there share the middle.
                            if way_id in {88927921, 75779745}:
                                self.narrow.add((origin, end))

    def route(self, start, end, via):
        points = []
        for a, b in pairwise([start, *via, end]):
            segment = path(self.graph, self.anchors[a], self.anchors[b])
            points.extend(segment if not points else segment[1:])
        pts = np.array(points)
        delta = np.diff(pts, axis=0)
        tangent = delta / np.linalg.norm(delta, axis=1)[:, None]
        cosines = np.sum(tangent[1:] * tangent[:-1], axis=1)
        if cosines.min() < -0.97:
            raise ValueError(f"Unconnected turn near {pts[cosines.argmin() + 1]}")
        # A local miter follows the driver's right-hand lane even on circuits
        # that return along the same road. GEOS offsets can trim such overlaps.
        normals = np.column_stack((tangent[:, 1], -tangent[:, 0]))
        corners = (normals[:-1] + normals[1:]) / np.maximum(0.8, 1 + cosines[:, None])
        widths = np.array(
            [
                0.6 if (tuple(a), tuple(b)) in self.narrow else 1.3
                for a, b in pairwise(pts)
            ]
        )
        width = np.r_[widths[0], np.minimum(widths[:-1], widths[1:]), widths[-1]]
        return pts + np.vstack([normals[0], corners, normals[-1]]) * width[:, None]


class Movement:
    def __init__(self, roads, start, end, via, speed):
        lane = roads.route(start.gate, end.gate, via)
        forward = (lane[1] - lane[0]) / np.linalg.norm(lane[1] - lane[0])
        # Back out onto the departure lane, straighten, then drive forward.
        self.reverse = rounded(
            [start.bay, start.approach, lane[0], lane[0] - 3.8 * forward], 2.4
        )
        self.forward = rounded(
            [self.reverse.coords[-1], *lane, end.approach, end.bay], 2.2
        )
        self.backing = self.reverse.length / 1.7
        self.speed = speed
        self.cruise = self.forward.length / speed + 1.5
        self.duration = self.backing + 0.7 + self.cruise

    def at(self, t):
        if t < self.backing + 0.7:
            return pose(self.reverse, min(t * 1.7, self.reverse.length), reverse=True)
        s = min(t - self.backing - 0.7, self.cruise)
        if s < 1.5:
            distance = self.speed * s**2 / 3
        elif s > self.cruise - 1.5:
            distance = self.forward.length - self.speed * (self.cruise - s) ** 2 / 3
        else:
            distance = self.speed * (s - 0.75)
        return pose(self.forward, distance)


def pose(line, distance, reverse=False):
    d = np.clip(distance, 0, line.length)
    xy = line.interpolate(d).coords[0]
    a = line.interpolate(max(0, d - 0.1))
    b = line.interpolate(min(line.length, d + 0.1))
    angle = math.atan2(b.y - a.y, b.x - a.x) + (math.pi if reverse else 0)
    return *xy, angle


class Schedule:
    def __init__(self, roads, trip):
        self.trip = trip
        self.outward = Movement(
            roads, trip.home, trip.destination or trip.home, trip.via, trip.speed
        )
        self.returning = None
        self.walk = None
        if trip.destination:
            self.walk = rounded(trip.destination.walk, 0.45)
            self.returning = Movement(
                roads, trip.destination, trip.home, (), trip.speed
            )
        self.walk_time = self.walk.length / 1.35 if self.walk else 0
        self.at_bay = self.outward.duration
        self.leaving = self.at_bay + (
            2 * self.walk_time + trip.dwell + 2 if self.walk else 0
        )
        self.home = self.leaving + (self.returning.duration if self.returning else 0)
        if self.home > trip.period - 3:
            raise ValueError(
                f"{trip.id} needs more than {trip.period}s (home at {self.home:.2f})"
            )

    def car(self, s):
        if s < self.at_bay:
            return self.outward.at(s)
        if self.returning and s >= self.leaving:
            return self.returning.at(min(self.returning.duration, s - self.leaving))
        return self.outward.at(self.at_bay)

    def driver(self, t):
        # The shopper takes a real bag back; the guest stays with the hosts on
        # the lawn for the complete visit. Indoor shopping hides only the driver.
        s = t - self.at_bay - 1
        if s < 0 or s >= 2 * self.walk_time + self.trip.dwell:
            return None
        if s < self.walk_time:
            return *pose(self.walk, s * 1.35), "courier", round(s * 10) % 12
        if s < self.walk_time + self.trip.dwell:
            if self.trip.destination == PARTY:
                return *pose(self.walk, self.walk.length), "courier", round(s * 3) % 12
            return None
        d = (2 * self.walk_time + self.trip.dwell - s) * 1.35
        return (
            *pose(self.walk, d, reverse=True),
            "basket" if self.trip.destination == SHOP else "courier",
            round(s * 10) % 12,
        )


def camera_track(points, step=1 / FPS):
    """Time-sensitive simplification keeps waits and bends within 0.35 native pixels."""

    def simplify(first, last):
        span = np.arange(last - first + 1)[:, None] / (last - first)
        prediction = points[first] + span * (points[last] - points[first])
        errors = np.linalg.norm(prediction - points[first : last + 1], axis=1)
        mid = int(errors.argmax())
        if errors[mid] <= 0.35:
            return [first]
        return simplify(first, first + mid) + simplify(first + mid, last)

    return [
        [i * step, *points[i].tolist()]
        for i in [*simplify(0, len(points) - 1), len(points) - 1]
    ]


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")


@cache
def anna_bridge():
    features = json.loads(
        gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
    )
    tags, rings = next((t, r) for t, r in features if t.get("osm_id") == 215456209)
    return Deck(tags, rings[0], lambda x, y: elevation(*pixel((x, y))))


def bake(schedule, samples, shift):
    t = schedule.trip
    scene = Scene("resident-drive-" + t.id)
    car, driver, positions = [], [], []
    for i, (x, y, angle) in enumerate(samples):
        u, v = pixel((x, y))
        lift = 0
        if -246 < x < -218 and 289 < y < 313:
            deck = anna_bridge()
            distance = deck.line.project(Point(x, y))
            if (
                0 < distance < deck.line.length
                and deck.line.distance(Point(x, y)) < 3.5
            ):
                lift = deck.height(distance) + 0.03 - elevation(u, v)
        pos = (round(u * 4) / 4, round((v - SCALE * D * lift) * 4) / 4)
        positions.append(pos)
        car.append((u, v, "tour-car", t.shade, round(angle * 32 / math.tau), 0, lift))
        if schedule.walk:
            p = schedule.driver(i / FPS)
            if p is None:
                driver.append((*pos, None, t.shade, 0, 0, 0))
            else:
                x, y, a, role, phase = p
                driver.append(
                    (*pixel((x, y)), role, t.shade, round(a * 32 / math.tau), phase, 0)
                )
    scene.track(t.id, t.period, car)
    if driver:
        scene.track(t.id + "-driver", t.period, driver)
    # Published paused links and parked calls must show an actual car, even
    # when a canopy partially clips its silhouette. Motion under roofs is fine.
    frames = list(scene.frames)
    times = [shift, t.period - 1]
    if t.destination:
        times.append(schedule.at_bay + 1)
    for sec in times:
        frame = np.frombuffer(
            scene.records, "<u2", count=1, offset=round(sec * FPS) * 6 + 4
        )[0]
        if (np.frombuffer(frames[frame][0], np.uint8)[3::4] > 60).sum() < 65:
            raise ValueError(
                f"{t.id}: hidden car in parked or opening view at {sec:.2f} s"
            )
    for route in scene.routes:
        route["phase"] = shift / t.period
    view = scene.save(
        positions[shift * FPS],
        manifest=DATA / "resident-drives" / (t.id + ".json"),
        sheet_name="actors.rgba.webp",
    )
    stops = []
    if t.destination:
        stops.append(
            {
                "start": round(schedule.at_bay, 3),
                "end": round(schedule.leaving, 3),
                "label": t.stop,
                "point": list(pixel(t.destination.bay)),
            }
        )
    stops.append(
        {
            "start": round(schedule.home, 3),
            "end": t.period,
            "label": "Wieder daheim",
            "point": positions[0],
        }
    )
    previous_end = 0
    for stop in stops:
        start, end = stop["start"], stop["end"]
        if not previous_end <= start < end <= t.period:
            raise ValueError(f"{t.id}: invalid parking interval {start}–{end}")
        parked = np.array(positions[math.ceil(start * FPS) : math.ceil(end * FPS)])
        if not len(parked) or np.any(
            np.linalg.norm(parked - stop["point"], axis=1) > math.sqrt(2) / 8 + 1e-8
        ):
            raise ValueError(
                f"{t.id}: car leaves its marked bay during {stop['label']}"
            )
        previous_end = end
    walking = None
    if schedule.walk:
        times = np.linspace(
            0, schedule.walk_time, math.ceil(schedule.walk_time * FPS) + 1
        )
        path_xy = np.array(
            [
                np.round(pixel(schedule.walk.interpolate(t * 1.35).coords[0]), 2)
                for t in times
            ]
        )
        walking = {
            "start": schedule.at_bay + 1,
            "dwell": t.dwell,
            "outside": t.destination == PARTY,
            "track": camera_track(path_xy, times[1]),
        }
    return dict(
        walking=walking,
        id=t.id,
        title=t.title,
        location=t.location,
        phase=shift,
        period=t.period,
        camera=camera_track(np.array([*positions, positions[0]])),
        stops=stops,
        **view,
    )


@cache
def contact_region(heading_a, heading_b):
    """Relative centre positions at which two oriented car footprints touch."""

    def corners(heading):
        angle = heading * math.tau / 32
        front = np.array([math.cos(angle), math.sin(angle)]) * CAR_LENGTH / 2
        side = np.array([-math.sin(angle), math.cos(angle)]) * CAR_WIDTH / 2
        return np.array([front + side, front - side, -front + side, -front - side])

    # The Minkowski difference of two convex rectangles is the convex hull of
    # all differences between their corners.
    points = corners(heading_a)[:, None, :] - corners(heading_b)[None, :, :]
    return MultiPoint(points.reshape(-1, 2)).convex_hull


def overlaps(first, second):
    # Each pair repeats after the LCM of its two periods in authored samples.
    # A third car with a relatively prime period cannot lengthen this check.
    period = math.lcm(len(first), len(second))
    a = np.tile(first, (period // len(first), 1))
    b = np.tile(second, (period // len(second), 1))
    start = a[:, :2] - b[:, :2]
    end = np.roll(start, -1, axis=0)
    step = end - start
    speed2 = np.sum(step**2, axis=1)
    closest = np.clip(-np.sum(start * step, axis=1) / np.where(speed2, speed2, 1), 0, 1)
    distance = np.linalg.norm(start + closest[:, None] * step, axis=1)
    radius_sum = math.hypot(CAR_LENGTH, CAR_WIDTH) + RELATIVE_ANCHOR_ERROR
    for i in np.flatnonzero(distance <= radius_sum):
        # streetSprite switches between the two baked headings at the midpoint.
        # Conservatively allow either heading anywhere along the whole segment,
        # including a rounding tie where only one sprite switches frames.
        j = (i + 1) % period
        headings_a = {round(a[k, 2] * 32 / math.tau) % 32 for k in (i, j)}
        headings_b = {round(b[k, 2] * 32 / math.tau) % 32 for k in (i, j)}
        swept = MultiPoint((start[i], end[i])).convex_hull
        for heading_a in headings_a:
            for heading_b in headings_b:
                region = contact_region(heading_a, heading_b)
                if swept.distance(region) <= RELATIVE_ANCHOR_ERROR:
                    return True
    return False


def main():
    (DATA / "resident-drives").mkdir(exist_ok=True)
    roads = Roads()
    schedules = [Schedule(roads, trip) for trip in TRIPS]
    samples = [
        np.array([s.car(i / FPS) for i in range(s.trip.period * FPS)])
        for s in schedules
    ]
    playback = []
    manifest = []
    for s, poses, preferred in zip(schedules, samples, [5, 10, 28, 43], strict=True):
        if (
            np.max(np.linalg.norm(np.diff(poses[:, :2], axis=0), axis=1))
            > s.trip.speed / FPS + 0.2
        ):
            raise ValueError(f"Disconnected journey: {s.trip.id}")
        if np.linalg.norm(poses[0, :2] - poses[-1, :2]) > 0.01:
            raise ValueError(f"Discontinuous wrap: {s.trip.id}")
        for offset in range(s.trip.period):
            phase = (preferred + offset) % s.trip.period
            stream = np.roll(poses, -phase * FPS, axis=0)
            if all(not overlaps(other, stream) for other in playback):
                break
        else:
            raise ValueError(f"No collision-free slot for {s.trip.id}")
        playback.append(stream)
        print(
            s.trip.id, "returns home at", round(s.home), "s; phase", phase, flush=True
        )
        manifest.append(bake(s, poses, phase))
    write_json(DATA / "resident-drives.json", manifest)


if __name__ == "__main__":
    main()
