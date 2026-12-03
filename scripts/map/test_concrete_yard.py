"""Verify the shipped loading pause and the mixer's routes through the yard."""

import json
import unittest

import numpy as np
from concrete_yard import (
    CYCLE,
    OUT,
    START_DEPARTURE,
    START_LOADING,
    START_REVERSE,
    mixer_journey,
)
from PIL import Image
from pose_stream import read_poses
from raster import project
from shapely import LineString, Point
from sources import OSM


class MixerJourney(unittest.TestCase):
    def test_return_uses_the_westbound_lane_on_stolzenseeweg(self):
        road = next(
            LineString(points)
            for tags, points, *_ in json.loads(OSM.read_text())
            if tags.get("name") == "Stolzenseeweg"
            and LineString(points).distance(Point(0, 779)) < 1
        )
        poses = list(mixer_journey())
        packed = read_poses(OUT / "actors.bin")[: CYCLE * 8]
        for tick in range((CYCLE - 20) * 8, (CYCLE - 8) * 8):
            (x, y), _ = poses[tick]
            at = Point(x, y)
            center = road.interpolate(road.project(at))
            self.assertLess(1.35, y - center.y)
            self.assertLess(at.distance(road), 2.4)
            self.assertLess(x, poses[tick - 1][0][0])
            # East-west screen projection is independent of terrain elevation.
            self.assertAlmostEqual(packed[tick, 0] / 4, project(x, y, 0)[0], delta=0.13)

    def test_forward_turns_have_room_for_the_truck(self):
        xy = np.array([p for p, _ in mixer_journey()])
        for leg in (xy[: START_REVERSE * 8], xy[START_DEPARTURE * 8 :]):
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(leg, axis=0), axis=1))]
            d = np.arange(0, arc[-1], 1.0)
            points = np.column_stack([np.interp(d, arc, axis) for axis in leg.T])
            heading = np.unwrap(np.arctan2(*np.diff(points, axis=0).T[::-1]))
            self.assertLess(np.max(np.abs(np.diff(heading))), 1 / 7)

    def test_discharge_position_hides_part_of_the_waiting_mixer(self):
        track = read_poses(OUT / "actors.bin")
        np.testing.assert_array_equal(
            track[START_LOADING * 8, :2], track[(START_DEPARTURE - 1) * 8, :2]
        )
        with Image.open(OUT / "actors.rgba.webp") as sheet:

            def coverage(second):
                frame = track[second * 8, 2]
                col, row = frame % 16, frame // 16
                return np.count_nonzero(
                    np.array(
                        sheet.crop((col * 76, row * 76, (col + 1) * 76, (row + 1) * 76))
                    )[:, :, 3]
                )

            self.assertGreater(coverage(0), 150)
            self.assertGreater(coverage(START_LOADING + 4), 0)
            self.assertLess(coverage(START_LOADING + 4), coverage(START_REVERSE - 1))
