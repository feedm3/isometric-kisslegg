"""Bake fictional outdoor encounters with the town's garden miniature painter.

Run .venv/bin/python scripts/map/encounters.py after the town and regional scenery builds.
Each site uses local east/north metres relative to (566000, 5293000), the town
terrain and depth survey, and the same ground anchor at all three art densities.
Sites on roofs include the local LoD2 height above the atlas datum.
"""

import math
from pathlib import Path
from tempfile import TemporaryDirectory

import cosmic_scenes
import dinosaurs
import farm_scenes
import forest_scenes
import lakeside_scene
import market_scene
import meadow_scene
import moor_scenes
import numpy as np
import pasture_scene
import peat_workings
import stork_scene
import sun
import tall_tales
import town_scenes
import village_scenes
import waterside_scenes
import wedding_scene
from neighbourhood import BASE, CLOSE, COLS, MIDDLE, baked_frames, sheet, write_json
from neighbourhood_art import (
    AX,
    AY,
    BLUE,
    CORAL,
    GOLD,
    HONEY,
    INK,
    LINEN,
    SIZE,
    WOOD,
    Paint,
    person,
)
from PIL import Image
from raster import ground, project
from sources import CACHE, ROOT
from venue_survey import pixel


def progress(t, start, end):
    return min(1.0, max(0.0, (t - start) / (end - start)))


def ease(t):
    return t * t * (3 - 2 * t)


def fetch(p, phase):
    # A running start, a catch in mid-air and a trot back to the thrower.
    release, catch = 6 / FRAMES, 21 / FRAMES
    flight = progress(phase, release, catch)
    out = progress(phase, 0.06, catch)
    back = progress(phase, 0.51, 0.94)
    jump = max(0, 1 - ((phase - catch) / 0.075) ** 2)
    stride = math.sin(math.tau * (3 * ease(out) + 4 * ease(back)))
    x = -4.7 + 12.6 * (ease(out) - ease(back))
    y = 0.8 - 1.65 * math.sin(math.pi * out) + 1.1 * math.sin(math.pi * back)
    reach = math.sin(math.pi * progress(phase, 0, release * 2))
    take = math.sin(math.pi * progress(phase if phase > 0.5 else 1 + phase, 0.87, 1.05))
    wrist = (1.55 + 0.50 * reach, -2.73 - 1.75 * reach + 0.59 * take)
    hand = person(
        p,
        -7.65,
        1,
        3,
        hat=True,
        gaze=0.12 * take - 0.06 * math.sin(math.pi * flight),
        lean=0.25 * reach + 0.48 * take,
        hands=((-0.8, -2.72), wrist),
    )(*wrist)
    p.ground(y)
    y -= 1.75 * jump + 0.14 * abs(stride)
    turn = (
        -math.cos(math.pi * progress(phase, 0.01, 0.09))
        if phase < catch
        else math.cos(math.pi * progress(phase, 0.49, 0.57))
    )
    for side in (-1, 1):
        for limb in (-1, 1):
            hip = x + limb * 0.67 * turn + side * 0.26 * (1 - abs(turn))
            # Reach out at the apex. Stagger the far paws so they remain
            # visible even when the running stride passes through zero.
            paw = hip + side * (stride * 0.42 + 0.13) + limb * turn * jump * 0.66
            height = y - 0.09 + side * 0.06 - jump * (0.12 + limb * 0.09)
            shade = WOOD if side < 0 else HONEY
            p.line(
                [(hip, y - 0.95), (paw, height)],
                shade,
                0.24,
                0.23 + jump / 2,
            )
            p.oval(paw + turn * 0.06, height, 0.16, 0.09, shade, 0.08 + jump / 2)
    p.line(
        [
            (x - turn * 0.82, y - 1.05),
            (x - turn * 1.74, y - 1.83 + 0.35 * math.sin(phase * 8 * math.tau)),
        ],
        WOOD,
        0.29,
        0.52 + jump / 2,
    )
    p.oval(x, y - 1.05, 0.56 + 0.53 * abs(turn), 0.58, "#ad7041", 0.37 + jump / 2)
    p.oval(x + 0.55 * turn, y - 1.05, 0.38, 0.5, LINEN, 0.4 + jump / 2)
    p.line(
        [(x + turn * 0.35, y - 1.44), (x + turn * 0.88, y - 1.2)],
        BLUE,
        0.17,
        0.5 + jump / 2,
    )
    p.oval(x + 0.83 * turn, y - 1.66, 0.59, 0.58, HONEY, 0.61 + jump / 2)
    p.oval(x + 0.45 * turn, y - 1.62, 0.26, 0.47, WOOD, 0.65 + jump / 2)
    nose = x + 1.4 * turn, y - 1.59
    p.oval(*nose, 0.19, 0.16, INK, 0.58 + jump / 2)
    p.oval(x + 1.03 * turn, y - 1.83, 0.08, 0.09, INK, 0.68 + jump / 2)
    if phase < release:
        dx, dy = hand
    elif phase < catch:
        # Match the extended wrist at release and the muzzle at the apex.
        glide = (flight - 1.25 * max(0, flight - 0.6) ** 2) / 0.8
        dx = -5.376 + (9.64 + 5.376) * glide
        dy = -3.48 + 1.13 * flight**6 - 3.65 * math.sin(math.pi * flight)
        p.ground(0.8)
    else:
        dx, dy = nose[0] + 0.34 * turn, nose[1] + 0.19
        give = ease(progress(phase, 0.93, 0.99))
        dx += (hand[0] - dx) * give
        dy += (hand[1] - dy) * give
    p.oval(dx, dy, 0.78, 0.20, "#ba3e2d", 1.35)
    p.oval(dx, dy - 0.10, 0.75, 0.15, "#fc7142", 1.4)


