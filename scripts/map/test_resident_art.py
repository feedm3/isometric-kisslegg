"""Visual and spatial regressions for the atlas-wide reusable figures."""

import json
import unittest
from unittest.mock import patch

import numpy as np
from atlas_resident_art import ART
from atlas_residents import fits_surface
from PIL import Image
from shapely import STRtree, box
from sources import ROOT


class ResidentArtTests(unittest.TestCase):
    def test_paved_anchor_is_not_enough_for_a_sweeping_scene(self):
        # The broom reaches east and south of the anchor in this projection.
        with patch(
            "atlas_residents.hardstanding", return_value=STRtree([box(0, 0, 5, 5)])
        ):
            self.assertTrue(fits_surface(np.array([2, 2]), 2))
            self.assertFalse(fits_surface(np.array([4.75, 2]), 2))
            self.assertFalse(fits_surface(np.array([2, 0.3]), 2))
            # The gardener can stand in grass with the bed crossing the drive.
            self.assertFalse(fits_surface(np.array([-0.25, 2]), 1))
            self.assertTrue(fits_surface(np.array([-2, 2]), 1))

    def test_detail_and_overview_keep_the_same_subject_at_the_same_anchor(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())
        count = info["baseFrames"]
        with Image.open(ART / "base.rgba.webp") as image:
            base = np.asarray(image)[:, :, 3]
        n = base.shape[1] // count
        for density, crops in info["crops"].items():
            for style, (x, y, w, h) in enumerate(crops):
                with self.subTest(density=density, style=style):
                    with Image.open(ART / f"{style}-{density}.rgba.webp") as image:
                        detail = np.asarray(image)[:, :, 3]
                    self.assertEqual(detail.shape, (h, w * info["detailFrames"]))
                    for i, pose in enumerate(
                        np.split(detail, info["detailFrames"], axis=1)
                    ):
                        self.assertGreater(pose.max(), 200)
                        if i % (info["detailFrames"] // count):
                            continue
                        j = i * count // info["detailFrames"]
                        overview = base[
                            style * n : (style + 1) * n, j * n : (j + 1) * n
                        ]

                        def centre(alpha):
                            return np.average(
                                np.indices(alpha.shape)[::-1].reshape(2, -1) + 0.5,
                                axis=1,
                                weights=alpha.ravel(),
                            )

                        delta = (centre(pose) + [x, y]) / int(density) - centre(
                            overview
                        ) / 2
                        self.assertLess(np.linalg.norm(delta), 0.18)
