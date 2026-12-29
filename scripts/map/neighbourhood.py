"""Bake the Gartenstraße and Blumenstraße household survey and looping miniatures.

Run .venv/bin/python scripts/map/neighbourhood.py after the town scenery build.
"""

import hashlib
import json
import math
from functools import partial
from io import BytesIO
from tempfile import TemporaryDirectory

import courtyard
import numpy as np
import sun
from neighbourhood_art import AX, AY, SIZE, artwork
from neighbourhood_sites import RADIUS, STREETS, flower_bed_side, garden_sites
from PIL import Image
from raster import WIDTH, ground
from resident_spacing import PILOT_GESTURES
from sources import CACHE, ROOT

DIRECTORY = ROOT / "public/map/neighbourhood"
DATA = ROOT / "src/data"
# Stable LGL building IDs tie the individually staged discoveries to one house.
DISCOVERIES = [
    ("gartenfest", "Gartenfest mit Wimpelkette", "001000dhihQ", 5.2),
    ("gartendrachen", "Drachen über dem Garten", "001000dhiho", 5.6),
    ("seifenblasen", "Seifenblasen im Sonnenlicht", "001000dhihB", 4.1),
    ("gartentischtennis", "Tischtennis im Grünen", "001000dhiim", 2.8),
    ("gartenatelier", "Ein Bild für die Gartenwand", "001000dhiig", 6.4),
    ("blumendusche", "Eine Dusche für die Blumen", "001000dhihL", 5.7),
    ("hundetrick", "Ein Leckerli für den Sprung", "001000dhiie", 3.8),
    ("seilspringen", "Seilspringen vor dem Haus", "001000dhihc", 2.0),
    ("hofrennen", "Mit dem Kart über die Schanze", "001000dhii2", 6),
    ("apfelernte", "Äpfel für den Obstkorb", "001000dhiih", 5.5),
    ("gartenmusik", "Gitarre und Gartentanz", "001000dhihk", 4.5),
]
ORDINARY = [
    ("lesestunde", "Lesestunde auf der Gartenbank", 7.2),
    ("blumenpflege", "Blumenpflege im Viertel", 6.8),
    ("hofkehren", "Mit dem Besen über den Hof", 5.8),
]
FRAMES = 16
COLS = 4
BASE = 2
MIDDLE = 6
CLOSE = 12


def write_json(path, value):
    path.write_text(
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )


def assign(houses):
    by_id = {h["house"]: h for h in houses}
    groups = {}
    selected = []
    for key, title, suffix, seconds in DISCOVERIES:
        h = by_id[f"DEBW_{suffix}"]
        setting = {
            "seilspringen": "play",
            "seifenblasen": "play",
            "hofrennen": "play",
            "blumendusche": "planting",
        }.get(key, "garden")
        if setting not in h["sites"]:
            raise ValueError(f"{key} lost its {setting} in this survey")
        h.update(h["sites"][setting])
        # Reviewed lawn, connected to the visitor's trip by a foot leg.
        if key == "gartenfest":
            h["garden"] = (-219.79, 357.40)
            h["point"] = (717.07, 981.17)
        selected.append(h)
        groups[key] = (title, seconds, [h])
    settings = {
        "hofkehren": "court",
        "lesestunde": "garden",
        "blumenpflege": "planting",
    }
    for key, title, seconds in ORDINARY:
        groups[key] = (title, seconds, [])
    target = math.floor(len(houses) * 0.7 + 0.5)
    while len(selected) < target:
        before = len(selected)
        for key, _, _ in ORDINARY:
            setting = settings[key]
            available = [
                h
                for h in houses
                if h not in selected
                and setting in h["sites"]
                and all(
                    math.dist(k["point"], h["sites"][setting]["point"]) >= 20
                    for k in selected
                )
            ]
            peers = [h["point"] for h in groups[key][2]]

            def repeat_distance(h, setting=setting, peers=peers):
                return min(
                    (math.dist(h["sites"][setting]["point"], other) for other in peers),
                    default=1000,
                )

            available = [h for h in available if repeat_distance(h) >= 100]
            if available:
                h = max(
                    available,
                    key=lambda h: (
                        min(repeat_distance(h), 210),
                        h["sites"][setting]["score"],
                    ),
                )
                h.update(h["sites"][setting])
                groups[key][2].append(h)
                selected.append(h)
            if len(selected) == target:
                break
        if before == len(selected):
            print(
                f"Placed {before} of the {target} requested households: the remaining sites lack compatible ground or gesture spacing."
            )
            break
    # Keep the household survey stable. Centre the larger circuit on the
    # adjoining paved apron once the garden assignments are complete.
    yard = groups["hofrennen"][2][0]
    yard["garden"] = (-201.21, 409.13)
    yard["point"] = (698, 854)
    # Keep the easel on the lawn by its own house, well clear of the flock.
    studio = groups["gartenatelier"][2][0]
    studio["garden"] = (-129, 410)
    studio["point"] = (945.29, 776.56)
    return groups


