"""Small, terrain-anchored details along the Burgermoos nature trail."""

import itertools
import json
import math
from random import Random

import numpy as np
from hikers import APPROACH, CIRCUIT, Trail
from neighbourhood_art import Paint
from PIL import Image, ImageDraw
from roads import ROAD
from shapely import LineString, Point
from sources import ROOT

# Projected OSM information boards, benches and fingerposts (2026-11-30).
# Board locations 3–5 carry position fixmes in OSM.
FURNITURE = [
    (-672.3, 465, 1),
    (-791.3, 374, 2),
    (-1001.5, -27.6, 3),
    (-1232.2, -104, 4),
    (-1332, -107.9, 5),
    (-1602.9, -116.1, 6),
    (-1594, -108, 6),
    (-1562.2, 66, 7),
    (-1501.2, 346.1, 8),
    (-1455.9, 791.6, 9),
    (-937.6, 543.9, 10),
    (-1587, -41.5, "bench"),
    (-933.9, 438.4, "bench"),
    (-671.4, 469.4, "post"),
    (-894.6, 682.8, "post"),
    (-1000.6, 768.2, "post"),
]
DENSITY = 12


class Patch(Paint):
    def __init__(self, trail, a, b):
        self.trail = trail
        self.scale = 1
        self.origin = (0, 0, 0)
        self.d = DENSITY
        samples = np.array([trail.screen(d) for d in np.linspace(a, b, 24)])
        self.left, self.top = np.floor(samples[:, :2].min(axis=0) - 17).astype(int)
        w, h = np.ceil(samples[:, :2].max(axis=0) + 17 - [self.left, self.top]).astype(
            int
        )
        self.image = Image.new("RGBA", (w * self.d, h * self.d))
        self.pen = ImageDraw.Draw(self.image)
        self.height = Image.new("L", self.image.size)
        self.heights = ImageDraw.Draw(self.height)
        self.stand = Image.new("I", self.image.size)
        self.stands = ImageDraw.Draw(self.stand)
        self.footing = [0, False]
        self.cast = None
        self.z = samples[:, 2].mean()

    def xy(self, x, y):
        return round((x - self.left) * self.d), round((y - self.top) * self.d)

    def save(self, out, key):
        lit = self.lit(grade=False)
        crop = lit.getbbox()
        if not crop:
            return
        l, t, r, b = crop
        image = lit.crop(crop)
        # Reuse the measured foreground, including the illustrated handrails.
        xs = (np.arange(l, r) + 0.5) / self.d
        ys = (np.arange(t, b) + 0.5) / self.d
        depth = self.trail.occlusion(self.left, self.top, xs, ys)
        z = np.asarray(self.height.crop(crop)) / 32 + self.z
        alpha = np.array(image.getchannel("A"))
        alpha[depth > z + 0.05] = 0
        image.putalpha(Image.fromarray(alpha))
        box = image.getbbox()
        if not box:
            return
        image = image.crop(box)
        image.save(out / f"{key}.webp", lossless=True, method=4)
        image.resize(
            (math.ceil(image.width / 6), math.ceil(image.height / 6)),
            Image.Resampling.LANCZOS,
        ).save(out / f"{key}-base.webp", lossless=True)
        return {
            "path": f"burgermoos/trail/{key}.webp",
            "left": round(float(self.left + (l + box[0]) / self.d), 3),
            "top": round(float(self.top + (t + box[1]) / self.d), 3),
            "width": round(image.width / self.d, 3),
            "height": round(image.height / self.d, 3),
        }


