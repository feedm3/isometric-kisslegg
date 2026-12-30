"""Check the gzip transport against real geometry cells and the publication pass."""

import gzip
import json
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

import ground_marks
import vector_region as region
from regional_pack import STREET_MATERIAL


def original_cell(name):
    return gzip.decompress((region.OUT / f"{name}.pack").read_bytes())


def ordinary(payload):
    return gzip.compress(payload, compresslevel=9, mtime=0)


class RegionCompression(unittest.TestCase):
    def test_exact_json_in_one_member_from_freight_yards_to_open_fields(self):
        baseline = published = 0
        for cell in ("16/9", "17/9", "18/9", "3/2", "-10/12", "-1/-3"):
            with self.subTest(cell=cell):
                payload = original_cell(cell)
                previous = ordinary(payload)
                packed, has_trees = region.published_cell(previous)
                stream = zlib.decompressobj(31)
                self.assertEqual(stream.decompress(packed), payload)
                self.assertTrue(stream.eof)
                self.assertFalse(stream.unused_data)
                self.assertEqual(packed[4:8], bytes(4))
                self.assertEqual(packed[9], 255)
                self.assertEqual(has_trees, bool(json.loads(payload)[4]))
                self.assertLessEqual(len(packed), len(previous))
                self.assertEqual(region.published_cell(packed)[0], packed)
                baseline += len(previous)
                published += len(packed)
        self.assertLess(published, baseline)

    def test_keep_the_ordinary_member_for_short_or_differently_spaced_input(self):
        # A tiny cell cannot repay the block headers. Re-encoding the
        # larger one would save bytes only at the cost of its trailing LF.
        for raw in (
            b'[[],"","",[],[],[0,0,""],100]',
            original_cell("16/9") + b"\n",
        ):
            with self.subTest(length=len(raw)):
                previous = ordinary(raw)
                self.assertEqual(region.published_cell(previous)[0], previous)

    def test_publish_compresses_after_pruning_and_adding_the_pitch(self):
        # 6/6 spans a pitch and the eastern edge of the inspection coverage.
        # Remove the sport artwork to reconstruct its input, then include a
        # post inside a baked block. Both changes must precede compression.
        raw = original_cell("6/6")
        survey = json.loads(raw)
        paint, shade, goals = ground_marks.additions(6, 6, region.SPAN, region.paths)
        self.assertTrue(paint and shade and goals)
        del survey[0][-len(paint) :]
        survey[1] = survey[1].removesuffix(shade)
        del survey[3][-len(goals) :]
        survey[3].append(
            [
                [417, 319, 15, 0, 418, 319, 15, 0, 418, 320, 15, 0],
                [0, 1, 2],
                [63, 64, 65],
                STREET_MATERIAL,
                0,
                0,
            ]
        )
        cached = ordinary(json.dumps(survey, separators=(",", ":")).encode())
        trees = (region.OUT / "trees.pack").read_bytes()
        inspection = (region.ROOT / "src/data/inspection-region.json").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            store, out = root / "cache", root / "out"
            (store / "6").mkdir(parents=True)
            (store / "6/6.pack").write_bytes(cached)
            (store / "trees.pack").write_bytes(trees)
            data = root / "src/data"
            data.mkdir(parents=True)
            left, right = 6 * region.SPAN, 7 * region.SPAN
            footprint = {
                "bounds": [left, left, right, right],
                "terrain": [[left, left], [right, left], [right, right], [left, right]],
            }
            (data / "footprint.json").write_text(json.dumps(footprint))
            (data / "inspection-region.json").write_bytes(inspection)
            with patch.multiple(region, ROOT=root, STORE=store, OUT=out):
                region.publish()
            published = (out / "6/6.pack").read_bytes()
            self.assertEqual(gzip.decompress(published), raw)
            self.assertLess(len(published), len(ordinary(raw)))
            self.assertEqual((store / "6/6.pack").read_bytes(), cached)
            self.assertEqual((out / "trees.pack").read_bytes(), trees)
            self.assertEqual(
                json.loads((data / "geometry.json").read_text())["treeless"], []
            )
