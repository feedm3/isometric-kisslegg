"""Use the same small street models for the three ground painters."""

import json
import math
from functools import cache

import numpy as np
import street_models
from PIL import Image
from raster import HEIGHT, WIDTH, draw_face, ground, project
from site_surfaces import PARKING_ROWS
from sources import ROOT
from sun import TONE


def parked():
    from vehicle_yard import PAINT

    for row, (x, y, dx, dy, mask) in enumerate(PARKING_ROWS):
        for i, tone in enumerate(mask):
            if tone == ".":
                continue
            angle = math.atan2(dx, -dy)
            if (i + row) % 4 == 1:
                angle += math.pi
            yield (
                (x + i * dx, y + i * dy),
                angle,
                PAINT[int(tone) - 1],
                (row + i) % 3 == 1,
            )


@cache
def catalogue():
    entries = []

    def add(x, y, model):
        shadows = [
            np.asarray(s.exterior.coords) + [x, y]
            for s in street_models.shadow_shapes(model)
        ]
        entries.append((x, y, model.faces, shadows))

    for _, kind, x, y, angle in json.loads(
        (ROOT / "data/osm/street-furniture.json").read_text()
    ):
        add(x, y, street_models.furniture(kind, math.radians(angle)))
    for (x, y), angle, tone, wagon in parked():
        add(x, y, street_models.vehicle(angle, tone, wagon))
    return entries


def town_shadows(draw, window):
    for x, y, _, shadows in catalogue():
        if not (
            window.west - 5 <= x <= window.east + 5
            and window.south - 5 <= y <= window.north + 5
        ):
            continue
        for ring in shadows:
            draw.polygon([window.point(*p) for p in ring], fill=TONE[3])


def town(rgb, depth, height, density=1, emit=draw_face):
    for x, y, faces, _ in catalogue():
        if not (-999 <= x < 999 and -999 <= y < 999):
            continue
        z = ground(height, x, y)
        u, v = project(x, y, z)
        if not (-18 < u < WIDTH + 18 and -18 < v < HEIGHT + 18):
            continue
        for points, indices, color in faces:
            emit(rgb, depth, points + [x, y, z], indices, color, density=density)


def regional(terrain, objects, shadows, covered=None):
    """Project onto regional terrain. Skip wholly rasterised objects in packs."""
    for x, y, faces, shade in catalogue():
        z = terrain.at(x, y)
        if not np.isfinite(z):
            continue
        u, v = project(x, y, z)
        if covered and covered(u, v):
            continue
        for polygon in shade:
            ring = np.column_stack(project(*polygon.T, z))
            shadows.add((*ring.min(0), *ring.max(0)), ring)
        for points, indices, color in faces:
            points = points + [x, y, z]
            px, py = project(*points.T)
            objects.add(
                (px.min(), py.min(), px.max(), py.max()),
                (points, indices, color),
            )


def draw_regional(rgb, depth, objects, l, t, w, h, density):
    faces = objects.query(l, t, l + w, t + h)
    if not faces:
        return
    if density >= 4:
        for face in faces:
            draw_face(rgb, depth, *face, offset=(l, t), density=density)
        return
    # A thin support measures only a third of a native pixel. Sample
    # occupied parts of the overview at 4x and integrate their coverage.
    # Reuse the finished survey depth so a foreground crown still wins.
    scale = 4 // density
    for y in range(t, t + h, 64):
        for x in range(l, l + w, 64):
            right, bottom = min(x + 64, l + w), min(y + 64, t + h)
            group = objects.query(x, y, right, bottom)
            if not group:
                continue
            i = slice((y - t) * density, (bottom - t) * density)
            j = slice((x - l) * density, (right - l) * density)
            tile = rgb[i, j]
            canvas = tile.repeat(scale, 0).repeat(scale, 1)
            heights = depth[i, j].repeat(scale, 0).repeat(scale, 1)
            for face in group:
                draw_face(canvas, heights, *face, offset=(x, y), density=4)
            tile[:] = Image.fromarray(canvas).resize(
                (tile.shape[1], tile.shape[0]), Image.Resampling.BOX
            )
