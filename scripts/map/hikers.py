"""Bake walking parties on the mapped Kißlegg trails, in local survey metres."""

import gzip
import json
import math
import struct
from functools import cache, cached_property

import numpy as np
from bridges import Deck, draw_faces
from driver_journeys import simplify
from figures import figure, save_figure_sheet, save_model_strip
from pose_stream import write_poses
from raster import WIDTH, ground, project
from region_osm import OUTPUT
from region_scene import Terrain
from roads import ribbon_axes
from sources import CACHE, ROOT
from venue_survey import foreground
from world_time import WORLD_LOOP_SECONDS

# Signed OSM ways of relation 18587869. The access path is retraced.
APPROACH = (1180062397, -1221250627, -56699494, -1236244876, -1236244877)
CIRCUIT = (
    -30080305,
    -56699495,
    -1236244866,
    -1236244861,
    -1236244862,
    -56699497,
    -1236244867,
    -1236244868,
    -1236244869,
    -1236244870,
    -1236244871,
    -1236244872,
    -1236244873,
    -1236244874,
    -1353309835,
    -1180062398,
    -1353309833,
    -1236244875,
    -1353309838,
)

# Way, start and stop along the original centreline, repetitions per world
# loop, phase advance in seconds, outfits. A party keeps its order along
# the path on the return walk, so nobody turns through another person.
WALKS = {
    "burgermoos": [
        (56699497, 49, 35, 18, 0, (0, 1, 2)),
        (56699494, 182, 111, 5, 59, (3, 4, 0)),
        (30080305, 81, 26, 7, 37, (2,)),
        (56699495, 538, 498, 10, 14, (0, 3)),
        (1236244866, 126, 73, 7, 16, (2, 4)),
        (1236244872, 85, 67, 18, 23, (3,)),
        (1236244874, 86, 7, 5, 51, (0,)),
        (1353309835, 193, 136, 7, 66, (2, 3)),
        (1353309838, 193, 9, 2, 139, (3, 1)),
    ],
    "zellersee-runde": [(42378358, 114, 195, 5, 0, (3, 0))],
    "wiesengaenger": [(30079890, 207, 256, 8, 0, (2, 3))],
}
BASE, DETAIL, SIZE, FPS = 4, 20, 9, 10
AX, AY = 4.5, 7
# Anorak, rucksack, hat, face, hair, height factor
OUTFITS = (
    ("e55c3b", "285968", "fac35b", "e7ac7c", "603c2b", 1),
    ("ffbf31", "b23938", "239798", "eab589", "6f4930", 0.68),
    ("178986", "c75b37", "f3e5b3", "bd7d55", "412f29", 0.96),
    ("427eb7", "e9a43c", "963e38", "f1bb8f", "9a5d35", 0.99),
    ("c64665", "595590", "f5da7d", "b97c51", "44322e", 0.75),
)
INK, BOOT, PANTS, TRIM, BOTTLE = "303332", "553b30", "374658", "ffefcb", "80cdd5"
MATERIALS = tuple(
    dict.fromkeys(
        [INK, BOOT, PANTS, TRIM, BOTTLE] + [c for look in OUTFITS for c in look[:-1]]
    )
)


