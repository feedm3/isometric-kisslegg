"""The cemetery spans both the western mesh and the central inspection strip."""

import unittest

import numpy as np
from anna_chapel import chapel
from anna_grounds import east_hall, hedges
from civic_models import Model
from raster import ground
from region_scene import detailed_terrain
from region_sources import filepath
from shapely import LineString, MultiPoint, box, union_all
from sources import cemetery_paths
from test_fire_drill import sample
from test_industry_details import regional_sample
from test_realschule import patch
from venue_survey import foreground


class ChapelTests(unittest.TestCase):
    @unittest.skipUnless(
        filepath("terrain", 565, 5292).exists(),
        "needs the DGM1 archive in .cache/sources",
    )
    def test_clipped_hedges_clear_the_rising_ground(self):
        # The bank north of the chapel rises sharply at the far end of
        # the eastern bed. Check the corners of each flat crown, even
        # where a tree conceals the hedge in the rendered view.
        height = detailed_terrain(565, 5292)
        plants = Model((0, 0, 0))
        hedges(plants)
        crowns = [p for p, *_ in plants.faces if np.ptp(p[:, 2]) < 0.01]
        self.assertEqual(len(crowns), 6)
        for crown in crowns:
            for x, y, z in crown:
                with self.subTest(x=x, y=y):
                    self.assertGreater(z - ground(height, x, y), 0.5)

    def test_south_gate_and_paths_remain_open(self):
        # The 4 m approach from the first south path leads out to the road.
        entrance = box(-449.3, 340, -445.3, 350)
        for building in (chapel(), east_hall()):
            for p, *_ in building.faces:
                self.assertFalse(entrance.intersects(MultiPoint(p[:, :2]).convex_hull))
        plants = Model((0, 0, 0))
        hedges(plants)
        paths = union_all([LineString(line) for line in cemetery_paths()])
        for p, *_ in plants.faces:
            self.assertGreater(paths.distance(MultiPoint(p[:, :2]).convex_hull), 2)

    def test_dome_and_south_arch_are_distinct_from_the_nave(self):
        for level in (2, 3):
            with self.subTest(level=level):
                roof = patch(level, -136, 1211).mean((0, 1))
                dome = patch(level, -106, 1179).mean((0, 1))
                glass = patch(level, -111, 1235).mean((0, 1))
                plaster = patch(level, -117, 1237).mean()
                self.assertGreater(roof[0] - dome[0], 24)
                self.assertGreater(roof[0] - roof[2], 32)
                self.assertGreater(glass[2] - glass[0], 12)
                self.assertGreater(plaster - glass.mean(), 48)

    def test_coping_and_pale_base_continue_down_the_slope(self):
        for x, y in ((9, 1200), (40, 1194), (102, 1182), (120, 1178)):
            red, _, blue = sample(3, x, y)
            self.assertGreater(red - blue, 65)
            for level in (4, 5, 6):
                with self.subTest(x=x, level=level):
                    red, _, blue = regional_sample(level, x, y)
                    self.assertGreater(red - blue, 85)
                    base = regional_sample(level, x, y + 4)
                    self.assertGreater(min(base), 175)

    def test_bell_dome_sits_above_the_main_ridge(self):
        heights = foreground(-106, 1179, np.array([-0.5, 0, 0.5]))
        np.testing.assert_allclose(heights, 32.6, atol=0.8)
