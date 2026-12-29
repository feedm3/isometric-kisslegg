"""Verify the visible parish church in the exported survey artwork."""

import unittest

import numpy as np
from test_fire_drill import sample


class ParishChurch(unittest.TestCase):
    def test_road_at_the_foot_of_kirchweg_stays_sunlit(self):
        # Steps below the church's shadow plane used to darken this patch
        # of road. Compare it with the same paving just east of the stairs.
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                foot = sample(level, 1890.5, 1537.5)
                road = sample(level, 1899.5, 1537.5)
                self.assertGreater(road.mean(), 170)
                np.testing.assert_allclose(foot, road, atol=12)

    def test_both_flights_of_kirchweg_retain_their_treads(self):
        # Count the transitions from shaded risers to sunlit paving along
        # each centreline and near the upper flight's west rail. The ground
        # on the steep bank used to obscure three of those western ends.
        for level in (5, "inspection"):
            for start, end, steps in (
                ((1893.18, 1535.68), (1891.75, 1513.51), 10),
                ((1891.40, 1510.67), (1889.82, 1496.52), 12),
                ((1889.40, 1510.67), (1887.82, 1496.52), 12),
            ):
                with self.subTest(level=level, start=start):
                    light = np.array(
                        [
                            sample(level, *p).mean() > 180
                            for p in np.linspace(start, end, 240)
                        ]
                    )
                    self.assertEqual(np.count_nonzero(light[1:] & ~light[:-1]), steps)

    def test_both_clock_faces_and_the_openings_below_survive_downsampling(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                for x, y in ((1739.89, 1394.74), (1758.67, 1396.08)):
                    red, _, blue = sample(level, x, y)
                    self.assertGreater(blue - red, 45)
                red, green, _ = sample(level, 1758.20, 1410.22)
                self.assertGreater(red - green, 32)
                wall = sample(level, 1764.15, 1406.71)
                self.assertGreater(min(wall), 180)

    def test_the_sundial_sits_between_two_glazed_bays_on_the_south_wall(self):
        for level in (3, 5, "inspection"):
            dial = sample(level, 1838.96, 1461.79)
            for x, y in ((1827.45, 1466.64), (1850.37, 1456.97)):
                with self.subTest(level=level, x=x):
                    glass = sample(level, x, y)
                    self.assertGreater(glass[2] - glass[0], 15)
                    self.assertGreater(dial[0] - glass[0], 60)
