"""Verify the shipped camera and actor assets against each other and the atlas."""

import gzip
import json
import unittest

import numpy as np
from glider_models import fleet
from shapely.geometry import Point, Polygon
from sources import ROOT
from world_time import WORLD_LOOP_SECONDS


class GliderDeliveryTests(unittest.TestCase):
    def test_published_meshes_match_aircraft_dimensions_and_touch_the_ground(self):
        pack = json.loads(
            gzip.decompress((ROOT / "public/map/gliders/flight.bin").read_bytes())
        )
        dimensions = {
            "ASK 13": (8.18, 16, 1.45),
            "DG 300": (6.80, 15, 1.39),
            "Twin Astir II Acro": (8.18, 17.50, 1.55),
        }
        for model in pack["models"]:
            with self.subTest(model=model["name"]):
                vertices = np.array(model["vertices"])
                np.testing.assert_allclose(
                    np.ptp(vertices, axis=0), dimensions[model["name"]], atol=0.002
                )
                np.testing.assert_allclose(
                    vertices[vertices[:, 2] == 0, 0], [0.12, 0.12], atol=0.001
                )
                if model["name"] == "DG 300":
                    # The widest body section and the canopy are all ahead of
                    # the wing, which would otherwise dominate the width.
                    forward_fuselage = vertices[vertices[:, 0] > 0.5, 1:]
                    np.testing.assert_allclose(
                        np.ptp(forward_fuselage, axis=0), (0.63, 0.81), atol=0.003
                    )
        self.assertEqual(pack["models"], json.loads(json.dumps(fleet())))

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
        indices = np.array(
            [-model["launch"] / step for model in manifest["fleet"]], int
        )
        positions = track[indices]
        previous = track[indices - 1]
        self.assertTrue(np.all(positions[0] == previous[0]))
        self.assertTrue(np.all(poses[0, [0, 2, 3]] == poses[-1, [0, 2, 3]]))
        self.assertAlmostEqual((poses[0, 1] - poses[-1, 1] + 180) % 360 - 180, 0)
        advance = np.linalg.norm(positions[1:] - previous[1:], axis=1)
        self.assertTrue(np.all((advance > 0.1) & (advance < 60)))
