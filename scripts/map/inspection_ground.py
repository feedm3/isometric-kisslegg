"""Project high-density town ground artwork; sample smooth light at a lower rate."""

import math
from dataclasses import replace

import numpy as np
from bridges import paint_decks, town_decks
from landscape import GroundWindow, ground_art, ground_shadows, model_points
from PIL import Image, ImageChops
from region_scene import SpatialIndex
from terrain_relief import relief_material, terrain_relief
from town_ground import TownProjection, sample_ground

MESH_STEP = 4
LIGHT_DENSITY = 2


def textured_mesh(source, window, east, north, span, density):
    grid = len(east) - 1
    block = span * density // grid
    u, v = (
        (east - window.west) * window.resolution,
        (window.north - north) * window.resolution,
    )
    mesh = []
    for j in range(grid):
        for i in range(grid):
            quad = (
                u[j, i],
                v[j, i],
                u[j + 1, i],
                v[j + 1, i],
                u[j + 1, i + 1],
                v[j + 1, i + 1],
                u[j, i + 1],
                v[j, i + 1],
            )
            mesh.append(
                ((i * block, j * block, (i + 1) * block, (j + 1) * block), quad)
            )
    return source.transform(
        (span * density,) * 2,
        Image.Transform.MESH,
        mesh,
        resample=Image.Resampling.BILINEAR,
    )


class TownGround:
    def __init__(self, height, features, buildings, trees, fine_height=None):
        self.height = height
        self.projection = TownProjection(height)
        self.fine_height = fine_height
        self.decks = town_decks(features, height)
        self.features, self.models, self.trees = (
            SpatialIndex(),
            SpatialIndex(),
            SpatialIndex(),
        )
        for feature in features:
            points = np.asarray(feature[1])
            minimum, maximum = points.min(axis=0) - 12, points.max(axis=0) + 12
            self.features.add((*minimum, *maximum), feature)
        for model in buildings:
            points = model_points(model)
            xy = points[:, :2]
            # Include the longest shadow from the displaced roof vertices.
            rise = points[:, 2].max() - model[2]
            self.models.add(
                (*(xy.min(axis=0) - 4), *(xy.max(axis=0) + rise * 0.55 + 4)), model
            )
        for tree in trees:
            self.trees.add(
                (
                    tree.x - tree.radius_x - 4,
                    tree.y - tree.radius_y - 4,
                    tree.x + tree.height * 0.45 + tree.radius_x + 4,
                    tree.y + tree.height * 0.32 + tree.radius_y + 4,
                ),
                tree,
            )

    def render(self, x, y, span, density, relief_bounds=None):
        # A mesh-cell gutter gives adjacent blocks the same light samples
        # across their shared edge, including the final interpolation.
        origin = x, y
        fine = self.fine_height if relief_bounds is not None else None
        gutter = MESH_STEP if fine is not None else 0
        x, y, span = x - gutter, y - gutter, span + 2 * gutter
        sx, sy = np.meshgrid(
            np.arange(x, x + span + 1, MESH_STEP),
            np.arange(y, y + span + 1, MESH_STEP),
        )
        east, north, z, _ = self.projection.project(sx, sy)
        window = GroundWindow(
            math.floor(east.min()) - 3,
            math.floor(north.min()) - 3,
            math.ceil(east.max()) + 3,
            math.ceil(north.max()) + 3,
            64,
        )
        bounds = window.west, window.south, window.east, window.north
        texture = ground_art(self.features.query(*bounds), window)
        art = textured_mesh(texture, window, east, north, span, density)
        coarse = replace(window, resolution=6)
        shadow = ground_shadows(
            (
                (coarse.east - coarse.west) * coarse.resolution,
                (coarse.north - coarse.south) * coarse.resolution,
            ),
            self.models.query(*bounds),
            self.trees.query(*bounds),
            coarse,
        )
        shade = (
            np.asarray(textured_mesh(shadow, coarse, east, north, span, LIGHT_DENSITY))
            / 255
        )
        light_span = span * LIGHT_DENSITY
        offsets = (np.arange(light_span) + 0.5) / LIGHT_DENSITY
        sx, sy = np.meshgrid(x + offsets, y + offsets)
        e, n, _, slope = self.projection.project(sx, sy)
        material = np.asarray(art.resize((light_span,) * 2, Image.Resampling.BOX)).astype(
            int
        )
        if fine is not None:
            detail = terrain_relief(
                fine, lambda x, y: sample_ground(self.height, x, y)[0], e, n
            )
            left, top, right, bottom = relief_bounds
            edge = np.minimum(
                np.minimum(sx - left, right - sx), np.minimum(sy - top, bottom - sy)
            )
            slope += detail * relief_material(material) * np.clip(edge / 32, 0, 1)
        ripple = (material[:, :, 2] > material[:, :, 0] + 20) * (
            np.sin(n * 1.6 + np.sin(e * 0.19)) * 2.2 + np.sin(e * 0.09 + n * 0.64) * 2.5
        )
        light = (1 - shade) * slope + ripple / 185
        # Subtract and add an interpolated illumination fraction using Pillow's
        # integer image operations; retain native-resolution material boundaries.
        dark = (
            Image.fromarray(np.uint8(np.clip(light, 0, 1) * 255))
            .resize(art.size, Image.Resampling.BILINEAR)
            .convert("RGB")
        )
        lit = ImageChops.multiply(art, dark)
        bright = (
            Image.fromarray(np.uint8(np.clip(light - 1, 0, 1) * 255))
            .resize(art.size, Image.Resampling.BILINEAR)
            .convert("RGB")
        )
        colour = ImageChops.add(lit, ImageChops.multiply(art, bright))
        if gutter:
            low, high = gutter * density, (span - gutter) * density
            colour = colour.crop((low, low, high, high))
            spacing = gutter // MESH_STEP
            # Keep the original depth interpolation at the block edge. The
            # lighting gutter must never change how a surveyed face is clipped.
            z = z[spacing:-spacing, spacing:-spacing]
        heights = Image.fromarray(z.astype(np.float32)).resize(
            colour.size, Image.Resampling.BILINEAR
        )
        rgb, depth = np.array(colour), np.array(heights)
        paint_decks(rgb, depth, self.decks, origin, density)
        return rgb, depth
