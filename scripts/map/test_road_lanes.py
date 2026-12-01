"""Access, direction, sample spacing and coverage for the rural vehicle bake."""

import gzip
import json
import unittest
from unittest.mock import patch

import numpy as np
from road_lanes import (
    STEP,
    continuous_roads,
    permission,
    protect_junctions,
    right_hand_samples,
    road_lanes,
    settlements,
)
from roads import official_corridors
from shapely import LineString, Polygon, box
from sources import ROOT


class RoadLaneTests(unittest.TestCase):
    def test_merge_keeps_oneway_direction_and_breaks_at_restricted_segments(self):
        tags = {"name": "Dorfweg", "highway": "residential", "oneway": "-1"}
        features = [
            [tags, [[(30, 0), (60, 0)]]],
            [tags, [[(0, 0), (30, 0)]]],
            [{**tags, "access": "private"}, [[(60, 0), (110, 0)]]],
            [tags, [[(110, 0), (150, 0)]]],
        ]
        lines = [
            list(line.coords)
            for key, line, _ in continuous_roads(
                features, box(-10, -10, 200, 30), Polygon()
            )
        ]
        self.assertIn([(60, 0), (30, 0), (0, 0)], lines)
        self.assertIn([(150, 0), (110, 0)], lines)

    def test_official_corridor_carries_names_through_village_and_respects_hgv_change(
        self,
    ):
        tags = {"highway": "secondary", "ref": "L 265"}
        features = [
            [tags, [[(0, 0), (50, 0)]]],
            [{**tags, "name": "Hauptstraße"}, [[(50, 0), (100, 0)]]],
            [{**tags, "name": "Marktstraße"}, [[(150, 0), (100, 0)]]],
            [{**tags, "hgv": "no"}, [[(150, 0), (200, 0)]]],
        ]
        with patch("road_lanes.main_road_ref", return_value="L 265"):
            merged = list(continuous_roads(features, box(-5, -5, 205, 5), Polygon()))
        self.assertEqual(len(merged), 2)
        _key, road, labels = next(part for part in merged if part[0][-1])
        self.assertEqual(road.length, 150)
        if road.coords[0][0] != 0:
            labels.reverse()
        self.assertEqual(labels, ["L 265", "Hauptstraße", "Marktstraße"])
        self.assertEqual(next(p[1].length for p in merged if not p[0][-1]), 50)

    def test_width_change_continues_to_node_but_crossing_on_same_reference_yields(self):
        x = np.arange(0, 80, 0.8)
        main = np.column_stack([x, np.zeros_like(x)])
        onward = main + [80, 0.4]
        cross = np.column_stack([np.full_like(x, 35), x - 40])
        labels = np.full(len(x), "Riedstraße")
        lanes = list(
            protect_junctions(
                [
                    ("L 265", "A", 0, "truck", main, labels),
                    ("L 265", "B", 1, "car", onward, labels),
                    ("L 265", "C", 2, "car", cross, labels),
                ]
            )
        )
        paths = [LineString(xy) for _, _, _, xy in lanes]
        self.assertEqual(len(paths), 4)
        self.assertLess(paths[0].distance(paths[1]), 1)
        self.assertGreater(paths[0].distance(paths[2]), 8.5)
        self.assertGreater(paths[0].distance(paths[3]), 8.5)

    def test_directional_right_lane_remains_on_correct_side_through_bend(self):
        road = LineString([(0, 0), (80, 0), (80, 100)])
        (forward,) = right_hand_samples(road, 1.5)
        (backward,) = right_hand_samples(road.reverse(), 1.5)
        np.testing.assert_allclose(forward[0], [0, -1.5])
        np.testing.assert_allclose(backward[0], [78.5, 100])
        self.assertGreater(forward[-1][0], 80)
        self.assertGreater(backward[-1][1], 0)
        np.testing.assert_allclose(
            np.linalg.norm(np.diff(forward, axis=0), axis=1), STEP, atol=0.04
        )

    def test_lower_priority_traffic_ends_before_a_crossing_in_the_baked_lanes(self):
        x = np.arange(-60, 61, 0.8)
        main = np.column_stack([x, np.zeros_like(x)])
        side = np.column_stack([np.zeros_like(x), x])
        lanes = list(
            protect_junctions(
                [
                    ("", "Nebenstraße", 1, "car", side, np.full(len(x), "Nebenstraße")),
                    (
                        "L 265",
                        "Hauptstraße",
                        0,
                        "truck",
                        main,
                        np.full(len(x), "Hauptstraße"),
                    ),
                    (
                        "L 265",
                        "Hauptstraße",
                        0,
                        "car",
                        main[::-1] + [0, 3.2],
                        np.full(len(x), "Hauptstraße"),
                    ),
                ]
            )
        )
        through = [LineString(xy) for _, ref, _, xy in lanes if ref]
        approaches = [LineString(xy) for _, ref, _, xy in lanes if not ref]
        self.assertEqual(len(through), 2)
        self.assertEqual(len(approaches), 2)
        for link in approaches:
            for priority in through:
                self.assertGreater(link.distance(priority), 8.5)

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

    def test_region_extract_reaches_official_roads_settlements_and_station(self):
        with gzip.open(ROOT / "data/osm/region.json.gz", "rt") as source:
            routes = list(road_lanes(json.load(source)))
        bounds, refs = official_corridors()
        self.assertEqual({ref for _, ref, _, _ in routes if ref}, set(refs))
        local = [LineString(xy) for _, ref, _, xy in routes if ref is None]
        for name, centre in settlements(bounds).items():
            self.assertLess(min(line.distance(centre) for line in local), 300, name)
        industrial = {
            name
            for labels, _, kind, _ in routes
            if kind == "truck"
            for name in set(labels)
        }
        self.assertIn("Emmelhofer Straße", industrial)
        self.assertIn("Stolzenseeweg", industrial)