def hiker(outfit, heading, stride, density):
    coat, pack, hat, skin, hair, size = OUTFITS[outfit]
    pixels, z, oval = figure(
        heading * math.tau / 16,
        SIZE * density,
        density * size,
        AX * density,
        AY * density,
        MATERIALS,
    )
    phase = stride * math.tau / 10
    sway = math.sin(phase) if stride >= 0 else 0
    swing = math.cos(phase) if stride >= 0 else 0
    bob = 0.033 * abs(swing)
    for side in (-1, 1):
        reach = side * sway
        lift = 0.115 * max(0, side * swing)
        oval(
            (0.15 * reach, side * 0.12, 0.51 + lift / 2),
            (0.117, 0.112, 0.44),
            PANTS,
            -0.7 * reach,
        )
        foot = 0.32 * reach + 0.04
        oval((foot, side * 0.12, 0.075 + lift), (0.202, 0.112, 0.067), INK)
        oval((foot, side * 0.12, 0.137 + lift), (0.194, 0.11, 0.09), BOOT)
        oval((foot - 0.04, side * 0.12, 0.20 + lift), (0.122, 0.109, 0.053), hat)
        oval(
            (-0.13 * reach, side * 0.267, 1.215 + bob),
            (0.106, 0.098, 0.295),
            coat,
            0.55 * reach,
        )
        oval(
            (-0.26 * reach + 0.04, side * 0.268, 0.98 + bob), (0.10, 0.092, 0.116), skin
        )
    oval((0.025, 0, 1.16 + bob), (0.222, 0.269, 0.418), coat, 0.11)
    oval((0.045, 0, 1.446 + bob), (0.245, 0.264, 0.14), coat)
    oval((0.105, 0, 1.648 + bob), (0.175, 0.18, 0.208), skin)
    oval((0.013, 0, 1.708 + bob), (0.16, 0.196, 0.183), hair)
    oval((0.102, 0, 1.814 + bob), (0.213, 0.215, 0.126), hat)
    oval(
        (0.18 if outfit in (1, 3) else 0.083, 0, 1.781 + bob),
        (0.275, 0.221 if outfit in (1, 3) else 0.272, 0.031),
        hat,
    )
    for side in (-1, 1):
        oval((0.098, side * 0.195, 1.311 + bob), (0.108, 0.047, 0.232), INK, -0.29)
        oval((0.264, side * 0.085, 1.665 + bob), (0.024, 0.024, 0.031), INK)
    oval((-0.212, 0, 1.175 + bob), (0.155, 0.242, 0.368), INK, 0.1)
    oval((-0.273, 0, 1.187 + bob), (0.149, 0.226, 0.32), pack, 0.1)
    oval((-0.255, 0, 1.412 + bob), (0.171, 0.238, 0.126), pack)
    oval((-0.391, 0, 1.12 + bob), (0.065, 0.17, 0.158), pack)
    oval((-0.447, 0, 1.167 + bob), (0.02, 0.111, 0.025), TRIM)
    oval((-0.254, -0.23, 1.1 + bob), (0.069, 0.065, 0.141), BOTTLE)
    oval((-0.254, -0.23, 1.24 + bob), (0.041, 0.045, 0.039), TRIM)
    return pixels, z * size


@cache
def ways():
    return {
        t["osm_id"]: (t, p[0])
        for t, p in json.loads(gzip.decompress(OUTPUT.read_bytes()))
        if "osm_id" in t
    }


@cache
def terrain():
    cells = [(563, 5292), (565, 5292)]
    grid = Terrain(cells)
    for cell in cells:
        grid.add(*cell)
    return grid


@cache
def town():
    return tuple(
        np.load(CACHE / f"town-{key}.npy", mmap_mode="r") for key in ("height", "depth")
    )


