"""Publish the illustrated Kißlegg footprint in native town-camera pixels."""

import json
import math
from pathlib import Path

import numpy as np
from cloud_detail import export_cloud_detail
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public/map"


def rounded_outline():
    from scipy.interpolate import BSpline
    from shapely.geometry import Polygon

    # Clockwise control polygon in the town camera. The spline stays inside it,
    # bending through the fields outside Reute, Bayums and Schattenhof.
    controls = [
        (-3750, -4850),
        (1700, -5900),
        (7050, -4050),
        (11550, -1750),
        (14350, 3650),
        (14250, 8600),
        (9000, 12050),
        (4100, 13350),
        (-1250, 11650),
        (-6400, 9950),
        (-9150, 4900),
        (-6750, -200),
    ]
    n = len(controls)
    # Repeating the first three controls closes the cubic with a smooth tangent.
    curve = BSpline(np.arange(n + 7), controls + controls[:3], 3)
    samples = curve(np.linspace(3, n + 3, n * 24, endpoint=False))
    # Keep more vertices in the bends. Twelve native pixels are under half a
    # CSS pixel on an 800 px overview, well within the painted transition.
    ring = Polygon(samples).simplify(12).exterior.coords
    return [(round(x), round(y)) for x, y in ring[:-1]]


OUTLINE = rounded_outline()


