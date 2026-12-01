"""Station dwell artwork clipped against the same fine survey surfaces as the platform map."""

import numpy as np
from landscape import draw_buildings, draw_trees
from PIL import Image
from raster import project
from region_scene import SpatialIndex, visit_survey
from region_sources import inverse
from train_models import CELL, render_carriage
from vehicle_art import DENSITY, save_heading


def station_geometry(terrain):
    """Retain survey models intersecting the station area for bounded depth crops."""
    houses, crowns = SpatialIndex(), SpatialIndex()

    def building(model):
        points = np.vstack([ring[0] for _, ring in model[1]])
        x, y = project(*points.T)
        houses.add((x.min(), y.min(), x.max(), y.max()), model)

    def tree(u, v, base, height, radius, seed):
        x, y = inverse(u, v, base)
        crowns.add(
            (u - 50, v - 180, u + 50, v + 50), ((x, y, base, height, radius), seed)
        )

    visit_survey(terrain, SpatialIndex(), [(565, 5292)], building, tree)

    def depth(bounds):
        left, top, right, bottom = bounds
        z = np.full(
            ((bottom - top) * DENSITY, (right - left) * DENSITY), -100, np.float32
        )
        rgb = np.zeros((*z.shape, 3), np.uint8)
        draw_buildings(
            rgb, z, houses.query(*bounds), offset=(left, top), density=DENSITY
        )
        for crown, seed in crowns.query(*bounds):
            draw_trees(rgb, z, [crown], offset=(left, top), density=DENSITY, seed=seed)
        return z

    return depth


def save_platform_models(depth, coaches, out):
    """Render a bounded depth crop covering the nine parked ground anchors."""
    half = CELL // 4
    xy = np.array([anchor for _, _, anchor, _, _ in coaches])
    left, top = np.floor(xy.min(axis=0)).astype(int) - half - 1
    right, bottom = np.ceil(xy.max(axis=0)).astype(int) + half + 1
    z = depth((left, top, right, bottom))
    cell = CELL * DENSITY // 2
    results = {}
    for pose, model, (sx, sy), elevation, name in coaches:
        px, py, roof, colours = render_carriage(*model, density=DENSITY)
        col = np.floor((sx - left) * DENSITY + px + 0.5 - cell / 2).astype(int)
        row = np.floor((sy - top) * DENSITY + py + 0.5 - cell / 2).astype(int)
        visible = elevation + roof + 0.07 >= z[row, col]
        if visible.all():
            continue
        key = f"platform-{name}"
        if not visible.any():
            Image.new("RGBA", (2, 2)).save(out / (key + ".webp"), lossless=True)
            results[pose] = key + ".webp"
            continue
        save_heading(key, cell, px[visible], py[visible], colours[visible], out)
        results[pose] = key + ".webp"
    return results
