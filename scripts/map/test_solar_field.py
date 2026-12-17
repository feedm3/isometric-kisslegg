"""Measure the shipped solar tables and the gaps reserved for access and actors."""

import json
import unittest

import numpy as np
from PIL import Image
from sources import ROOT
from venue_survey import pixel


class SolarField(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((ROOT / "src/data/solar-field.json").read_text())
        cls.left, cls.top, *_ = cls.manifest["bounds"]
        with Image.open(ROOT / "public/map/solar-field/base.webp") as base:
            cls.base = np.array(base)

    def test_service_lanes_are_connected_and_the_sheep_have_grass(self):
        for xy in [(1451, -431), (1500, -439), (1420, -458.45)]:
            x, y = pixel(xy)
            r, _, b, a = self.base[
                round((y - self.top) * 2), round((x - self.left) * 2)
            ].astype(int)
            self.assertGreater(a, 200, xy)
            self.assertGreater(r - b, 35, xy)
        x, y = pixel((1356, -553))
        u, v = round((x - self.left) * 2), round((y - self.top) * 2)
        self.assertFalse(self.base[v - 14 : v + 8, u - 20 : u + 20, 3].any())

    def test_southern_rows_keep_the_same_projected_pitch_across_tiers(self):
        # A horizontal cut across two complete rows at the field entrance.
        # The oblique 4.4 m pitch spans about 19 native px here.
        for density in (2, 8):
            left = 7583
            top = 1230
            length = 46 * density
            if density == 2:
                x = (left - self.left) * 2
                alpha = self.base[(top - self.top) * 2, x : x + length, 3]
            else:
                scan = Image.new("L", (length, 1))
                for tile in self.manifest["tiles"]:
                    if tile["top"] <= top < tile["top"] + tile["height"]:
                        with Image.open(ROOT / "public/map" / tile["path"]) as patch:
                            scan.paste(
                                patch.getchannel("A"),
                                (
                                    round((tile["left"] - left) * density),
                                    round((tile["top"] - top) * density),
                                ),
                            )
                alpha = np.asarray(scan)[0]
            painted = alpha > 170
            starts = np.flatnonzero(painted[1:] & ~painted[:-1])
            ends = np.flatnonzero(~painted[1:] & painted[:-1])
            self.assertEqual(len(starts), 3)
            self.assertEqual(len(ends), 3)
            np.testing.assert_allclose(np.diff(starts) / density, 19, atol=0.75)
            np.testing.assert_allclose(
                (ends[1:] - starts[:-1]) / density, 15.4, atol=0.75
            )
