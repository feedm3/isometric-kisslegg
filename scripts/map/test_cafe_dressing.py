"""The dressed ice-cream terrace: timing, scale and site."""

import unittest

import cafe_dressing
import numpy as np
from dressing_checks import CENTRE, feet, size
from neighbourhood_art import Paint
from shapely import LineString
from test_scene_dressing import VIEWS, painted, solid, tint


class Cafe(unittest.TestCase):
    def test_the_glasses_rise_and_meet_well_below_the_ice_cream_table(self):
        def toast(t):
            p = painted(cafe_dressing.second_table, t)
            beer, height = tint(p, cafe_dressing.AMBER)
            spritz, _ = tint(p, cafe_dressing.CORAL)
            return spritz.min() - beer.max(), height.mean()

        gap, start = toast(0)
        clink, raised = toast(0.5)
        self.assertGreater(gap, 1.5)
        self.assertLess(clink, 0.15)
        self.assertGreater(start - raised, 1.2)
        self.assertEqual(toast(1), toast(0))
        _, guests = solid("eisnase", "tisch")
        self.assertGreater(guests.min() - VIEWS["eisnase"]["bounds"][3], 25)

    def test_the_terrace_keeps_off_the_pedestrian_street(self):
        (street,) = [
            LineString(points)
            for tags, points, _ in CENTRE
            if tags.get("highway") == "pedestrian"
            and tags.get("name") == "Dr.-Franz-Reich-Straße"
        ]
        for name, point in feet("eisnase"):
            # The lane is paved 2.5 m to either side of its centre line.
            self.assertGreater(street.distance(point), 2.5, name)

    def test_board_and_tubs_are_life_size(self):
        width, height = size(cafe_dressing.menu_board, 0, 0)
        self.assertAlmostEqual(height / 2.99, 1.0, delta=0.05)
        self.assertAlmostEqual(width / 3.8, 0.55, delta=0.05)
        p = Paint(12)
        cafe_dressing.tub(p, 0, 0, ("#ff0000",))
        x, y = tint(p, cafe_dressing.TERRACOTTA)
        self.assertAlmostEqual(np.ptp(x) / 3.8, 0.5, delta=0.05)
        self.assertAlmostEqual(np.ptp(y) / 2.99, 0.35, delta=0.05)


if __name__ == "__main__":
    unittest.main()
