"""Reconcile survey evidence with known roads, buildings and open land."""

import unittest
from itertools import combinations

import garden_cover
import numpy as np
from raster import project
from shapely import Point, Polygon


class GardenCover(unittest.TestCase):
    def test_household_clearance_uses_projected_height_and_keeps_adjacent_plants(self):
        # A nearby canopy would cover the resident's raised hand. The other
        # two lie beside the resident and on the hillside behind the house.
        plants = [[14, -32, 1.7, 2, 4], [19, -32, 1.7, 2, 4], [14, -32, 1.7, 2, 12]]
        u, v = project(14, -32, 4)
        self.assertEqual(garden_cover.reserved_positions(plants, [(u, v + 6)]), [0])
        self.assertEqual(garden_cover.reserved_positions(plants, [(u + 19, v)]), [1])
        self.assertEqual(garden_cover.reserved_positions(plants, []), [])

    def test_raise_only_infrared_plants_clear_of_roofs_and_paths(self):
        shape = (64, 64)
        rgb = np.full((*shape, 3), [117, 140, 80], np.uint8)
        green = np.ones(shape, bool)
        heights = np.zeros(shape)
        roofs, roads, protected, yards = np.zeros((4, *shape), np.uint8)
        roofs[:, :7] = 1
        roads[:, 15:18] = 1
        protected[33:43] = 1
        yards[46:55] = 1
        heights[4:30] = 1.8
        heights[20:25, 20:25] = 8.0
        green[5:15, 23:30] = False
        green[55:64, 8:14] = False
        rgb[55:64, 8:14] = 152
        groups, centres = garden_cover.masks(
            rgb, green, heights, roofs, roads, protected, yards
        )
        self.assertTrue(centres[10, 11])
        self.assertFalse(centres[10, 26])  # elevated, no infrared evidence
        self.assertFalse(centres[19:26, 19:26].any())  # tall canopy and shoulder
        self.assertFalse(centres[:, 14:19].any())
        self.assertFalse(centres[:, 42:].any())  # far from every home
        self.assertTrue(groups["court"][59, 10])
        self.assertFalse(groups["court"][59, 19])
        self.assertTrue(groups["lawn-light"][58, 20])
        for samples in groups.values():
            self.assertFalse(samples[roofs + roads + protected + yards > 0].any())

    def test_flat_beds_have_separated_peaks_in_real_metres(self):
        bed = np.zeros((22, 24), bool)
        bed[2:20, 2:22] = True
        plants = list(garden_cover.shrubs(bed, bed, np.full(bed.shape, 2.0), [-50, 20]))
        self.assertGreater(len(plants), 2)
        for x, y, radius, _ in plants:
            self.assertTrue(-48 < x < -28 and 22 < y < 40)
            self.assertLess(radius, 2)
        for a, b in combinations(plants, 2):
            self.assertGreaterEqual(
                np.linalg.norm(np.subtract(a[:2], b[:2])), a[2] + b[2]
            )

    def test_contours_keep_the_unplanted_interior_of_a_garden(self):
        mask = np.ones((40, 40), bool)
        mask[9:31, 9:31] = False
        mask[15:25, 15:25] = True
        shapes = list(garden_cover.outlines(mask, [30, 60], 8, 1.1))
        self.assertFalse(any(p.contains(Point(41, 79)) for p in shapes))
        for point in (Point(34, 79), Point(50, 80)):
            self.assertTrue(any(p.contains(point) for p in shapes))

    def test_published_vegetation_has_no_invalid_rings(self):
        for records, _ in (garden_cover.surfaces(), garden_cover.margins()):
            for name, rings in records:
                shape = Polygon(rings[0], rings[1:])
                self.assertTrue(shape.is_valid and shape.area > 0, (name, shape.bounds))
