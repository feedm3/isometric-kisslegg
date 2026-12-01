"""Small geometric regressions independent of the production scene and bake."""

import unittest

import numpy as np
from numpy.testing import assert_array_equal
from raster import project, stamp_surface, triangle
from traffic import visible_pixels


class GeometryTests(unittest.TestCase):
    def test_car_on_sloping_road_behind_wall_edge(self):
        # The two sides of one car straddle a wall. The other car occupies higher ground.
        surface = np.array([9.9, 10.4, 11.3, 11.9, 13.2])
        body = np.array([-100.0, 0.65, 1.35, 1.35, 1.37])
        assert_array_equal(
            visible_pixels(body, 10, surface), [False, True, True, False, False]
        )
        assert_array_equal(
            visible_pixels(body, 13, surface), [False, True, True, True, True]
        )

    def test_nearest_triangle_wins_independent_of_draw_order(self):
        near = np.array([[0, 0, 3, 0], [4, 0, 3, 0], [0, 4, 3, 0]], dtype=float)
        slope = near.copy()
        slope[:, 2] = [0, 8, 0]
        for surfaces in [[near, slope], [slope, near]]:
            rgb = np.zeros((4, 4, 3), np.uint8)
            depth = np.full((4, 4), -100.0, np.float32)
            for s in surfaces:
                triangle(rgb, depth, s, np.array([1.0, 2.0, 3.0]))
            self.assertEqual(depth[0, 0], 3)  # at x=0.5 the sloping face is at z=1
            self.assertEqual(depth[0, 2], 5)  # at x=2.5 it is closer than the z=3 plane

    def test_tree_crosses_sloping_roof_at_tile_boundary(self):
        # The right part of a cropped crown reaches the next tile. Its ground
        # elevation puts its tip in front of one roof sample and behind another.
        tree = np.array([[2, 7, 9]], np.float32)
        roof = np.array([[15, 21]], np.float32)
        red = np.full((1, 2, 3), [200, 84, 66], np.uint8)
        green = np.full((1, 3, 3), [92, 146, 75], np.uint8)
        surfaces = [(0, red, roof, 0.0), (-1, green, tree, 10.0)]
        for order in [surfaces, surfaces[::-1]]:
            rgb = np.zeros((1, 2, 3), np.uint8)
            depth = np.zeros((1, 2), np.float32)
            for x, colors, heights, z in order:
                stamp_surface(rgb, depth, x, 0, colors, heights, z)
            assert_array_equal(rgb[0], [green[0, 1], red[0, 1]])
            assert_array_equal(depth[0], [17, 21])

    def test_north_is_upper_left_and_height_is_vertical(self):
        x, y = project(0, 0, 0)
        nx, ny = project(0, 10, 0)
        tx, ty = project(0, 0, 10)
        self.assertLess(nx, x)
        self.assertLess(ny, y)
        self.assertEqual(tx, x)
        self.assertLess(ty, y)


if __name__ == "__main__":
    unittest.main()
