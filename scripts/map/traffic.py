"""Bake car silhouettes against the same per-pixel height buffer as the town."""

import heapq
import itertools
import math
import struct

import numpy as np
from PIL import Image
from raster import SCALE, TOWN_MARGIN, A, B, C, D, project, triangle

STEP = 0.32  # metres per sampled pose; below two map pixels
CELL = 32
JUNCTION = (150.1, 86.9)


def street_graph(features, network="L 265"):
    graph = {}
    for tags, points, _ in features:
        if network != "residential":
            road_class = "secondary" if network == "L 265" else "tertiary"
            if tags.get("ref") != network or tags.get("highway") != road_class:
                continue
        elif (
            tags.get("name") not in {"Schützengasse", "Jägerstraße"}
            or tags.get("highway") != "residential"
        ):
            continue
        access = next(
            (
                tags[key]
                for key in ("motorcar", "motor_vehicle", "vehicle", "access")
                if key in tags
            ),
            "yes",
        )
        if access not in {"yes", "permissive", "designated"}:
            continue
        for a, b in itertools.pairwise(points):
            a, b = tuple(a), tuple(b)
            if tags.get("oneway") != "-1":
                graph.setdefault(a, []).append(b)
            if tags.get("oneway") != "yes":
                graph.setdefault(b, []).append(a)
    return graph


def path(graph, start, end):
    previous = {start: None}
    dist = {start: 0}
    queue = [(0, start)]
    while queue:
        d, node = heapq.heappop(queue)
        if node == end:
            break
        if d != dist[node]:
            continue
        for nxt in graph.get(node, []):
            cost = d + math.dist(node, nxt)
            if cost < dist.get(nxt, math.inf):
                dist[nxt] = cost
                previous[nxt] = node
                heapq.heappush(queue, (cost, nxt))
    if end not in previous:
        raise ValueError(f"No connected road from {start} to {end}")
    points = []
    while end is not None:
        points.append(end)
        end = previous[end]
    return np.array(points[::-1])


def car(angle, body):
    """Sprite colour and relative world height from a little 3D car in metres."""
    cos, sin = np.cos(angle), np.sin(angle)
    rgb = np.zeros((CELL, CELL, 3), np.uint8)
    depth = np.full((CELL, CELL), -100.0, np.float32)

    def face(points, col):
        lng, side, z = np.array(points).T
        x, y = lng * cos - side * sin, lng * sin + side * cos
        u = CELL // 2 + SCALE * (A * x - B * y)
        v = CELL // 2 - SCALE * (C * (B * x + A * y) + D * z)
        q = np.column_stack([u, v, z, lng])
        cl = np.array(col, np.float64)
        for i in range(1, len(q) - 1):
            triangle(rgb, depth, q[[0, i, i + 1]], cl)

    def box(a, b, w, z, Z, col):
        for flank in [-1, 1]:
            face(
                [
                    (a, flank * w, z),
                    (b, flank * w, z),
                    (b, flank * w, Z),
                    (a, flank * w, Z),
                ],
                np.array(col) * (0.77 if flank < 0 else 0.87),
            )
        for end in [a, b]:
            face(
                [(end, -w, z), (end, w, z), (end, w, Z), (end, -w, Z)],
                np.array(col) * 0.81,
            )
        face([(a, -w, Z), (a, w, Z), (b, w, Z), (b, -w, Z)], col)

    box(-2.2, 2.2, 0.89, 0.23, 0.91, body)
    box(-1.32, 0.82, 0.77, 0.91, 1.42, [64, 85, 87])
    box(-1.04, 0.45, 0.73, 1.42, 1.47, body)
    return rgb, depth


def visible_pixels(car_z, road_z, scene_z):
    """Absolute sample heights along an orthographic ray, with 6 cm raster tolerance."""
    return (car_z > -99) & (car_z + road_z + 0.06 >= scene_z)


