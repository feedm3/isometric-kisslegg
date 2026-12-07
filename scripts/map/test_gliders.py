"""Verify the shipped camera and actor assets against each other and the atlas."""

import gzip
import json
import unittest

import numpy as np
from shapely.geometry import Point, Polygon
from sources import ROOT
from world_time import WORLD_LOOP_SECONDS


class GliderDeliveryTests(unittest.TestCase):
    def test_follow_track_matches_fleet_and_fits_visible_land(self):
        manifest = json.loads((ROOT / "src/data/gliders.json").read_text())
        pack = json.loads(
            gzip.decompress((ROOT / "public/map/gliders/flight.bin").read_bytes())
        )
        self.assertEqual(
            [m["name"] for m in manifest["fleet"]], [m["name"] for m in pack["models"]]
        )
        self.assertEqual(len(manifest["track"]), len(pack["attitudes"]))
        outline = json.loads((ROOT / "src/data/footprint.json").read_text())["outline"]
        land = Polygon(outline)
        for x, y in manifest["track"]:
            self.assertTrue(land.contains(Point(x, y)), (x, y))
            self.assertTrue(
                any(
                    l <= x - 38 and t <= y - 38 and r >= x + 38 and b >= y + 38
                    for l, t, r, b in manifest["bounds"]
                ),
                (x, y),
            )

    def test_launch_slots_and_ground_pose_match_across_the_world_boundary(self):
        manifest = json.loads((ROOT / "src/data/gliders.json").read_text())
        pack = json.loads(
            gzip.decompress((ROOT / "public/map/gliders/flight.bin").read_bytes())
        )
        track = np.array(manifest["track"])
        poses = np.array(pack["attitudes"])
        step = manifest["step"]
        period = len(track) * step
        self.assertEqual(period, WORLD_LOOP_SECONDS / 3)
        self.assertEqual([model["launch"] for model in manifest["fleet"]], [0, 80, 160])
        # ASK 13 is at rest during the seam. The other models already occupy
        # separate parts of the circuit and move a normal half-second segment.
        indices = np.array([-model["launch"] / step for model in manifest["fleet"]], int)
        positions = track[indices]
        previous = track[indices - 1]
        self.assertTrue(np.all(positions[0] == previous[0]))
        self.assertTrue(np.all(poses[0, [0, 2, 3]] == poses[-1, [0, 2, 3]]))
        self.assertAlmostEqual((poses[0, 1] - poses[-1, 1] + 180) % 360 - 180, 0)
        advance = np.linalg.norm(positions[1:] - previous[1:], axis=1)
        self.assertTrue(np.all((advance > 0.1) & (advance < 60)))
