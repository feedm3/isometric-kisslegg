"""Verify whole-wall alignment across the independently packed regional cells."""

import unittest

import numpy as np
from facades import SurveyFaces
from region_scene import SpatialIndex
from vector_region import index_building


class RegionalHouses(unittest.TestCase):
    def test_crossing_wall_retains_full_bays_without_sending_the_remote_return(self):
        # The building straddles the native x=2048 cell seam. Only its broad
        # elevation crosses the seam, the return is entirely in the west cell.
        front = np.array([[6, 0, 7], [-6, 0, 7], [-6, 0, 1], [6, 0, 1]], float)
        side = np.array([[-6, 0, 7], [-6, 9, 7], [-6, 9, 1], [-6, 0, 1]], float)
        faces = SurveyFaces([(1, [front]), (1, [side])], "31001_1010")
        index = SpatialIndex()
        index_building(index, (12, faces, 1, 7))
        west = index.query(1535, 1023, 2049, 1537)
        east = index.query(2047, 1023, 2561, 1537)
        self.assertEqual(len(west), 2)
        self.assertEqual(len(east), 1)
        points, indices, _, kind, base, width = east[0]
        self.assertEqual(len(indices), 6)
        self.assertEqual((kind % 16, kind // 16 % 32, base, width), (7, 2, 1, 12))
        np.testing.assert_array_equal(points[:, 3], [12, 0, 0, 12])
        np.testing.assert_array_equal(west[0][0], points)
