"""An illustrated lawn party on the park side of the Neues Schloss."""

import json
import math
import struct
from dataclasses import dataclass

import numpy as np
from figures import figure, save_figure_sheet
from lossless_webp import save_lossless_webp
from PIL import Image
from pose_stream import write_poses
from raster import draw_face, ground, project
from shapely import Point, Polygon
from sources import CACHE, OSM, ROOT
from traffic import visible_pixels
from walkers import MATERIALS, WARDROBES, building_clearance

# Red mark registered against the palace roof and map marker at native
# (1914.8, 1010.5). The LGL DOP20 shows the terrace edge running ENE.
STAGE = (58.39, 208.20)  # EPSG:25832 relative to the town origin
TANGENT = np.array([0.959, 0.283])
TANGENT /= np.linalg.norm(TANGENT)
INTO_PARK = np.array([-TANGENT[1], TANGENT[0]])
BAND = ("accordion", "horn", "guitar", "drum")
DECK_HALF_WIDTH, DECK_HALF_DEPTH = 7.5, 2.45
# The 770 distinct gestures fill 35 columns by 22 rows with no padded cells.
CELL, DENSITY, COLUMNS = 60, 6, 35
AX, AY, POSITION_SCALE = 28, 47, 4
FRAMES = 16
GOLD, CREAM, BERRY, CORNFLOWER = "daa450", "f2dbab", "c25566", "647d9f"
PAINT = (*MATERIALS, GOLD, CREAM, BERRY, CORNFLOWER)


@dataclass(frozen=True)
class Guest:
    role: str
    x: float
    y: float
    facing: float
    period: float
    phase: float


def cast():
    guests = [
        Guest(role, x, y, math.pi / 2 + yaw, 2.4, i * 0.21)
        for i, (role, x, y, yaw) in enumerate(
            zip(
                BAND,
                [-4.8, -1.7, 1.55, 4.78],
                [0.25, -0.2, 0.35, -0.3],
                [-0.12, 0.03, -0.08, 0.12],
                strict=True,
            )
        )
    ]
    # Small groups fan out from the terrace. Individuals leave each other
    # room to move while sharing the same focal point across the lawn.
    groups = [
        (-3.6, 12.05, 4),
        (0.1, 10.8, 4),
        (5.0, 11.6, 4),
        (-8.3, 14.7, 5),
        (-3.2, 14.9, 5),
        (2.3, 15.4, 4),
        (7.7, 16.0, 5),
        (-8.8, 19.5, 4),
        (-3.4, 19.2, 3),
        (1.6, 20.4, 4),
        (7, 20.7, 4),
    ]
    offsets = [(-1.32, -0.22), (0.16, -0.81), (1.53, 0.1), (-0.49, 0.98), (1.2, 1.63)]
    gestures = ("sway", "step", "clap", "cheer", "step", "clap", "sway")
    for group, (cx, cy, count) in enumerate(groups):
        yaw = 0.48 * math.sin(1.7 * group)
        for j, (dx, dy) in enumerate(offsets[:count]):
            x = cx + dx * math.cos(yaw) - dy * math.sin(yaw)
            y = cy + dx * math.sin(yaw) + dy * math.cos(yaw)
            i = len(guests)
            facing = math.atan2(-y, -x) + 0.09 * math.sin(i * 1.72)
            guests.append(
                Guest(
                    gestures[(i + group) % len(gestures)],
                    x,
                    y,
                    facing,
                    2.7 + 0.23 * ((i + group) % 6),
                    (i * 0.37 + group * 0.13) % 1,
                )
            )
    return guests


def world_xy(x, y):
    # Stage-right and the front apron form the local coordinates. The audience
    # occupies the positive y side, looking back towards the palace.
    xy = np.array(STAGE) + TANGENT * x + INTO_PARK * y
    return xy[0], xy[1]


def position(guest, angle):
    x, y, facing = guest.x, guest.y, guest.facing
    if guest.role == "step":
        x += 0.24 * math.sin(angle)
        y += 0.09 * math.cos(2 * angle)
        facing += 0.09 * math.sin(angle)
    elif guest.role == "sway":
        facing += 0.11 * math.sin(angle)
    heading = TANGENT * math.cos(facing) + INTO_PARK * math.sin(facing)
    return *world_xy(x, y), math.atan2(heading[1], heading[0])


