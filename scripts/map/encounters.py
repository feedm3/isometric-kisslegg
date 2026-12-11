"""Bake three fictional outdoor encounters with the town's garden miniature painter.

Run .venv/bin/python scripts/map/encounters.py after the town scenery build.
Each site uses local east/north metres relative to (566000, 5293000), the town
terrain and depth survey, and the same ground anchor at all three art densities.
Review #fliegende-scheibe, #doppelpass and #kaffeepause-am-see at zoom 6.
"""

import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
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
    table,
)
from PIL import Image
from raster import ground, project
from sources import CACHE, ROOT


def progress(t, start, end):
    return min(1.0, max(0.0, (t - start) / (end - start)))


def ease(t):
    return t * t * (3 - 2 * t)


def fetch(p, phase):
    # A running start, a catch in mid-air and a trot back to the thrower.
    flight = progress(phase, 0.12, 0.45)
    out = progress(phase, 0.04, 0.45)
    back = progress(phase, 0.51, 0.94)
    jump = math.sin(math.pi * progress(phase, 0.36, 0.54))
    stride = math.sin(math.tau * (4 * out + 5 * back))
    facing = 1 if 0.04 <= phase < 0.5 else -1
    x = -4.7 + 12.6 * (ease(out) - ease(back))
    y = 0.8 - 1.65 * math.sin(math.pi * out) + 1.1 * math.sin(math.pi * back)
    reach = math.sin(math.pi * progress(phase, 0.02, 0.23))
    lower = 1 - math.sin(math.pi * progress(phase, 0, 0.26))
    hand = person(
        p,
        -7.65,
        1,
        3,
        hat=True,
        lean=0.25 * reach,
        hands=((-0.8, -2.72), (1.55 + 0.5 * reach, -4.48 + 1.75 * lower)),
    )(1.55 + 0.5 * reach, -4.48 + 1.75 * lower)
    p.shadow(x, y, 1.55 - 0.3 * jump)
    y -= 1.75 * jump + 0.14 * abs(stride)
    turn = math.cos(math.pi * progress(phase, 0.45, 0.55)) if phase >= 0.45 else facing
    for side in (-1, 1):
        for limb in (-1, 1):
            hip = x + limb * 0.67
            p.line(
                [(hip, y - 0.95), (hip + side * stride * 0.48, y - jump * 0.36)],
                WOOD if side < 0 else HONEY,
                0.29,
                0.23 + jump / 2,
            )
    p.line(
        [
            (x - turn * 0.82, y - 1.05),
            (x - turn * 1.74, y - 1.83 + 0.35 * math.sin(phase * 52)),
        ],
        WOOD,
        0.29,
        0.52 + jump / 2,
    )
    p.oval(x, y - 1.05, 1.09, 0.58, "#ad7041", 0.37 + jump / 2)
    p.oval(x + 0.55 * turn, y - 1.05, 0.38, 0.5, LINEN, 0.4 + jump / 2)
    p.oval(x + 0.83 * turn, y - 1.66, 0.59, 0.58, HONEY, 0.61 + jump / 2)
    p.oval(x + 0.45 * turn, y - 1.62, 0.26, 0.47, WOOD, 0.65 + jump / 2)
    nose = x + 1.4 * turn, y - 1.59
    p.oval(*nose, 0.19, 0.16, INK, 0.58 + jump / 2)
    p.oval(x + 1.03 * turn, y - 1.83, 0.08, 0.09, INK, 0.68 + jump / 2)
    if phase < 0.12:
        dx, dy = hand
    elif phase < 0.45:
        dx = -5.68 + 14.98 * flight
        dy = -3.48 + 0.94 * flight - 3.65 * math.sin(math.pi * flight)
    else:
        dx, dy = nose[0], nose[1] + 0.19
        give = ease(progress(phase, 0.94, 1))
        dx += (hand[0] - dx) * give
        dy += (hand[1] - dy) * give
    p.oval(dx, dy, 0.97, 0.24, "#ba3e2d", 1.35)
    p.oval(dx, dy - 0.12, 0.93, 0.18, "#fc7142", 1.4)


