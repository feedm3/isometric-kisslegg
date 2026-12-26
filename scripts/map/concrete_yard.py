"""Bake the Rinninger yard against regional buildings, crowns and terrain."""

import json
import math
import struct
import sys
from functools import lru_cache

import numpy as np
from authored_traffic import FPS, write_reservations
from cast_frames import arrange, reorder
from concrete_plant import (
    ELEVATOR,
    SILO_HALL,
    Steelwork,
    administration,
    retained_faces,
)
from figures import SHADES, figure
from landscape import draw_buildings
from lorry import truck
from lossless_webp import save_lossless_webp
from PIL import Image
from pose_stream import write_poses
from raster import project
from region import Scene
from region_scene import SpatialIndex, Terrain, read_ground, visit_survey
from scene_tiles import save_tile
from scipy.interpolate import PchipInterpolator
from sources import ROOT
from traffic import visible_pixels
from tree_mesh import draw_trees, screen_bounds
from world_time import WORLD_LOOP_SECONDS

OUT = ROOT / "public/map/concrete-works"
# Region in native camera pixels covering both gates and the tower crown.
LEFT, TOP, WIDTH, HEIGHT = 460, -500, 485, 420
BASE, DETAIL, CELL = 2, 24, 38
# Corners are rounded before distance sampling. The gates share a straight
# tangent across the cycle boundary; the only reversal is at the loading bay.
INBOUND = [
    (-40.8, 801),
    (-37.9, 846.8),
    (-28, 879.5),
    (9, 879.5),
    (9, 863.5),
    (0.7, 863.5),
]
BAY = (19.5, 863.5)
OUTBOUND = [
    BAY,
    (0, 863.5),
    (0, 847.5),
    (55, 844),
    (53, 814),
    (29, 779.4),
    (-42.05, 783.95),
    (-40.8, 801),
]
START_REVERSE, START_LOADING, START_DEPARTURE, CYCLE = 46, 70, 102, 180
MIXER_PHASE = 54 / CYCLE
# Walking and inspection rounds are kept on the stock side of the truck lane.
CREW = [
    [
        (0, -22, 852),
        (8, -16, 853),
        (12, -16, 853),
        (18, -19, 857),
        (25, -23, 856),
        (33, -22, 852),
    ],
    [
        (0, -18, 840),
        (10, -30, 840),
        (16, -30, 840),
        (23, -31, 834),
        (36, -18, 834),
        (42, -18, 840),
    ],
    [(0, 13, 855), (5, 13, 860), (12, 13, 860), (18, 8, 856), (25, 13, 855)],
]
PAINT = ("e58d47", "c4c39f", "465866", "bb9376", "e8d591", "4d4a43", "8e9da0")


def local_survey():
    terrain = Terrain([(565, 5292)])
    terrain.add(565, 5292)
    models, trees, shadows = [], [], SpatialIndex()

    def nearby(x, y):
        return (
            x.max() >= LEFT - 20
            and x.min() <= LEFT + WIDTH + 20
            and y.max() >= TOP - 20
            and y.min() <= TOP + HEIGHT + 20
        )

    def building(model):
        xyz = np.vstack([rings[0] for _, rings in model[1]])
        if nearby(*project(*xyz.T)):
            models.append(model)

    def tree(crown):
        l, t, r, b = screen_bounds(crown)
        if l < LEFT + WIDTH and r >= LEFT and t < TOP + HEIGHT and b >= TOP:
            trees.append(crown)

    visit_survey(terrain, shadows, [(565, 5292)], building, tree)
    return terrain, models, trees, Scene(terrain, read_ground(terrain), None, shadows)


def scenery(terrain, models, trees, scene, density, rect):
    l, t, w, h = rect
    rgb, depth = scene.ground_surface(l, t, w, h, density)
    args = {"offset": (l, t), "density": density}
    # First paint all unchanged buildings and canopies. Expose ground or the
    # actual hall behind openings in the tower's former LoD2 envelope.
    for model in models:
        draw_buildings(rgb, depth, retained_faces(model), **args)
    draw_trees(rgb, depth, trees, **args)
    old, old_depth = rgb.copy(), depth.copy()
    for model in models:
        if model[0] in (ELEVATOR, SILO_HALL):
            draw_buildings(old, old_depth, [model], **args)
    plant = Steelwork(rgb, depth, (l, t), density, float(terrain.at(22, 864)))
    plant.tower()
    plant.stock()
    administration(rgb, depth, (l, t), density, 7.7)  # Surveyed base of the office.
    mask = np.any(old != rgb, axis=2)
    # The lossless base sheet preserves RGB even under transparent pixels.
    # Don't encode the surrounding scenery a second time.
    rgb[~mask] = 0
    return Image.fromarray(np.dstack((rgb, mask.astype(np.uint8) * 255))), depth