def drum_stroke(sign, beat):
    # Alternate left and right, hinging a fixed-length stick at each wrist.
    # The low point meets the skin at z = 1.30, just inside the rim.
    lift = (1 + sign * beat) / 2
    hand = (0.32, sign * 0.30, 1.37 + 0.15 * lift)
    dz = -0.07 + 0.22 * lift
    tip = (hand[0] + math.sqrt(0.26**2 - 0.17**2 - dz**2), sign * 0.13, hand[2] + dz)
    return hand, tip


def guest_sprite(index, role, heading, angle, scale=1):
    pixels, depth, oval = figure(
        heading, CELL * scale, DENSITY * scale, AX * scale, AY * scale, PAINT
    )
    coat, legs, skin, hair = WARDROBES[(index * 5 + index // 6) % len(WARDROBES)]
    if index % 7 == 0:
        coat = BERRY
    elif index % 7 == 3:
        coat = CORNFLOWER
    beat, off = math.sin(angle), math.cos(angle)
    bob = (0.045 if role == "sway" else 0.09) * (1 + math.sin(2 * angle)) / 2
    lean = 0.105 * beat if role == "sway" else 0
    waist = 0.91 + bob
    head = 1.64 + bob

    def stroke(start, end, r, colour):
        delta = np.subtract(end, start)
        centre = (np.array(start) + end) / 2
        if abs(delta[2]) > 0.12 and max(abs(delta[:2])) < 2 * abs(delta[2]):
            oval(
                centre,
                (r, r, abs(delta[2]) / 2 + r * 0.45),
                colour,
                delta[0] / delta[2],
                delta[1] / delta[2],
            )
        else:
            for t in np.linspace(
                0, 1, max(2, math.ceil(np.linalg.norm(delta) / r * 1.3))
            ):
                oval(start + t * delta, (r, r, r), colour)

    for sign in (-1, 1):
        reach = 0.26 * sign * beat if role == "step" else 0
        knee = (reach * 0.38, sign * 0.13, 0.5)
        foot = (reach, sign * 0.14, 0.12)
        stroke((0, sign * 0.13, waist), knee, 0.132, legs)
        stroke(knee, foot, 0.11, legs)
        oval(foot, (0.178, 0.12, 0.10), "443e38")
    oval((0, lean * 0.45, waist + 0.25), (0.235, 0.30, 0.40), coat, 0.08, lean)
    oval((0.03, lean, head), (0.185, 0.19, 0.228), skin)
    oval((-0.02, lean, head + 0.11), (0.19, 0.198, 0.14), hair)
    # Hats, a contrasting scarf or a skirt hem give the six coat colours
    # several silhouettes. Their proportions stay legible in the wide view.
    if index % 8 in (1, 5):
        oval(
            (0.035, lean, head + 0.15),
            (0.255, 0.226, 0.048),
            CREAM if index % 2 else coat,
        )
        oval(
            (-0.01, lean, head + 0.20),
            (0.172, 0.163, 0.085),
            CREAM if index % 2 else coat,
        )
    elif index % 8 == 4:
        oval((0, 0, waist + 0.48), (0.225, 0.26, 0.055), CREAM)
    if index % 5 == 1:
        oval((0, 0, waist + 0.02), (0.245, 0.342, 0.26), coat)
    for sign in (-1, 1):
        shoulder = (0, sign * 0.245, waist + 0.47)
        if role == "sway":
            hand = (0.39 + 0.06 * off, sign * 0.22, waist + 0.10 + 0.14 * max(beat, 0))
        elif role == "clap":
            hand = (
                0.40,
                sign * (0.082 + 0.27 * off**2),
                waist + 0.65 + 0.12 * beat,
            )
        elif role == "cheer":
            hand = (0.13, sign * (0.34 + 0.12 * off), waist + 1.02 + 0.12 * beat)
        elif role == "step":
            hand = (0.46, sign * 0.28, waist + 0.43 + 0.19 * beat)
        elif role == "horn":
            hand = (0.39 if sign == 1 else 0.27, sign * 0.11, waist + 0.58)
        elif role == "guitar":
            hand = (
                (0.45, -0.14, 1.12 + 0.12 * beat)
                if sign < 0
                else (0.37, 0.33 + 0.05 * off, 1.47 + 0.04 * off)
            )
        elif role == "drum":
            hand, tip = drum_stroke(sign, beat)
        else:
            hand = (0.37, sign * (0.32 + 0.06 * beat), 1.24)
        elbow = (
            0.17,
            sign * max(0.34, abs(hand[1])),
            (shoulder[2] + hand[2]) / 2 - 0.12,
        )
        stroke(shoulder, elbow, 0.099, coat)
        stroke(elbow, hand, 0.079, skin)
        oval(hand, (0.095, 0.088, 0.10), skin)
        if role == "drum":
            stroke(hand, tip, 0.028, CREAM)
    if role == "accordion":
        oval((0.34, 0, 1.22), (0.19, 0.32 + 0.06 * beat, 0.225), BERRY)
        for k in (-2, -1, 0, 1, 2):
            oval((0.465, k * (0.074 + 0.014 * beat), 1.22), (0.05, 0.024, 0.188), CREAM)
    elif role == "horn":
        stroke(
            (0.17, 0, head - 0.07), (0.59, 0.02, head - 0.12 + 0.08 * beat), 0.075, GOLD
        )
        oval((0.68, 0, head - 0.12 + 0.08 * beat), (0.14, 0.20, 0.205), GOLD)
        oval((0.78, 0, head - 0.12 + 0.08 * beat), (0.06, 0.15, 0.155), "70524b")
    elif role == "guitar":
        oval((0.30, -0.14, 1.07), (0.13, 0.25, 0.27), GOLD)
        oval((0.31, 0.046, 1.21), (0.118, 0.15, 0.185), GOLD)
        oval((0.426, -0.06, 1.14), (0.033, 0.071, 0.071), "443e38")
        stroke((0.31, -0.04, 1.18), (0.37, 0.54, 1.64), 0.057, "70524b")
        oval((0.37, 0.56, 1.66), (0.065, 0.091, 0.085), GOLD)
    elif role == "drum":
        oval((0.36, 0, 1.02), (0.31, 0.38, 0.26), BERRY)
        oval((0.36, 0, 1.23), (0.30, 0.37, 0.075), CREAM)
    return pixels, depth


def deck_level(height):
    # One level platform spans the gently sloping paved terrace.
    return (
        max(
            ground(height, *world_xy(x, y))
            for x in (-DECK_HALF_WIDTH, DECK_HALF_WIDTH)
            for y in (-DECK_HALF_DEPTH, DECK_HALF_DEPTH)
        )
        + 0.82
    )


def decorations(height, scene, scene_density, path, density):
    level = deck_level(height)
    corners = []
    for x in (-8.2, 8.2):
        for y in (-3.15, 3.8):
            e, n = world_xy(x, y)
            for z in (ground(height, e, n) - 0.4, level + 3.4):
                corners.append(project(e, n, z))
    left, top = np.floor(np.min(corners, axis=0)).astype(int) - 1
    right, bottom = np.ceil(np.max(corners, axis=0)).astype(int) + 1
    w, h = int(right - left), int(bottom - top)
    rgb = np.zeros((h * density, w * density, 3), np.uint8)
    relief = np.full(rgb.shape[:2], -100.0, np.float32)

    def face(vertices, colour):
        coords = np.array([(*world_xy(x, y), z) for x, y, z in vertices])
        indices = [[0, i, i + 1] for i in range(1, len(vertices) - 1)]
        draw_face(
            rgb,
            relief,
            coords,
            indices,
            np.array(tuple(bytes.fromhex(colour)), float),
            offset=(left, top),
            density=density,
        )

    def box(x0, y0, x1, y1, z0, z1, colours):
        base = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for i in range(4):
            a, b = base[i - 1], base[i]
            face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], colours[i % 2])
        face([(*a, z1) for a in base], colours[2])

    def slab(x0, y0, x1, y1, z, tint):
        face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], tint)

    # A timber apron, boards and steps make the deck readable from the
    # palace-side camera. The two speaker stacks frame the band.
    dx, dy = DECK_HALF_WIDTH, DECK_HALF_DEPTH
    box(-dx, -dy, dx, dy, level - 2.2, level, ("754f3e", "916448", "c4966c"))
    for y in np.arange(-dy + 0.4, dy, 0.55):
        slab(-dx, y, dx, y + 0.055, level + 0.012, "a77e59")
    box(-dx, -dy, dx, dy, level - 0.16, level - 0.07, ("b68a62", "c29871", "c79d75"))
    for x in (-6.6, 6.6):
        box(
            x - 0.39,
            -0.27,
            x + 0.39,
            0.51,
            level,
            level + 1.50,
            ("3d4545", "4d5351", "62685d"),
        )
        for z in (0.38, 1.00):
            box(
                x - 0.31,
                -0.29,
                x + 0.32,
                -0.24,
                level + z - 0.10,
                level + z + 0.10,
                ("39413f", "333b39", "414b47"),
            )
    for i in range(3):
        front = dy + (3 - i) * 0.32
        box(
            -2.1,
            dy - 0.02,
            2.1,
            front,
            level - 1.6,
            level - 0.22 * (3 - i),
            ("92705a", "8c6750", "c89f76"),
        )
    # Light canvas flags hang high enough for the players to remain visible.
    for x in (-7.15, 7.15):
        box(
            x - 0.065,
            -1.99,
            x + 0.065,
            -1.86,
            level,
            level + 3.32,
            ("7a6049", "8a7057", "be9368"),
        )
    y = -1.92

    def rope(x):
        return level + 3.24 - 0.48 * (1 - (x / 7.15) ** 2)

    for a, b in zip(
        np.linspace(-7.15, 7.15, 21)[:-1], np.linspace(-7.15, 7.15, 21)[1:], strict=True
    ):
        face(
            [
                (a, y, rope(a)),
                (b, y, rope(b)),
                (b, y, rope(b) - 0.04),
                (a, y, rope(a) - 0.04),
            ],
            "766047",
        )
    for i, a in enumerate(np.arange(-7.0, 6.6, 1.08)):
        b = a + 0.8
        face(
            [
                (a, y - 0.025, rope(a)),
                (b, y - 0.025, rope(b)),
                ((a + b) / 2, y - 0.025, rope((a + b) / 2) - 0.69),
            ],
            ["b75648", "ddb861", "608c83", "ece1bd"][i % 4],
        )
    rows = (
        (top + (np.arange(relief.shape[0]) + 0.5) / density) * scene_density
    ).astype(int)
    cols = (
        (left + (np.arange(relief.shape[1]) + 0.5) / density) * scene_density
    ).astype(int)
    visible = (relief > -99) & (relief + 0.05 >= scene[np.ix_(rows, cols)])
    rgba = np.dstack((rgb, visible.astype(np.uint8) * 255))
    rgba[~visible] = 0
    save_lossless_webp(Image.fromarray(rgba), path)
    return {"left": int(left), "top": int(top), "width": w, "height": h}, relief