class Trail:
    def __init__(self, way):
        self.tags, points = ways()[way]
        self.p, lengths, _, self.normals = ribbon_axes(points)
        self.arc = np.r_[0, np.cumsum(lengths)]
        self.in_town = way == 42378358
        self.deck = None
        if self.tags.get("bridge"):
            self.deck = Deck(self.tags, points, terrain().at)
        self.height = terrain().at(*self.p.T)
        if self.in_town:
            self.height = np.array([ground(town()[0], *p) for p in self.p])

    def at(self, d, side=0):
        i = np.clip(
            np.searchsorted(self.arc, d, side="right") - 1, 0, len(self.arc) - 2
        )
        f = (d - self.arc[i]) / (self.arc[i + 1] - self.arc[i])
        xy = self.p[i] + f * (self.p[i + 1] - self.p[i])
        normal = self.normals[i] + f * (self.normals[i + 1] - self.normals[i])
        xy += side * normal
        z = self.height[i] + f * (self.height[i + 1] - self.height[i])
        if self.in_town:
            z = ground(town()[0], *xy)
        if self.deck:
            z = self.deck.height(d) + 0.015
        return xy, z

    def screen(self, d, side=0):
        xy, z = self.at(d, side)
        return (*project(*xy, z), z)

    def occlusion(self, u, v, xs, ys):
        if self.in_town:
            depth = town()[1]
            density = depth.shape[1] // WIDTH
            return depth[
                np.ix_(
                    ((v + ys) * density).astype(int), ((u + xs) * density).astype(int)
                )
            ]
        result = foreground(u, v, xs, ys)
        if self.deck:
            left, top, depth = self.rail
            rows = ((v + ys - top) * BASE).astype(int).clip(0, depth.shape[0] - 1)
            cols = ((u + xs - left) * BASE).astype(int).clip(0, depth.shape[1] - 1)
            result = np.maximum(result, depth[np.ix_(rows, cols)])
        return result

    @cached_property
    def rail(self):
        # The regional packs include the railings as ground polygons. Rebuild
        # only their vertical faces to clip boots through the openings.
        faces = [
            (color, face)
            for color, face in self.deck.faces()
            if color in ("#806d51", "#b29871", "#6c7974", "#9eaaa0")
        ]
        uv = np.column_stack(project(*np.vstack([face for _, face in faces]).T))
        lo = uv.min(axis=0).astype(int) - 18
        width, height = (uv.max(axis=0).astype(int) + 18 - lo) * BASE
        depth = np.full((height, width), -10000, np.float32)
        draw_faces(np.empty((height, width, 3), np.uint8), depth, faces, lo, BASE)
        return *lo, depth


def walk(trail, start, end, repeats, advance, outfits):
    count = round(WORLD_LOOP_SECONDS * FPS / repeats)
    # Continuous centreline with a rest at either end. All family members
    # slow together, turning in place before setting off again.
    half = count // 2
    moving = half - min(65, round(half * 0.24))
    for j, outfit in enumerate(outfits):
        offset = (j - (len(outfits) - 1) / 2) * 1.6
        for frame in range(count):
            clock = (frame + advance * FPS) % count
            returning = clock >= half
            elapsed = clock - half if returning else clock
            travel = min(elapsed, moving)
            d = (
                start
                + (end - start)
                * (1 - travel / moving if returning else travel / moving)
                + offset
            )
            before = trail.at(d - 0.35)[0]
            after = trail.at(d + 0.35)[0]
            heading = round(math.atan2(*(after - before)[::-1]) * 16 / math.tau)
            if (end < start) != returning:
                heading += 8
            if elapsed >= moving:
                heading += min(8, max(0, elapsed - moving - 14))
            step = abs(end - start) * travel / moving
            stride = (
                round(step * 10 / (1.37 * OUTFITS[outfit][-1]) + 3 * j) % 10
                if elapsed < moving
                else -1
            )
            yield j, trail.screen(d), (outfit, heading % 16, stride)