def outline_mask(bounds, step):
    l, t, r, b = bounds
    mask = Image.new("L", ((r - l) // step, (b - t) // step))
    ImageDraw.Draw(mask).polygon(
        [((x - l) / step, (y - t) / step) for x, y in OUTLINE], fill=255
    )
    return mask


def clouds(bounds):
    from scipy.ndimage import distance_transform_edt
    from scipy.spatial import cKDTree

    step = 32
    mask = np.asarray(outline_mask(bounds, step)) > 0
    inland, shore = distance_transform_edt(mask, return_indices=True)
    height, width = mask.shape
    with Image.open(ROOT / "data/cloud-study.webp") as study:
        painting = ImageOps.fit(
            study, (width, height), Image.Resampling.LANCZOS
        ).convert("RGBA")

    # Let the light crowns reach farther over the fields than the blue gaps.
    # A little variation at two scales breaks up the silhouette in the haze.
    rng = np.random.default_rng(815)

    def variation(span):
        coarse = rng.uniform(-1, 1, (height // span + 2, width // span + 2)).astype(
            "float32"
        )
        return np.asarray(
            Image.fromarray(coarse).resize((width, height), Image.Resampling.BICUBIC)
        )

    red = np.asarray(painting.getchannel("R"), dtype=np.float32)
    light = np.clip((red - 155) / 85, 0, 1)
    reach = np.clip(13 + 19 * light + 13 * variation(23) + 6 * variation(6), 8, 44)
    # Let mist reach farther over open fields than over a hamlet. Measure
    # clearance AT THE SHORE, then taper the whole bank from there inland.
    # This keeps roads and farmyards clear without punching holes over roofs.
    villages = json.loads((ROOT / "src/data/settlements.json").read_text())
    centres = (np.array([v["point"] for v in villages]) - bounds[:2]) / step
    centres = [
        (x, y)
        for x, y in centres
        if 0 <= x < width and 0 <= y < height and mask[int(y), int(x)]
    ]
    near_edge = mask & (inland <= 46)
    field_clearance = np.full(mask.shape, 44, dtype=np.float32)
    if centres:
        shore_points = np.column_stack((shore[1][near_edge], shore[0][near_edge]))
        clearance = cKDTree(centres).query(shore_points)[0]
        # Leave space for the buildings and approach roads around each name.
        field_clearance[near_edge] = np.clip(clearance - 11, 3, 44)
        reach = np.minimum(reach, field_clearance)
    # Opaque coverage across the cut prevents raster/tile rounding seams.
    t = np.clip((inland - 2) / reach, 0, 1)
    alpha = 1 - t * t * (3 - 2 * t)

    # At extreme aspect ratios, dissolve the ends of the painting into the map sky.
    yy, xx = np.ogrid[:height, :width]
    edge = np.minimum(np.minimum(xx, width - 1 - xx), np.minimum(yy, height - 1 - yy))
    fade = np.clip(edge / 110, 0, 1)
    alpha *= fade * fade * (3 - 2 * fade)
    painting.putalpha(Image.fromarray((255 * alpha).round().astype("uint8")))
    # Four foreground banks skim the clearings at different heights. Keep the
    # embedded artwork world-anchored, just like the terrain underneath it.
    with Image.open(ROOT / "data/cloud-banks.webp") as sheet:
        half_w, half_h = sheet.width // 2, sheet.height // 2
        for index, (x, y, span) in enumerate(
            (
                (-3250, -4800, 3850),
                (15220, 4440, 3280),
                (5760, 12720, 4680),
                (-8350, 4160, 2590),
            )
        ):
            left, top = index % 2 * half_w, index // 2 * half_h
            cell = sheet.crop((left, top, left + half_w, top + half_h))
            # Near-transparent sheet noise extends to the cell edges. Fit the
            # painted body and retain a little room for wisps around its rim.
            body = cell.getchannel("A").point(lambda a: 255 if a > 6 else 0).getbbox()
            l, t, r, b = body
            bank = cell.crop(
                (max(0, l - 5), max(0, t - 5), min(half_w, r + 5), min(half_h, b + 5))
            )
            w = round(span / step)
            bank = bank.resize(
                (w, round(w * bank.height / bank.width)), Image.Resampling.LANCZOS
            )
            bx = round((x - bounds[0]) / step - bank.width / 2)
            by = round((y - bounds[1]) / step - bank.height / 2)
            rect = np.s_[by : by + bank.height, bx : bx + bank.width]
            # Preserve the banks' painted silhouettes over open fields. Taper
            # their last few samples before they reach a hamlet or its approach.
            veil = np.clip((field_clearance[rect] + 2 - inland[rect]) / 5, 0, 1)
            veil = veil * veil * (3 - 2 * veil)
            bank.putalpha(
                Image.fromarray(
                    (np.asarray(bank.getchannel("A")) * veil).round().astype("uint8")
                )
            )
            painting.alpha_composite(bank, (bx, by))
    painting.save(OUT / "clouds.webp", quality=90, method=6)


def clear_sky(bounds, cloud_bounds):
    """Record only the longest fully transparent land span of each 256 px row."""
    l, t, r, b = bounds
    left, top, *_ = cloud_bounds
    rows = []
    with Image.open(OUT / "clouds.webp") as image:
        # Use the shipped alpha, including the painted banks. Keep a two-
        # texel halo for filtering when the client scales the backdrop.
        alpha = image.getchannel("A")
        for y in range(t, b, 256):
            longest = [0, 0]
            start = None
            for x in range(l, r, 256):
                i, j = (x - left) // 32, (y - top) // 32
                covered = alpha.crop((i - 2, j - 2, i + 10, j + 10)).getbbox()
                if covered:
                    start = None
                else:
                    if start is None:
                        start = x
                    if x + 256 - start > longest[1] - longest[0]:
                        longest = [start, x + 256]
            rows.append(longest)
    return {"top": t, "span": 256, "rows": rows}


def export_footprint():
    xs, ys = zip(*OUTLINE)
    bounds = [
        min(xs) // 32 * 32,
        min(ys) // 32 * 32,
        math.ceil(max(xs) / 32) * 32,
        math.ceil(max(ys) / 32) * 32,
    ]
    l, t, r, b = bounds
    cloud_bounds = [l - 20480, t - 22528, r + 20480, b + 22528]
    clouds(cloud_bounds)
    export_cloud_detail(OUT)
    preview = Image.new("RGB", ((r - l) // 32, (b - t) // 32))
    for x in range(l // 16384, math.ceil(r / 16384)):
        for y in range(t // 16384, math.ceil(b / 16384)):
            with Image.open(OUT / f"region/-3/{x}/{y}.webp") as tile:
                preview.paste(tile, (512 * x - l // 32, 512 * y - t // 32))
    preview.putalpha(outline_mask(bounds, 32).filter(ImageFilter.GaussianBlur(0.5)))
    preview.save(OUT / "region-overview.webp", quality=84)
    manifest = {
        "bounds": bounds,
        "cloudBounds": cloud_bounds,
        "outline": OUTLINE,
        "clearSky": clear_sky(bounds, cloud_bounds),
    }
    (ROOT / "src/data/footprint.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    export_footprint()
