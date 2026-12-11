"""Bake shopping trips on the four forecourts in the illustrated survey edition."""

import json
import math
import struct
import sys
from functools import cache

import numpy as np
from authored_traffic import FPS, overlaps, reserve, schedule_phase, write_reservations
from driver_journeys import write_journeys
from lossless_webp import save_lossless_webp
from PIL import Image, ImageDraw, ImageFont
from pose_stream import write_poses
from raster import WIDTH, draw_face
from region_scene import SpatialIndex, Terrain, add_survey
from regional_traffic import BLOCK, road_surface, survey_depth
from shapely import LineString, box
from sources import CACHE, ROOT
from traffic import car
from venue_models import SIZE, artwork
from world_time import WORLD_LOOP_SECONDS

# Local metres, rotated onto each car park, relative to a modelled entrance. Each row has
# a first bay centre, 2.85 m spacing along +y and a parked-car occupancy mask.
SITES = {
    "feneberg": {
        "origin": (5.0, -355.6),
        "angle": 0,
        "name": "Feneberg",
        "colours": ("fff4de", "be302a"),
        "sign": (-20, 13),
        "carts": (-6.1, 8),
        "rows": [
            (-15, 14, "1203041"),
            (-4.2, 14, "0310002"),
            (1.3, 14, "1002300"),
            (14, 14, "3100201"),
            (-15, 49, "013012"),
            (1.3, 49, "100310"),
        ],
        "arrival": [(-31, 39.5), (-8.1, 39.5), (-8.1, 22.55)],
        "visitor_bays": {"customer": (1, 3), "hotel": (0, 2), "waiting": (1, 0)},
        "local_aisle": -10.1,
        "shopper_period": 72,
        # Clear both sides of the incoming hotel's tight west-row manoeuvre.
        "relocated": {(0, 1): (0, 4), (0, 3): (2, 1)},
        "walk": [(-4.2, 21.3), (-7.35, 21.3), (-7.35, 7.3), (0, 3), (0, -0.5)],
        "other": [(14, 15.3), (10.4, 15.3), (10.4, 6), (0, 3), (0, -0.5)],
        "station": (15, 10),
        "focus": (-2, 23),
    },
    "aldi": {
        "origin": (747.3, -1566.9),
        "angle": -5.7,
        "name": "ALDI SÜD",
        "colours": ("234a74", "fff4dd"),
        "sign": (10.5, -7.0),
        "carts": (4, -4.5),
        "outward": (0, -1),
        "rows": [
            (-10.2, -64, "10301000214030301"),
            (-3.8, -64, "30021001000301002"),
            (8.5, -64, "01200140301000200"),
            (15.2, -64, "20301000000200102"),
        ],
        "arrival": [(28, -11.6), (2.8, -11.6), (2.8, -38.35)],
        "visitor_bays": {"customer": (2, 9), "errand": (1, 14), "waiting": (1, 1)},
        "local_turn": 1.6,
        "shopper_timetable": (72, 42),
        "walk": [(8.5, -37.1), (3.8, -37.1), (3.8, -11), (0, -4), (0, 0.5)],
        "other": [(-3.8, -19.7), (0.2, -19.7), (0.2, -10), (0, -4), (0, 0.5)],
        "focus": (2, -21),
    },
    "netto": {
        "origin": (789.9, -207.2),
        "outward": (-1, 0),
        "angle": 3.4,
        "name": "Netto",
        "colours": ("f6c742", "ac322c"),
        "sign": (-2.0, 10),
        "carts": (-1.6, 5),
        "rows": [
            (-10.3, -22, "1003102003010"),
            (-20.9, -22, "2030140010201"),
        ],
        "arrival": [(-56, 20.8), (-27.3, 20.8), (-27.3, -13.45)],
        "visitor_bays": {"customer": (1, 3), "errand": (1, 11), "waiting": (1, 1)},
        "local_turn": 2.2,
        "shopper_timetable": (80, 5.5),
        "walk": [
            (-20.9, -12.15),
            (-17.5, -12.15),
            (-16.4, -9.0),
            (-6.5, -9.0),
            (-4, -2.0),
            (0.7, 0),
        ],
        "other": [(-10.3, -20.7), (-6.3, -20.7), (-5.1, -8), (-3.4, -2), (0.7, 0)],
        "focus": (-15, -1),
    },
    "edeka": {
        "origin": (698.8, -145.0),
        "angle": -86,
        "name": "EDEKA",
        "colours": ("245487", "ffe04f"),
        "sign": (-2, 6),
        "carts": (2, 4),
        "flowers": (1, 2.7),
        "rows": [(-1.5, 10, "1200301"), (-13.4, 10, "3102010"), (-29, 9.5, "0210320")],
        "arrival": [(-7, 34), (-7, 18.55)],
        "visitor_bays": {"customer": (0, 3), "errand": (1, 6), "waiting": (0, 5)},
        "local_aisle": -8.0,
        "shopper_timetable": (72, 3.5),
        "walk": [(-1.5, 17.3), (-4.6, 17.3), (-4.6, 5), (0, 2), (0, -0.5)],
        "other": [(-13.4, 11.3), (-10, 11.3), (-10, 4), (0, 2), (0, -0.5)],
        "focus": (-8, 14),
    },
}
PAINTS = ["a74f37", "507c85", "d7c7a6", "637b59"]
DECOR_DENSITY = 8
ACTOR_DENSITY = 6