def bake(name, groups, destination):
    folder = destination / "public/map" / name
    models = folder / "models"
    models.mkdir(exist_ok=True, parents=True)
    records = bytearray()
    frames, codes, routes, bounds, camera = {}, [], [], [], []
    columns = 11
    axis = (np.arange(BASE * SIZE) + 0.5) / BASE

    @cache
    def base(*args):
        return hiker(*args, BASE)

    @cache
    def strip(outfit, heading):
        poses = [hiker(outfit, heading, stride, DETAIL)[0] for stride in range(-1, 10)]
        page = outfit * 16 + heading
        save_model_strip(poses, columns, models / f"{page}.rgba.webp", MATERIALS)
        return page

    for way, start, end, repeats, advance, outfits in groups:
        trail = Trail(way)
        if trail.tags["highway"] not in ("path", "track", "footway") or trail.tags.get(
            "foot", trail.tags.get("access")
        ) in ("no", "private"):
            raise ValueError(f"Check foot access on {way}")
        if min(start, end) < 2 or max(start, end) > trail.arc[-1] - 2:
            raise ValueError(f"Walk leaves way {way}")
        points = []
        for j, (u, v, z), model in walk(trail, start, end, repeats, advance, outfits):
            x, y = round(u * 4), round(v * 4)
            if not -32768 <= x <= 32767:
                raise ValueError("Check signed pose precision")
            if not routes or routes[-1]["id"] != f"{name}-{way}-{j}":
                routes.append(
                    {
                        "id": f"{name}-{way}-{j}",
                        "offset": len(records) // 6,
                        "length": 0,
                        "period": WORLD_LOOP_SECONDS / repeats,
                        "phase": 0,
                    }
                )
            route = routes[-1]
            if len(routes) == 1:
                camera.append((x / 4, y / 4))
            route["length"] += 1
            points.append((u, v))
            pixels, depth = base(*model)
            mask = (
                trail.occlusion(x / 4, y / 4, axis - AX, axis - AY) > depth + z + 0.08
            )
            clipped = np.any(mask & (pixels > 0))
            if clipped:
                pixels = pixels.copy()
                pixels[mask] = 0
            outfit, heading, stride = model
            code = (
                (strip(outfit, heading) * columns + stride + 2) * (-1 if clipped else 1)
                if pixels.any()
                else 0
            )
            key = pixels.tobytes(), code
            frame = frames.setdefault(key, len(frames))
            if frame == len(codes):
                codes.append(code)
            records.extend(struct.pack("<hhH", x, y, frame))
        pts = np.array(points)
        bounds.append(
            [
                *np.floor(pts.min(axis=0) - 10).astype(int).tolist(),
                *np.ceil(pts.max(axis=0) + 10).astype(int).tolist(),
            ]
        )
    anchors = np.array([*camera, camera[0]])
    camera = [
        [i / FPS, *anchors[i].tolist()] for i in simplify(anchors, 0, len(camera))
    ]
    if name == "burgermoos":
        # Include the static trail between groups, without loading it in the
        # large clearing in the middle or the village beyond the loop.
        for way in APPROACH + CIRCUIT:
            path = Trail(abs(way))
            points = np.array([path.screen(d)[:2] for d in path.arc])
            bounds.append(
                [
                    *np.floor(points.min(axis=0) - 18).astype(int).tolist(),
                    *np.ceil(points.max(axis=0) + 18).astype(int).tolist(),
                ]
            )
    rect = save_figure_sheet(
        [raw for raw, _ in frames],
        folder / "actors.rgba.webp",
        BASE * SIZE,
        64,
        MATERIALS,
    )
    write_poses(folder / "actors.bin", records)
    (models / "frames.bin").write_bytes(np.array(codes, dtype="<i2").tobytes())
    manifest = {
        "routes": routes,
        "frame": rect,
        "density": BASE,
        "cell": SIZE * BASE,
        "columns": 64,
        "anchorX": AX * BASE,
        "anchorY": AY * BASE,
        "positionScale": 4,
        "models": {"folder": f"{name}/models", "columns": columns, "density": DETAIL},
    }
    print(name, len(records) // 6, len(frames), len(camera), flush=True)
    return manifest, {"bounds": bounds, "camera": camera}


if __name__ == "__main__":
    views = {}
    loops = {}
    for name, groups in WALKS.items():
        loops[name], views[name] = bake(name, groups, ROOT)
    for key, value in (("hikes", views), ("hikers", loops)):
        (ROOT / f"src/data/{key}.json").write_text(
            json.dumps(value, separators=(",", ":")) + "\n"
        )