def fixture(p, x, y, kind):
    p.ground(y)
    if kind == "bench":
        for dx in (-2.4, 2.4):
            p.line([(x + dx, y), (x + dx, y - 2.7)], "#604935", 0.34)
        for i in range(3):
            p.line(
                [(x - 3.1, y - 1.6 + i * 0.37), (x + 3.1, y - 1.6 + i * 0.37)],
                "#b8854e",
                0.31,
            )
        for i in range(2):
            p.line(
                [(x - 3.1, y - 2.8 + i * 0.49), (x + 3.1, y - 2.8 + i * 0.49)],
                "#92613c",
                0.41,
            )
    elif kind == "post":
        p.line([(x, y), (x, y - 6.7)], "#564536", 0.46)
        p.line([(x - 0.09, y), (x - 0.09, y - 6.7)], "#bb965d", 0.15)
        for side, dy in ((1, 6.1), (-1, 5.25)):
            p.poly(
                [
                    (x + side * a, y - dy + b)
                    for a, b in [
                        (-0.6, -0.36),
                        (2.6, -0.36),
                        (3.1, 0),
                        (2.6, 0.36),
                        (-0.6, 0.36),
                    ]
                ],
                "#ffce46",
            )
            p.line(
                [(x + side * 0.4, y - dy), (x + side * 2.15, y - dy)], "#6e5327", 0.13
            )
    else:
        for dx in (-1.84, 1.84):
            p.line([(x + dx, y), (x + dx, y - 5.3)], "#624631", 0.37)
            p.line([(x + dx - 0.09, y), (x + dx - 0.09, y - 5.3)], "#ba8c52", 0.13)

        def panel(l, t, r, b, colour):
            p.poly(
                [(x + l, y - t), (x + r, y - t), (x + r, y - b), (x + l, y - b)], colour
            )

        panel(-2.2, 5.38, 2.2, 2.15, "#5a422f")
        panel(-2, 5.12, 2, 2.35, "#fff2ce")
        panel(-2, 5.12, 2, 4.52, "#266458")
        panel(-2.45, 5.68, 2.45, 5.36, "#95683f")
        panel(-2.5, 5.72, 2.45, 5.59, "#deac6a")
        for i in range(4):
            panel(
                0.28, 4.2 - i * 0.41, 1.7 - (i % 2) * 0.37, 4.05 - i * 0.41, "#7f785f"
            )
        # Small illustrated landscape, water and reed silhouette.
        panel(-1.78, 4.31, 0.04, 2.6, "#83bccc")
        p.poly(
            [
                (x - 1.78, y - 3.8),
                (x - 1.1, y - 3.23),
                (x + 0.04, y - 4.1),
                (x + 0.04, y - 3),
                (x - 1.78, y - 3),
            ],
            "#638848" if kind % 2 else "#8b643a",
        )
        p.oval(x - 1.31, y - 4, 0.19, 0.19, "#ffe67d")


def bog_edge(p, a, b):
    """Break up the flat ground with sphagnum cushions and damp peat."""
    rng = Random(f"bog-{p.trail.tags['osm_id']}-{a}")
    for side in (-1, 1):
        for d in np.arange(a + 0.6, b, 1.15):
            if rng.random() < 0.21:
                continue
            offset = rng.uniform(2.2, 3.8)
            x, y, _ = p.trail.screen(d, side * offset)
            # Tiny, irregular islands instead of a continuous bank. The long
            # axis follows the receding perspective of the ground plane.
            for _ in range(13):
                u, v = x + rng.uniform(-2.2, 2.2), y + rng.uniform(-1.6, 1.6)
                radius = rng.uniform(0.42, 1.67)
                p.oval(
                    u,
                    v,
                    radius,
                    radius * 0.59,
                    rng.choice(
                        [
                            (122, 122, 55, 75),
                            (99, 108, 48, 69),
                            (150, 135, 64, 81),
                            (115, 93, 52, 65),
                        ]
                    ),
                )
            for _ in range(3):
                u, v = x + rng.uniform(-1.6, 1.6), y + rng.uniform(-1.1, 1.1)
                p.oval(u + 0.19, v, 0.88, 0.37, (63, 64, 34, 88))
                for n in range(7):
                    tx, ty = u + rng.uniform(-0.75, 0.75), v + rng.uniform(-0.38, 0.32)
                    p.oval(
                        tx,
                        ty,
                        0.31,
                        0.23,
                        rng.choice(["#78803c", "#8f9743", "#a4a550", "#a9ae62"]),
                    )
                    p.oval(tx - 0.09, ty - 0.08, 0.15, 0.082, "#c0be72")
            for _ in range(2):
                u = x + rng.uniform(-1.26, 1.26)
                for i in range(8):
                    dx = rng.uniform(-0.84, 0.84)
                    h = rng.uniform(0.68, 1.95)
                    p.poly(
                        [
                            (u - 0.09, y),
                            (u + dx * 0.32, y - h * 0.81),
                            (u + dx, y - h),
                            (u + 0.09, y),
                        ],
                        rng.choice(["#4a602f", "#73803b", "#a9a844", "#666b37"]),
                    )
                if rng.random() < 0.33:
                    for i in range(3):
                        sx = u + rng.uniform(-0.49, 0.49)
                        sy = y - rng.uniform(1.5, 2.1)
                        p.line([(u, y), (sx, sy)], "#576732", 0.079)
                        p.oval(sx, sy, 0.14, 0.18, "#f7f0cf")


