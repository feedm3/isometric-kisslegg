"""Bake car silhouettes against the same per-pixel height buffer as the town."""

import heapq
import itertools
import math
import struct

import numpy as np
from bridges import town_decks
from PIL import Image
from pose_stream import write_poses
from raster import (
    HEIGHT,
    SCALE,
    TOWN_MARGIN,
    WIDTH,
    A,
    B,
    C,
    D,
    ground,
    project,
    triangle,
)
from roads import ROAD, right_hand_samples
from shapely import LineString, intersects_xy, line_locate_point
from shapely import points as lane_points
from vehicle_art import road_art

STEP = 0.32  # metres per sampled pose; below two map pixels
POSITION_SCALE = 8  # signed int16 across the 4096 px town
DENSITY = 2
CELL = 36
WITNESS_AREA = (2400, 1040, 3400, 1200)  # building/tree checks east of Herrenstraße
JUNCTION = (150.1, 86.9)
ROAD_CLASS = {"L 265": "secondary", "K 8043": "tertiary", "residential": "residential"}


def street_graph(features, network="L 265"):
    graph = {}
    for tags, points, _ in features:
        if network != "residential":
            road_class = ROAD_CLASS[network]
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


def car(angle, body, wagon=False, density=DENSITY, *, punto=False, open_hatch=False):
    """Render a 4.4 × 1.8 m silhouette and the world height at each pixel."""
    co, si = math.cos(angle), math.sin(angle)
    cell = CELL * density // DENSITY
    rgb = np.zeros((cell, cell, 3), np.uint8)
    depth = np.full((cell, cell), -100.0, np.float32)

    def face(points, colour):
        lng, side, z = np.asarray(points).T
        if punto:
            lng, side = lng * 0.88, side * 0.94
        x, y = lng * co - side * si, lng * si + side * co
        u = cell / 2 + density * SCALE * (A * x - B * y)
        v = cell / 2 - density * SCALE * (C * (B * x + A * y) + D * z)
        q = np.column_stack([u, v, z, lng])
        col = np.asarray(colour, np.float64)
        for i in range(1, len(q) - 1):
            triangle(rgb, depth, q[[0, i, i + 1]], col)

    car_faces(angle, body, wagon, face, density > DENSITY, punto, open_hatch)
    return rgb, depth


