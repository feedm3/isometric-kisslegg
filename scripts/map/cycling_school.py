"""Bake the children's riding lesson on the mapped Kißlegg training streets."""

import json
import math
import struct
from functools import lru_cache

import numpy as np
from figures import SHADES, figure, save_figure_sheet, save_model_strip
from lossless_webp import save_lossless_webp
from PIL import Image, ImageDraw, ImageFilter
from pose_stream import write_poses
from raster import TOWN_MARGIN, WIDTH
from region_scene import SpatialIndex, Terrain, add_survey
from region_sources import inverse
from regional_traffic import BLOCK, road_surface, survey_depth
from scene_tiles import save_tile
from school_course import (
    ORIGIN_XY,
    SCALE,
    STOP_LINES,
    approach,
    itinerary,
    plan_texture,
    stop_visits,
    world,
)
from shapely import get_coordinates, line_interpolate_point
from sources import CACHE, OSM, ROOT
from traffic import visible_pixels
from world_time import WORLD_LOOP_SECONDS

CELL, DENSITY, AX, AY = 64, 6, 32, 49
NAVY, BLUE, RUBBER, SILVER = "24384c", "487091", "303835", "c0ccca"
YELLOW, WHITE, ORANGE, SKIN = "e1eb55", "fff4d9", "e86a39", "d89e78"
RED = "c54437"
HELMETS = [
    "53a2c2",
    "d85754",
    "75679c",
    "efab49",
    "70a77a",
    "dd7eab",
    "6e91c7",
    "83bdb0",
]
PAINT = [
    NAVY,
    BLUE,
    RUBBER,
    SILVER,
    YELLOW,
    WHITE,
    ORANGE,
    SKIN,
    RED,
    "ff3432",
    "39ff70",
    *HELMETS,
]
SAMPLES_PER_SECOND = 8
SIGNAL_PERIOD = 12
WAIT = 3
LESSON_PERIOD = WORLD_LOOP_SECONDS // 2


