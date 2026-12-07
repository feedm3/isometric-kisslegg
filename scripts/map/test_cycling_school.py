import itertools
import json
import unittest

import numpy as np
from cycling_school import SAMPLES_PER_SECOND, SIGNAL_PERIOD, green, ride, riding_distances
from school_course import (
    FRONT_CLEARANCE,
    PLAN,
    STOP_LINES,
    itinerary,
    stop_visits,
    world,
)
from shapely import Polygon
from sources import ROOT
from world_time import WORLD_LOOP_SECONDS


class CyclingSchoolTest(unittest.TestCase):
    def test_bicycles_fit_between_the_surveyed_kerbs_and_islands(self):
        outer, *lawns = PLAN["pavement"]
        track = Polygon(world(outer), [world(island) for island in lawns])
        self.assertTrue(track.covers(itinerary().buffer(0.25)))

    def test_each_approach_waits_behind_the_line_and_crosses_on_green(self):
        lane = itinerary()
        distance, resting = riding_distances(lane)
        seconds = np.arange(len(distance)) / SAMPLES_PER_SECOND
        self.assertEqual(len(seconds) % (SIGNAL_PERIOD * SAMPLES_PER_SECOND), 0)
        visits = stop_visits(lane)
        self.assertEqual({name for _, name in visits}, set(STOP_LINES))
        for stop, name in visits:
            at_stop = np.isclose(distance, stop, atol=1e-6, rtol=0)
            self.assertGreater(np.count_nonzero(at_stop), SAMPLES_PER_SECOND)
            self.assertTrue(np.all(resting[at_stop]))
            leaving = at_stop & ~np.roll(at_stop, -1)
            self.assertTrue(np.all(green(name, seconds[leaving])))
            self.assertFalse(np.any(green(name, seconds[at_stop & ~leaving])))
            # Check the moment the front tyre reaches the actual painted bar.
            before = (distance + 0.88 - stop - FRONT_CLEARANCE) % lane.length
            crossings = np.roll(before, 1) - before > lane.length / 2
            self.assertEqual(np.count_nonzero(crossings), 1)
            self.assertTrue(np.all(green(name, seconds[crossings])))
        self.assertFalse(np.any(green("east", seconds) & green("north", seconds)))

    def test_all_shipped_riders_keep_clearance_and_speed_at_the_world_boundary(self):
        manifest = json.loads((ROOT / "src/data/cycling-school.json").read_text())
        riders = [route for route in manifest["routes"] if route["id"].startswith("child-")]
        self.assertEqual(len(riders), 8)
        period, xy, heading, _ = ride(itinerary())
        self.assertEqual(period * 2, WORLD_LOOP_SECONDS)
        axis = 0.62 * np.column_stack((np.cos(heading), np.sin(heading)))
        centres = [xy - axis, xy, xy + axis]
        offsets = []
        for rider in riders:
            self.assertEqual(rider["period"], period)
            offset = round(rider["phase"] * len(xy))
            self.assertEqual(offset % (SIGNAL_PERIOD * SAMPLES_PER_SECOND), 0)
            offsets.append(offset)
        # Include the 359.875 → 0 seam in the actual body speed check.
        advances = np.linalg.norm(xy - np.roll(xy, 1, axis=0), axis=1)
        self.assertLess(float(advances.max()), 2.6 / SAMPLES_PER_SECOND)
        for a, b in itertools.combinations(offsets, 2):
            separation = min(
                np.min(np.linalg.norm(front - np.roll(rear, a - b, axis=0), axis=1))
                for front in centres
                for rear in centres
            )
            self.assertGreaterEqual(float(separation), 0.94)
