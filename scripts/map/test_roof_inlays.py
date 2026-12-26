"""Roof observations may add colour without editing foreground geometry."""

import json
import unittest
from itertools import combinations

import numpy as np
from raster import draw_face
from roof_arrays import TRIANGLES, array_meshes
from roof_inlays import SOURCE, catalogue, quads, round_lid
from roof_observations import observed_meshes
from shapely import Polygon, box
from sources import ORIGIN
from venue_survey import depth_tile


class RoofInk(unittest.TestCase):
    def test_round_tank_masks_its_centre_but_leaves_the_corner_clear(self):
        # A tank east of Zaisenhofen. Both probes lie inside the quad used
        # to draw its lid, but only one is inside the circular roof.
        height = depth_tile(18, 7)
        self.assertAlmostEqual(height[120 * 2, 215 * 2], 45.65, places=3)
        self.assertLess(height[125 * 2, 255 * 2], -1000)

    def test_surveyed_inserts_stay_in_the_reviewed_crop_and_on_the_roof_plane(self):
        normal = np.array([0.38, 0.26, 0.7])
        existing = array_meshes().keys() | observed_meshes().keys()
        for seed, face, bounds, _, fields in json.loads(SOURCE.read_text())["checks"]:
            self.assertNotIn(seed, existing)
            origin = np.array([*fields[0][1:3], 8.0])
            sample = box(*bounds)
            pieces = []
            for p, _, _, _, _, _ in quads(seed, face, origin, normal):
                np.testing.assert_allclose((p - origin) @ normal, 0, atol=1e-10)
                shape = Polygon(p[:, :2] + ORIGIN[:2])
                self.assertTrue(sample.covers(shape), (seed, face))
                self.assertTrue(shape.is_valid and shape.area > 0.2)
                pieces.append(shape)
            for a, b in combinations(pieces, 2):
                # Shared ends are rounded to centimetres in the catalogue.
                self.assertFalse(
                    a.buffer(-0.01).intersects(b.buffer(-0.01)), (seed, face)
                )
        self.assertIn((2153405118, 0), catalogue())  # large array by Zaisenhofen

    def test_inserts_skip_sky_and_a_nearer_object_but_preserve_the_dividers(self):
        # A horizontal survey roof below a taller foreground wall. Leave a
        # hole under the left third and only the centre strip free for ink.
        corners = np.array([[-3, -3, 1], [3, -3, 1], [3, 3, 1], [-3, 3, 1]], float)
        rgb = np.zeros((320, 320, 3), np.uint8)
        depth = np.full((320, 320), -100.0)
        draw_face(
            rgb,
            depth,
            corners,
            TRIANGLES,
            np.full(3, 200.0),
            offset=(2028, 1516),
            density=8,
        )
        depth[:, :130] = -100
        depth[:, 190:] = 3.0
        old = depth.copy()
        before = rgb.copy()
        draw_face(
            rgb,
            depth,
            corners,
            TRIANGLES,
            np.array([63, 81, 103]),
            19,
            3,
            4,
            offset=(2028, 1516),
            density=8,
        )
        np.testing.assert_array_equal(depth, old)
        roof = np.isclose(old, 1)
        np.testing.assert_array_equal(rgb[~roof], before[~roof])
        painted = rgb[roof]
        self.assertGreater((painted[:, 2] > painted[:, 0]).sum(), 2000)
        self.assertGreater(painted[:, 2].max() - painted[:, 2].min(), 60)

    def test_lid_keeps_the_corners_of_the_texture_outside_the_painted_disc(self):
        angle = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        ring = np.column_stack(
            [4 * np.cos(angle), 4 * np.sin(angle), np.zeros(len(angle))]
        )
        corners, radius = round_lid(ring)
        rgb = np.zeros((352, 352, 3), np.uint8)
        depth = np.zeros((352, 352))
        draw_face(
            rgb,
            depth,
            corners,
            TRIANGLES,
            np.full(3, 120.0),
            21,
            1,
            radius,
            offset=(2026, 1514),
            density=8,
        )
        self.assertTrue(rgb[176, 176].all())
        # The unmasked square would extend past the left and right limbs.
        self.assertTrue((rgb[:, :54] == 0).all())
        self.assertTrue((rgb[:, 299:] == 0).all())
        self.assertIsNone(round_lid(ring * [1.35, 1, 1]))
        ring[4, 2] += 1.2
        self.assertIsNone(round_lid(ring))