def pass_ball(p, phase):
    # Each player traps the ball briefly before passing through the cones.
    for side in (-1, 1):
        for dy in (-2.4, 2.4):
            x, y = side * 4.5 - dy * 0.42, side * 0.96 + dy
            p.ground(y)
            p.poly([(x - 0.52, y), (x, y - 1.15), (x + 0.52, y)], CORAL, 0.2)
            p.line([(x - 0.25, y - 0.4), (x + 0.25, y - 0.4)], LINEN, 0.16, 0.21)
    for side in (-1, 1):
        local = (phase + (0.5 if side < 0 else 0)) % 1
        # Plant the supporting foot and follow through after contact.
        kick = max(0, 1 - abs((local + 0.46) % 1 - 0.5) / 0.08)
        trap = max(0, 1 - abs(local - 0.84) / 0.07)
        step = 0.91 * kick + 0.19 * trap
        balance = math.sin(math.tau * local)
        person(
            p,
            side * (8.55 - 0.55 * 0.82 * step),
            side * 1.5,
            0 if side < 0 else 3,
            size=0.82,
            facing=-side,
            lean=-side * (0.29 * kick + 0.18 * trap + 0.12 * balance),
            step=step,
            gaze=0.13,
            hands=(
                (-1.1 + 0.28 * balance, -3.3 - kick),
                (1.26 - 0.46 * balance, -3.3 - 0.9 * kick),
            ),
        )
    t = min(1, ((phase * 2) % 1) / 0.68)
    side = 1 if phase < 0.5 else -1
    x, y = side * 7 * (1 - 2 * t), side * 1.5 * (1 - 2 * t)
    lift = 0.72 * abs(math.sin(2.5 * math.pi * t)) * (1 - t) ** 2
    p.ground(y)
    y -= 0.41 + lift
    p.oval(x, y, 0.48, 0.48, INK, 0.23 + lift / 3)
    p.oval(x, y, 0.42, 0.42, LINEN, 0.24 + lift / 3)
    for i in range(3):
        turn = side * t * math.tau * 2 + i * math.tau / 3
        p.oval(
            x + 0.26 * math.sin(turn),
            y + 0.26 * math.cos(turn),
            0.11,
            0.11,
            INK,
            0.25 + lift / 3,
        )


