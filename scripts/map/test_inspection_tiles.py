import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
from sources import ROOT


class InspectionDetail(unittest.TestCase):
    def test_surveyed_edges_improve_on_the_zoom_five_parent(self):
        records = json.loads(
            (Path(__file__).parent / "fixtures/inspection-edges.json").read_text()
        )
        for sample in records:
            x, y = sample["cell"]
            pixels = np.array(sample["pixels"])
            u, v = pixels[:, :2].T
            with (
                self.subTest(cell=(x, y)),
                Image.open(ROOT / f"public/map/5/{x}/{y}.webp") as parent,
                Image.open(ROOT / f"public/map/inspection/{x}/{y}.webp") as fine,
            ):
                baseline = np.array(
                    parent.resize((1024, 1024), Image.Resampling.BICUBIC)
                )[v, u]
                actual = np.array(fine)[v, u]
                reference = pixels[:, 2:]
                self.assertLess(
                    np.abs(actual - reference).mean(),
                    0.85 * np.abs(baseline - reference).mean(),
                )
