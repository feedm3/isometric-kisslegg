"""Publish the illustrated Kißlegg footprint in native town-camera pixels."""

import json
import math
from pathlib import Path

import numpy as np
from cloud_detail import export_cloud_detail
from PIL import Image, ImageDraw, ImageFilter
from shapely import Polygon

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public/map"


def rounded_outline():
    from scipy.interpolate import BSpline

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


def outline_mask(bounds, step, outline):
    l, t, r, b = bounds
    mask = Image.new("L", ((r - l) // step, (b - t) // step))
    ImageDraw.Draw(mask).polygon(
        [((x - l) / step, (y - t) / step) for x, y in outline], fill=255
    )
    return mask


def clear_sky(bounds, cloud_bounds):
    """Keep all clear stretches, including small gaps between cloud banks."""
    l, t, r, b = bounds
    left, top, right, bottom = cloud_bounds
    step, span = 32, 128
    with Image.open(OUT / "clouds.webp") as image:
        if (image.width * step, image.height * step) != (right - left, bottom - top):
            raise ValueError("Check cloud filtering against the new texel size")
        # Use the shipped alpha with a two-texel halo on every side. A
        # single nonzero sample disqualifies its column for the entire row.
        alpha = image.getchannel("A").filter(ImageFilter.MaxFilter(5))
        rows = []
        for y in range(t, b, span):
            rect = ((l - left) // step, (y - top) // step, (r - left) // step, (y + span - top) // step)
            clear = ~np.asarray(alpha.crop(rect)).any(axis=0)
            edges = np.flatnonzero(np.diff(clear, prepend=False, append=False))
            rows.append((l + edges * step).tolist())
    return {"top": t, "span": span, "rows": rows}


def terrain_outline():
    # Keep authored trips and turnbacks on their surveyed boundary. A narrow
    # apron of extra terrain lets the fog retreat beyond the outer farmyards.
    apron = Polygon(OUTLINE).buffer(768, join_style="mitre")
    land = [[round(x), round(y)] for x, y in apron.exterior.coords[:-1]]
    if not apron.exterior.is_ccw:  # Clockwise in screen coordinates.
        land.reverse()
    return land


def export_footprint():
    from moor_mist import mist

    survey = Polygon(OUTLINE)
    land = terrain_outline()
    xs, ys = zip(*land)
    bounds = [
        min(xs) // 32 * 32,
        min(ys) // 32 * 32,
        math.ceil(max(xs) / 32) * 32,
        math.ceil(max(ys) / 32) * 32,
    ]
    l, t, r, b = bounds
    cloud_bounds = [-10240, -8192, 17408, 15872]
    pixels, camera = mist(survey, Polygon(land), cloud_bounds)
    Image.fromarray(pixels).save(OUT / "clouds.webp", quality=86, method=6)
    export_cloud_detail(OUT)
    preview = Image.new("RGB", ((r - l) // 32, (b - t) // 32))
    for x in range(l // 16384, math.ceil(r / 16384)):
        for y in range(t // 16384, math.ceil(b / 16384)):
            with Image.open(OUT / f"region/-3/{x}/{y}.webp") as tile:
                preview.paste(tile, (512 * x - l // 32, 512 * y - t // 32))
    preview.putalpha(
        outline_mask(bounds, 32, land).filter(ImageFilter.GaussianBlur(0.5))
    )
    preview.save(OUT / "region-overview.webp", quality=84)
    manifest = {
        "bounds": bounds,
        "cloudBounds": cloud_bounds,
        "outline": OUTLINE,
        "terrain": land,
        "camera": camera,
        "clearSky": clear_sky(bounds, cloud_bounds),
    }
    (ROOT / "src/data/footprint.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    export_footprint()
