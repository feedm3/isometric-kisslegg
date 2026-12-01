"""Publish the illustrated Kißlegg footprint in native town-camera pixels."""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public/map"
# Clockwise, convex screen coordinates registered to the four guide villages.
# The southwest edge clears the Bayums farmyards. The eastern edge passes
# between farmyards and includes the small eastern loop near Schattenhof.
OUTLINE = [
    (1694, -5411),
    (3357, -5049),
    (6774, -4087),
    (8075, -3578),
    (9546, -2730),
    (10428, -2096),
    (10836, -1678),
    (12135, -295),
    (14480, 5450),
    (14560, 6350),
    (12544, 9297),
    (11164, 10474),
    (8539, 11967),
    (6100, 12750),
    (3500, 12930),
    (-3400, 11050),
    (-3750, 10900),
    (-7878, 7657),
    (-8138, 6955),
    (-8217, 6005),
    (-7920, 2330),
    (-7750, 1750),
    (-4900, -3000),
    (-2968, -4382),
    (-1146, -5479),
    (-614, -5524),
]


def outline_mask(bounds, step):
    l, t, r, b = bounds
    mask = Image.new("L", ((r - l) // step, (b - t) // step))
    ImageDraw.Draw(mask).polygon(
        [((x - l) / step, (y - t) / step) for x, y in OUTLINE], fill=255
    )
    return mask


def clouds(bounds):
    from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

    step = 16
    mask = np.asarray(outline_mask(bounds, step)) > 0
    distance = distance_transform_edt(~mask) - distance_transform_edt(mask)
    height, width = mask.shape
    rng = np.random.default_rng(815)

    # Smooth noise at three scales breaks up the fog line and the lit cloud tops.
    def noise(span):
        coarse = rng.normal(0, 1, (height // span + 2, width // span + 2)).astype(
            "float32"
        )
        return np.asarray(
            Image.fromarray(coarse).resize((width, height), Image.Resampling.BICUBIC)
        )

    texture = 0.62 * noise(35) + 0.28 * noise(12) + 0.10 * noise(4)
    # Sunlit cumulus banks, with smaller lobes sharing a shadowed base.
    relief = np.zeros(mask.shape, dtype=np.float32)
    for _ in range(880):
        cx, cy = rng.integers(width), rng.integers(height)
        if not -12 < distance[cy, cx] < rng.uniform(75, 235):
            continue
        size = rng.uniform(16, 62)
        for _ in range(rng.integers(3, 8)):
            x, y = cx + rng.normal(0, size * 0.6), cy + rng.normal(0, size * 0.22)
            rx = size * rng.uniform(0.55, 1.15)
            ry = rx * rng.uniform(0.50, 0.83)
            l, r = max(0, int(x - rx)), min(width, math.ceil(x + rx))
            t, b = max(0, int(y - ry)), min(height, math.ceil(y + ry))
            if l >= r or t >= b:
                continue
            yy, xx = np.ogrid[t:b, l:r]
            dome = np.maximum(0, 1 - ((xx - x) / rx) ** 2 - ((yy - y) / ry) ** 2)
            patch = relief[t:b, l:r]
            np.maximum(patch, ry * dome**0.72, out=patch)
    # Warp each bank before lighting it so the lobes curl into one another.
    yy, xx = np.indices(mask.shape, dtype=np.float32)
    relief = map_coordinates(
        relief, [yy + 6 * texture, xx + 8 * noise(22)], order=1, mode="nearest"
    )
    relief = gaussian_filter(relief, 4) + 1.8 * texture * np.clip(relief / 12, 0, 1)
    dy, dx = np.gradient(relief)
    light = np.clip(0.63 + 0.19 * dx + 0.34 * dy + 0.06 * texture, 0, 1)
    density = np.clip(relief / 11, 0, 1)
    # Dissolve into the same clear sky used beyond the image's four edges.
    density *= np.clip((240 - distance) / 85, 0, 1)
    sky = np.array([202, 220, 227])
    shade = np.array([167, 191, 207])
    sun = np.array([255, 254, 245])
    color = sky + density[..., None] * (shade + light[..., None] * (sun - shade) - sky)
    # Vary the width inland, keeping the final two samples fully opaque so
    # subpixel differences between the raster and tile polygon stay invisible.
    feather = np.clip(13 + 5 * texture + 0.17 * relief, 8, 24)
    inland = np.clip((-distance - 2) / feather, 0, 1)
    alpha = 1 - inland**2 * (3 - 2 * inland)
    rgba = np.dstack((color, 255 * alpha)).round().astype("uint8")
    Image.fromarray(rgba).save(OUT / "clouds.webp", quality=89, method=6)


def export_footprint():
    xs, ys = zip(*OUTLINE)
    bounds = [
        min(xs) // 32 * 32,
        min(ys) // 32 * 32,
        math.ceil(max(xs) / 32) * 32,
        math.ceil(max(ys) / 32) * 32,
    ]
    l, t, r, b = bounds
    cloud_bounds = [l - 4096, t - 4096, r + 4096, b + 4096]
    clouds(cloud_bounds)
    preview = Image.new("RGB", ((r - l) // 32, (b - t) // 32))
    for x in range(l // 16384, math.ceil(r / 16384)):
        for y in range(t // 16384, math.ceil(b / 16384)):
            with Image.open(OUT / f"region/-3/{x}/{y}.webp") as tile:
                preview.paste(tile, (512 * x - l // 32, 512 * y - t // 32))
    preview.putalpha(outline_mask(bounds, 32).filter(ImageFilter.GaussianBlur(0.5)))
    preview.save(OUT / "region-overview.webp", quality=84)
    manifest = {"bounds": bounds, "cloudBounds": cloud_bounds, "outline": OUTLINE}
    (ROOT / "src/data/footprint.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    export_footprint()