def worker(heading, gait, density, role):
    size = (CELL if density == BASE else 16) * density
    pixels, depth, oval = figure(heading, size, density, size / 2, size / 2, PAINT)
    swing = math.sin(gait * math.tau / 8) if gait < 8 else 0
    # At the inspection stops the left hand steadies a stock sheet while
    # the right hand runs down the list. Keep the sheet on the walk back.
    checking = gait >= 8
    mark = math.sin((gait - 8) * math.tau / 4) if checking else 0
    board = (0.39, 0.06, 1.21) if checking else (0.34, 0.24, 1.07)
    bx, by, bz = board
    oval(board, (0.18, 0.16, 0.035), PAINT[5])
    oval((bx, by, bz + 0.018), (0.16, 0.14, 0.032), PAINT[1])
    oval((bx + 0.13, by, bz + 0.04), (0.024, 0.075, 0.019), PAINT[6])

    def limb(start, end, radius, colour):
        for fraction in (0, 0.25, 0.5, 0.75, 1):
            joint = tuple(
                a + fraction * (b - a) for a, b in zip(start, end, strict=True)
            )
            oval(joint, (radius,) * 3, colour)

    for side in (-1, 1):
        stride = side * swing
        lift = 0.1 * max(0, side * math.cos(gait * math.tau / 8)) if not checking else 0
        knee = (0.14 * stride + lift, side * 0.13, 0.5)
        ankle = (0.30 * stride, side * 0.13, 0.13 + lift)
        limb((0, side * 0.13, 0.89), knee, 0.12, PAINT[2])
        limb(knee, ankle, 0.102, PAINT[2])
        oval((ankle[0] + 0.05, ankle[1], 0.11 + lift), (0.19, 0.12, 0.10), PAINT[5])
        shoulder = (0, side * 0.25, 1.38)
        if side > 0:
            elbow = (0.07, 0.32, 1.1)
            hand = (bx - 0.045, by + 0.13, bz - 0.02)
        elif checking:
            elbow = (0.09, -0.3, 1.12)
            hand = (bx + 0.075 * mark, by - 0.105, bz + 0.11)
            oval(
                (hand[0], hand[1] + 0.06, bz + 0.14),
                (0.019, 0.019, 0.106),
                PAINT[5],
                0,
                -0.41,
            )
        else:
            elbow = (-0.14 * stride, -0.32, 1.13)
            hand = (-0.26 * stride + 0.12, -0.3, 0.94 + 0.13 * swing**2)
        limb(shoulder, elbow, 0.106, PAINT[0])
        limb(elbow, hand, 0.083, PAINT[0])
        oval(hand, (0.094, 0.09, 0.09), PAINT[3])
    oval((0, 0, 1.18), (0.24, 0.32, 0.40), PAINT[0] if role != 2 else PAINT[1])
    oval((0, 0, 1.13), (0.245, 0.324, 0.068), PAINT[1])
    oval((0.02, 0, 1.62), (0.18, 0.18, 0.22), PAINT[3])
    oval((0.181, 0, 1.59), (0.052, 0.044, 0.038), PAINT[3])
    for side in (-1, 1):
        oval((0.18, side * 0.066, 1.63), (0.02, 0.019, 0.021), PAINT[5])
    oval((0.025, 0, 1.75), (0.235, 0.215, 0.047), PAINT[4])
    oval((-0.01, 0, 1.80), (0.183, 0.18, 0.13), PAINT[4])
    palette = np.array(
        [[0, 0, 0], [82, 79, 67]]
        + [
            (np.array(list(bytes.fromhex(c))) * s).astype(int).tolist()
            for c in PAINT
            for s in SHADES
        ],
        np.uint8,
    )
    return palette[pixels], depth


def artwork(key, density):
    role, direction, gait = key
    heading = direction * math.tau / 32
    if role == "mixer":
        return truck(heading, [176, 183, 170], density)
    return worker(heading, gait, density, role)


base_art = lru_cache(maxsize=256)(artwork)


def drive_line(corners):
    """Tangent straights and circular arcs with an eight-metre centre radius."""
    points = np.array(corners, dtype=float)
    path = [points[0]]
    for before, corner, after in zip(points, points[1:], points[2:]):
        approach, departure = corner - before, after - corner
        approach /= np.linalg.norm(approach)
        departure /= np.linalg.norm(departure)
        turn = math.atan2(
            approach[0] * departure[1] - approach[1] * departure[0],
            approach @ departure,
        )
        radius = 8.0
        tangent = corner - approach * radius * math.tan(abs(turn) / 2)
        left = np.array([-approach[1], approach[0]])
        center = tangent + math.copysign(radius, turn) * left
        start = math.atan2(*(tangent - center)[::-1])
        angles = start + np.linspace(0, turn, 1 + math.ceil(abs(turn) * 64))
        path.extend(center + radius * np.column_stack((np.cos(angles), np.sin(angles))))
    path.append(points[-1])
    path = np.array(path)
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    return distance, path


