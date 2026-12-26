import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from inspection_tiles import town_image
from PIL import Image, ImageDraw
from sources import ROOT


class MeadowDetail(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.folder = self.root / "18"
        self.folder.mkdir()
        self.source = Image.new("RGB", (1280, 1280), (150, 178, 98))
        for n in range(20):
            self.source.paste(
                (150 + n, 178 + n, 98 + n), (n * 64, 0, (n + 1) * 64, 1280)
            )
        parent = self.source.resize((512, 512))
        for row in (14, 15):
            parent.save(self.folder / f"{row}.webp", lossless=True)

    def test_smooth_ground_reuses_both_slots_but_a_face_keeps_full_detail(self):
        for row in (14, 15):
            self.assertIsNone(town_image(self.source, True, 18, row, self.root))
        data = town_image(self.source, False, 18, 15, self.root)
        with Image.open(BytesIO(data)) as fine:
            self.assertEqual(fine.size, (1024, 1024))

    def test_a_shallow_ditch_keeps_its_shading(self):
        ImageDraw.Draw(self.source).line((633, 400, 633, 830), (147, 175, 95), 5)
        self.assertIsNotNone(town_image(self.source, True, 18, 14, self.root))

    def test_a_faint_continuous_bank_is_visible_even_below_the_peak_threshold(self):
        self.source.paste((155, 183, 103), (646, 0, 670, 1280))
        self.source.paste((165, 193, 113), (670, 0, 694, 1280))
        self.assertIsNotNone(town_image(self.source, True, 18, 15, self.root))

    def test_a_slight_tint_change_without_shading_can_reuse_the_parent(self):
        self.source.paste((165, 186, 106), (642, 0, 702, 1280))
        self.assertIsNone(town_image(self.source, True, 18, 15, self.root))

    def test_a_small_water_edge_is_not_a_meadow(self):
        self.source.paste((150, 166, 130), (0, 0, 100, 1280))
        self.source.resize((512, 512)).save(self.folder / "15.webp", lossless=True)
        self.assertIsNotNone(town_image(self.source, True, 18, 15, self.root))

    def test_a_costly_or_missing_neighbour_keeps_the_single_webp(self):
        self.assertIsNotNone(town_image(self.source, True, 19, 15, self.root))
        textured = np.random.default_rng(42).integers(0, 256, (512, 512, 3), np.uint8)
        Image.fromarray(textured).save(self.folder / "14.webp")
        self.assertIsNotNone(town_image(self.source, True, 18, 15, self.root))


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