def bake(features, height, world, buildings_depth, out):
    routes = [
        ((-201.3, 763.5), (688.9, -313.7)),
        ((688.9, -313.7), (-201.3, 763.5)),
        ((130.1, 164.3), (263.6, -0.5)),
        ((-749.3, -1313.5), (65.1, 79.8)),
        ((65.1, 79.8), (-749.3, -1313.5)),
    ]
    networks = ["L 265", "L 265", "residential", "K 8043", "K 8043"]
    bodies = [
        [169, 65, 48],
        [239, 220, 168],
        [62, 119, 145],
        [61, 110, 97],
        [199, 144, 77],
    ]
    atlas = []
    lookup = {}
    binary = bytearray()
    meta = []
    metrics = {"visible": 0, "partial": 0, "hidden": 0}
    samples = {}
    witnesses = {}
    for ri, (start, end) in enumerate(routes):
        road = path(street_graph(features, networks[ri]), start, end)
        segments = []
        for a, b in itertools.pairwise(road):
            if np.linalg.norm(b - a) > 0.05:
                segments.append((a, b))
        ds = np.array([np.linalg.norm(b - a) for a, b in segments])
        tangents = np.array([(b - a) / length for (a, b), length in zip(segments, ds)])
        lengths = np.r_[0, np.cumsum(ds)]
        sprites = [car(i * 2 * math.pi / 48, bodies[ri]) for i in range(48)]
        start_frame = len(binary) // 6
        near = []
        ended = False
        for s in np.arange(0, lengths[-1], STEP):
            k = min(len(ds) - 1, np.searchsorted(lengths, s, side="right") - 1)
            a, b = segments[k]
            direction = (b - a) / ds[k]
            p = a + direction * (s - lengths[k])

            # Right-hand lane. Blend directions around nodes so the lane follows bends.
            blend = min(3, ds[k] / 2)
            before = s - lengths[k]
            after = lengths[k + 1] - s
            if before < blend:
                direction = direction * (0.5 + 0.5 * before / blend) + tangents[
                    max(0, k - 1)
                ] * (0.5 - 0.5 * before / blend)
            elif after < blend:
                direction = direction * (0.5 + 0.5 * after / blend) + tangents[
                    min(k + 1, len(ds) - 1)
                ] * (0.5 - 0.5 * after / blend)
            direction = direction / np.linalg.norm(direction)
            x, y = p + np.array([direction[1], -direction[0]]) * 1.52
            h = height[int(np.clip(y + 1000, 0, 1999)), int(np.clip(x + 1000, 0, 1999))]
            sx, sy = project(x, y, h)
            sx, sy = round(sx), round(sy)
            rgb, z = sprites[
                round(math.atan2(direction[1], direction[0]) * 48 / (2 * math.pi)) % 48
            ]
            left, top = sx - CELL // 2, sy - CELL // 2
            original = z > -99
            index = len(binary) // 6 - start_frame
            if (
                left < TOWN_MARGIN
                or top < TOWN_MARGIN
                or left + CELL > world.shape[1] - TOWN_MARGIN
                or top + CELL > world.shape[0] - TOWN_MARGIN
            ):
                ended = index > 0
                continue
            if ended:
                raise ValueError(
                    f"Route {ri} leaves and re-enters the town; split it into continuous lanes"
                )
            if math.dist(p, JUNCTION) < 10:
                near.append(index)
            foreground = world[top : top + CELL, left : left + CELL]
            mask = visible_pixels(z, h, foreground)
            state = (
                "hidden"
                if not mask.any()
                else "visible"
                if np.array_equal(mask, original)
                else "partial"
            )
            metrics[state] += 1
            if state not in samples and (
                state != "partial" or 0.18 < mask.sum() / original.sum() < 0.8
            ):
                samples[state] = [
                    ri,
                    index,
                    sx,
                    sy,
                    int(mask.sum()),
                    int(original.sum()),
                ]
            # Record real poses for an independent browser compositing check.
            if ri == 0 and 2640 < index < 3400 and state != "visible":
                stone = buildings_depth[top : top + CELL, left : left + CELL]
                blocked = original & ~mask
                vegetation = foreground > stone + 0.08
                if np.all(vegetation[blocked]):
                    occluder = "tree"
                elif np.all(~vegetation[blocked]) and np.median(stone[blocked]) - h > 2:
                    occluder = "building"
                else:
                    occluder = None
                if occluder and (
                    state == "hidden" or 0.18 < mask.sum() / original.sum() < 0.8
                ):
                    witnesses.setdefault(
                        occluder + "-" + state,
                        [ri, index, sx, sy, int(mask.sum()), int(original.sum())],
                    )
            rgba = np.dstack([rgb, mask.astype(np.uint8) * 255])
            rgba[~mask] = 0
            key = rgba.tobytes()
            if key not in lookup:
                lookup[key] = len(atlas)
                atlas.append(rgba)
            binary.extend(struct.pack("<hhH", sx, sy, lookup[key]))
        if ri < 3 and not near:
            raise ValueError(f"Route {ri} missed junction")
        meta.append(
            {
                "offset": start_frame,
                "length": len(binary) // 6 - start_frame,
                "entry": min(near, default=-1),
                "exit": max(near, default=-1),
            }
        )
    sheet = Image.new("RGBA", (64 * CELL, math.ceil(len(atlas) / 64) * CELL))
    for i, arr in enumerate(atlas):
        sheet.paste(Image.fromarray(arr), ((i % 64) * CELL, (i // 64) * CELL))
    sheet.save(out / "cars.png", optimize=True)
    (out / "traffic.bin").write_bytes(binary)
    if not all(metrics.values()):
        raise ValueError(f"Incomplete occlusion classes: {metrics}")
    return {
        "routes": meta,
        "step": STEP,
        "cell": CELL,
        "columns": 64,
        "poses": metrics,
        "examples": {**samples, **witnesses},
    }
