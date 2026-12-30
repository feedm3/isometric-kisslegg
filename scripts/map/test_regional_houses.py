"""Verify whole-wall alignment across the independently packed regional cells."""

import unittest

import numpy as np
from facades import SurveyFaces
from ground_marks import path_tiles
from region import complete_buildings
from region_scene import SpatialIndex
from regional_pack import PATH_UNITS, commands, shadow_rings
from vector_region import index_building


class RegionalHouses(unittest.TestCase):
    def test_detail_reaches_the_last_gable_but_stops_at_the_field(self):
        # The second building spans a previously soft block. An isolated
        # barn and a wall ending exactly at the boundary need no new tiles.
        detail = {(-2, 1)}
        complete_buildings(
            detail,
            [
                (-12, 600, 32, 673),
                (-520, 610, -490, 670),
                (428, 620, 512, 650),
                (1010, 620, 1060, 635),
            ],
        )
        self.assertEqual(detail, {(-2, 1), (-1, 1), (0, 1)})

    def test_shadow_holes_and_signed_steps_start_at_their_own_origins(self):
        # A clipped ring from the neighbour crosses the west gutter and
        # turns back in both axes. Restore the hole independently.
        points = [(-12.34, 3.72), (21.5, 15), (3.4, -1.05), (-12.34, 3.72)]
        hole = [(1, 4), (7, 3), (10, 7), (1, 4)]
        path = commands(points, True) + commands(hole, True)
        a, b = shadow_rings(path, PATH_UNITS)
        np.testing.assert_array_equal(a, points[:-1])
        np.testing.assert_array_equal(b, hole[:-1])
        self.assertEqual(commands([(1, 5), (0.25, 4.5)], False), "M100 500l-75-50")

    def test_ground_bounds_include_stroke_and_rounding_at_negative_cell_seams(self):
        # A rail runs just above y=64. Only the bottom of its stroke reaches
        # tile row 2. Clamp its western gutter instead of wrapping to column 15.
        bounds = (-528, 60, -479.5, 60)
        self.assertEqual(path_tiles(bounds, -512, 0, 0, 512), 0x1110)
        self.assertEqual(path_tiles(bounds, -512, 0, 7, 512), 0x2110)
        self.assertEqual(path_tiles((-15, 13, 30, 30.5), 0, 0, 0, 512), 0)
        self.assertEqual(path_tiles((482, 481, 523, 520), 0, 0, 0, 512), 0xFFFF)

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
        # A plain two-storey home has no surveyed entrance. Both cells
        # must preserve the window-only wall and its full 12 m cadence.
        self.assertEqual((kind % 16, kind // 16 % 32, base, width), (6, 2, 1, 12))
        self.assertEqual(west[0][3:], east[0][3:])
        np.testing.assert_array_equal(points[:, 3], [12, 0, 0, 12])
        np.testing.assert_array_equal(west[0][0], points)
