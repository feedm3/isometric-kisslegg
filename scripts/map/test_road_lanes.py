"""Lane geometry and access restrictions for local and regional trips."""

import unittest

import numpy as np
from road_lanes import permission
from roads import right_hand_samples
from shapely import LineString, distance, points

STEP = 0.8


class RoadLaneTests(unittest.TestCase):
    def test_directional_right_lane_remains_on_correct_side_through_bend(self):
        road = LineString([(0, 0), (80, 0), (80, 100)])
        (forward,) = right_hand_samples(road, 1.5, STEP)
        (backward,) = right_hand_samples(road.reverse(), 1.5, STEP)
        np.testing.assert_allclose(forward[0], [0, -1.5])
        np.testing.assert_allclose(backward[0], [78.5, 100])
        self.assertGreater(forward[-1][0], 80)
        self.assertGreater(backward[-1][1], 0)
        for lane, side in [(forward, -1), (backward, 1)]:
            # Stay parallel on both straights. Spread the 90-degree turn across
            # multiple poses even in the tighter, inside lane.
            np.testing.assert_allclose(lane[lane[:, 0] < 75, 1], side * 1.5)
            np.testing.assert_allclose(lane[lane[:, 1] > 5, 0], 80 - side * 1.5)
            delta = np.diff(lane, axis=0)
            np.testing.assert_allclose(np.linalg.norm(delta, axis=1), STEP, atol=0.04)
            heading = np.unwrap(np.arctan2(delta[:, 1], delta[:, 0]))
            self.assertLess(np.degrees(np.abs(np.diff(heading))).max(), 35)

    def test_argenstrasse_hairpin_keeps_car_body_inside_the_carriageway(self):
        # The two surveyed K 8025 edges turn 154 degrees at the shared node.
        road = LineString([(1371.8, -7161.9), (1382.4, -7129.5), (1358.3, -7154.2)])
        (lane,) = right_hand_samples(road, 1.75, STEP)
        clearance = 3.5 - distance(points(lane), road)
        self.assertGreaterEqual(clearance.min(), 0.9)  # half the car body width
        delta = np.diff(lane, axis=0)
        heading = np.unwrap(np.arctan2(delta[:, 1], delta[:, 0]))
        self.assertLess(np.degrees(np.abs(np.diff(heading))).max(), 35)

    def test_mapped_limits_are_specific_to_vehicle_and_direction(self):
        for tags in [
            {"bridge": "viaduct"},
            {"tunnel": "yes"},
            {"access:conditional": "no @ (winter)"},
            {"motor_vehicle": "agricultural"},
        ]:
            for reverse in [False, True]:
                self.assertFalse(permission(tags, reverse))
        tags = {"motorcar": "yes", "hgv:backward": "no"}
        self.assertTrue(permission(tags, True))
        self.assertFalse(permission(tags, True, truck=True))
        self.assertTrue(permission(tags, False, truck=True))
        self.assertFalse(permission({"maxweight": "3.5"}, False, truck=True))
        self.assertFalse(
            permission({"hgv:conditional": "no @ (22:00-06:00)"}, False, truck=True)
        )
        self.assertTrue(
            permission({"access": "private", "motor_vehicle": "yes"}, False)
        )
