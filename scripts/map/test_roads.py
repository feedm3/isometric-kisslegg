"""Cross-section and access checks for routes that otherwise look alike."""

import json
import unittest
from pathlib import Path

import numpy as np
from roads import main_road_ref, surfaces
from traffic import street_graph


class RoadTests(unittest.TestCase):
    def test_pavement_side_follows_the_way_and_separate_side_is_not_duplicated(self):
        road = {
            "highway": "secondary",
            "sidewalk:left": "separate",
            "sidewalk:right": "yes",
        }
        eastbound = [[0, 0], [20, 0]]
        for points, sign in [(eastbound, -1), (eastbound[::-1], 1)]:
            pavements = [
                p for layer, p in surfaces(road, points) if layer == "sidewalk"
            ]
            self.assertEqual(len(pavements), 1)
            self.assertTrue(np.all(pavements[0][:, 1] * sign > 3.75))

    def test_classified_centre_lines_follow_both_named_streets_and_skip_their_branches(
        self,
    ):
        path = Path(__file__).resolve().parents[2] / "data/osm/centre.json"
        ways = json.loads(path.read_text())
        for name, ref in [("Emmelhofer Straße", "K 7902"), ("Schloßstraße", "L 265")]:
            through = 0
            branches = 0
            for tags, points, _ in ways:
                if tags.get("name") != name or "highway" not in tags:
                    continue
                actual = main_road_ref(tags, points)
                has_mark = any(layer == "mark" for layer, _ in surfaces(tags, points))
                if tags.get("ref") == ref:
                    self.assertEqual(actual, ref)
                    self.assertTrue(has_mark)
                    through += 1
                else:
                    self.assertIsNone(actual)
                    self.assertFalse(has_mark)
                    branches += 1
            self.assertGreater(through, 1)
            self.assertGreater(branches, 0)

    def test_one_way_and_single_lane_roads_keep_their_carriageway_clear(self):
        path = Path(__file__).resolve().parents[2] / "data/osm/centre.json"
        tags, points, _ = next(
            row
            for row in json.loads(path.read_text())
            if row[0].get("name") == "Schloßstraße" and row[0].get("ref") == "L 265"
        )
        for forbidden in (
            {"oneway": "yes"},
            {"oneway": "-1"},
            {"lanes": "1"},
            {"junction": "roundabout"},
            {"highway": "residential"},
        ):
            self.assertFalse(
                any(
                    layer == "mark"
                    for layer, _ in surfaces({**tags, **forbidden}, points)
                )
            )
        # Retaining the same reference on a parallel, unsurveyed carriageway
        # must not let it inherit the official classification.
        self.assertIsNone(main_road_ref(tags, np.asarray(points) + [95, 0]))

    def test_through_route_ignores_same_named_side_road_and_motorcar_restriction(self):
        base = {"name": "Herrenstraße", "highway": "secondary", "ref": "L 265"}
        features = [
            (base, [[0, 0], [1, 0]], "outer"),
            (
                {"name": "Herrenstraße", "highway": "residential"},
                [[1, 0], [2, 1]],
                "outer",
            ),
            ({**base, "motorcar": "no", "access": "yes"}, [[1, 0], [2, 0]], "outer"),
        ]
        self.assertEqual(street_graph(features), {(0, 0): [(1, 0)], (1, 0): [(0, 0)]})
