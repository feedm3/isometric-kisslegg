"""Bake the Bärenweiler enclosure against the regional terrain and roof depths."""

import itertools
import json
import math
from functools import cache

import numpy as np
import sun
from PIL import Image
from raster import triangle
from scene_tiles import save_tile
from sources import ROOT
from venue_survey import elevation, foreground, pixel

# OSM way 33736238, projected to the atlas's local ETRS89 / UTM 32N grid.
RING = [
    (-954.35, -1331.98),
    (-954.48, -1342.77),
    (-964.6, -1345.79),
    (-1003.31, -1358.62),
    (-1014.86, -1361.95),
    (-1084.72, -1381.65),
    (-1141.71, -1397.47),
    (-1160.64, -1343.44),
    (-1114.31, -1328.57),
    (-1089.13, -1320.49),
    (-1042.55, -1298.98),
    (-987.33, -1284.47),
    (-973.56, -1276.46),
    (-969.97, -1274.38),
    (-972.59, -1264.68),
    (-965.31, -1262.52),
    (-937.94, -1252.55),
    (-934.07, -1276.58),
    (-930.14, -1327.08),
    (-953.47, -1325.58),
    (-953.84, -1328.19),
]
# Half widths at service gates 10305042772, 10305042795 and private gate 10305042771.
GATES = {8: 2.4, 12: 1.55, 20: 2.4}
HEIGHT = 1.4
DENSITY = 8
TILE = 128


@cache
def foot(x, y):
    u, v = pixel((x, y))
    return u, v, elevation(u, v)


def block(a, b, w, h):
    """Render a short terrain-following section, plinth and overhanging cap."""
    along = (b - a) / np.linalg.norm(b - a)
    across = np.array([-along[1], along[0]])

    def corner(xy, z):
        u, v, g = foot(*xy)
        return (u, v - z * sun.RISE, g + z, 0.0)

    offset = np.array([sun.EAST, sun.NORTH]) * h
    yield [corner(q, -0.01) for q in (a, b, b + offset, a + offset)], (0, 0, 0)
    for low, high, r, colour in [
        (0, 0.18, w, (161, 149, 130)),
        (0.18, h - 0.11, w, (235, 222, 193)),
        (h - 0.11, h, w + 0.05, (123, 117, 107)),
    ]:
        half = across * r
        edge = [a - half, b - half, b + half, a + half]
        for c, d in zip(edge, edge[1:] + edge[:1], strict=True):
            dx, dy = d - c
            shade = 0.86 + 0.13 * (dx - dy) / math.hypot(dx, dy)
            yield (
                [corner(c, low), corner(d, low), corner(d, high), corner(c, high)],
                np.array(colour) * shade,
            )
        if high == h:
            yield [corner(c, h) for c in edge], (176, 166, 145)


def sections():
    for i, point in enumerate(RING):
        j = (i + 1) % len(RING)
        a, b = np.array(point), np.array(RING[j])
        direction = (b - a) / np.linalg.norm(b - a)
        a += direction * GATES.get(i, -0.09)
        b -= direction * GATES.get(j, -0.09)
        for k, end in ((i, a), (j, b)):
            if k in GATES:
                yield from block(
                    end - 0.29 * direction, end + 0.29 * direction, 0.29, HEIGHT + 0.34
                )
        points = np.linspace(a, b, math.ceil(math.dist(a, b) / 2) + 1)
        for c, d in itertools.pairwise(points):
            yield from block(c, d, 0.18, HEIGHT)


def bake():
    out = ROOT / "public/map/spital-wall"
    out.mkdir(exist_ok=True)
    faces, colours = map(np.asarray, zip(*sections(), strict=True))
    lo, hi = faces[:, :, :2].min(axis=1), faces[:, :, :2].max(axis=1)
    left, top = np.floor(lo.min(axis=0)).astype(int).tolist()
    right, bottom = np.ceil(hi.max(axis=0)).astype(int).tolist()
    base = Image.new("RGBA", ((right - left) * 2, (bottom - top) * 2))
    tiles = []
    axis = (np.arange(TILE * DENSITY) + 0.5) / DENSITY
    for u in range(left, right, TILE):
        for v in range(top, bottom, TILE):
            selected = np.where(
                ((hi >= (u, v)) & (lo < (u + TILE, v + TILE))).all(axis=1)
            )[0]
            if not len(selected):
                continue
            depth = np.full((len(axis), len(axis)), -20000, np.float32)
            rgb = np.zeros((*depth.shape, 3), np.uint8)
            for i in selected:
                quad = faces[i].copy()
                quad[:, :2] = (quad[:, :2] - (u, v)) * DENSITY
                for indices in ([0, 1, 2], [0, 2, 3]):
                    triangle(rgb, depth, quad[indices], colours[i])
            alpha = np.where(
                # Sample the facade and wall at identical pixel centres where
                # they meet, otherwise the depth steps show through as stripes.
                depth >= foreground(u, v, axis, density=DENSITY),
                np.where(rgb[:, :, 0], 255, sun.BUILDING),
                0,
            )
            image = Image.fromarray(np.dstack((rgb, alpha.astype(np.uint8))))
            tile = save_tile(image, out, u, v, DENSITY)
            if tile:
                tiles.append(tile)
                base.paste(
                    image.resize((TILE * 2, TILE * 2), Image.Resampling.LANCZOS),
                    ((u - left) * 2, (v - top) * 2),
                )
    base.save(out / "base.webp", lossless=True)
    data = {"bounds": [left, top, right, bottom], "tiles": tiles}
    (ROOT / "src/data/spital-wall.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    bake()