def baked_frames(
    kind,
    point,
    garden,
    shade,
    terrain,
    depth,
    *,
    paint=artwork,
    frames=FRAMES,
    close=CLOSE,
):
    u, v = point
    # Closest depth samples come from the same LoD2 roofs, crowns and terrain
    # as the published town. Each painted part carries its own local height.
    density = depth.shape[1] / WIDTH
    axis = (np.arange(SIZE * close) + 0.5) / close
    xx = np.floor((u - AX + axis) * density).astype(int)
    yy = np.floor((v - AY + axis) * density).astype(int)
    if (
        xx[0] >= 0
        and yy[0] >= 0
        and xx[-1] < depth.shape[1]
        and yy[-1] < depth.shape[0]
    ):
        # A surveyed roof ridge supplies its own support height.
        z = garden[2] if len(garden) == 3 else ground(terrain, *garden)
        foreground = depth[np.ix_(yy, xx)]
    else:
        # A regional site can also lie beyond the limits of the town DGM.
        from venue_survey import elevation
        from venue_survey import foreground as regional_foreground

        z = elevation(u, v)
        foreground = regional_foreground(u, v, axis - AX, axis - AY)
    result = []
    fractions = []
    extent = []
    for frame in range(frames):
        a = paint(kind, frame / frames, shade, close)
        rgba = np.array(a.image)
        painted = rgba[:, :, 3] > 0
        hidden = foreground > (z + np.asarray(a.height) / 32.0 + 0.20)
        rgba[hidden] = 0
        fractions.append(
            np.count_nonzero(painted & ~hidden) / np.count_nonzero(painted)
        )
        extent.append(Image.fromarray(rgba).getbbox())
        # The shadow lies on the site's ground and stops at roofs and crowns.
        art = sun.graded(Image.fromarray(rgba), a.stand, close)
        result.append(sun.shaded(art, *a.shade(), foreground <= z + 0.20))
    if min(fractions) < 0.62:
        raise ValueError(
            f"{kind} garden at {garden} has only {min(fractions):.1%} visible art"
        )
    # Scene bounds follow the painted subject, not the shadow beside it.
    box = [
        pick(edge) / close
        for pick, edge in zip((min, min, max, max), zip(*extent), strict=True)
    ]
    return result, round(float(min(fractions)), 3), box


def pack_motion(image, rect, count):
    """Keep stationary pixels once above a grid of the moving regions."""
    w, h = rect["width"], rect["height"]
    rows = math.ceil(count / COLS)
    poses = np.asarray(image).reshape(rows, h, COLS, w, 4)
    first = poses[0, :, 0]
    changed = np.any(poses != first[:, None], axis=(0, 2, 4))
    y, x = np.where(changed)
    if not len(x):
        return image
    left, top = int(x.min()), int(y.min())
    width, height = int(np.ptp(x)) + 1, int(np.ptp(y)) + 1
    size = max(w, width * COLS), h + rows * height
    # Keep a regular sheet if splitting would save less than a third.
    if size[0] * size[1] * 3 > image.width * image.height * 2:
        return image
    rect["motion"] = [left, top, width, height]
    packed = Image.new("RGBA", size)
    packed.paste(image.crop((0, 0, w, h)))
    packed.paste(0, (left, top, left + width, top + height))
    for i in range(count):
        row, col = divmod(i, COLS)
        u, v = col * w + left, row * h + top
        patch = image.crop((u, v, u + width, v + height))
        packed.paste(patch, (col * width, h + row * height))
    return packed


