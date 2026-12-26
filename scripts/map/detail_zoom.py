"""Render close-up town tiles from the survey in bounded-memory blocks."""

import json

import numpy as np
import street_scene
from bridges import paint_decks, town_decks
from building_supplement import models as supplementary_models
from landscape import (
    GroundWindow,
    buildings,
    draw_buildings,
    ground_art,
    shade_ground,
)
from PIL import Image
from raster import HEIGHT, WIDTH, draw_face, project
from region_scene import SpatialIndex
from region_sources import inverse
from sources import OSM, ROOT, rasters
from tree_mesh import draw_trees
from tree_scene import town_trees

MANIFEST = ROOT / "src/data/detail-zoom.json"
TILE = 128  # zoom-3 logical pixels per zoom-4 tile
# Keep the outer tile ring for the existing town-to-region blend.
BOUNDS = (TILE, TILE, WIDTH - TILE, HEIGHT - TILE)
OUTPUT = 512  # two source samples per CSS pixel at each integral zoom
DENSITY = 10  # antialias geometry before exporting eight samples per logical pixel
# Keep the three close-up tiers on the same bandwidth and edge-quality tradeoff.
WEBP_QUALITY = 80


def geometry(models, trees, height, coverage=BOUNDS):
    index = SpatialIndex()

    def collect(_rgb, _depth, points, indices, color, *style, **_):
        x, y = project(*points.T)
        bounds = (x.min(), y.min(), x.max(), y.max())
        l, t, r, b = coverage
        if bounds[0] < r and bounds[2] >= l and bounds[1] < b and bounds[3] >= t:
            index.add(bounds, (points, indices, color, *style))

    # Visit every crown once to keep its seeded colour and shape across all tiers.
    draw_buildings(None, None, models, emit=collect)
    draw_trees(None, None, trees, emit=collect)
    street_scene.town(None, None, height, emit=collect)
    return index


def render_block(out, features, height, elevations, models, trees, faces, bounds):
    l, t, r, b = bounds
    # Leave Lanczos a gutter even where independently rendered blocks meet.
    padded = (l - 1, t - 1, r + 1, b + 1)
    # Cover all inverse-projected ground samples, including the shadow blur.
    corners = [
        inverse(x, y, z) for x in padded[::2] for y in padded[1::2] for z in elevations
    ]
    west, south = np.floor(np.min(corners, axis=0)).astype(int) - 5
    east, north = np.ceil(np.max(corners, axis=0)).astype(int) + 5
    window = GroundWindow(west, south, east, north, resolution=32)
    ground = ground_art(features, window)
    rgb, depth = shade_ground(
        ground, height, models, trees, DENSITY, bounds=padded, window=window
    )
    paint_decks(rgb, depth, town_decks(features, height), padded[:2], DENSITY)
    for face in faces.query(*padded):
        draw_face(rgb, depth, *face, offset=padded[:2], density=DENSITY)
    scene = Image.fromarray(rgb)
    for zoom, span in ((4, TILE), (5, TILE // 2)):
        for x in range(l, r, span):
            folder = out / str(zoom) / str(x // span)
            folder.mkdir(parents=True, exist_ok=True)
            for y in range(t, b, span):
                # Include neighbouring samples in the reconstruction filter at tile edges.
                u, v = (x - padded[0]) * DENSITY, (y - padded[1]) * DENSITY
                box = (u, v, u + span * DENSITY, v + span * DENSITY)
                scene.resize((OUTPUT, OUTPUT), Image.Resampling.LANCZOS, box=box).save(
                    folder / f"{y // span}.webp", quality=WEBP_QUALITY, method=6
                )


def main():
    features = json.loads(OSM.read_text())
    height, canopy = rasters()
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
    elevations = (min(float(height.min()), 8.0), max(float(height.max()), 8.0))
    left, top, right, bottom = BOUNDS
    out = ROOT / "public/map"
    previous = (
        json.loads(MANIFEST.read_text())["bounds"] if MANIFEST.exists() else BOUNDS
    )
    for y in range(top, bottom, 3 * TILE):
        for x in range(left, right, 4 * TILE):
            r, b = min(x + 4 * TILE, right), min(y + 3 * TILE, bottom)
            render_block(
                out, features, height, elevations, models, trees, faces, (x, y, r, b)
            )
        print(f"Close zoom through row {b // TILE - 1}", flush=True)

    # Publish coverage after every tile succeeds. Only the formerly declared
    # rectangle belongs to this generator; preserve unrelated artwork.
    temporary = MANIFEST.with_suffix(".tmp")
    temporary.write_text('{ "bounds": ' + json.dumps(BOUNDS) + " }\n")
    temporary.replace(MANIFEST)
    if tuple(previous) != BOUNDS:
        for zoom, span in ((4, TILE), (5, TILE // 2)):
            for x in range(previous[0], previous[2], span):
                for y in range(previous[1], previous[3], span):
                    if not (left <= x < right and top <= y < bottom):
                        (out / str(zoom) / str(x // span) / f"{y // span}.webp").unlink(
                            missing_ok=True
                        )


if __name__ == "__main__":
    main()
