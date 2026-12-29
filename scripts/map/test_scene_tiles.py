"""Check distant scenery against the complete, georeferenced 2× originals."""

import json
import math
import unittest

import numpy as np
from PIL import Image
from sources import ROOT


def premultiplied(image):
    pixels = np.array(image, dtype=np.float32)
    pixels[:, :, :3] *= pixels[:, :, 3:] / 255
    return pixels


class SceneOverviews(unittest.TestCase):
    def test_painted_footprint_and_colour_survive_on_the_smaller_grid(self):
        for name in ("spital-wall", "solar-field", "vehicle-yard"):
            manifest = json.loads((ROOT / f"src/data/{name}.json").read_text())
            left, top, right, bottom = manifest["bounds"]
            self.assertEqual(
                [item["density"] for item in manifest["overviews"]],
                [0.25, 0.5] if name == "solar-field" else [0.5],
            )
            original = ROOT / "public/map" / name / "base.webp"
            with Image.open(original) as base:
                for item in manifest["overviews"]:
                    source = ROOT / "public/map" / item["path"]
                    density = item["density"]
                    with self.subTest(path=source), Image.open(source) as picture:
                        self.assertLess(
                            source.stat().st_size, original.stat().st_size / 3
                        )
                        self.assertEqual(
                            picture.size,
                            (
                                math.ceil((right - left) * density),
                                math.ceil((bottom - top) * density),
                            ),
                        )
                        # Independent area sampling, including translucent edges.
                        # Blank corners must not dilute an error in the actual art.
                        expected = premultiplied(
                            base.resize(picture.size, Image.Resampling.BOX)
                        )
                        actual = premultiplied(picture)
                        ink = (expected[:, :, 3] > 8) | (actual[:, :, 3] > 8)
                        self.assertLess(np.abs(actual[ink] - expected[ink]).mean(), 8)
                        self.assertAlmostEqual(
                            actual[:, :, 3].mean()
                            / np.asarray(base.getchannel("A")).mean(),
                            1,
                            delta=0.02,
                        )