def paint(trail, a, b, objects, rng):
    p = Patch(trail, a, b)
    width = ROAD[trail.tags["highway"]] / 2
    timber = trail.tags.get("bridge") == "boardwalk"

    def point(d, side):
        return trail.screen(d, side)[:2]

    if timber:
        bog_edge(p, a, b)
        # Weathered alternating boards, joins, grain and twin fastenings.
        for start, end in zip(
            np.arange(a, b, 0.24), np.minimum(np.arange(a, b, 0.24) + 0.24, b)
        ):
            colour = rng.choice(["#b38b5e", "#be9a6e", "#bf9d74", "#cca97b", "#b99068"])
            p.poly(
                [
                    point(d, s)
                    for d, s in [
                        (start, -0.76),
                        (start, 0.76),
                        (end, 0.76),
                        (end, -0.76),
                    ]
                ],
                colour,
                0.025,
            )
            p.line([point(start, -0.76), point(start, 0.76)], "#77583f", 0.085, 0.025)
            p.line(
                [point(start + 0.05, -0.76), point(start + 0.05, 0.76)],
                "#e5bf8b",
                0.072,
                0.025,
            )
            p.line(
                [
                    point(start + 0.14, rng.uniform(-0.6, 0)),
                    point(start + 0.14, rng.uniform(0.1, 0.6)),
                ],
                "#a8835c",
                0.056,
                0.025,
            )
            for s in (-0.58, 0.58):
                p.oval(*point(start + 0.12, s), 0.068, 0.064, "#5d523d", 0.025)
    elif trail.tags["highway"] in ("path", "track") and not trail.deck:
        # Keep the original survey fill and shadows between irregular patches.
        for _ in range(round((b - a) * 10)):
            d = rng.uniform(a, b)
            side = rng.uniform(-width, width)
            x, y = point(d, side)
            p.oval(
                x,
                y,
                rng.uniform(0.04, 0.24),
                rng.uniform(0.04, 0.11),
                rng.choice(
                    [
                        (102, 78, 48, 88),
                        (255, 237, 182, 136),
                        (133, 104, 75, 97),
                        (181, 147, 92, 128),
                    ]
                ),
            )
    for _ in range(round((b - a) * 1.3)):
        d = rng.uniform(a, b)
        side = rng.choice([-1, 1]) * rng.uniform(width + 0.22, width + 1.55)
        x, y = point(d, side)
        h = rng.uniform(0.33, 1.55 if timber else 1.1)
        p.oval(x + 0.16, y, h * 0.65, h * 0.22, (53, 63, 29, 79))
        for i in range(7):
            dx = rng.uniform(-0.68, 0.68) * h
            dy = rng.uniform(0.5, 1.25) * h
            p.poly(
                [
                    (x - 0.12, y),
                    (x + dx * 0.42, y - dy * 0.77),
                    (x + dx, y - dy),
                    (x + 0.07, y),
                ],
                rng.choice(["#536532", "#728440", "#9ca449", "#b3b962", "#566f44"]),
            )
        if timber and rng.random() < 0.25:
            for i in range(3):
                u = x + rng.uniform(-0.53, 0.53)
                v = y - rng.uniform(1.05, 1.74)
                p.line([(x, y), (u, v)], "#687934", 0.075)
                p.oval(u, v, 0.125, 0.18, "#fff6d8")
    for d, side, kind in objects:
        if a <= d < b or d == b == trail.arc[-1]:
            fixture(p, *point(d, side), kind)
    return p


def bake(destination):
    trails = {abs(i): Trail(abs(i)) for i in APPROACH + CIRCUIT}
    sites = {way: [] for way in trails}
    for x, y, kind in FURNITURE:
        node = Point(x, y)
        way = min(trails, key=lambda i: LineString(trails[i].p).distance(node))
        trail = trails[way]
        line = LineString(trail.p)
        d = line.project(node)
        # Shift the illustrated heath board along the same verge, just
        # clear of the projected crown hiding the entire panel at its node.
        if kind == 7:
            d += 3
        # Set the boards on the verge, even for imprecise fixes on the path.
        sign = (
            1
            if Point(trail.at(d, 1)[0]).distance(node)
            < Point(trail.at(d, -1)[0]).distance(node)
            else -1
        )
        sites[way].append((d, sign * (ROAD[trail.tags["highway"]] / 2 + 1.23), kind))
    out = destination / "public/map/burgermoos/trail"
    out.mkdir(exist_ok=True, parents=True)
    tiles = []
    for way, trail in trails.items():
        rng = Random(way)
        edges = np.linspace(0, trail.arc[-1], math.ceil(trail.arc[-1] / 35) + 1)
        for index, (a, b) in enumerate(itertools.pairwise(edges)):
            page = paint(trail, a, b, sites[way], rng).save(out, f"{way}-{index}")
            if page:
                tiles.append(page)
    (destination / "src/data/hiking-trail.json").write_text(
        json.dumps(tiles, separators=(",", ":")) + "\n"
    )
    print(len(tiles), "trail sections")


if __name__ == "__main__":
    bake(ROOT)