class SchoolSurface:
    """A small continuous depth patch across the western edge of the town atlas."""

    def __init__(self, terrain, objects):
        self.terrain = terrain
        self.height = np.load(CACHE / "town-height.npy", mmap_mode="r")
        town = np.load(CACHE / "town-depth.npy", mmap_mode="r")
        self.density = town.shape[1] // WIDTH
        corners = self.project(world([[70, 55], [765, 55], [765, 880], [70, 880]]))[
            :, :2
        ]
        self.origin = np.floor(corners.min(axis=0) - 24).astype(int)
        width, height = np.ceil(corners.max(axis=0) + 24 - self.origin).astype(int)
        left, top = self.origin
        d = self.density
        self.depth = np.empty((height * d, width * d), np.float32)
        tile = survey_depth(terrain, objects)
        for bx in range(left // BLOCK, (left + width - 1) // BLOCK + 1):
            for by in range(top // BLOCK, (top + height - 1) // BLOCK + 1):
                data, x0, y0 = tile(bx, by)
                l, r = max(left, bx * BLOCK), min(left + width, (bx + 1) * BLOCK)
                t, b = max(top, by * BLOCK), min(top + height, (by + 1) * BLOCK)
                xs = l + (np.arange((r - l) * d) + 0.5) / d
                ys = t + (np.arange((b - t) * d) + 0.5) / d
                patch = data[
                    np.ix_(((ys - y0) * 2).astype(int), ((xs - x0) * 2).astype(int))
                ].copy()
                inside = xs >= 0
                if inside.any():
                    fine = town[
                        np.ix_((ys * d).astype(int), (xs[inside] * d).astype(int))
                    ]
                    patch[:, inside] += np.clip(xs[inside] / TOWN_MARGIN, 0, 1) * (
                        fine - patch[:, inside]
                    )
                self.depth[
                    (t - top) * d : (b - top) * d, (l - left) * d : (r - left) * d
                ] = patch

    def project(self, xy):
        return np.column_stack(
            road_surface(self.terrain, self.height, np.asarray(xy))[:3]
        )

    def foreground(self, sx, sy):
        ix = np.floor((sx - self.origin[0]) * self.density).astype(int)
        iy = np.floor((sy - self.origin[1]) * self.density).astype(int)
        return self.depth[np.ix_(iy, ix)]


def bake_pavement(surface, features, shadows, out, density=DENSITY):
    texture, factor = plan_texture(features, factor=density // 2)
    # Inverse-project every painted sample, including the eight-percent grade.
    # Row strips bound the work arrays and the depth test preserves crowns over paint.
    h, w = surface.depth.shape
    size = (w // surface.density * density, h // surface.density * density)
    decor = Image.new("RGBA", size)
    shadow = Image.new("L", size)
    draw = ImageDraw.Draw(shadow)
    for polygon in shadows.query(
        *surface.origin,
        *(surface.origin + [w // surface.density, h // surface.density]),
    ):
        draw.polygon([tuple(p) for p in (polygon - surface.origin) * density], fill=255)
    shade = np.asarray(shadow.filter(ImageFilter.GaussianBlur(density * 0.65)))
    xs = surface.origin[0] + (np.arange(size[0]) + 0.5) / density
    for row in range(0, size[1], 48):
        ys = (
            surface.origin[1] + (np.arange(row, min(row + 48, size[1])) + 0.5) / density
        )
        x, y = np.meshgrid(xs, ys)
        elevation = 0
        for _ in range(4):
            east, north = inverse(x, y, elevation)
            xy = np.column_stack((east.ravel(), north.ravel()))
            elevation = road_surface(surface.terrain, surface.height, xy)[2].reshape(
                x.shape
            )
        u = np.clip(
            ((east - ORIGIN_XY[0]) * SCALE * factor).astype(int),
            0,
            texture.shape[1] - 1,
        )
        v = np.clip(
            ((ORIGIN_XY[1] - north) * SCALE * factor).astype(int),
            0,
            texture.shape[0] - 1,
        )
        rgba = texture[v, u].copy()
        rgba[:, :, 3][surface.foreground(xs, ys) > elevation + 0.16] = 0
        # Carry the atlas's surveyed shadows over the new pavement and kerbs.
        intensity = (
            1
            - (0.24 / 255) * shade[row : row + len(ys)]
            + 0.008 * np.sin(east * 8.3 + north * 5.7) * np.sin(north * 4.9)
        )
        rgba[:, :, :3] = np.clip(rgba[:, :, :3] * intensity[:, :, None], 0, 255).astype(
            np.uint8
        )
        decor.paste(Image.fromarray(rgba), (0, row))
    box = decor.getbbox()
    left, top = (np.array(box[:2]) // density) * density
    right, bottom = np.ceil(np.array(box[2:]) / density).astype(int) * density
    if density > DENSITY:
        tiles = []
        side = 48 * density
        for y in range(top, bottom, side):
            for x in range(left, right, side):
                tile = decor.crop((x, y, min(x + side, right), min(y + side, bottom)))
                saved = save_tile(
                    tile,
                    out / "cycling-close",
                    int(surface.origin[0] + x // density),
                    int(surface.origin[1] + y // density),
                    density,
                )
                if saved:
                    tiles.append(saved)
        return tiles
    save_lossless_webp(
        decor.crop((left, top, right, bottom)), out / "cycling-school-markings.webp"
    )
    return {
        "left": int(surface.origin[0] + left // density),
        "top": int(surface.origin[1] + top // density),
        "width": int((right - left) // density),
        "height": int((bottom - top) // density),
    }


def green_start(name):
    return WAIT if name in ("east", "west") else WAIT + SIGNAL_PERIOD / 2


def green(name, seconds):
    # Both directions stay red briefly while the last rider clears the junction.
    return (seconds - green_start(name)) % SIGNAL_PERIOD < SIGNAL_PERIOD / 2 - 3


def riding_distances(lane):
    visits = stop_visits(lane)
    start = next(i for i, (_, name) in enumerate(visits) if name == "east")
    visits = visits[start:] + visits[:start]
    # Reserve whole signal-cycle differences between stop lines. The two
    # approaches named west are distinct passes through the lesson itinerary.
    legs = (120, 54, 60, 90, 36)
    if sum(legs) != LESSON_PERIOD:
        raise ValueError("The lesson must repeat twice per atlas cycle")
    pairs = zip(visits, visits[1:] + visits[:1], strict=True)
    distances, resting = [], []
    for ((a, name), (b, following)), leg in zip(pairs, legs, strict=True):
        length = (b - a) % lane.length
        phase = green_start(following) - green_start(name)
        if (leg - phase) % SIGNAL_PERIOD:
            raise ValueError(f"Lesson leg {name} to {following} misses its green period")
        run = leg - WAIT
        t = np.minimum(
            np.arange(round(leg * SAMPLES_PER_SECOND)) / SAMPLES_PER_SECOND, run
        )
        progress = (
            t
            - 0.5
            + 0.5 * np.maximum(1 - t, 0) ** 2
            - 0.5 * np.maximum(t - run + 1, 0) ** 2
        )
        distances.extend((a + progress * length / (run - 1)) % lane.length)
        resting.extend((t == 0) | (t == run))
    # Start with a rider at the instructor's red light.
    shift = WAIT * SAMPLES_PER_SECOND
    return np.roll(distances, shift), np.roll(resting, shift)


def ride(lane):
    distance, resting = riding_distances(lane)

    def points(offset):
        return get_coordinates(
            line_interpolate_point(lane, (distance + offset) % lane.length)
        )

    xy = points(0)
    delta = points(0.16) - xy
    heading = np.arctan2(delta[:, 1], delta[:, 0])
    pedal = np.where(resting, 4, (distance * 1.35).astype(int) % 4)
    return len(distance) / SAMPLES_PER_SECOND, xy, heading, pedal


def rider_offsets(xy, heading, visible, count):
    # Whole-cycle shifts keep every rider synchronised with the same four lights.
    length = len(xy)
    step = SIGNAL_PERIOD * SAMPLES_PER_SECOND
    assert length % step == 0
    axis = 0.62 * np.column_stack((np.cos(heading), np.sin(heading)))
    centres = [xy - axis, xy, xy + axis]
    safe = set()
    for shift in range(step, length // 2 + 1, step):
        if all(
            np.min(np.linalg.norm(a - np.roll(b, shift, axis=0), axis=1)) >= 0.94
            for a in centres
            for b in centres
        ):
            safe.update([shift, length - shift])

    def choose(offsets, candidates):
        if len(offsets) == count:
            return offsets
        # Prefer an initial view with the children spread over different streets.
        ordered = sorted(
            candidates,
            reverse=True,
            key=lambda s: min(np.linalg.norm(xy[s] - xy[o]) for o in offsets),
        )
        while len(ordered) >= count - len(offsets):
            s = ordered.pop(0)
            result = choose(
                [*offsets, s], [o for o in ordered if (o - s) % length in safe]
            )
            if result:
                return result
        return None

    offsets = choose([0], sorted(s for s in safe if visible[s]))
    if offsets is None:
        raise ValueError("The riding lesson needs more clearance between riders")
    return offsets


@lru_cache(maxsize=256)
def artwork(role, bearing, phase, scale=1):
    heading = bearing * math.tau / 32
    pixels, depth, oval = figure(
        heading, CELL * scale, DENSITY * scale, AX * scale, AY * scale, PAINT
    )

    def stroke(a, b, radius, colour):
        a, b = np.array(a), np.array(b)
        for t in np.linspace(0, 1, max(2, math.ceil(np.linalg.norm(b - a) / radius))):
            oval(a + t * (b - a), (radius, radius, radius), colour)

    if role == "child":
        for hub in [-0.56, 0.56]:
            for angle in np.linspace(0, math.tau, 48, endpoint=False):
                oval(
                    (hub + 0.32 * math.cos(angle), 0, 0.36 + 0.32 * math.sin(angle)),
                    (0.046, 0.045, 0.046),
                    RUBBER,
                )
            for angle in (0, math.pi / 3, 2 * math.pi / 3):
                dx, dz = 0.28 * math.cos(angle), 0.28 * math.sin(angle)
                stroke(
                    (hub - dx, 0, 0.36 - dz), (hub + dx, 0, 0.36 + dz), 0.019, SILVER
                )
        rear, front = (-0.56, 0, 0.36), (0.56, 0, 0.36)
        seat, crank, bars = (-0.17, 0, 0.78), (0, 0, 0.32), (0.42, 0, 0.89)
        for a, b in [
            (rear, seat),
            (seat, crank),
            (rear, crank),
            (crank, bars),
            (bars, front),
        ]:
            stroke(a, b, 0.048, ORANGE)
        stroke((0.42, -0.22, 0.92), (0.42, 0.22, 0.92), 0.04, RUBBER)
        oval(seat, (0.16, 0.11, 0.056), RUBBER)
        for side in (-1, 1):
            angle = phase * math.pi / 2
            foot = (
                0.05 + side * 0.13 * math.cos(angle),
                side * 0.14,
                0.34 + side * 0.13 * math.sin(angle),
            )
            if phase == 4 and side == -1:
                foot = (-0.14, -0.24, 0.065)
            knee = (0.10 + foot[0] * 0.5, side * 0.15, 0.60 + (foot[2] - 0.34) * 0.65)
            stroke((-0.15, side * 0.09, 0.84), knee, 0.098, BLUE)
            stroke(knee, foot, 0.074, NAVY)
            oval(foot, (0.14, 0.075, 0.064), WHITE)
            stroke(
                (0.03, side * 0.17, 1.20), (0.21, side * 0.20, 1.02), 0.082, HELMETS[0]
            )
            stroke((0.21, side * 0.20, 1.02), (0.42, side * 0.21, 0.94), 0.054, SKIN)
        oval((-0.07, 0, 1.05), (0.15, 0.21, 0.28), YELLOW, 0.42)
        oval((-0.10, 0, 0.99), (0.154, 0.215, 0.042), SILVER, 0.42)
        oval((0.08, 0, 1.40), (0.147, 0.14, 0.17), SKIN)
        oval((0.07, 0, 1.50), (0.185, 0.165, 0.127), HELMETS[0])
        oval((0.07, 0, 1.607), (0.10, 0.031, 0.023), WHITE)
    elif role == "officer":
        for side in (-1, 1):
            stroke((0, side * 0.14, 0.91), (0.04, side * 0.19, 0.16), 0.108, NAVY)
            oval((0.09, side * 0.19, 0.10), (0.18, 0.12, 0.09), RUBBER)
        oval((0, 0, 1.19), (0.19, 0.275, 0.38), BLUE)
        oval((0, 0, 0.96), (0.20, 0.266, 0.056), NAVY)
        oval((0.09, 0.21, 1.35), (0.08, 0.055, 0.10), NAVY)
        oval((0, 0, 1.64), (0.163, 0.175, 0.21), SKIN)
        oval((0.07, 0, 1.78), (0.243, 0.21, 0.045), NAVY)
        oval((-0.01, 0, 1.83), (0.183, 0.19, 0.091), BLUE)
        oval((0.168, 0, 1.83), (0.025, 0.045, 0.041), WHITE)
        stroke((0, -0.22, 1.39), (0.06, -0.32, 1.03), 0.089, BLUE)
        oval((0.08, -0.32, 1.0), (0.078, 0.074, 0.1), SKIN)
        lift = 0.16 * math.cos(phase * math.tau / 8)
        stroke((0, 0.23, 1.40), (0.24, 0.40, 1.36), 0.091, BLUE)
        stroke((0.24, 0.40, 1.36), (0.08, 0.77, 1.51 + lift), 0.069, BLUE)
        oval((0.06, 0.84, 1.53 + lift), (0.112, 0.074, 0.072), SKIN)
    elif role == "cone":
        oval((0, 0, 0.055), (0.26, 0.24, 0.055), RUBBER)
        for z in np.linspace(0.09, 0.66, 22):
            r = 0.19 * (0.76 - z) / 0.67
            oval((0, 0, z), (r, r, 0.04), WHITE if 0.32 < z < 0.46 else ORANGE)
    elif role == "signal":
        stroke((0, 0, 0.08), (0, 0, 1.88), 0.073, SILVER)
        # Repeater faces on the reverse keep the active lens visible in the atlas.
        for z in np.linspace(1.50, 2.09, 10):
            oval((0, 0, z), (0.19, 0.25, 0.14), RUBBER)
        for side in (-1, 1):
            for z, colour in [
                (2.05, NAVY if phase else "ff3432"),
                (1.56, "39ff70" if phase else NAVY),
            ]:
                oval((side * 0.16, 0, z), (0.138, 0.194, 0.17), colour)
    elif role == "yield":
        stroke((0, 0, 0.05), (0, 0, 1.85), 0.055, SILVER)
        for z in np.linspace(1.48, 2.13, 30):
            w = (z - 1.48) * 0.6 + 0.03
            oval((0, 0, z), (0.04, w, 0.031), RED)
            if 1.65 < z < 2.07:
                for side in (-1, 1):
                    oval((side * 0.051, 0, z), (0.02, w - 0.077, 0.025), WHITE)
    return pixels, depth


def bake_school(terrain, objects, shadows):
    out = ROOT / "public/map"
    features = json.loads(OSM.read_text())
    surface = SchoolSurface(terrain, objects)
    lane = itinerary()
    line, incoming, right = approach("east")
    decor = bake_pavement(surface, features, shadows, out)
    tiles = bake_pavement(surface, features, shadows, out, density=12)
    pages, codes = {}, []
    rows = (np.arange(CELL) + 0.5 - AY) / DENSITY
    cols = (np.arange(CELL) + 0.5 - AX) / DENSITY
    frames, binary, routes = {}, bytearray(), []

    def pose(point, role, heading, phase=0, colour=0):
        x, y, h = point
        sx, sy = round(x * 4), round(y * 4)
        bearing = round(heading / math.tau * 32) % 32
        pixels, z = artwork(role, bearing, phase)
        foreground = surface.foreground(sx / 4 + cols, sy / 4 + rows)
        sprite = np.where(visible_pixels(z, h, foreground), pixels, 0).astype(np.uint8)
        clipped = not np.array_equal(pixels, sprite)
        if colour:
            first = 2 + PAINT.index(HELMETS[0]) * len(SHADES)
            sprite[sprite >= first] += colour * len(SHADES)
        frame = frames.setdefault(sprite.tobytes(), len(frames))
        if frame == len(codes):
            code = 0
            if sprite.any():
                page = pages.setdefault((role, bearing, colour), len(pages))
                code = 1 + page * 8 + int(phase)
            codes.append(-code if clipped else code)
        binary.extend(struct.pack("<hhH", sx, sy, frame))

    def actor(name, length, period=1, phase=0):
        routes.append(
            {
                "id": name,
                "offset": len(binary) // 6,
                "length": length,
                "period": period,
                "phase": phase,
            }
        )

    duration, xy, heading, pedal = ride(lane)
    path = surface.project(xy)
    visible = np.zeros(len(path), dtype=bool)
    for i in range(0, len(path), SIGNAL_PERIOD * SAMPLES_PER_SECOND):
        (x, y, h), yaw, phase = path[i], heading[i], pedal[i]
        pixels, z = artwork("child", round(yaw / math.tau * 32) % 32, phase)
        body = pixels > 1
        mask = visible_pixels(z, h, surface.foreground(x + cols, y + rows))
        visible[i] = np.count_nonzero(mask & body) >= 0.98 * np.count_nonzero(body)
    for child, offset in enumerate(rider_offsets(xy, heading, visible, len(HELMETS))):
        actor(f"child-{child + 1}", len(path), duration, offset / len(path))
        for point, yaw, phase in zip(path, heading, pedal, strict=True):
            pose(point, "child", yaw, phase, child)

    facing = math.atan2(-incoming[1], -incoming[0])
    officer = surface.project([line + right * 3.1 + incoming * 1.4])[0]
    actor("officer", 8, 5)
    for phase in range(8):
        pose(officer, "officer", facing, phase)
    actor("yield", 1)
    pose(surface.project(world([[216, 577]]))[0], "yield", 0.24)
    for i in range(3):
        actor(f"cone-{i + 1}", 1)
        pose(
            surface.project([line - incoming * (3 + i * 2.8) - right * 1.8])[0],
            "cone",
            0,
        )

    for name in STOP_LINES:
        bar, forward, kerb = approach(name)
        where = surface.project([bar + kerb * 2.6])[0]
        bearing = math.atan2(-forward[1], -forward[0])
        ticks = SIGNAL_PERIOD * SAMPLES_PER_SECOND
        # The sprite renderer selects the nearest sample. Offset the phase by
        # half a sample so the displayed colour changes exactly at green_start.
        actor(f"signal-{name}", ticks, SIGNAL_PERIOD, 1 - 0.5 / ticks)
        for tick in range(ticks):
            pose(where, "signal", bearing, green(name, tick / SAMPLES_PER_SECOND))

    folder = out / "cycling-art"
    folder.mkdir(exist_ok=True)
    (folder / "frames.bin").write_bytes(np.array(codes, dtype="<i2").tobytes())
    for (role, bearing, colour), idx in pages.items():
        phases = (
            5
            if role == "child"
            else 8
            if role == "officer"
            else 2
            if role == "signal"
            else 1
        )
        images = []
        for phase in range(phases):
            pixels = artwork(role, bearing, phase, scale=3)[0].copy()
            if colour:
                first = 2 + PAINT.index(HELMETS[0]) * len(SHADES)
                pixels[pixels >= first] += colour * len(SHADES)
            images.append(pixels)
        save_model_strip(images, 8, folder / f"{idx}.rgba.webp", PAINT)
    columns = 64
    frame = save_figure_sheet(frames, out / "cycling-school.rgba.webp", CELL, columns, PAINT)
    write_poses(out / "cycling-school.bin", binary)
    left, top = decor["left"], decor["top"]
    manifest = {
        "decorTiles": tiles,
        "models": {"folder": "cycling-art", "density": 18, "columns": 8},
        "bounds": [left, top - 5, left + decor["width"], top + decor["height"]],
        "density": DENSITY,
        "cell": CELL,
        "anchorX": AX,
        "anchorY": AY,
        "positionScale": 4,
        "columns": columns,
        "frame": frame,
        "routes": routes,
        "decor": decor,
    }
    (ROOT / "src/data/cycling-school.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )


if __name__ == "__main__":
    terrain = Terrain([(565, 5292)])
    terrain.add(565, 5292)
    objects, shadows = SpatialIndex(), SpatialIndex()
    add_survey(terrain, objects, shadows, [(565, 5292)])
    bake_school(terrain, objects, shadows)
