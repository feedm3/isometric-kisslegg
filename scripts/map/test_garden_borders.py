"""Verify that survey strips separate gardens without covering mapped access."""

import unittest

import ground_surfaces
import numpy as np
from garden_borders import candidates, surfaces
from shapely import Point, Polygon, STRtree, union_all


class GardenBorderTest(unittest.TestCase):
    def test_strip_needs_green_summit_and_lower_ground_on_both_sides(self):
        heights = np.zeros((24, 24), np.float32)
        heights[11:13, 4:19] = 1.65
        green = heights > 0
        (row,) = candidates(heights, green, -80, 320)
        self.assertAlmostEqual(row[1], 332)
        self.assertAlmostEqual(row[3], 332)
        # A low wall has height but no RGBI vegetation signal.
        self.assertFalse(list(candidates(heights, ~green, -80, 320)))
        # The same narrow return on the edge of a taller crown lacks
        # a valley on the north side.
        heights[14:, :] = 5
        self.assertFalse(list(candidates(heights, green, -80, 320)))

    def test_paint_follows_native_orthophoto_witnesses_and_spares_yards(self):
        sides = [
            Polygon(rings[0]) for key, rings in surfaces()[0] if key == "hedge-side"
        ]
        borders = union_all(sides)
        # LGL DOP20. The long planted rows west of the centre and beside
        # the southern farm both have a clear lawn beyond their outer edge.
        for x, y in [(-227, 134), (-2031, -2779), (451, -190)]:
            self.assertTrue(borders.contains(Point(x, y)), (x, y))
            self.assertFalse(borders.contains(Point(x + 5, y)), (x, y))
        courts = STRtree(
            [Polygon(r[0], r[1:]) for _, r in ground_surfaces.surfaces()[0]]
        )
        self.assertEqual(courts.query(sides, predicate="intersects").size, 0)
