"""Survey, clearance and painted-size checks for the trail parties."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np
from hikers import APPROACH, BASE, CIRCUIT, DETAIL, WALKS, Trail, hiker, ways
from pose_stream import read_poses
from region_sources import filepath
from shapely import LineString
from sources import CACHE, ROOT

# The projected trail needs the LGL terrain and the baked town surface, which a
# fresh checkout does not carry. Record each surveyed centre line once with
# `python scripts/map/test_hikers.py record` so the published poses are checked
# everywhere, and compare the record with the survey wherever that is present.
RECORD = Path(__file__).parent / "fixtures/hiker-trails.json"
SURVEY = (
    filepath("terrain", 563, 5292),
    filepath("terrain", 565, 5292),
    CACHE / "town-height.npy",
)


def surveyed_trails():
    trails = {}
    for name, groups in WALKS.items():
        for way, start, end, *_ in groups:
            trail = Trail(way)
            trails[f"{name}-{way}"] = LineString(
                [
                    trail.screen(d)[:2]
                    for d in np.arange(min(start, end) - 2, max(start, end) + 2, 0.1)
                ]
            )
    return trails


def record():
    lines = {
        key: [[round(x, 3), round(y, 3)] for x, y in line.simplify(0.005).coords]
        for key, line in surveyed_trails().items()
    }
    RECORD.write_text(json.dumps(lines, separators=(",", ":")) + "\n")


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
        recorded = json.loads(RECORD.read_text())
        self.assertEqual(
            set(recorded),
            {
                f"{name}-{group[0]}"
                for name, groups in WALKS.items()
                for group in groups
            },
        )
        for name, groups in WALKS.items():
            m = loops[name]
            poses = read_poses(ROOT / "public/map" / name / "actors.bin")
            for way, start, end, _, _, outfits in groups:
                route = LineString(recorded[f"{name}-{way}"])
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

    @unittest.skipUnless(
        all(path.exists() for path in SURVEY),
        "needs the LGL terrain and town surface in .cache/sources",
    )
    def test_recorded_trails_match_the_survey(self):
        recorded = json.loads(RECORD.read_text())
        for key, line in surveyed_trails().items():
            self.assertLess(
                line.hausdorff_distance(LineString(recorded[key])), 0.02, key
            )


if __name__ == "__main__":
    if sys.argv[1:] == ["record"]:
        record()
    else:
        unittest.main()