def car_faces(angle, body, wagon, face, detailed=True, punto=False, open_hatch=False):
    """Local metre polygons shared by traffic sprites and baked parking bays."""
    co, si = math.cos(angle), math.sin(angle)
    paint = np.array(body)
    tyre, hub = [48, 47, 41], [157, 151, 129]
    # Narrower bumpers and a dropped bonnet give the lower body its silhouette.
    stations = [
        (-2.2, 0.65, 0.72),
        (-1.88, 0.87, 0.88),
        (1.05, 0.89, 0.88),
        (1.87, 0.83, 0.73),
        (2.2, 0.64, 0.68),
    ]
    for (a, wa, za), (b, wb, zb) in itertools.pairwise(stations):
        face([(a, -wa, za), (a, wa, za), (b, wb, zb), (b, -wb, zb)], paint)
        for side in (-1, 1):
            face(
                [
                    (a, side * wa, za),
                    (a, side * wa, 0.27),
                    (b, side * wb, 0.27),
                    (b, side * wb, zb),
                ],
                paint * (0.72 if side * (0.6 * si - 0.45 * co) < 0 else 0.88),
            )
    for end, width, belt in (stations[0], stations[-1]):
        face(
            [
                (end, -width, 0.28),
                (end, width, 0.28),
                (end, width, belt),
                (end, -width, belt),
            ],
            paint * 0.8,
        )
        for side in (-1, 1):
            x = end + math.copysign(0.01, end)
            face(
                [
                    (x, side * 0.28, 0.49),
                    (x, side * 0.61, 0.50),
                    (x, side * 0.61, 0.66),
                    (x, side * 0.28, 0.64),
                ],
                [244, 220, 167] if end > 0 else [157, 53, 40],
            )

    base_rear = -1.82 if wagon else -1.55
    roof_rear = -1.39 if wagon else -0.91
    roof_z = 1.54 if wagon else 1.45
    base_front, roof_front = 1.03, 0.34
    wb, wt, zb = 0.79, 0.65, 0.88
    if punto:
        base_rear, roof_rear, roof_front, roof_z = -1.91, -1.49, 0.35, 1.53
    # Sloped windshields, split side glass and a painted roof.
    for end, top, glass in [
        (base_front, roof_front, [119, 151, 154]),
        (base_rear, roof_rear, [79, 107, 111]),
    ]:
        face(
            [(end, -wb, zb), (end, wb, zb), (top, wt, roof_z), (top, -wt, roof_z)],
            glass,
        )

    def window_edge(side, fraction):
        return [
            (base_rear + fraction * (base_front - base_rear), side * wb, zb),
            (roof_rear + fraction * (roof_front - roof_rear), side * wt, roof_z),
        ]

    for side in (-1, 1):
        for start, end, colour in [
            (0, 0.49, [63, 84, 86]),
            (0.49, 0.55, paint * 0.79),
            (0.55, 1, [75, 98, 101]),
        ]:
            low_a, high_a = window_edge(side, start)
            low_b, high_b = window_edge(side, end)
            face([low_a, low_b, high_b, high_a], colour)
    face(
        [
            (roof_rear, -wt, roof_z),
            (roof_rear, wt, roof_z),
            (roof_front, wt, roof_z),
            (roof_front, -wt, roof_z),
        ],
        np.minimum(249, paint * 1.04 + 4),
    )

    if open_hatch:
        # The liftgate pivots from the roof. Two pizza cartons sit on the
        # exposed boot floor during loading and unloading.
        face(
            [
                (-1.93, -0.75, 0.90),
                (-1.93, 0.75, 0.90),
                (-1.49, 0.62, 1.51),
                (-1.49, -0.62, 1.51),
            ],
            [53, 58, 56],
        )
        for z in (0.91, 0.995):
            face(
                [
                    (-1.99, -0.48, z),
                    (-1.99, 0.23, z),
                    (-1.99, 0.23, z + 0.07),
                    (-1.99, -0.48, z + 0.07),
                ],
                [183, 137, 84],
            )
            face(
                [
                    (-1.99, -0.48, z + 0.07),
                    (-1.99, 0.23, z + 0.07),
                    (-1.62, 0.23, z + 0.07),
                    (-1.62, -0.48, z + 0.07),
                ],
                [237, 210, 161],
            )
        face(
            [
                (-1.49, -0.65, 1.54),
                (-1.49, 0.65, 1.54),
                (-2.51, 0.73, 1.89),
                (-2.51, -0.73, 1.89),
            ],
            [92, 117, 118],
        )
        face(
            [
                (-2.48, -0.73, 1.88),
                (-2.48, 0.73, 1.88),
                (-2.74, 0.71, 1.96),
                (-2.74, -0.71, 1.96),
            ],
            paint,
        )

    if punto:
        # Tall rear pillar lamps and the little illuminated delivery roof sign.
        for side in (-1, 1):
            face(
                [
                    (-1.91, side * 0.78, 0.89),
                    (-1.80, side * 0.78, 0.89),
                    (-1.40, side * 0.65, 1.48),
                    (-1.51, side * 0.65, 1.48),
                ],
                [202, 66, 47],
            )
            face(
                [
                    (-0.79, side * 0.29, 1.54),
                    (0.16, side * 0.29, 1.54),
                    (0.07, 0, 1.83),
                    (-0.71, 0, 1.83),
                ],
                [247, 218, 162],
            )
            face(
                [
                    (-0.49, side * 0.22, 1.60),
                    (-0.24, side * 0.22, 1.60),
                    (-0.36, side * 0.04, 1.79),
                ],
                [178, 63, 38],
            )

    if detailed:
        for side in (-1, 1):
            # Flush door handles sit just below the split side glass.
            for x in (-1.10, 0.24):
                face(
                    [
                        (x, side * 0.90, 0.80),
                        (x + 0.19, side * 0.90, 0.80),
                        (x + 0.19, side * 0.90, 0.84),
                        (x, side * 0.90, 0.84),
                    ],
                    [181, 181, 161],
                )
        face(
            [
                (2.205, -0.29, 0.35),
                (2.205, 0.29, 0.35),
                (2.205, 0.29, 0.44),
                (2.205, -0.29, 0.44),
            ],
            [60, 65, 60],
        )

    for x in (-1.34, 1.32):
        for side in (-1, 1):
            for radius, y, colour in [(0.32, 0.90, tyre), (0.14, 0.91, hub)]:
                face(
                    [
                        (
                            x + radius * math.cos(t),
                            side * y,
                            0.34 + radius * math.sin(t),
                        )
                        for t in (i * math.tau / 10 for i in range(10))
                    ],
                    colour,
                )