def bake_party(features, height, scene, scene_density, models, out):
    guests = cast()
    park = next(Polygon(p) for t, p, _ in features if t.get("leisure") == "park")
    clearance = building_clearance(models)
    terrace = Polygon(
        [
            world_xy(x, y)
            for x, y in [(-7.5, -2.45), (7.5, -2.45), (7.5, 2.45), (-7.5, 2.45)]
        ]
    )
    if clearance.intersects(terrace):
        raise ValueError("Check stage clearance in the palace survey")
    (out / "party-detail").mkdir(exist_ok=True)
    base = bake_cast(guests, park, clearance, height, scene, scene_density, out, 1)
    base["details"] = [
        bake_cast(guests, park, clearance, height, scene, scene_density, out, scale)
        for scale in (2, 4)
    ]
    (ROOT / "src/data/party.json").write_text(json.dumps(base, indent=2) + "\n")


def bake_cast(guests, park, clearance, height, scene, scene_density, out, scale):
    detail = scale > 1
    cell, density = CELL * scale, DENSITY * scale
    decor_file = f"party-detail/decor-{scale}.webp" if detail else "party-decor.webp"
    decor, relief = decorations(height, scene, scene_density, out / decor_file, density)
    level = deck_level(height)
    anchors = []
    routes = []
    binary = bytearray()
    frames = {}
    groups = []
    detail_frames = []
    rows = (np.arange(cell) + 0.5 - AY * scale) / density
    cols = (np.arange(cell) + 0.5 - AX * scale) / density
    for i, guest in enumerate(guests):
        route = {
            "id": f"{guest.role}-{i + 1}",
            "role": guest.role,
            "offset": i * FRAMES,
            "length": FRAMES,
            "period": round(guest.period, 3),
            "phase": round(guest.phase, 3),
        }
        routes.append(route)
        for step in range(FRAMES):
            angle = math.tau * step / FRAMES
            x, y, facing = position(guest, angle)
            onstage = guest.role in BAND
            if onstage:
                h = level
            else:
                h = ground(height, x, y)
                if not park.covers(Point(x, y).buffer(0.4)) or clearance.contains(
                    Point(x, y)
                ):
                    raise ValueError(f"{route['id']} needs a position on the park lawn")
            px, py = [round(v * POSITION_SCALE) for v in project(x, y, h)]
            pixels, z = guest_sprite(i, guest.role, facing, angle, scale)
            r = ((py / POSITION_SCALE + rows) * scene_density).astype(int)
            c = ((px / POSITION_SCALE + cols) * scene_density).astype(int)
            anchors.append((px / POSITION_SCALE, py / POSITION_SCALE))
            foreground = scene[np.ix_(r, c)]
            if onstage:
                # The foreground PA cabinets, rope and deck edge can hide a
                # musician too. Sample those surfaces in the very same rays.
                sr = np.floor(
                    (py / POSITION_SCALE + rows - decor["top"]) * density
                ).astype(int)
                sc = np.floor(
                    (px / POSITION_SCALE + cols - decor["left"]) * density
                ).astype(int)
                ri = (sr >= 0) & (sr < relief.shape[0])
                ci = (sc >= 0) & (sc < relief.shape[1])
                foreground[np.ix_(ri, ci)] = np.maximum(
                    foreground[np.ix_(ri, ci)], relief[np.ix_(sr[ri], sc[ci])]
                )
            visible = visible_pixels(z, h, foreground)
            sprite = np.where(visible, pixels, 0).astype(np.uint8)
            if np.count_nonzero(sprite > 1) < np.count_nonzero(pixels > 1) * (
                0.60 if onstage else 0.80
            ):
                raise ValueError(f"{route['id']} needs a clearer spot on the lawn")
            key = sprite.tobytes()
            if detail:
                detail_frames.append(key)
                continue
            binary.extend(
                struct.pack("<hhH", px, py, frames.setdefault(key, len(frames)))
            )
        # Four nearby guests share one texture. The close tier uses one frame
        # per pose so its pages reuse the base book's coordinates and clock.
        if detail and ((i + 1) % 4 == 0 or i == len(guests) - 1):
            first = (i // 4) * 4
            points = np.array(anchors[first * FRAMES :])
            name = f"party-detail/{first}-{scale}.rgba.webp"
            frame = save_figure_sheet(detail_frames, out / name, cell, 8, PAINT)
            groups.append(
                {
                    "first": first,
                    "count": i - first + 1,
                    "bounds": [
                        math.floor(points[:, 0].min()) - 5,
                        math.floor(points[:, 1].min()) - 9,
                        math.ceil(points[:, 0].max()) + 5,
                        math.ceil(points[:, 1].max()) + 2,
                    ],
                    "art": name,
                    "frame": frame,
                }
            )
            detail_frames.clear()
    if detail:
        return {"scale": scale, "columns": 8, "decor": decor_file, "groups": groups}
    frame = save_figure_sheet(frames, out / "party.webp", cell, COLUMNS, PAINT)
    write_poses(out / "party.bin", binary)
    poses = np.array(anchors)
    bounds = [
        min(decor["left"], math.floor(poses[:, 0].min()) - 5),
        min(decor["top"], math.floor(poses[:, 1].min()) - 9),
        max(decor["left"] + decor["width"], math.ceil(poses[:, 0].max()) + 5),
        max(decor["top"] + decor["height"], math.ceil(poses[:, 1].max()) + 2),
    ]
    focus = [round((bounds[0] + bounds[2]) / 2), round((bounds[1] + bounds[3]) / 2)]
    return {
        "sheetPath": "party.webp",
        "center": focus,
        "bounds": bounds,
        "cell": CELL,
        "density": DENSITY,
        "columns": COLUMNS,
        "frame": frame,
        "anchorX": AX,
        "anchorY": AY,
        "positionScale": POSITION_SCALE,
        "decor": decor,
        "routes": routes,
    }


if __name__ == "__main__":
    from building_supplement import models as supplementary_models
    from landscape import buildings
    from raster import HEIGHT, WIDTH

    height = np.load(CACHE / "town-height.npy", mmap_mode="r")
    models = buildings()
    models.extend(
        supplementary_models(
            (565, 5292),
            lambda x, y: height[int(y + 1000), int(x + 1000)],
            (0, 0, WIDTH, HEIGHT),
        )
    )
    depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    bake_party(
        json.loads(OSM.read_text()),
        height,
        depth,
        depth.shape[1] // WIDTH,
        models,
        ROOT / "public/map",
    )
