"""Survey, clearance and painted-size checks for the trail parties."""

import json
import unittest

import numpy as np
from hikers import APPROACH, BASE, CIRCUIT, DETAIL, WALKS, Trail, hiker, ways
from pose_stream import read_poses
from shapely import LineString
from sources import ROOT


class HikingTests(unittest.TestCase):
    def test_connected_loop_from_recreation_area_returns_to_fork(self):
        points = []
        for way in APPROACH + CIRCUIT:
            coords = ways()[abs(way)][1][:: 1 if way > 0 else -1]
            if points:
                self.assertEqual(points[-1], coords[0])
            points.extend(coords)
            if way == APPROACH[-1]:
                fork = points[-1]
                access = LineString(points).length
        self.assertEqual(points[-1], fork)
        self.assertAlmostEqual(LineString(points).length + access, 3900, delta=50)
        self.assertEqual(
            sum(ways()[abs(i)][0].get("bridge") == "boardwalk" for i in CIRCUIT), 5
        )

    def test_adult_in_hat_and_schoolchild_against_peat_worker(self):
        for density in (BASE, DETAIL):
            for outfit, reference in ((0, 6.2), (1, 4.2)):
                pixels, _ = hiker(outfit, 15, -1, density)
                ys = np.where(pixels > 1)[0]
                self.assertAlmostEqual(
                    (np.ptp(ys) + 1) / density, reference, delta=0.45
                )

    def test_published_parties_follow_the_path_and_stay_apart(self):
        loops = json.loads((ROOT / "src/data/hikers.json").read_text())
        for name, groups in WALKS.items():
            m = loops[name]
            poses = read_poses(ROOT / "public/map" / name / "actors.bin")
            for way, start, end, _, _, outfits in groups:
                trail = Trail(way)
                route = LineString(
                    [
                        trail.screen(d)[:2]
                        for d in np.arange(
                            min(start, end) - 2, max(start, end) + 2, 0.1
                        )
                    ]
                )
                previous = None
                for j in range(len(outfits)):
                    entry = next(
                        r for r in m["routes"] if r["id"] == f"{name}-{way}-{j}"
                    )
                    k = entry["offset"]
                    points = poses[k : k + entry["length"], :2] / m["positionScale"]
                    path = LineString(points)
                    self.assertTrue(route.buffer(0.25).covers(path), entry["id"])
                    self.assertGreater(path.length, abs(end - start) * 4)
                    self.assertLess(
                        np.linalg.norm(
                            points - np.roll(points, 1, axis=0), axis=1
                        ).max(),
                        0.9,
                    )
                    if previous is not None:
                        self.assertGreater(
                            np.linalg.norm(points - previous, axis=1).min(), 2.4
                        )
                    previous = points
