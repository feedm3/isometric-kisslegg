"""Cross-section and access checks for routes that otherwise look alike."""

import unittest

import numpy as np
from roads import surfaces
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

    def test_county_road_dashes_stop_on_one_way_or_explicitly_unmarked_sections(self):
        tags = {
            "name": "Fürst-Maximilian-Straße",
            "highway": "tertiary",
            "ref": "K 8043",
        }
        for overrides, visible in [
            ({}, True),
            ({"lane_markings": "no"}, False),
            ({"oneway": "yes"}, False),
            ({"junction": "roundabout"}, False),
            ({"name": "Seitengasse"}, False),
        ]:
            materials = [
                k for k, _ in surfaces({**tags, **overrides}, [[0, 0], [60, 0]])
            ]
            self.assertEqual("mark" in materials, visible)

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