def unique_frames(image, rect, count):
    """Retain the fixed background and one copy of each distinct moving crop."""
    width, height = rect["width"], rect["height"]
    offset = 0
    if "motion" in rect:
        _, _, width, height = rect["motion"]
        offset = rect["height"]
    samples = {}
    order = []
    for i in range(count):
        row, col = divmod(i, COLS)
        x, y = col * width, offset + row * height
        raw = image.crop((x, y, x + width, y + height)).tobytes()
        order.append(samples.setdefault(raw, len(samples)))
    bottom = offset + math.ceil(len(samples) / COLS) * height
    # Retain the simple linear grid for small gains or a partial last row.
    if image.width * (image.height - bottom) * 4 < 64 * 1024:
        return None
    packed = Image.new("RGBA", (image.width, bottom))
    if offset:
        packed.paste(image.crop((0, 0, image.width, offset)))
    for raw, index in samples.items():
        row, col = divmod(index, COLS)
        patch = Image.frombytes("RGBA", (width, height), raw)
        packed.paste(patch, (col * width, offset + row * height))
    return packed, order


def encoded_sheet(image):
    result = BytesIO()
    image.save(result, format="WEBP", lossless=True, exact=True, method=4)
    return result.getvalue()


def sheet(frames, path, *, compact=False, palette=False, share_frames=False):
    boxes = [im.getbbox() for im in frames]
    l = min(b[0] for b in boxes)
    t = min(b[1] for b in boxes)
    r = max(b[2] for b in boxes)
    b = max(b[3] for b in boxes)
    if min(l, t) <= 0 or max(r, b) >= frames[0].width:
        raise ValueError(f"Artwork touches edge of {path.name}")
    width, height = r - l, b - t
    image = Image.new("RGBA", (COLS * width, math.ceil(len(frames) / COLS) * height))
    for i, frame in enumerate(frames):
        image.paste(
            frame.crop((l, t, r, b)), ((i % COLS) * width, (i // COLS) * height)
        )
    # Downsampling introduces thousands of almost identical edge
    # colours; one palette for the whole motion cycle retains stable shading.
    if palette or path.name.endswith("mid.rgba.webp"):
        image = image.quantize(
            colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE
        ).convert("RGBA")
    rect = {"left": l, "top": t, "width": width, "height": height}
    if compact:
        image = pack_motion(image, rect, len(frames))
    data = encoded_sheet(image)
    # Select after palette conversion. This preserves even the translucent
    # edge colours of every original pose, and each tier can share different holds.
    if share_frames and (result := unique_frames(image, rect, len(frames))):
        packed, order = result
        alternative = encoded_sheet(packed)
        if len(alternative) <= len(data):
            rect["order"] = order
            data = alternative
    path.write_bytes(data)
    return rect


def bake(output):
    houses = garden_sites()
    groups = assign(houses)
    terrain = np.load(CACHE / "town-height.npy", mmap_mode="r")
    depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    views = []
    manifests = {}
    roles = {}
    earlier_gestures = {}
    for i, (key, (title, seconds, sites)) in enumerate(groups.items()):
        folder = output / "neighbourhood" / key
        folder.mkdir(parents=True, exist_ok=True)
        base = []
        routes = []
        # Long cycles are capped at one texel per CSS pixel at zoom 6.
        close = 8 if key == "hofrennen" else CLOSE
        details = {MIDDLE: [], close: []}
        bounds = []
        for j, h in enumerate(sites):
            seed = int.from_bytes(
                hashlib.sha256(h["house"].encode()).digest()[:4], "little"
            )
            point = h["point"]
            paint = artwork
            if key in {"blumenpflege", "blumendusche"}:
                side = flower_bed_side(h["garden"])
                paint = partial(artwork, bed_side=side)
            count = courtyard.FRAMES if key == "hofrennen" else FRAMES
            high, visible, art = baked_frames(
                key,
                point,
                h["garden"],
                seed % 6,
                terrain,
                depth,
                paint=paint,
                frames=count,
                close=close,
            )
            offset = len(base)
            base.extend(
                im.resize((SIZE * BASE,) * 2, Image.Resampling.LANCZOS) for im in high
            )
            route_id = f"{key}-{h['house']}"
            routes.append(
                {
                    "id": route_id,
                    "point": [round(value * 8) / 8 for value in point],
                    "offset": offset,
                    "length": count,
                    "period": seconds
                    if key == "hofrennen"
                    else round(seconds * (1 + (seed % 17) / 100), 2),
                    "phase": 0 if key == "hofrennen" else round((seed % 101) / 101, 3),
                }
            )
            if key in PILOT_GESTURES:
                earlier = earlier_gestures.setdefault(PILOT_GESTURES[key], [])
                if earlier:
                    routes[-1]["repeatDistance"] = math.floor(
                        min(math.dist(point, p) for p in earlier)
                    )
                earlier.append(point)
            rect = sheet(high, folder / f"garden-{j}.rgba.webp")
            box = [
                math.floor(point[0] - AX + art[0]) - 1,
                math.floor(point[1] - AY + art[1]) - 1,
                math.ceil(point[0] - AX + art[2]) + 1,
                math.ceil(point[1] - AY + art[3]) + 1,
            ]
            bounds.append(box)
            middle_frame = sheet(
                [
                    im.resize((SIZE * MIDDLE,) * 2, Image.Resampling.LANCZOS)
                    for im in high
                ],
                folder / f"garden-{j}-mid.rgba.webp",
            )
            for density, suffix, frame in (
                (MIDDLE, "-mid", middle_frame),
                (close, "", rect),
            ):
                details[density].append(
                    {
                        "first": j,
                        "count": 1,
                        "bounds": box,
                        "art": f"neighbourhood/{key}/garden-{j}{suffix}.rgba.webp",
                        "frame": frame,
                    }
                )
            roles[h["house"]] = {
                "activity": key,
                "garden": h["garden"],
                "point": point,
                "minimumVisible": visible,
            }
        rect = sheet(base, folder / "actors.rgba.webp")
        manifests[key] = {
            "fixed": True,
            "cell": SIZE * BASE,
            "columns": COLS,
            "density": BASE,
            "anchorX": AX * BASE,
            "anchorY": AY * BASE,
            "positionScale": 8,
            "frame": rect,
            "routes": routes,
            "details": [
                {"scale": density // BASE, "columns": COLS, "groups": pages}
                for density, pages in details.items()
            ],
        }
        views.append(
            {
                "id": key,
                "title": title,
                "location": sites[0]["street"]
                if len(sites) == 1
                else "Blumenstraße und Gartenstraße",
                "point": sites[0]["point"],
                "bounds": bounds,
                "discovery": i < len(DISCOVERIES),
            }
        )
    write_json(output / "neighbourhood.json", views)
    write_json(output / "neighbourhood-loops.json", manifests)
    write_json(
        output / "neighbourhood-houses.json",
        {
            "streets": STREETS,
            "radiusMetres": RADIUS,
            "buildingFunction": "31001_1010",
            "houseCount": len(houses),
            "activeHouseCount": len(roles),
            "houses": [
                {
                    "house": h["house"],
                    "home": h["home"],
                    "street": h["street"],
                    **roles.get(h["house"], {}),
                }
                for h in houses
            ],
        },
    )
    print(
        f"{len(roles)}/{len(houses)} homes, {len(DISCOVERIES)} discoveries; min visible area "
        f"{min(v['minimumVisible'] for v in roles.values()):.1%}"
    )


if __name__ == "__main__":
    # A bad survey placement or a failed encode leaves the working atlas intact.
    from pathlib import Path

    with TemporaryDirectory(dir=ROOT / ".cache") as workdir:
        output = Path(workdir)
        bake(output)
        for path in sorted((output / "neighbourhood").rglob("*")):
            if path.is_file():
                dest = DIRECTORY / path.relative_to(output / "neighbourhood")
                dest.parent.mkdir(parents=True, exist_ok=True)
                path.replace(dest)
        for path in output.glob("*.json"):
            path.replace(DATA / path.name)
