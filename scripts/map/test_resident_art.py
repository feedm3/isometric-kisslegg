"""Visual and spatial regressions for the atlas-wide reusable figures."""

import json
import unittest
from unittest.mock import patch

import numpy as np
from atlas_resident_art import ART
from atlas_residents import fits_surface
from PIL import Image
from raster import SCALE, D
from shapely import STRtree, box
from sources import ROOT


class ResidentArtTests(unittest.TestCase):
    def test_wildlife_sizes_in_the_delivered_close_sheet(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())

        def silhouette(style):
            # First pose at 12×. Restore the crop to the resident's native
            # frame and ignore translucent shadows beneath the feet.
            left, top, width, height = info["crops"]["12"][style]
            with Image.open(ART / f"{style}-12.rgba.webp") as image:
                alpha = np.asarray(image.crop((0, 0, width, height)))[:, :, 3]
            y, x = np.where(alpha > 127)
            return (x + left) / 12 - 5, (y + top) / 12 - 8

        def span(samples, low, high):
            metres = np.ptp(samples) / SCALE
            self.assertGreater(metres, low)
            self.assertLess(metres, high)

        # Side-on lengths, with room for rounding at 12 samples/native px.
        fox, _ = silhouette(15)
        span(fox, 0.9, 1.4)
        hare, upright = silhouette(12)
        span(hare, 0.43, 0.70)
        self.assertLess(np.ptp(upright) / (SCALE * D), 0.65)  # includes ears
        x, y = silhouette(14)
        span(x[(x < 0) & (y <= 0.35)], 0.39, 0.56)  # left grebe above its wake
        x, y = silhouette(7)
        span(x[(x > 2.6) & (y > -0.75)], 0.09, 0.18)  # robin beside feeder
        for style, above in ((8, -3.6), (13, -2)):
            x, y = silhouette(style)
            span(x[(x > 1.8) & (y < above)], 0.04, 0.12)  # open butterfly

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
