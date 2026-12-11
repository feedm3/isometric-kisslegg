"""Small map artwork for first paint and the place directory."""

import json

from PIL import Image
from sources import ROOT


def preview_box(key, x, y):
    # Include the Zellersee reed point and the tree-lined inlet in the
    # photograph. The actual pin and shared camera stay on the lake.
    if key == "lake":
        x, y = 1100, 1630
    return ((x - 170) * 2, (y - 140) * 2, (x + 170) * 2, (y + 100) * 2)


def town_preview(scene, out):
    scene.resize((1280, 960), Image.Resampling.LANCZOS).save(
        out / "overview.webp", quality=76, method=6
    )


def guide_previews(out):
    directory = out / "guide"
    directory.mkdir(exist_ok=True)
    for place in json.loads((ROOT / "data/places.json").read_text()):
        if place.get("listed") is False:
            continue
        name = place["id"]
        source = out / f"{name}.webp"
        if place["group"] not in {"landmark", "story"} or not source.exists():
            continue
        # 68 × 48 covers the 60 × 47 CSS crop without stretching the image.
        with Image.open(source) as image:
            for density in (1, 2, 3):
                image.resize((68 * density, 48 * density), Image.Resampling.LANCZOS).save(
                    directory / f"{name}-{density}.webp", quality=84, method=6
                )
