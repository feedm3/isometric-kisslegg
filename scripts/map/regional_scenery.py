"""Bake static quad meshes against regional terrain and foreground depths."""

import json
from functools import cache

import numpy as np
import sun
from PIL import Image
from raster import triangle
from scene_tiles import save_tile
from sources import ROOT
from venue_survey import elevation, foreground, pixel

DENSITY = 8
TILE = 128


@cache
def foot(x, y):
    u, v = pixel((x, y))
    return u, v, elevation(u, v)


def bake(name, sections, *, compact=False):
    out = ROOT / "public/map" / name
    out.mkdir(exist_ok=True)
    faces, colours = map(np.asarray, zip(*sections, strict=True))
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
    if compact:
        # A regular grid creates thousands of similar antialiased edge tones.
        # Keep the transparent surround clear even after palette reduction.
        base = base.quantize(64, method=Image.Quantize.FASTOCTREE).convert("RGBA")
        base.putalpha(base.getchannel("A").point(lambda a: 0 if a < 4 else a))
    base.save(out / "base.webp", lossless=True)
    data = {"bounds": [left, top, right, bottom], "tiles": tiles}
    (ROOT / f"src/data/{name}.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n"
    )
