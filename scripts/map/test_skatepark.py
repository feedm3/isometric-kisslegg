"""Measure the shipped quarter pipe, skater clearance and tree masks."""

import json
import unittest

import numpy as np
from PIL import Image
from sources import ROOT


class Skatepark(unittest.TestCase):
    def test_ramp_and_tree_cover_on_both_tiers(self):
        manifest = json.loads((ROOT / "src/data/skatepark.json").read_text())
        (tile,) = manifest["tiles"]
        for path, left, top, density in (
            ("skatepark/base.webp", *manifest["bounds"][:2], 2),
            (tile["path"], tile["left"], tile["top"], 8),
        ):
            with (
                self.subTest(path=path),
                Image.open(ROOT / "public/map" / path) as patch,
            ):
                pixels = np.array(patch, dtype=int)

                # Horizontal transect across the curved face. Its 4.2 m lip
                # spans 15.15 native px at an angle. The bright riding surface
                # across this cut is about 13.5 px between the teal bands.
                strip = pixels[
                    int((905 - top) * density),
                    int((4946 - left) * density) : int((4972 - left) * density),
                ]
                light = strip[:, 0] > 185
                gaps = np.flatnonzero(~light)
                width = (np.diff(gaps).max() - 1) / density
                self.assertAlmostEqual(width, 13.5, delta=0.8)
                # The skater needs an unbroken run of bare asphalt.
                run = pixels[
                    int((922 - top) * density),
                    int((4942 - left) * density) : int((4972 - left) * density),
                ]
                self.assertGreater(run[:, 3].min(), 230)
                self.assertLess(np.abs(run[:, 0] - run[:, 1]).max(), 12)
                self.assertGreater(run[:, 0].min(), 145)
                self.assertLess(run[:, 0].max(), 185)
                # Windows for the western tree and two foreground crowns.
                for u, v in [(4930, 930), (4970, 948), (4985, 952)]:
                    self.assertLess(
                        pixels[int((v - top) * density), int((u - left) * density), 3],
                        10,
                    )
