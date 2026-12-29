"""Pedestrian placement and occlusion at footpath discontinuities."""

import itertools
import json
import unittest

import numpy as np
from PIL import Image
from pose_stream import read_poses
from shapely import Point, Polygon
from sources import ROOT
from traffic import visible_pixels
from walkers import STEP, building_clearance, person, walking_routes


class WalkingTests(unittest.TestCase):
    def test_walk_ends_before_side_road_intrudes_on_pavement(self):
        main = {"osm_id": 1, "highway": "secondary", "sidewalk": "right"}
        side_road = {"highway": "residential"}
        features = [
            (main, [(0, 0), (100, 0)], "outer"),
            (side_road, [(60, 0), (60, -35)], "outer"),
        ]
        definition = {"id": "test", "way": 1, "side": "right"}
        _, walk = next(walking_routes(features, [definition]))
        for x, y in walk.coords:
            self.assertLess(x, 60 - 5.3 / 2)
            self.assertLess(y, -7.5 / 2)
            self.assertGreater(y, -7.5 / 2 - 1.85)
        self.assertGreater(walk.length, 45)

    def test_path_stops_before_gate_and_respects_access(self):
        tags = {"osm_id": 2, "highway": "footway", "walk_stops": [[1, 200]]}
        points = [(0, 0), (25, 0), (100, 0)]
        route = {"id": "path", "way": 2, "side": "path", "reverse": True}

        def walk(tags):
            return next(walking_routes([(tags, points, "outer")], [route]))[1]

        section = walk(tags)
        self.assertGreater(section.coords[0][0], section.coords[-1][0])
        self.assertGreater(section.coords[-1][0], 25)
        for override in [
            {"foot": "no"},
            {"access": "private"},
            {"footway": "crossing"},
        ]:
            with self.assertRaises(ValueError):
                walk({**tags, **override})

    def test_path_clears_the_eaves_of_an_intruding_building(self):
        # A surveyed roof extends across the right-hand pavement. The second
        # ring leaves a courtyard, which must stay open in the footprint.
        outline = np.array([(35, -12, 6), (55, -12, 6), (55, -3, 6), (35, -3, 6)])
        hole = np.array([(40, -10, 6), (50, -10, 6), (50, -6, 6), (40, -6, 6)])
        roof = (42, [(2, [outline, hole])], 0, 6)
        clearance = building_clearance([roof])
        self.assertFalse(clearance.contains(Point(45, -8)))
        features = [
            (
                {"highway": "secondary", "sidewalk": "right", "osm_id": 1},
                [(0, 0), (100, 0)],
                "outer",
            )
        ]
        route = {"id": "pavement", "way": 1, "side": "right"}
        _, walk = next(walking_routes(features, [route], clearance))
        self.assertGreater(walk.length, 35)
        self.assertGreater(walk.bounds[0], 55.4)
        self.assertGreater(walk.distance(Polygon(outline[:, :2])), 0.4)

    def test_return_walk_keeps_the_same_footprints_and_faces_the_other_way(self):
        manifest = json.loads((ROOT / "src/data/walks.json").read_text())
        data = read_poses(ROOT / "public/map/walkers.bin", "<u2")
        with Image.open(ROOT / "public/map/walkers.webp") as book:
            sheet = np.asarray(book.convert("RGBA"))
        width, height = manifest["frame"]["width"], manifest["frame"]["height"]
        frames = (
            sheet.reshape(-1, height, manifest["columns"], width, 4)
            .transpose(0, 2, 1, 3, 4)
            .reshape(-1, height, width, 4)
        )
        first = manifest["firstCut"]
        cuts = np.asarray(manifest["cuts"])
        models = np.fromfile(ROOT / "public/map/walker-models.bin", "<i2")
        self.assertEqual(len(models), first)
        self.assertTrue(np.all(cuts < first))
        self.assertLess(data[:, 2].max(), first + len(cuts))
        # A mask hides actual pixels of a stride, including part of its shadow.
        original = frames[cuts]
        mask = frames[first : first + len(cuts), :, :, 3]
        self.assertTrue(np.all((mask == 0) | (mask == 255)))
        hidden = original[mask == 255, 3]
        self.assertTrue(np.all(hidden > 0))
        self.assertTrue(np.any(hidden < 255))
        self.assertTrue(np.any(hidden == 255))
        frames = np.concatenate(
            [frames[:first], np.where(mask[:, :, :, None], 0, original)]
        )
        body_pixels = np.count_nonzero(frames[:, :, :, 3] == 255, axis=(1, 2))
        for route in manifest["routes"]:
            length = route["length"]
            a, b = route["offset"], route["returnOffset"]
            outward = data[a : a + length]
            returning = data[b : b + length][::-1]
            np.testing.assert_array_equal(outward[:, :2], returning[:, :2])
            start = route["startPose"]
            front, back = frames[outward[start, 2]], frames[returning[start, 2]]
            self.assertFalse(np.array_equal(front, back))
            self.assertGreater(np.count_nonzero(front[:, :, 3] == 255), 60)
            self.assertGreater(np.count_nonzero(back[:, :, 3] == 255), 60)
            # Include both turnarounds in the longest hidden stretch. Shadow
            # pixels alone cannot make a person recognizable on the map.
            trip = body_pixels[np.r_[outward[:, 2], returning[::-1, 2]]]
            self.assertGreater(np.mean(trip >= 30), 0.35, route["id"])
            hidden_runs = (
                sum(1 for _ in run)
                for hidden, run in itertools.groupby(np.tile(trip == 0, 2))
                if hidden
            )
            self.assertLess(max(hidden_runs, default=0) * STEP, 40, route["id"])

    def test_head_remains_visible_above_a_low_wall_as_the_stride_changes(self):
        for heading in (0, 4, 8, 12):
            for phase in (0, 2, 6):
                pixels, height = person(0, heading, phase)
                mask = visible_pixels(height, 10, 11.5)
                body_rows = np.nonzero(pixels > 1)[0]
                head_rows = np.nonzero(mask)[0]
                self.assertGreater(len(head_rows), 4)
                self.assertLess(max(head_rows), max(body_rows) - 5)
                self.assertEqual(min(head_rows), min(body_rows))


if __name__ == "__main__":
    unittest.main()