def parking_bay(site, visitor):
    reservations = site["visitor_bays"]
    row, slot = reservations[visitor]
    x, y, occupancy = site["rows"][row]
    if occupancy[slot] != "0" or list(reservations.values()).count((row, slot)) != 1:
        raise ValueError(
            f"{site['name']}: parking bay {row}/{slot} is already occupied"
        )
    return x, round(y + slot * 2.85, 2)


def arrival_route(site):
    return [*site["arrival"], parking_bay(site, "customer")]


def parked_spaces(site):
    rows = site["rows"]
    claimed = set()
    for row, (_, _, mask) in enumerate(rows):
        for i, slot in enumerate(mask):
            if slot != "0":
                place, bay = site.get("relocated", {}).get((row, i), (row, i))
                x, y, occupancy = rows[place]
                if (place, bay) != (row, i) and (
                    occupancy[bay] != "0"
                    or (place, bay) in site["visitor_bays"].values()
                ):
                    raise ValueError(f"{site['name']}: relocation uses occupied bay")
                if (place, bay) in claimed:
                    raise ValueError(
                        f"{site['name']}: two parked cars claim bay {place}/{bay}"
                    )
                claimed.add((place, bay))
                angle = math.radians(site["angle"] + (180 if (i + row) % 3 else 0))
                yield (
                    row,
                    i,
                    (x, y + bay * 2.85),
                    PAINTS[int(slot) - 1],
                    angle,
                    i % 4 == 0,
                )


