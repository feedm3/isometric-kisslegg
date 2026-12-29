"""Station dwell artwork clipped against the same fine survey surfaces as the platform map."""

import math

import cv2
import numpy as np
from landscape import draw_buildings, model_points
from PIL import Image
from raster import AZIMUTH, SCALE, C, project
from region_scene import SpatialIndex, visit_survey
from train_models import CELL, LENGTHS, render_carriage
from tree_mesh import draw_trees, screen_bounds
from vehicle_art import DENSITY, save_heading


def station_geometry(terrain):
    """Retain survey models intersecting the station area for bounded depth crops."""
    houses, crowns = SpatialIndex(), SpatialIndex()

    def building(model):
        points = model_points(model)
        x, y = project(*points.T)
        houses.add((x.min(), y.min(), x.max(), y.max()), model)

    def tree(crown):
        crowns.add(screen_bounds(crown), crown)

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
        draw_trees(rgb, z, crowns.query(*bounds), offset=(left, top), density=DENSITY)
        return z

    return depth


def platform_ground(depth, model, cx, cy, elevation):
    """Visible ground for the shadow, in native pixels around the coach anchor."""
    kind, cab, heading = model
    # Avoid tracing distant trees. Beyond the projected half-length, 5 m
    # covers the 1.4 m half-width, 2.55 m roof displacement and the soft rim.
    along = abs(math.sin(AZIMUTH + heading * math.tau / 256))
    span = along * LENGTHS[kind][0 if cab else 1] / 2 + 5
    rx = CELL * DENSITY // 4
    ry = min(rx, math.ceil(span * SCALE * C * DENSITY))
    clear = np.uint8(depth[cy - ry : cy + ry, cx - rx : cx + rx] <= elevation + 0.07)
    # Keep openings inside the foreground with an even-odd canvas clip.
    contours, _ = cv2.findContours(clear, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    rings = []
    for contour in contours:
        points = cv2.approxPolyDP(contour, 1.25, True).reshape(-1, 2)
        if len(points) < 3:
            continue
        native = (points + 0.5 - [rx, ry]) / DENSITY
        rings.append("M" + " ".join(f"{p:.2f}" for p in native.flat) + "Z")
    return "".join(rings)


def save_platform_models(depth, coaches, out):
    """Render a bounded depth crop covering the parked ground anchors."""
    half = CELL // 4
    xy = np.array([anchor for _, _, anchor, _, _ in coaches])
    left, top = np.floor(xy.min(axis=0)).astype(int) - half - 1
    right, bottom = np.ceil(xy.max(axis=0)).astype(int) + half + 1
    z = depth((left, top, right, bottom))
    cell = CELL * DENSITY // 2
    results = {}
    ground = {}
    for pose, model, (sx, sy), elevation, name in coaches:
        px, py, roof, colours = render_carriage(*model, density=DENSITY)
        cx = math.floor((sx - left) * DENSITY + 0.5)
        cy = math.floor((sy - top) * DENSITY + 0.5)
        col = cx + px - cell // 2
        row = cy + py - cell // 2
        visible = elevation + roof + 0.07 >= z[row, col]
        if visible.all():
            continue
        ground[pose] = platform_ground(z, model, cx, cy, elevation)
        key = f"platform-{name}"
        if not visible.any():
            Image.new("RGBA", (2, 2)).save(out / (key + ".webp"), lossless=True)
            results[pose] = key + ".webp"
            continue
        save_heading(key, cell, px[visible], py[visible], colours[visible], out)
        results[pose] = key + ".webp"
    return results, ground
