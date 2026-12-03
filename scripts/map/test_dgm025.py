import unittest

import numpy as np
from dgm025 import Dgm025Grid


class Dgm025SamplingTest(unittest.TestCase):
    def test_registered_centres_and_broadcasting(self):
        # A non-square plane with different east and north slopes detects
        # corner offsets, north/south reversal and axis transposition.
        grid = Dgm025Grid(np.array([[2, 6, 10], [14, 18, 22]], np.float32), 5, -7)
        east = np.array([[5.125, 5.25, 5.625]])
        north = np.array([[-6.875], [-6.75]])
        np.testing.assert_array_equal(grid.at(east, north), [[2, 4, 10], [8, 10, 16]])
        self.assertEqual(grid.at(5.5, -6.875), 8)
        self.assertTrue(np.isnan(grid.at(5, -6.875)))
        self.assertTrue(np.isnan(grid.at(5.75, -6.875)))
        self.assertTrue(np.isnan(grid.at(float("nan"), -6.875)))

    def test_missing_value_only_masks_nonzero_contributors(self):
        grid = Dgm025Grid(np.array([[3, np.nan], [7, 10]], np.float32), 0, 0)
        self.assertEqual(grid.at(0.125, 0.125), 3)
        self.assertEqual(grid.at(0.25, 0.375), 8.5)
        self.assertTrue(np.isnan(grid.at(0.25, 0.125)))
        self.assertTrue(np.isnan(grid.at(0.25, 0.25)))


if __name__ == "__main__":
    unittest.main()
