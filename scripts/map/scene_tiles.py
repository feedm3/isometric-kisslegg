"""Static scenery pages share the map camera and contain only their painted rectangle."""

import json
import math

from PIL import Image
from sources import ROOT

# Native pixels per overview sample, coarsest first. The little skatepark
# already fits in a 216 × 130 base and needs no extra image.
OVERVIEWS = {"solar-field": (4, 2), "spital-wall": (2,), "vehicle-yard": (2,)}


def save_tile(image, out, left, top, density):
    crop = image.getbbox()
    if not crop:
        return None
    out.mkdir(exist_ok=True)
    file = f"{left}_{top}.webp"
    image.crop(crop).save(out / file, lossless=True, method=4)
    return {
        "path": f"{out.name}/{file}",
        "left": left + crop[0] / density,
        "top": top + crop[1] / density,
        "width": (crop[2] - crop[0]) / density,
        "height": (crop[3] - crop[1]) / density,
    }


def write_scenery(out, bounds, tiles):
    data = {"bounds": bounds, "tiles": tiles}
    if out.name in OVERVIEWS:
        data["overviews"] = []
        with Image.open(out / "base.webp") as base:
            for step in OVERVIEWS[out.name]:
                # The 2× base covers the exact native rectangle. Round up
                # on each axis so a fractional edge never loses a sample.
                size = tuple(math.ceil(s / (2 * step)) for s in base.size)
                small = base.resize(size, Image.Resampling.LANCZOS)
                # Five bits per channel keep the thin shadows and bound
                # the rounding error, including alpha, to four units.
                small = small.point(lambda v: round(round(v * 31 / 255) * 255 / 31))
                file = f"overview-{step}.webp"
                small.save(out / file, lossless=True)
                data["overviews"].append(
                    {"path": f"{out.name}/{file}", "density": 1 / step}
                )
    (ROOT / f"src/data/{out.name}.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    # Regenerate just the overviews from the committed bases, without surveys.
    for name in OVERVIEWS:
        scene = json.loads((ROOT / f"src/data/{name}.json").read_text())
        write_scenery(ROOT / "public/map" / name, scene["bounds"], scene["tiles"])
