"""The dressed station forecourt: timing, scale and site."""

import json
import unittest

import numpy as np
import station_dressing as station
import town_scenes
from dressing_checks import CENTRE, feet, track
from neighbourhood_art import COATS, SKINS
from pose_stream import read_poses
from shapely import Polygon
from sources import ROOT
from test_scene_dressing import CELLS, VIEWS, solid

KEY = "endlich-da"


class Forecourt(unittest.TestCase):
    def test_everything_stands_on_the_forecourt(self):
        (area,) = [
            Polygon(points)
            for tags, points, _ in CENTRE
            if tags.get("amenity") == "biergarten"
            and Polygon(points).distance(Polygon.from_bounds(60, 700, 95, 720)) == 0
        ]
        for name, point in feet(KEY):
            self.assertTrue(area.covers(point), name)

    def test_travellers_wave_while_the_child_is_in_the_air(self):
        coat = track(town_scenes.homecoming, COATS[0][0], None, np.mean)
        aloft = coat < coat.max() - 0.8 * np.ptp(coat)
        rest = coat > coat.max() - 0.1 * np.ptp(coat)
        wave = track(station.welcome, SKINS[1][0], None)
        self.assertGreater(wave[rest].min() - wave[aloft].max(), 0.7)
        case = track(station.welcome, station.CASE, None)
        self.assertEqual(np.ptp(case), 0)

    def test_nobody_walks_through_the_greeters(self):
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