def mixer_journey():
    approach, depart = drive_line(INBOUND), drive_line(OUTBOUND)
    bay = np.array([INBOUND[-1], BAY])
    reverse = (np.array([0, np.linalg.norm(bay[1] - bay[0])]), bay)
    for start, end, track, backing in [
        (0, START_REVERSE, approach, False),
        (START_REVERSE, START_LOADING, reverse, True),
        (START_LOADING, START_DEPARTURE, None, False),
        (START_DEPARTURE, CYCLE, depart, False),
    ]:
        for tick in range((end - start) * 8):
            if track is None:
                yield np.array(BAY), ("mixer", 16, 0)
                continue
            distance, path = track
            # Ease in and out at the loading manoeuvre. Preserve road speed
            # where the two forward legs join in the middle of the entrance.
            t = tick / (8 * (end - start))
            if backing:
                fraction = t * t * (3 - 2 * t)
            elif start == 0:
                fraction = t + t * t - t * t * t
            else:
                fraction = t * t * (2 - t)
            d = fraction * distance[-1]
            j = min(np.searchsorted(distance, d, side="right"), len(path) - 1)
            direction = path[j] - path[j - 1]
            xy = path[j - 1] + direction * (d - distance[j - 1]) / (
                distance[j] - distance[j - 1]
            )
            heading = math.atan2(direction[1], direction[0]) + (
                math.pi if backing else 0
            )
            yield xy, ("mixer", round(heading / math.tau * 32) % 32, 0)


def journey(stops, role):
    times = np.array(stops)[:, 0]
    curve = PchipInterpolator(times, np.array(stops)[:, 1:], axis=0)
    samples = np.arange(0, times[-1], 1 / 8)
    points = curve(samples)
    directions = curve.derivative()(samples)
    heading = 0.0
    distance = 0.0
    for i, (time, xy, velocity) in enumerate(
        zip(samples, points, directions, strict=True)
    ):
        if i:
            distance += np.linalg.norm(xy - points[i - 1])
        speed = np.linalg.norm(velocity)
        if speed > 0.05:
            heading = math.atan2(velocity[1], velocity[0])
        gait = int(distance / 0.16) % 8 if speed > 0.15 else 8 + int(time * 2) % 4
        yield xy, (role, round(heading / math.tau * 32) % 32, gait)


