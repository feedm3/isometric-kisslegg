"""Measure the contact poses in the shipped artwork, in close-up samples."""

import json
import unittest

import numpy as np
from shapely import LineString, Point, Polygon
from sources import OSM
from test_encounter_art import frames, painted
from town_scenes import PARK, PITCH, STATION


def trajectories(key, *colours):
    paths = []
    for frame in frames(key):
        paths.append(
            [
                np.argwhere(painted(frame, rgb)).mean(axis=0)[::-1]
                for rgb in colours
            ]
        )
    return np.array(paths).transpose(1, 2, 0)


class TownScenes(unittest.TestCase):
    def test_sites_keep_their_land_use_and_pedestrian_access(self):
        survey = json.loads(OSM.read_bytes())
        # The keeper stands just inside the goal line, the flea market needs room.
        for site, kind, room in [(PITCH, "pitch", 0.2), (PARK, "park", 6)]:
            areas = [
                Polygon(r)
                for tags, r, _ in survey
                if tags.get("leisure") == kind and r[0] == r[-1]
            ]
            self.assertTrue(any(area.contains(Point(site).buffer(room)) for area in areas))
        paths = [
            LineString(r)
            for tags, r, _ in survey
            if tags.get("highway") == "footway" and tags.get("surface") == "asphalt"
        ]
        self.assertLess(min(path.distance(Point(STATION)) for path in paths), 0.5)
        for tags, r, _ in survey:
            if tags.get("amenity") == "biergarten" or tags.get("railway") == "platform":
                self.assertGreater(Polygon(r).distance(Point(STATION)), 1.2)

    def test_child_and_heart_rise_together_while_the_suitcase_stays_put(self):
        balloon, coat, case = trajectories(
            "endlich-da", (219, 49, 79), (217, 96, 77), (21, 133, 150)
        )
        self.assertLess(np.ptp(case, axis=1).max(), 1)
        self.assertGreater(np.ptp(coat[1]), 42)
        self.assertGreater(np.ptp(balloon[1]), 57)
        self.assertLessEqual(abs(coat[1].argmin() - balloon[1].argmin()), 1)
        self.assertLess(np.linalg.norm(coat[:, 0] - coat[:, -1]), 1)

    def test_engine_makes_one_complete_circuit_around_the_bear(self):
        engine, bear = trajectories("baerenexpress", (200, 47, 41), (190, 128, 66))
        x, y = engine - bear
        angles = np.unwrap(np.arctan2(y, x))
        self.assertGreater(angles[-1] - angles[0], 6)
        self.assertLess(np.max(np.abs(np.diff(angles))), 0.75)
        self.assertGreater(np.ptp(x), 94)
        self.assertGreater(np.ptp(y), 45)

    def test_keeper_catches_at_full_stretch_then_returns_the_ball(self):
        ball, gloves = trajectories("glanzparade", (255, 253, 249), (252, 234, 89))
        gap = np.linalg.norm(ball - gloves, axis=0)
        self.assertGreater(np.ptp(ball[0]), 200)
        self.assertLessEqual(gap[ball[1].argmin()], 3)
        self.assertGreaterEqual((gap < 4).sum(), 9)
        self.assertGreater(gap[-1], 150)
        self.assertLess(np.linalg.norm(ball[:, 0] - ball[:, -1]), 1)