def pass_ball(p, phase):
    angle = phase * math.tau
    # The ball moves between two pairs of marker cones with a small first bounce.
    for side in (-1, 1):
        for dx in (-2, 2):
            x, y = side * 8 + dx, 3.6 * side
            p.shadow(x, y, 0.6, 0.22)
            p.poly([(x - 0.52, y), (x, y - 1.15), (x + 0.52, y)], CORAL, 0.2)
            p.line([(x - 0.25, y - 0.4), (x + 0.25, y - 0.4)], LINEN, 0.16, 0.21)
    for side in (-1, 1):
        kick = max(0, side * math.cos(angle)) ** 9
        run = math.sin(angle)
        person(
            p,
            side * (8.3 + run * 0.95),
            side * 1.5 + 2.6 * run,
            0 if side < 0 else 3,
            size=0.82,
            facing=-side,
            lean=0.28 * kick,
            step=1.5 * kick + math.sin(4 * angle) * (1 - kick),
            hands=((-1.4, -3.7 - 0.8 * kick), (1.52, -3.3 - 0.65 * kick)),
        )
    t = (phase * 2) % 1
    side = 1 if phase < 0.5 else -1
    x, y = side * 7 * (1 - 2 * t), side * 1.5 * (1 - 2 * t)
    lift = 1.85 * abs(math.sin(1.5 * math.pi * t)) * (1 - t)
    p.shadow(x, y, 0.55, 0.21)
    y -= 0.58 + lift
    p.oval(x, y, 0.62, 0.62, INK, 0.23 + lift / 3)
    p.oval(x, y, 0.55, 0.55, LINEN, 0.24 + lift / 3)
    for i in range(3):
        turn = angle * 5 + i * math.tau / 3
        p.oval(
            x + 0.36 * math.sin(turn),
            y + 0.36 * math.cos(turn),
            0.14,
            0.14,
            INK,
            0.25 + lift / 3,
        )


def coffee(p, phase):
    # A bicycle against the picnic table and two neighbours toasting with mugs.
    for x in (-7.9, -3.9):
        p.shadow(x, 0.6, 0.95, 0.25)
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
        [(-7.9, -0.57), (-6.5, -2.4), (-4.65, -2.65), (-6.0, -0.6), (-7.9, -0.57)],
        BLUE,
        0.25,
        0.52,
    )
    p.line([(-6.0, -0.6), (-6.7, -2.9)], BLUE, 0.24, 0.56)
    p.line([(-7.2, -2.9), (-6.14, -2.9)], INK, 0.26, 0.88)
    p.line([(-3.9, -0.57), (-4.85, -3.5), (-4.12, -3.6)], INK, 0.19, 0.8)
    table(p, 0, 0, "#a25c4c")
    p.oval(0, -2.04, 0.77, 0.36, LINEN, 0.81)
    for x in (-0.3, 0.24):
        p.oval(x, -2.18, 0.28, 0.2, HONEY, 0.85)
    approach = ease(progress(phase, 0.04, 0.34)) - ease(progress(phase, 0.7, 0.98))
    toast = math.sin(math.pi * progress(phase, 0.34, 0.7))
    wave = math.sin(math.pi * progress(phase, 0.04, 0.32))
    for side in (-1, 1):
        right = side > 0
        movement = 5 * (1 - approach) if right else 0
        step = math.sin(movement * 2.8)
        x, y = side * (2.35 + movement), 1.35 + 0.3 * side + 0.32 * movement
        hand = (1.25 + 0.67 * toast, -3.1 - 1.47 * toast)
        hold = person(
            p,
            x,
            y,
            2 if right else 1,
            facing=-side,
            lean=0.43 * toast,
            step=step,
            hands=((-0.8 - wave, -2.5 - 3.4 * wave), hand),
        )
        a, b = hold(*hand)
        p.oval(a, b - 0.28, 0.35, 0.43, LINEN if right else GOLD, 1.25)
        p.oval(a, b - 0.62, 0.33, 0.16, WOOD, 1.33)


# Camera target, projected from the reviewed lawn, pitch and lakeshore sites.
SCENES = [
    ("fliegende-scheibe", "Fang die Scheibe!", "Schlosspark", (80, 400), 5, fetch),
    (
        "doppelpass",
        "Doppelpass auf dem Bolzplatz",
        "Bei der Sebastian-Kneipp-Straße",
        (-133, -232),
        4,
        pass_ball,
    ),
    (
        "kaffeepause-am-see",
        "Kaffeepause am Zellersee",
        "Wiese am Zellersee",
        (-150, 89),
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
        point = [
            round(float(c) * 8) / 8 for c in project(*site, ground(terrain, *site))
        ]

        def paint(_kind, phase, _shade, density, artist=draw):
            p = Paint(density)
            artist(p, phase)
            return p

        high, visible = baked_frames(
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
            rect = sheet(frames, path)
            if density == CLOSE:
                left = point[0] - AX + rect["left"] / CLOSE
                top = point[1] - AY + rect["top"] / CLOSE
                bounds = [
                    math.floor(left) - 1,
                    math.floor(top) - 1,
                    math.ceil(left + rect["width"] / CLOSE) + 1,
                    math.ceil(top + rect["height"] / CLOSE) + 1,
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
        print(key, point, bounds, visible)
    write_json(destination / "encounters.json", views)
    write_json(destination / "encounter-loops.json", loops)


if __name__ == "__main__":
    with TemporaryDirectory(dir=ROOT / ".cache") as path:
        output = Path(path)
        bake(output)
        for source in (output / "encounters").rglob("*.webp"):
            dest = ROOT / "public/map" / source.relative_to(output)
            dest.parent.mkdir(parents=True, exist_ok=True)
            source.replace(dest)
        for source in output.glob("*.json"):
            source.replace(ROOT / "src/data" / source.name)