class Court:
    def __init__(self, site, terrain, height, town, tile, timetable):
        self.site = site
        self.walks = [rounded(site[key], 0.7) for key in ("walk", "other")]
        a = math.radians(site["angle"])
        self.axes = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        self.terrain, self.height = terrain, height
        pts = [site["sign"], *site["walk"], *arrival_route(site), *site["other"]]
        for stages in timetable[:2]:
            for _, line, *_ in stages:
                pts.extend(line.coords)
        for x, y, mask in site["rows"]:
            pts.extend([(x, y), (x, y + len(mask) * 2.85)])
        u, v, _ = self.surface(pts)
        self.left, self.top = np.floor([u.min() - 18, v.min() - 26]).astype(int)
        self.width, self.tall = np.ceil(
            [u.max() + 18 - self.left, v.max() + 16 - self.top]
        ).astype(int)
        d = DECOR_DENSITY
        xs = self.left + (np.arange(self.width * d) + 0.5) / d
        ys = self.top + (np.arange(self.tall * d) + 0.5) / d
        if xs.max() < WIDTH:
            scale = town.shape[1] // WIDTH
            self.depth = town[
                np.ix_((ys * scale).astype(int), (xs * scale).astype(int))
            ].copy()
        else:
            self.depth = np.empty((len(ys), len(xs)), np.float32)
            for bx in np.unique(xs.astype(int) // BLOCK):
                for by in np.unique(ys.astype(int) // BLOCK):
                    z, l, t = tile(bx, by)
                    ix, iy = (
                        xs.astype(int) // BLOCK == bx,
                        ys.astype(int) // BLOCK == by,
                    )
                    self.depth[np.ix_(iy, ix)] = z[
                        np.ix_(
                            ((ys[iy] - t) * 2).astype(int),
                            ((xs[ix] - l) * 2).astype(int),
                        )
                    ]
        self.rgb = np.zeros((*self.depth.shape, 3), np.uint8)

    def surface(self, points):
        xy = np.asarray(points) @ self.axes + self.site["origin"]
        return road_surface(self.terrain, self.height, xy)[:3]

    def face(self, vertices, colour):
        v = np.asarray(vertices)
        xy = v[:, :2] @ self.axes + self.site["origin"]
        z = self.surface(v[:, :2])[2] + v[:, 2]
        draw_face(
            self.rgb,
            self.depth,
            np.column_stack((xy, z)),
            [[0, i, i + 1] for i in range(1, len(z) - 1)],
            np.array(tuple(bytes.fromhex(colour)), float),
            offset=(self.left, self.top),
            density=DECOR_DENSITY,
        )

    def box(self, x, y, w, h, z, top, colour, side):
        # Check the whole stand, post or trolley, including protruding
        # handles. A shopper must be able to pass carrying a bag at one side.
        footprint = box(x, y, x + w, y + h)
        if any(path.distance(footprint) < 0.55 for path in self.walks):
            raise ValueError(
                f"{self.site['name']}: obstacle in walking route at {x},{y}"
            )
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
            self.face([(*a, z), (*b, z), (*b, top), (*a, top)], side)
        self.face([(*p, top) for p in corners], colour)

    def parked_shadow(self, x, y):
        contour = [
            (-2.0, -0.72),
            (-1.75, -0.98),
            (1.72, -0.98),
            (2.15, -0.65),
            (2.15, 0.62),
            (1.75, 0.95),
            (-1.82, 0.95),
            (-2.06, 0.65),
        ]
        self.face([(x + u + 0.36, y + v + 0.28, 0.08) for u, v in contour], "585449")

    def sign(self):
        # A two-post sign with original typesetting. Turn the printed face
        # along the camera's horizontal axis for legibility at miniature scale.
        x, y = self.site["sign"]
        bg, ink = self.site["colours"]
        direction = np.array([0.9063, -0.4226]) @ self.axes.T

        def at(u, z):
            return (*(np.array([x, y]) + direction * u), z)

        for u in (-1.2, 1.2):
            a, b, _ = at(u, 0)
            self.box(a - 0.1, b - 0.1, 0.20, 0.20, 0, 2.12, "bfc5bb", "788078")
        self.face([at(-2.2, 2.1), at(2.2, 2.1), at(2.2, 4.0), at(-2.2, 4.0)], bg)
        font = ImageFont.truetype(
            ROOT
            / "node_modules/@fontsource/dm-sans/files/dm-sans-latin-700-normal.woff",
            24,
        )
        name = self.site["name"]
        box = font.getbbox(name)
        mask = Image.new("1", (box[2] - box[0], box[3] - box[1]))
        ImageDraw.Draw(mask).text((-box[0], -box[1]), name, fill=1, font=font)
        # One quad per contiguous run of ink on the sign face.
        for row, bits in enumerate(np.array(mask)):
            edges = np.flatnonzero(np.diff(np.r_[False, bits, False]))
            for i, j in edges.reshape(-1, 2):
                l, r = -1.88 + 3.76 * i / mask.width, -1.88 + 3.76 * j / mask.width
                top = 3.67 - 1.10 * row / mask.height
                self.face(
                    [
                        at(l, top),
                        at(r, top),
                        at(r, top - 1.1 / mask.height),
                        at(l, top - 1.1 / mask.height),
                    ],
                    ink,
                )

    def furnish(self):
        for x, y, mask in self.site["rows"]:
            for i in range(len(mask) + 1):
                line = y + (i - 0.5) * 2.85
                self.face(
                    [
                        (x - 2.45, line, 0.065),
                        (x + 2.45, line, 0.065),
                        (x + 2.45, line + 0.12, 0.065),
                        (x - 2.45, line + 0.12, 0.065),
                    ],
                    "e5dfc8",
                )
        for _, _, (x, y), _, _, _ in parked_spaces(self.site):
            self.parked_shadow(x, y)
        # Glazed entrance and shallow canopy on the parking-facing wall.
        outward = np.array(self.site.get("outward", (0, 1)))
        across = np.array([outward[1], -outward[0]])

        def vertex(u, v, h):
            return (*(across * u + outward * v), h)

        def panel(u, v, w, low, high, colour):
            self.face(
                [
                    vertex(u, v, low),
                    vertex(u + w, v, low),
                    vertex(u + w, v, high),
                    vertex(u, v, high),
                ],
                colour,
            )

        panel(-2.2, 0.35, 4.4, 0, 2.95, "c2c7c0")
        for u in (-2.05, -1.05, 0.05, 1.05):
            panel(u, 0.41, 0.92, 0.16, 2.60, "527078")
            panel(u, 0.47, 0.92, 1.12, 1.19, "d1cdb7")
        self.face(
            [
                vertex(-2.6, 0.1, 3.3),
                vertex(2.6, 0.1, 3.3),
                vertex(2.6, 2.05, 3.3),
                vertex(-2.6, 2.05, 3.3),
            ],
            "b9b9ac",
        )
        panel(-2.6, 2.05, 5.2, 2.92, 3.30, self.site["colours"][0])
        self.sign()
        # A small trolley return, including nested wire baskets and handle bars.
        x, y = self.site["carts"]
        for i in range(5):
            cy = y + 0.42 * i
            for dx in (0.03, 0.53):
                # The rear casters and uprights sit beneath the handle.
                # Only the leading trolley's front is exposed.
                for dy in (0.02, 0.64) if i == 4 else (0.02,):
                    self.box(x + dx, cy + dy, 0.06, 0.11, 0, 0.13, "586362", "394748")
                    self.box(
                        x + dx,
                        cy + dy,
                        0.06,
                        0.06,
                        0.12,
                        0.96 if dy < 0.1 else 0.82,
                        "bfc9c3",
                        "738885",
                    )
                self.box(x + dx, cy, 0.06, 0.75, 0.15, 0.20, "a5b3b0", "738885")
            self.box(x, cy, 0.62, 0.75, 0.45, 0.82, "bdc6bf", "929f9b")
            self.box(x + 0.05, cy + 0.06, 0.52, 0.64, 0.82, 0.83, "7a8e8d", "82998d")
            self.box(x - 0.04, cy, 0.70, 0.08, 0.90, 1.0, *self.site["colours"])
        if stand := self.site.get("flowers"):
            x, y = stand
            for i, petals in enumerate(["d6a652", "bb6b67", "d6c6d6"]):
                u = x + i * 0.65
                self.box(u, y, 0.54, 0.56, 0, 0.42, "70825e", "53624b")
                for a, b in [(0.08, 0.12), (0.25, 0.33), (0.35, 0.17)]:
                    self.box(u + a, y + b, 0.14, 0.12, 0.42, 0.64, petals, "718458")
        if station := self.site.get("station"):
            x, y = station
            self.box(x, y, 1, 0.65, 0, 1.85, "e8e7d8", "d0d5c9")
            self.box(x + 0.15, y - 0.06, 0.7, 0.08, 0.95, 1.65, "566663", "3b5155")
            self.box(x + 0.82, y - 0.08, 0.13, 0.10, 0.55, 1.18, "468a69", "39664f")

    def save_decor(self, folder):
        alpha = np.uint8(self.rgb.any(axis=2)) * 255
        alpha[np.all(self.rgb == [88, 84, 73], axis=2)] = 62
        rgba = Image.fromarray(np.dstack((self.rgb, alpha)))
        return save_decor_tiles(
            folder, rgba, self.left, self.top, self.width, self.tall
        )


def save_decor_tiles(folder, rgba, left, top, width, height):
    save_lossless_webp(
        rgba.resize((width * 2, height * 2), Image.Resampling.LANCZOS),
        folder / "forecourt.rgba.webp",
    )
    tiles = []
    d = DECOR_DENSITY
    for x in range(0, width, 64):
        for y in range(0, height, 64):
            part = rgba.crop(
                (
                    x * d,
                    y * d,
                    min(x + 64, width) * d,
                    min(y + 64, height) * d,
                )
            )
            if rect := part.getbbox():
                name = f"detail-{x}-{y}.webp"
                part.crop(rect).save(folder / name, lossless=True)
                tiles.append(
                    {
                        "path": f"{folder.name}/{name}",
                        "left": left + x + rect[0] / d,
                        "top": top + y + rect[1] / d,
                        "width": (rect[2] - rect[0]) / d,
                        "height": (rect[3] - rect[1]) / d,
                    }
                )
    return tiles


def rounded(points, radius):
    coords = np.array(points, float)
    result = [coords[0]]
    for a, b, c in zip(coords, coords[1:], coords[2:]):
        ab, bc = a - b, c - b
        r = min(radius, np.linalg.norm(ab) * 0.48, np.linalg.norm(bc) * 0.48)
        p, q = b + r * ab / np.linalg.norm(ab), b + r * bc / np.linalg.norm(bc)
        for t in np.linspace(0, 1, 13):
            result.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return LineString([*result, coords[-1]])


@cache
def art(role, heading, stride, returning):
    d = ACTOR_DENSITY
    if role == "car":
        rgb, z = car(heading * math.tau / 32, (130, 151, 162), False, d)
        return np.dstack((rgb, np.uint8(z > -99) * 255)), z
    # Draw the same person in both directions. Their full bag appears
    # only on leaving the shop. Retain the compact 18-pixel forecourt cell.
    rgba, z = artwork("basket" if returning else "shopper", role, heading, stride, d)
    pad = (SIZE - 18) * d // 2
    return rgba[pad:-pad, pad:-pad].copy(), z[pad:-pad, pad:-pad].copy()


def check_bay_clearance(site, paths):
    for _, _, (x, y), _, _, _ in parked_spaces(site):
        parked = box(x - 2.2, y - 0.92, x + 2.2, y + 0.92)
        for path, clearance in paths:
            if path.distance(parked) < clearance:
                raise ValueError(
                    f"{site['name']}: route crosses occupied bay at {x}, {y}"
                )


def travel_stages(site, start, end):
    aisle_x = site.get("local_aisle", site["arrival"][-1][0])
    turn = site.get("local_turn", 2.7)
    direction = math.copysign(1, end[1] - start[1])
    backing = (aisle_x, start[1] - direction * 4.3)
    reverse = rounded([start, (aisle_x, start[1]), backing], turn)
    forward = rounded([backing, (aisle_x, end[1]), end], turn)
    return [
        move(reverse, reverse.length / 1.6, reverse=True),
        move(forward, forward.length / 2.5),
    ]


def move(line, time, reverse=False, returning=False):
    a, b = (line.length, 0) if returning else (0, line.length)
    return time, line, a, b, reverse, True


def hold(line, time, at, visible):
    return time, line, at, at, False, visible


def stage_pose(stages, time):
    for duration, line, start, end, backwards, visible in stages:
        if time <= duration:
            break
        time -= duration
    dist = start + (end - start) * min(time, duration) / duration
    xy = line.interpolate(dist).coords[0]
    a, b = [
        np.array(line.interpolate(np.clip(dist + delta, 0, line.length)).coords[0])
        for delta in (-0.05, 0.05)
    ]
    angle = math.atan2(*(b - a)[::-1]) + (math.pi if backwards else 0)
    return xy, angle, visible, dist, end < start


def plan_customer(key, site, reservations):
    walk, other = (rounded(site[key], 0.7) for key in ("walk", "other"))
    home = parking_bay(site, "waiting")
    destination = parking_bay(site, "customer")
    outward, returning = (
        travel_stages(site, home, destination),
        travel_stages(site, destination, home),
    )
    check_bay_clearance(
        site,
        [(walk, 0.22), (other, 0.22)]
        + [(stage[1], 0.95) for stage in outward + returning],
    )
    entry, exit_lane = outward[-1][1], returning[-1][1]
    drive_time = sum(stage[0] for stage in outward)
    walking = walk.length / 1.25
    dwell = 2 + walking * 2 + 19 + 2
    car_trip = [
        *outward,
        hold(entry, dwell, entry.length, True),
        *returning,
        hold(exit_lane, 4, exit_lane.length, True),
    ]
    driver_trip = [
        hold(walk, drive_time + 2, 0, False),
        move(walk, walking),
        hold(walk, 19, walk.length, False),
        move(walk, walking, True, True),
        hold(walk, sum(stage[0] for stage in returning) + 6, 0, False),
    ]
    trip_duration = sum(stage[0] for stage in car_trip)
    length = math.ceil(trip_duration * FPS) + 1
    angle = math.radians(site["angle"])
    axes = np.array(
        [[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]]
    )

    def ground(xy):
        return np.asarray(xy) @ axes + site["origin"]

    samples = np.array(
        [
            (*ground(xy), heading + angle)
            for xy, heading, _, _, _ in (
                stage_pose(car_trip, min(i / FPS, trip_duration)) for i in range(length)
            )
        ]
    )
    if np.linalg.norm(samples[0, :2] - samples[-1, :2]) > 1e-8:
        raise ValueError(f"{site['name']}: local car must return to its bay")
    if len(samples) > WORLD_LOOP_SECONDS * FPS:
        raise ValueError(f"{site['name']}: local customer exceeds the world loop")
    if (
        np.max(np.linalg.norm(np.diff(samples[:, :2], axis=0), axis=1))
        > 2.5 / FPS + 1e-3
    ):
        raise ValueError(f"{site['name']}: disconnected local customer path")
    home_yaw = (samples[-1, 2] - samples[0, 2] + math.pi) % math.tau - math.pi
    if abs(home_yaw) > 1e-8:
        raise ValueError(f"{site['name']}: local car turns at the world seam")

    # The named shops' main errands, all local customers and their stationary
    # parking spots share these swept clearance checks.
    stationary = [
        reserve(np.array([(*ground(xy), angle)]), 0)
        for _, _, xy, _, angle, _ in parked_spaces(site)
    ]
    unshifted = reserve(samples, 0)
    if any(overlaps(parked, unshifted) for parked in stationary):
        raise ValueError(f"{site['name']}: local customer hits a parked car")
    if any(
        overlaps(parked, active) for parked in stationary for active in reservations
    ):
        raise ValueError(f"{site['name']}: authored route hits a parked car")
    preferred_phase = round(drive_time + 2 + walking * 0.42)
    phase, scheduled = schedule_phase(samples, preferred_phase, reservations, key)
    reservations.extend([scheduled, *stationary])
    print(site["name"], "local customer phase", phase, flush=True)
    return car_trip, driver_trip, length, phase


def bake(key, site, court, folder, timetable):
    car_trip, driver_trip, length, phase = timetable
    site_angle = math.radians(site["angle"])
    other = rounded(site["other"], 0.7)
    frames, binary, routes = {}, bytearray(), []
    cell = ACTOR_DENSITY * 18
    axis = (np.arange(cell) + 0.5 - cell / 2) / ACTOR_DENSITY

    def write_pose(xy, render_art, stationary=False):
        x, y, h = [value.item() for value in court.surface([xy])]
        sx, sy = round(x * 4), round(y * 4)
        sprite = np.zeros((cell, cell, 4), np.uint8)
        if render_art:
            rgba, z = render_art
            ix = ((sx / 4 + axis - court.left) * DECOR_DENSITY).astype(int)
            iy = ((sy / 4 + axis - court.top) * DECOR_DENSITY).astype(int)
            if (
                min(ix) < 0
                or min(iy) < 0
                or max(ix) >= court.depth.shape[1]
                or max(iy) >= court.depth.shape[0]
            ):
                raise ValueError(
                    f"{site['name']}: rendered pose outside the forecourt at {xy}, "
                    f"projected {x:.2f},{y:.2f}, canvas {court.left},{court.top} "
                    f"with shape {court.depth.shape}"
                )
            mask = z + h + (0.06 if stationary else 0.08) < court.depth[np.ix_(iy, ix)]
            sprite = rgba.copy()
            sprite[mask] = 0
        frame = frames.setdefault(sprite.tobytes(), len(frames))
        binary.extend(struct.pack("<hhH", sx, sy, frame))

    def track(name, role, stages, phase, shared=False):
        duration = sum(s[0] for s in stages)
        count = length if shared else math.ceil(duration * FPS)
        route = {
            "id": f"{key}-{name}",
            "length": count,
            "offset": len(binary) // 6,
            "period": WORLD_LOOP_SECONDS if shared else duration,
            "phase": phase / WORLD_LOOP_SECONDS if shared else phase,
        }
        if shared:
            route["samplePeriod"] = count / FPS
        routes.append(route)
        for tick in range(count):
            elapsed = min(tick / FPS, duration) if shared else tick * duration / count
            xy, angle, visible, dist, returning = stage_pose(stages, elapsed)
            if visible:
                turn = (angle + site_angle) / math.tau
                if role == "car":
                    render_art = art(role, round(turn * 32) % 32, 0, False)
                else:
                    # The whole forecourt decodes at once. Keep the 16
                    # pedestrian headings and eight phases at this density.
                    steps = round((-dist if returning else dist) * 8 / 1.4)
                    render_art = art(
                        role, round(turn * 16) % 16 * 2, steps % 8 * 1.5, returning
                    )
            else:
                render_art = None
            write_pose(xy, render_art)

    track("customer-car", "car", car_trip, phase, shared=True)
    track("driver", 2, driver_trip, phase, shared=True)
    w = other.length / 1.05
    track(
        "shopper",
        0,
        [
            move(other, w),
            hold(other, 14, other.length, False),
            move(other, w, True, True),
            hold(other, 9, 0, False),
        ],
        0.09,
    )
    shopper = routes[-1]
    if "shopper_timetable" in site:
        # Reserve the shared pedestrian approach around both drivers' visits.
        # Spend any extra time in the existing hidden hold at the bay.
        period, start = site["shopper_timetable"]
        if period < shopper["period"]:
            raise ValueError(
                f"{site['name']}: pedestrian trip exceeds its allotted period"
            )
        shopper["samplePeriod"] = shopper["period"]
        shopper["period"] = period
        shopper["phase"] = start / period
    else:
        # Feneberg retains the pace used by the original 72-second playback.
        shopper["period"] = site["shopper_period"]
    if WORLD_LOOP_SECONDS % shopper["period"]:
        raise ValueError(f"{site['name']}: shopper's period must divide the world loop")
    for row, slot, xy, colour, angle, wagon in parked_spaces(site):
        rgb, z = car(angle, tuple(bytes.fromhex(colour)), wagon, ACTOR_DENSITY)
        rgba = np.dstack((rgb, (z > -99) * np.uint8(255)))
        offset = len(binary) // 6
        write_pose(xy, (rgba, z), stationary=True)
        routes.append(
            {
                "id": f"{key}-parked-{row}-{slot}",
                "length": 1,
                "offset": offset,
                "period": WORLD_LOOP_SECONDS,
                "phase": 0,
            }
        )
    # Eliminate transparent margins shared by all models before browser decode.
    used = np.zeros((cell, cell), bool)
    for raw in frames:
        used |= np.frombuffer(raw, np.uint8).reshape(cell, cell, 4)[:, :, 3] > 0
    ys, xs = np.where(used)
    crop = tuple(map(int, (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)))
    w, h = crop[2] - crop[0], crop[3] - crop[1]
    columns = min(16, len(frames))
    sheet = Image.new("RGBA", (columns * w, math.ceil(len(frames) / columns) * h))
    for raw, index in frames.items():
        sheet.paste(
            Image.frombytes("RGBA", (cell, cell), raw).crop(crop),
            ((index % columns) * w, (index // columns) * h),
        )
    save_lossless_webp(sheet, folder / "actors.rgba.webp")
    write_poses(folder / "actors.bin", binary)
    print(folder.name, len(frames), "frames", flush=True)
    return {
        "cell": cell,
        "columns": columns,
        "density": ACTOR_DENSITY,
        "anchorX": cell // 2,
        "anchorY": cell // 2,
        "positionScale": 4,
        "routes": routes,
        "frame": {"left": crop[0], "top": crop[1], "width": w, "height": h},
    }


def main():
    from venue_life import plan_venue_reservations

    reservations = plan_venue_reservations()
    first_local = len(reservations)
    timetables = {
        key: plan_customer(key, site, reservations) for key, site in SITES.items()
    }
    write_reservations("shopping", reservations[first_local:])
    if "--reservations-only" in sys.argv:
        return
    tiles = [(565, 5292), (565, 5290)]
    terrain = Terrain(tiles)
    for cell in tiles:
        terrain.add(*cell)
    height, town = [
        np.load(CACHE / f"town-{key}.npy", mmap_mode="r") for key in ("height", "depth")
    ]
    objects = SpatialIndex()
    add_survey(terrain, objects, SpatialIndex(), tiles)
    tile = survey_depth(terrain, objects, objects_only=True)
    catalog = {}
    for key, site in SITES.items():
        folder = ROOT / "public/map" / f"shopping-{key}"
        folder.mkdir(exist_ok=True)
        court = Court(site, terrain, height, town, tile, timetables[key])
        court.furnish()
        tiles = court.save_decor(folder)
        manifest = bake(key, site, court, folder, timetables[key])
        manifest.update(
            decorDensity=2,
            decor={
                "left": int(court.left),
                "top": int(court.top),
                "width": int(court.width),
                "height": int(court.tall),
            },
            decorTiles=tiles,
        )
        (ROOT / f"src/data/shopping-{key}.json").write_text(
            json.dumps(manifest, indent=2) + "\n"
        )
        x, y, _ = court.surface([site["focus"]])
        catalog[key] = {
            "bounds": list(
                map(
                    int,
                    (
                        court.left,
                        court.top,
                        court.left + court.width,
                        court.top + court.tall,
                    ),
                )
            ),
            "point": [round(x.item()), round(y.item())],
        }
    (ROOT / "src/data/shopping.json").write_text(json.dumps(catalog, indent=2) + "\n")
    write_journeys()


if __name__ == "__main__":
    main()
