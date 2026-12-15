"""The dressed station beer garden: timing, scale and site."""

import json
import unittest

import beer_garden_dressing as garden
import numpy as np
import town_scenes
from dressing_checks import CENTRE, feet, track
from neighbourhood_art import COATS
from pose_stream import read_poses
from shapely import Polygon
from sources import ROOT
from test_scene_dressing import CELLS, VIEWS, solid

KEY = "endlich-da"


class BeerGarden(unittest.TestCase):
    def test_everything_stands_in_the_mapped_beer_garden(self):
        (area,) = [
            Polygon(points)
            for tags, points, _ in CENTRE
            if tags.get("amenity") == "biergarten"
            and Polygon(points).distance(Polygon.from_bounds(60, 700, 95, 720)) == 0
        ]
        for name, point in feet(KEY):
            # Troughs and tubs mark the front edge itself.
            room = 1.0 if name == "ground" else 0.0
            self.assertLessEqual(area.distance(point), room, name)

    def test_the_mugs_go_up_while_the_child_is_in_the_air(self):
        coat = track(town_scenes.homecoming, COATS[0][0], None, np.mean)
        aloft = coat < coat.max() - 0.8 * np.ptp(coat)
        rest = coat > coat.max() - 0.1 * np.ptp(coat)
        foam = track(garden.regulars, garden.FOAM, None)
        self.assertGreater(foam[rest].min() - foam[aloft].max(), 1.5)
        # The boy under the parasol leaves the ground only for the balloon.
        coat = track(garden.family, COATS[0][0], (-11, -8, -6, 3), np.mean)
        self.assertGreater(np.ptp(coat[aloft]), 0.5)
        self.assertLess(np.ptp(coat[rest]), 0.1)

    def test_nobody_walks_through_the_tables(self):
        walks = json.loads((ROOT / "src/data/walks.json").read_text())
        walkers = read_poses(ROOT / "public/map/walkers.bin")[:, :2]
        walkers = walkers / walks["positionScale"]
        for name in CELLS[KEY]:
            x, y = solid(KEY, name)
            near = walkers[
                (walkers[:, 0] > x.min() - 1.5)
                & (walkers[:, 0] < x.max() + 1.5)
                & (walkers[:, 1] > y.min())
                & (walkers[:, 1] < y.max() + 6.2)
            ]
            self.assertEqual(len(near), 0, name)

    def test_the_guests_leave_the_reunion_in_the_open(self):
        left, top, right, bottom = VIEWS[KEY]["bounds"]
        for name in CELLS[KEY]:
            x, y = solid(KEY, name)
            over = (x > left + 1) & (x < right - 1) & (y > top + 1) & (y < bottom - 1)
            self.assertFalse(over.any(), name)


if __name__ == "__main__":
    unittest.main()