def bake_actors(terrain, depth):
    raw = bytearray()
    frames, keys = {}, {}
    codes = []
    routes = []
    pixels = CELL * BASE
    axis = (np.arange(pixels) + 0.5) / BASE - CELL / 2
    walks = [(i, stops[-1][0], journey(stops, i)) for i, stops in enumerate(CREW)]
    for role, period, poses in [("mixer", CYCLE, mixer_journey()), *walks]:
        offset = len(raw) // 6
        for (x, y), key in poses:
            z = float(terrain.at(x, y))
            px, py = project(x, y, z)
            ix = np.floor((px - LEFT + axis) * BASE).astype(int)
            iy = np.floor((py - TOP + axis) * BASE).astype(int)
            if (
                min(ix) < 0
                or min(iy) < 0
                or max(ix) >= depth.shape[1]
                or max(iy) >= depth.shape[0]
            ):
                raise ValueError(f"Pose outside scenery at {px}, {py}")
            rgb, heights = base_art(key, BASE)
            visible = visible_pixels(heights, z, depth[np.ix_(iy, ix)])
            art = (
                np.dstack((rgb * visible[:, :, None], 255 * visible))
                .astype(np.uint8)
                .tobytes()
            )
            model = keys.setdefault(key, len(keys)) + 1
            if np.any((heights > -99) & ~visible):
                model = -model
            # Different close-up poses can share the same few base pixels.
            idx = frames.setdefault((model, art), len(frames))
            if idx == len(codes):
                codes.append(model)
            raw.extend(struct.pack("<hhH", round(px * 4), round(py * 4), idx))
        route = {
            "id": "fahrmischer" if role == "mixer" else f"worker-{role + 1}",
            "offset": offset,
            "length": len(raw) // 6 - offset,
            "period": period,
            "phase": MIXER_PHASE if role == "mixer" else round(0.19 * (role + 1), 2),
        }
        routes.append(route)
        if role == "mixer":
            routes.append({**route, "id": "fahrmischer-2", "phase": MIXER_PHASE + 0.5})
    # The browser casts the mixers' shadows and cuts them with the samples
    # that a clipped frame lacks against the whole silhouette.
    casts = {}
    for key, idx in keys.items():
        if key[0] != "mixer":
            continue
        casts[idx + 1] = ("truck", key[1])
        rgb, heights = base_art(key, BASE)
        whole = heights > -99
        art = np.dstack((rgb * whole[:, :, None], 255 * whole)).astype(np.uint8)
        if frames.setdefault((idx + 1, art.tobytes()), len(frames)) == len(codes):
            codes.append(idx + 1)
    order, runs = arrange(codes, casts)
    artwork_of = [art for _, art in frames]
    sheet = Image.new("RGBA", (pixels * 16, pixels * math.ceil(len(frames) / 16)))
    for idx, source in enumerate(order):
        sheet.paste(
            Image.frombytes("RGBA", (pixels, pixels), artwork_of[source]),
            ((idx % 16) * pixels, (idx // 16) * pixels),
        )
    save_lossless_webp(sheet, OUT / "actors.rgba.webp")
    write_poses(OUT / "actors.bin", reorder(raw, order))
    folder = OUT / "models"
    folder.mkdir(exist_ok=True)
    (folder / "frames.bin").write_bytes(
        np.array([codes[i] for i in order], dtype="<i2").tobytes()
    )
    for key, idx in keys.items():
        rgb, heights = artwork(key, DETAIL)
        mask = heights > -99
        yy, xx = np.nonzero(mask)
        mid = len(mask) // 2
        w = max(mid - xx.min(), xx.max() + 1 - mid)
        h = max(mid - yy.min(), yy.max() + 1 - mid)
        crop = np.s_[mid - h : mid + h, mid - w : mid + w]
        save_lossless_webp(
            Image.fromarray(np.dstack((rgb[crop], mask[crop] * 255)).astype(np.uint8)),
            folder / f"{idx}.rgba.webp",
        )
    return routes, runs


def main():
    if WORLD_LOOP_SECONDS % CYCLE:
        raise ValueError("The mixer cycle must divide the world clock")
    track = np.array(
        [(*xy, heading * math.tau / 32) for xy, (_, heading, _) in mixer_journey()]
    )
    if np.linalg.norm(track[-1, :2] - track[0, :2]) > 1:
        raise ValueError("The mixer must drive continuously through the loop seam")
    whole = np.tile(track, (WORLD_LOOP_SECONDS // CYCLE, 1))
    mixers = [
        np.roll(whole, -round(phase * CYCLE * FPS), axis=0)
        for phase in (MIXER_PHASE, MIXER_PHASE + 0.5)
    ]
    if np.min(np.linalg.norm(mixers[0][:, :2] - mixers[1][:, :2], axis=1)) < 10:
        raise ValueError("The two mixers cannot safely share the same 180-second route")
    write_reservations("concrete", mixers, radius=5)
    if "--reservations-only" in sys.argv:
        return
    OUT.mkdir(exist_ok=True)
    survey = local_survey()
    base, depth = scenery(*survey, BASE, (LEFT, TOP, WIDTH, HEIGHT))
    manifest = ROOT / "src/data/concrete-works.json"
    if "--actors-only" in sys.argv:
        # Repaint the crew and mixers against the scenery already published.
        data = json.loads(manifest.read_text())
        data["routes"], data["casts"] = bake_actors(survey[0], depth)
        manifest.write_text(json.dumps(data, indent=2) + "\n")
        return
    x, y, r, b = base.getbbox()
    save_lossless_webp(base.crop((x, y, r, b)), OUT / "plant-decor.webp")
    decor = {
        "left": LEFT + x / BASE,
        "top": TOP + y / BASE,
        "width": (r - x) / BASE,
        "height": (b - y) / BASE,
    }
    tiles = []
    for l in range(LEFT + x // BASE, LEFT + math.ceil(r / BASE), 64):
        for t in range(TOP + y // BASE, TOP + math.ceil(b / BASE), 64):
            patch, _ = scenery(*survey, DETAIL, (l, t, 64, 64))
            tile = save_tile(patch, OUT, l, t, DETAIL)
            if tile:
                tiles.append(tile)
    routes, casts = bake_actors(survey[0], depth)
    data = {
        "decor": decor,
        "decorTiles": tiles,
        "cell": CELL * BASE,
        "columns": 16,
        "density": BASE,
        "anchorX": CELL,
        "anchorY": CELL,
        "positionScale": 4,
        "routes": routes,
        "models": {"folder": "concrete-works/models", "columns": 1, "density": DETAIL},
        "casts": casts,
    }
    manifest.write_text(json.dumps(data, indent=2) + "\n")
    camera = {
        # Frame the tower and the office together. Keep the loading bay accessible on phones.
        "point": [720, -300],
        "bounds": [LEFT, TOP, LEFT + WIDTH, TOP + HEIGHT],
    }
    (ROOT / "src/data/concrete-works-view.json").write_text(json.dumps(camera) + "\n")


if __name__ == "__main__":
    main()
