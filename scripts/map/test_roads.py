"""Cross-section and access checks for routes that otherwise look alike."""

import gzip
import json
import unittest
from pathlib import Path

import numpy as np
from bridges import Deck
from roads import main_road_ref, surfaces, trail_material
from shapely import Point, Polygon
from traffic import street_graph


class RoadTests(unittest.TestCase):
    def test_timber_decks_keep_visible_joints_and_unpaved_bridges_have_no_ruts(self):
        axis = [(0, 0), (10, 0)]
        for attrs in [{"bridge": "boardwalk"}, {"bridge": "yes", "surface": "wood"}]:
            deck = Deck({"highway": "path", **attrs}, axis, lambda x, y: 0)
            colors = {
                face[0, 2]: np.array(list(bytes.fromhex(tone[1:])), dtype=int)
                for tone, face in deck.faces()
                if np.all(face[:, 2] == face[0, 2])
            }
            self.assertTrue(np.all(colors[0.015] - colors[0.025] >= 15))

        track = {"highway": "track", "tracktype": "grade4", "bridge": "yes"}
        self.assertEqual([k for k, _ in surfaces(track, axis)], ["curb", "path"])

    def test_shared_trails_keep_their_material_across_the_town_seam(self):
        directory = Path(__file__).resolve().parents[2] / "data/osm"
        with gzip.open(directory / "region.json.gz") as source:
            trails = {
                (tags["highway"], tuple(map(tuple, rings[0]))): tags
                for tags, rings in json.load(source)
                if tags.get("highway") in {"track", "path", "footway", "cycleway"}
            }
        graded = 0
        for tags, points, _ in json.loads((directory / "centre.json").read_text()):
            other = trails.get((tags.get("highway"), tuple(map(tuple, points))))
            if other:
                self.assertEqual(trail_material(tags), trail_material(other), other)
                graded += "tracktype" in other
        self.assertGreater(graded, 40)

    def test_worn_tracks_keep_a_grass_strip_through_bends(self):
        axis = [(0, 0), (12, 0), (12, 20)]
        for points in (axis, axis[::-1]):
            bands = list(surfaces({"highway": "track", "tracktype": "grade4"}, points))
            wheels = [Polygon(ring) for kind, ring in bands if kind == "track-wheel"]
            self.assertEqual(len(wheels), 2)
            self.assertTrue(wheels[0].disjoint(wheels[1]))
            for point in [(5, 0.75), (5, -0.75), (11.25, 16), (12.75, 16)]:
                self.assertTrue(any(p.contains(Point(point)) for p in wheels))
            self.assertTrue(all(p.distance(Point(12, 0)) > 0.4 for p in wheels))

    def test_use_explicit_finish_and_keep_sidewalks_and_walks_distinct(self):
        line = [(0, 0), (40, 0)]
        for tags, want in [
            (
                {"highway": "track", "surface": "asphalt", "tracktype": "grade3"},
                "sealed",
            ),
            ({"highway": "track", "tracktype": "grade2"}, "gravel"),
            (
                {"highway": "track", "surface": "mixed", "tracktype": "grade2"},
                "gravel",
            ),
            ({"highway": "track", "surface": "concrete:lanes"}, "sealed"),
            ({"highway": "path", "surface": "sand", "tracktype": "grade5"}, "path"),
            ({"highway": "path", "surface": "ground"}, "earth"),
            (
                {"highway": "footway", "footway": "sidewalk", "surface": "asphalt"},
                "sidewalk",
            ),
            ({"highway": "track"}, "path"),
        ]:
            layers = [k for k, _ in surfaces(tags, line)]
            self.assertIn(want, layers)
            self.assertNotIn("track-wheel", layers)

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
