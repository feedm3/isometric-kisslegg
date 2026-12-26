"""Geometric witnesses from cross-sections through the DOP20 entrance roofs."""

import json
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from pose_stream import read_poses
from raster import project
from schoolyard import Schoolyard
from shapely import Point, Polygon
from sources import ROOT
from sun import BACK, RISE


class PlaygroundTest(unittest.TestCase):
    def test_hopping_feet_clear_the_ground_while_their_shadow_stays_on_it(self):
        manifest = json.loads((ROOT / "src/data/schoolyard.json").read_text())
        poses = read_poses(ROOT / "public/map/schoolyard.bin", "<i2")
        detail = manifest["details"][-1]
        density = manifest["density"] * detail["scale"]
        jumpers = [r for r in manifest["routes"] if r["id"].startswith("hop-")]
        self.assertEqual(len(jumpers), 2)
        for actor in jumpers:
            group = detail["groups"][manifest["routes"].index(actor)]
            with Image.open(ROOT / "public/map" / group["art"]) as sheet:
                rows = np.split(
                    np.array(sheet), sheet.height // group["frame"]["height"]
                )
            frames = [
                frame
                for row in rows
                for frame in np.split(row, detail["columns"], axis=1)
            ]
            feet, shadows = [], []
            for index in range(actor["length"]):
                _, encoded_y, frame = poses[actor["offset"] + index]
                alpha = frames[frame - group["firstFrame"]][:, :, 3]
                y = encoded_y / manifest["positionScale"]
                feet.append(y + np.where(alpha == 255)[0].max() / density)
                shadows.append(
                    y + np.where((alpha > 0) & (alpha < 255))[0].max() / density
                )
            self.assertGreater(np.ptp(feet), 0.40)
            self.assertLess(np.ptp(feet), 0.9)
            # The near end of the shadow slides along the sun's ground
            # offset, which is less than half of the rise on screen.
            self.assertAlmostEqual(
                np.ptp(shadows), np.ptp(feet) * BACK / RISE, delta=0.05
            )


class EntranceTest(unittest.TestCase):
    def setUp(self):
        yard = Schoolyard(np.zeros((2000, 2000), np.float32))
        self.faces = []
        with patch.object(
            yard, "mesh", side_effect=lambda p, _, tint: self.faces.append((p, tint))
        ):
            yard.kindernest_entrance()

    def test_roof_continues_across_open_southern_bays_and_covers_the_annex(self):
        roofs = [Polygon(p[:, :2]) for p, _ in self.faces if p[:, 2].min() > 3.3]
        for point in [
            (348, 128),
            (352, 122),
            (354, 103),
            (354, 108),
            (355, 114),
            (356, 122),
            (355, 130),
            (353.5, 138),
        ]:
            self.assertTrue(any(roof.covers(Point(point)) for roof in roofs), point)

    def test_red_glazing_faces_the_courtyard_and_the_annex_has_closed_returns(self):
        walls = [p for p, tint in self.faces if tint in ("ae674e", "cfbe9f")]
        plan = Polygon([p[0, :2] for p in walls])
        self.assertTrue(plan.is_valid and plan.contains(Point(348, 128)))
        self.assertFalse(plan.covers(Point(348, 114)))
        for p in walls:
            self.assertTrue(any(np.allclose(p[1, :2], other[0, :2]) for other in walls))
        (red,) = [p for p, tint in self.faces if tint == "ae674e"]
        # The east face of the solid building is towards the climbing tower.
        self.assertGreater(red[:, 0].min(), 350)
        windows = [p for p, tint in self.faces if tint == "617479"]
        self.assertTrue(windows)
        for p in windows:
            self.assertGreater(p[:, 0].min(), 350)
            self.assertTrue(np.all([not plan.covers(Point(x, y)) for x, y, _ in p]))

    def test_only_slender_posts_reach_eye_level_in_the_southern_passage(self):
        walls = [p for p, _ in self.faces if p[:, 2].min() < 1.5 < p[:, 2].max()]
        # The passage can contain narrow posts along its edges, but no wall
        # or screen can close off a bay between them.
        for p in walls:
            if p[:, 0].min() > 351.25:
                self.assertLess(np.ptp(p[:, 0]), 0.30)
                self.assertLess(np.ptp(p[:, 1]), 0.30)
        posts = [p for p in walls if np.ptp(p[:, 0]) < 0.3 and np.ptp(p[:, 1]) < 0.3]
        for n, west, east in [
            (101.7, 352.1, 355.7),
            (108.2, 351.9, 356.0),
            (121.5, 353.5, 358.6),
            (124.6, 353.4, 358.4),
            (132.8, 352.4, 356.3),
        ]:
            for x in (west, east):
                self.assertTrue(
                    any(
                        abs(p[0, 0] - x) < 0.35 and abs(p[0, 1] - n) < 0.35
                        for p in posts
                    ),
                    (x, n),
                )

    def test_northern_canopy_remains_visible_beside_the_upper_floors(self):
        # The former LoD2 upper-storey projection masked these northern rays.
        # Compare with the open southern bay to allow future material changes.
        manifest = json.loads((ROOT / "src/data/schoolyard.json").read_text())
        decor = manifest["decor"]
        with Image.open(ROOT / "public/map/schoolyard-decor.webp") as image:
            scale = image.width / decor["width"]

            def roof_sample(north):
                x, y = project(354.5, north, 13.22)
                return image.getpixel(
                    (int((x - decor["left"]) * scale), int((y - decor["top"]) * scale))
                )

            clear = roof_sample(117)
            self.assertEqual(clear[3], 255)
            for n in (133, 135, 137):
                self.assertEqual(roof_sample(n), clear)
