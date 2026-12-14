"""Measure the athlete and check the exported routes against their surroundings."""

import json
import unittest

import numpy as np
from PIL import Image
from pose_stream import read_poses
from raster import project
from runners import FPS, footpaths, warmup
from sources import OSM, ROOT
from venue_models import BASE, DETAIL, artwork
from venue_survey import world


class RunningTests(unittest.TestCase):
    def test_planted_stride_is_adult_scale_at_both_densities(self):
        reference = project(0, 0, 0)[1] - project(0, 0, 1.80)[1]
        for density in (BASE, DETAIL):
            for kit in range(5):
                rgba, _ = artwork("runner", kit, 30, 2, density)
                rows = np.nonzero(rgba[:, :, 3] == 255)[0]
                height = (np.ptp(rows) + 1) / density
                self.assertLess(abs(height - reference), 0.30)
                self.assertLess(abs(rows.max() - len(rgba) / 2), 0.6 * density)

    def test_exported_cruise_speed_and_turnarounds(self):
        features = json.loads(OSM.read_text())
        self.assertTrue(300 < warmup(features).length < 320)
        # Check the final screen positions back in metres over two-second
        # windows. The median ignores the turns, the minimum detects a stop.
        for key, *_ in footpaths(features):
            manifest = json.loads((ROOT / f"src/data/venues/{key}.json").read_text())
            route = manifest["routes"][0]
            data = read_poses(ROOT / f"public/map/{key}/actors.bin")
            xy = np.array([world(pt) for pt in data[:, :2] / manifest["positionScale"]])
            span = round(2 * len(xy) / route["period"])
            speed = np.linalg.norm(xy - np.roll(xy, span, axis=0), axis=1) / 2
            self.assertAlmostEqual(np.median(speed), 1000 / 382, delta=0.20, msg=key)
            self.assertLess(speed.min(), 0.1, key)
            self.assertLess(speed.max(), 3, key)

    def test_tree_masks_hide_and_reveal_the_park_runner(self):
        directory = ROOT / "public/map/parklauf"
        manifest = json.loads((ROOT / "src/data/venues/parklauf.json").read_text())
        with Image.open(directory / "actors.rgba.webp") as sheet:
            alpha = np.asarray(sheet.convert("RGBA"))[:, :, 3]
        crop = manifest["frame"]
        cells = alpha.reshape(-1, crop["height"], manifest["columns"], crop["width"])
        ink = (cells == 255).sum(axis=(1, 3)).ravel()
        visible = ink[read_poses(directory / "actors.bin")[:, 2]]
        self.assertGreater(visible[0], 24)
        self.assertIn(0, visible)
        clear = np.flatnonzero(np.tile(visible, 2) > 8)
        self.assertLess(np.diff(clear).max(), 4 * FPS)
