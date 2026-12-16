import json
import unittest

import numpy as np
from rail_crossings import (
    WITNESS,
    barrier_windows,
    crossing_windows,
    crossing_witness,
    rail_reservations,
    validate_authored_crossings,
)
from world_time import WORLD_LOOP_SECONDS


class RailCrossingTests(unittest.TestCase):
    def test_baker_matches_the_gate_windows_checked_by_runtime_playback(self):
        witness = json.loads(WITNESS.read_text())
        self.assertEqual(crossing_witness(witness["fps"]), witness)

    def test_schlossstrasse_blocks_both_tracks_for_each_passing_train(self):
        windows = {record["osm"]: closed for record, closed in barrier_windows(8)}
        # The shuttle passes one track and the ICE the other. The full
        # crossing is blocked during each passage, including both approaches.
        for osm in (322788565, 2287200665):
            self.assertTrue(windows[osm][168 * 8])
            self.assertTrue(windows[osm][702 * 8])
            self.assertFalse(windows[osm][190 * 8])

    def test_wangen_services_close_public_crossings_in_both_directions(self):
        fps = 8
        windows = {record["osm"]: closed for record, closed in crossing_windows(fps)}
        gates = windows[255328110]
        # Both headings of both formations reach this surveyed road within the world period.
        for at in (172, 204, 531, 562):
            self.assertTrue(gates[at * fps])
        for at in (0, 130, 180, 400, 610, 719):
            self.assertFalse(gates[at * fps])
        # This surveyed crossing is beyond the turnback used by this timetable.
        self.assertFalse(windows[333217515].any())

    def test_road_reservations_use_the_survey_position_only_while_closed(self):
        points, radius = next(rail_reservations(8))
        self.assertEqual(len(points), WORLD_LOOP_SECONDS * 8)
        self.assertGreater(radius, 3)
        np.testing.assert_array_equal(points[172 * 8], [-821.09, -4008.84])
        self.assertTrue(np.isnan(points[130 * 8]).all())

    def test_authored_cars_are_rejected_at_a_closed_crossing(self):
        fps = 8
        points = np.full((1, WORLD_LOOP_SECONDS * fps, 2), np.nan)
        points[0, 130 * fps] = [-821.09, -4008.84]
        radius = np.array([2.7])
        validate_authored_crossings("guest trip", points, radius, fps)
        points[0, 172 * fps] = [-821.09, -4008.84]
        with self.assertRaisesRegex(ValueError, "guest trip vehicle 1.*255328110.*172.000"):
            validate_authored_crossings("guest trip", points, radius, fps)