def visible_pixels(car_z, road_z, scene_z):
    """Absolute sample heights along an orthographic ray, with 6 cm raster tolerance."""
    return (car_z > -99) & (car_z + road_z + 0.06 >= scene_z)


def bake(features, height, world, world_density, buildings_depth, out):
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
    palette = {(0, 0, 0): 0}  # transparent
    frames = {}
    details = []
    binary = bytearray()
    meta = []
    metrics = {"visible": 0, "partial": 0, "hidden": 0}
    samples = {}
    witnesses = {}
    bounds = []
    offsets = ((np.arange(CELL) + 0.5 - CELL / 2) / DENSITY) * world_density
    decks = town_decks(features, height)
    for ri, (start, end) in enumerate(routes):
        road = path(street_graph(features, networks[ri]), start, end)
        width = ROAD[ROAD_CLASS[networks[ri]]]
        lanes = list(right_hand_samples(LineString(road), width / 4, STEP))
        if len(lanes) != 1:
            raise ValueError(
                f"{networks[ri]} route {ri} needs one lane, got {len(lanes)}"
            )
        lane = lanes[0]
        heights = np.array(
            [
                ground(height, np.clip(x, -999.5, 999.49), np.clip(y, -999.5, 999.49))
                for x, y in lane
            ]
        )
        for deck in decks:
            if deck.tags.get("ref") != networks[ri]:
                continue
            on_deck = intersects_xy(
                deck.line.buffer(width / 2, cap_style="flat"), *lane.T
            )
            heights[on_deck] = deck.height(
                line_locate_point(deck.line, lane_points(lane[on_deck]))
            )
        directions = np.gradient(lane, axis=0)
        sprites = []
        for i in range(48):
            rgb, z = car(i * math.tau / 48, bodies[ri], ri in (1, 3))
            colours, indices = np.unique(
                rgb.reshape(-1, 3), axis=0, return_inverse=True
            )
            codes = [
                palette.setdefault(tuple(colour), len(palette)) for colour in colours
            ]
            if len(palette) > 256:
                raise ValueError("Car materials exceed the 8-bit palette")
            sprites.append((np.asarray(codes, np.uint8)[indices].reshape(z.shape), z))
        centres = []
        start_frame = len(binary) // 6
        near = []
        ended = False
        for (x, y), direction, h in zip(lane, directions, heights):
            sx, sy = project(x, y, h)
            px, py = round(sx * POSITION_SCALE), round(sy * POSITION_SCALE)
            sx, sy = px / POSITION_SCALE, py / POSITION_SCALE
            heading = round(math.atan2(direction[1], direction[0]) * 48 / math.tau) % 48
            pixels, z = sprites[heading]
            # Preserve the original 32 px route envelope at the town seam.
            left, top = sx - 16, sy - 16
            original = z > -99
            index = len(binary) // 6 - start_frame
            if (
                left < TOWN_MARGIN
                or top < TOWN_MARGIN
                or left + 32 > WIDTH - TOWN_MARGIN
                or top + 32 > HEIGHT - TOWN_MARGIN
            ):
                ended = index > 0
                continue
            if ended:
                raise ValueError(
                    f"Route {ri} leaves and re-enters the town; split it into continuous lanes"
                )
            if math.dist((x, y), JUNCTION) < 10:
                near.append(index)
            centres.append((sx, sy))
            cols = np.floor(sx * world_density + offsets).astype(int)
            rows = np.floor(sy * world_density + offsets).astype(int)
            foreground = world[np.ix_(rows, cols)]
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
                stone = buildings_depth[
                    np.ix_(
                        rows - WITNESS_AREA[1] * world_density,
                        cols - WITNESS_AREA[0] * world_density,
                    )
                ]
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
            key = np.where(mask, pixels, 0).tobytes()
            frame = frames.setdefault(key, len(frames))
            if frame == len(details):
                # Code 0 is fully hidden. A negative code needs the original foreground mask.
                model = 1 + ri * 48 + heading
                details.append(
                    0 if state == "hidden" else -model if state == "partial" else model
                )
                if state != "hidden":
                    road_art(
                        f"town-{model}",
                        "wagon" if ri in (1, 3) else "car",
                        heading,
                        48,
                        tuple(bodies[ri]),
                    )
            binary.extend(struct.pack("<hhH", px, py, frame))
        if ri < 3 and not near:
            raise ValueError(f"Route {ri} missed junction")
        # Visibility bounds for ~80 m lane sections, padded for the entire sprite.
        for first in range(0, len(centres), 250):
            block = np.array(centres[first : first + 250])
            margin = math.ceil(CELL / DENSITY / 2)
            bounds.append(
                (block.min(axis=0) - margin).tolist()
                + (block.max(axis=0) + margin).tolist()
            )
        meta.append(
            {
                "offset": start_frame,
                "length": len(binary) // 6 - start_frame,
                "entry": min(near, default=-1),
                "exit": max(near, default=-1),
            }
        )
    # Remove the common empty borders before packing. Keep the centre of the
    # original logical cell as the ground anchor when copying into the canvas.
    occupied = np.zeros((CELL, CELL), bool)
    for raw in frames:
        occupied |= np.frombuffer(raw, np.uint8).reshape(CELL, CELL) != 0
    left, top, right, bottom = Image.fromarray(occupied).getbbox()
    width, height_px = right - left, bottom - top
    columns = 64
    sheet = Image.new(
        "P", (columns * width, math.ceil(len(frames) / columns) * height_px)
    )
    for raw, index in frames.items():
        tile = Image.frombytes("P", (CELL, CELL), raw).crop((left, top, right, bottom))
        sheet.paste(tile, ((index % columns) * width, (index // columns) * height_px))
    sheet.putpalette([int(channel) for colour in palette for channel in colour])
    sheet.info["transparency"] = 0
    sheet.convert("RGBA").save(out / "cars.webp", lossless=True, exact=True, method=6)
    write_poses(out / "traffic.bin", binary)
    (out / "traffic-models.bin").write_bytes(np.array(details, dtype="<i2").tobytes())
    if not all(metrics.values()):
        raise ValueError(f"Incomplete occlusion classes: {metrics}")
    return {
        "routes": meta,
        "bounds": bounds,
        "density": DENSITY,
        "positionScale": POSITION_SCALE,
        "step": STEP,
        "cell": CELL,
        "columns": columns,
        "frame": {"left": left, "top": top, "width": width, "height": height_px},
        "poses": metrics,
        "examples": {**samples, **witnesses},
    }