def coffee(p, phase):
    # A touring bike on its kickstand beside a picnic rug on the grass.
    for x in (-9.1, -5.1):
        p.ground(0.6)
        rim = [
            (
                x + 1.15 * math.cos(i * math.pi / 10),
                -0.57 + 1.2 * math.sin(i * math.pi / 10),
            )
            for i in range(21)
        ]
        p.line(rim, INK, 0.19, 0.36)
        for i in range(0, 10, 2):
            p.line([rim[i], rim[i + 10]], "#b3b0a1", 0.07, 0.38)
    p.line(
        [(-9.1, -0.57), (-7.7, -2.4), (-5.85, -2.65), (-7.2, -0.6), (-9.1, -0.57)],
        BLUE,
        0.25,
        0.52,
    )
    p.line([(-7.2, -0.6), (-7.9, -2.9)], BLUE, 0.24, 0.56)
    p.line([(-8.4, -2.9), (-7.34, -2.9)], INK, 0.26, 0.88)
    p.line([(-5.1, -0.57), (-6.05, -3.5), (-5.32, -3.6)], INK, 0.19, 0.8)
    p.line([(-7.4, -0.6), (-7.85, 0.94), (-8.1, 0.94)], INK, 0.15, 0.19)
    p.oval(-7.2, -0.6, 0.25, 0.25, INK, 0.2)
    p.line([(-9.85, -1.99), (-7.8, -1.99)], INK, 0.16, 0.55)
    p.poly([(-9.52, -2), (-8.53, -2), (-8.63, -0.6), (-9.56, -0.65)], CORAL, 0.46)
    p.line([(-9.52, -1.63), (-8.53, -1.61)], LINEN, 0.11, 0.49)

    # A folded stripe at each end follows the same two ground axes.
    p.ground()
    p.poly([(-3.8, 0.7), (0.6, -1.48), (6.2, 0.18), (1.7, 2.52)], "#a45548")
    for x, y in ((-3.48, 0.79), (-3.18, 0.89), (0, -1.16), (0.26, -1.3)):
        p.line(
            [(x, y), (x + (4.37 if x < 0 else 5.57), y + (-2.18 if x < 0 else 1.66))],
            LINEN,
            0.1,
            0.05,
        )
    p.oval(0, 1.08, 0.84, 0.38, LINEN, 0.08)
    for x in (-0.3, 0.24):
        p.oval(x, 1.00, 0.28, 0.2, HONEY, 0.12)

    # Both mugs touch at the toast. One friend then takes a sip before the other.
    toast = math.sin(math.pi * progress(phase, 0.07, 0.47)) ** 2
    for side in (-1, 1):
        right = side > 0
        start = 0.55 if right else 0.46
        sip = math.sin(math.pi * progress(phase, start, start + 0.39)) ** 2
        x, y = side * 2.45, 0.98
        hand = (1.30 + 0.54 * toast - 0.40 * sip, -3.25 - 0.92 * toast - 1.0 * sip)
        hold = person(
            p,
            x,
            y,
            2 if right else 1,
            facing=-side,
            seated=True,
            lean=-side * (0.33 * toast + 0.18 * sip),
            hands=((-0.82, -2.52), hand),
        )
        # Fold the lower legs on the blanket, in front of the seated torso.
        knee = x - side * 1.12
        p.line(
            [(x + side * 0.49, y - 1.42), (knee, y - 1.09), (x + side * 0.1, y - 0.21)],
            "#4b6269",
            0.55,
            0.23,
        )
        p.oval(x + side * 0.12, y - 0.12, 0.45, 0.20, INK, 0.11)
        a, b = hold(*hand)
        colour = LINEN if right else GOLD
        p.line(
            [
                (a, b - 0.41),
                (a + side * 0.47, b - 0.38),
                (a + side * 0.43, b - 0.05),
                (a, b - 0.05),
            ],
            colour,
            0.12,
            0.68,
        )
        p.oval(a, b - 0.28, 0.35, 0.40, colour, 0.7)
        p.oval(a, b - 0.57, 0.31, 0.14, WOOD, 0.79)
    # Flask and wicker basket within reach of the two friends.
    p.ground(0.36)
    p.line(
        [(4.33, -0.55), (4.65, -1.54), (5.45, -1.69), (5.77, -0.57)], WOOD, 0.15, 0.42
    )
    p.poly([(3.95, -0.66), (6.3, -0.7), (6.01, 0.49), (4.20, 0.50)], HONEY, 0.20)
    for dy in (-0.45, -0.12, 0.21):
        p.line([(4.16, dy), (6.08, dy - 0.05)], WOOD, 0.07, 0.22)
    p.line([(4.03, 0.87), (4.03, -0.87)], BLUE, 0.58, 0.32)
    p.line([(4.03, -0.76), (4.03, -1.14)], LINEN, 0.49, 0.5)


# Camera target, projected from the reviewed lawn, pitch and lakeshore sites.
SCENES = [
    *town_scenes.SCENES,
    *farm_scenes.SCENES,
    *waterside_scenes.SCENES,
    *village_scenes.SCENES,
    *stork_scene.SCENES,
    *market_scene.SCENES,
    *lakeside_scene.SCENES,
    *meadow_scene.SCENES,
    *pasture_scene.SCENES,
    *wedding_scene.SCENES,
    *moor_scenes.SCENES,
    dinosaurs.SCENE,
    *forest_scenes.SCENES,
    *cosmic_scenes.SCENES,
    *tall_tales.SCENES,
    # Open grass within the dog training ground east of Burg 2 (DOP20).
    (
        "fliegende-scheibe",
        "Fang die Scheibe!",
        "Bei der Hundeschule in Burg",
        (-1225, 994),
        5,
        fetch,
    ),
    (
        "doppelpass",
        "Doppelpass auf dem Bolzplatz",
        # OSM 376216305 (sport=soccer), registered to DOP20 CIR 565-5292.
        "Am Sonnenbühl",
        (-116, -853),
        4,
        pass_ball,
    ),
    (
        "kaffeepause-am-see",
        "Kaffeepause am Zellersee",
        "Wiese am Zellersee",
        # The short, even grass north of the shoreline vegetation (565-5293).
        (-159, 102),
        6,
        coffee,
    ),
]
FRAMES = 48


