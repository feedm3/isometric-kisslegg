"""Record independent close-zoom edge samples for the committed regression fixture.

PYTHONPATH=scripts/map .venv/bin/python scripts/benchmark/inspection_reference.py
"""

import json
from math import ceil, floor

import numpy as np
from building_supplement import models as supplementary_models
from detail_zoom import geometry
from landscape import GroundWindow, buildings, ground_art, shade_ground
from PIL import Image
from raster import HEIGHT, WIDTH, draw_face
from region_sources import inverse
from scipy.ndimage import maximum_filter, minimum_filter
from sources import OSM, ROOT, rasters
from tree_scene import town_trees


def main():
    height, canopy = rasters()
    features = json.loads(OSM.read_text())
    models = buildings()
    models.extend(
        supplementary_models(
            (565, 5292),
            lambda x, y: height[int(y + 1000), int(x + 1000)],
            (0, 0, WIDTH, HEIGHT),
        )
    )
    trees = town_trees(canopy, height, models)
    faces = geometry(models, trees, height)
    records = []
    for col, row in [(29, 15), (30, 16), (35, 19)]:
        x, y = col * 64, row * 64
        bounds = (x - 1, y - 1, x + 65, y + 65)
        corners = [
            inverse(u, v, z)
            for u in bounds[::2]
            for v in bounds[1::2]
            for z in [height.min(), height.max(), 8.0]
        ]
        west, south = np.min(corners, axis=0)
        east, north = np.max(corners, axis=0)
        window = GroundWindow(
            floor(west) - 3, floor(south) - 3, ceil(east) + 3, ceil(north) + 3, 96
        )
        # The reference uses per-sample terrain inversion from the original
        # town rasterizer, double the final resolution and a Lanczos gutter.
        rgb, depth = shade_ground(
            ground_art(features, window),
            height,
            models,
            trees,
            32,
            bounds=bounds,
            window=window,
        )
        for face in faces.query(*bounds):
            draw_face(rgb, depth, *face, offset=bounds[:2], density=32)
        reference = np.array(
            Image.fromarray(rgb).resize(
                (1024, 1024), Image.Resampling.LANCZOS, box=(32, 32, 2080, 2080)
            )
        )
        gray = reference.mean(axis=2)
        edges = np.argwhere(maximum_filter(gray, 3) - minimum_filter(gray, 3) > 9)
        selected = edges[np.linspace(0, len(edges) - 1, 192, dtype=int)]
        records.append(
            {
                "cell": [col, row],
                "pixels": [
                    [int(px), int(py), *map(int, reference[py, px])]
                    for py, px in selected
                ],
            }
        )
    path = ROOT / "scripts/map/fixtures/inspection-edges.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(records, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