def bake(destination):
    terrain = np.load(CACHE / "town-height.npy", mmap_mode="r")
    depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    views, loops = [], {}
    for key, title, location, site, seconds, draw in SCENES:
        folder = destination / "encounters" / key
        folder.mkdir(parents=True, exist_ok=True)
        # The town DGM's one-metre cells are centred on half metres.
        if len(site) == 3:
            anchor = project(*site)
        elif all(-999.5 <= c < 999.5 for c in site):
            anchor = project(*site, ground(terrain, *site))
        else:
            anchor = pixel(site)
        point = [round(float(c) * 8) / 8 for c in anchor]

        # Multiple ground anchors and individual clocks share one discovery.
        if draw is dinosaurs.bake:
            bounds = draw(folder, point)
            views.append(
                {
                    "id": key,
                    "title": title,
                    "location": location,
                    "point": point,
                    "bounds": bounds,
                }
            )
            continue

        def paint(_kind, phase, _shade, density, artist=draw):
            if artist is moor_scenes.peat:
                fine = Paint(2 * density)
                artist(fine, phase)
                p = Paint(density)
                p.image = fine.image.reduce(2)
                p.height = fine.height.reduce(2)
                p.stand = Image.fromarray(np.asarray(fine.stand)[::2, ::2])
                flat = np.asarray(p.stand) == 0
                p.cast = sun.feather(fine.outline().reduce(2), density), flat
                return p
            p = Paint(density)
            artist(p, phase)
            return p

        high, visible, art = baked_frames(
            key, point, site, 0, terrain, depth, paint=paint, frames=FRAMES
        )
        if visible < 0.99:
            raise ValueError(f"{key} lost its open site")
        details = []
        for density, suffix in ((CLOSE, "close"), (MIDDLE, "mid"), (BASE, "actors")):
            frames = (
                high
                if density == CLOSE
                else [
                    frame.resize((SIZE * density,) * 2, Image.Resampling.LANCZOS)
                    for frame in high
                ]
            )
            path = folder / f"{suffix}.rgba.webp"
            rect = sheet(frames, path, compact=True, palette=density == BASE)
            if density == CLOSE:
                bounds = [
                    math.floor(point[0] - AX + art[0]) - 1,
                    math.floor(point[1] - AY + art[1]) - 1,
                    math.ceil(point[0] - AX + art[2]) + 1,
                    math.ceil(point[1] - AY + art[3]) + 1,
                ]
            if density != BASE:
                details.append(
                    {
                        "scale": density // BASE,
                        "columns": COLS,
                        "groups": [
                            {
                                "first": 0,
                                "count": 1,
                                "bounds": bounds,
                                "art": f"encounters/{key}/{path.name}",
                                "frame": rect,
                            }
                        ],
                    }
                )
        views.append(
            {
                "id": key,
                "title": title,
                "location": location,
                "point": point,
                "bounds": bounds,
            }
        )
        loops[key] = {
            "fixed": True,
            "cell": SIZE * BASE,
            "columns": COLS,
            "density": BASE,
            "anchorX": AX * BASE,
            "anchorY": AY * BASE,
            "positionScale": 8,
            "frame": rect,
            "routes": [
                {
                    "id": key,
                    "point": point,
                    "offset": 0,
                    "length": FRAMES,
                    "period": seconds,
                    "phase": 0,
                }
            ],
            "details": details[::-1],
        }
        if key == "torflore":
            scenery = peat_workings.bake(folder, point)
            loops[key].update(scenery)
            box = scenery["decor"]
            views[-1]["sceneryBounds"] = [
                box["left"],
                box["top"],
                box["left"] + box["width"],
                box["top"] + box["height"],
            ]
        print(key, point, bounds, visible)
    write_json(destination / "encounters.json", views)
    write_json(destination / "encounter-loops.json", loops)


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT / ".cache") as path:
        output = Path(path)
        bake(output)
        for source in (output / "encounters").rglob("*"):
            if not source.is_file():
                continue
            dest = ROOT / "public/map" / source.relative_to(output)
            dest.parent.mkdir(parents=True, exist_ok=True)
            source.replace(dest)
        for source in output.glob("*.json"):
            source.replace(ROOT / "src/data" / source.name)
