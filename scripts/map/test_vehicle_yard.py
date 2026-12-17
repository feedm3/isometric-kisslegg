"""Measure the parked cars and access lanes in the shipped artwork."""

import json
import unittest

import numpy as np
from PIL import Image
from sources import ROOT
from venue_survey import pixel


class VehicleYard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene = json.loads((ROOT / "src/data/vehicle-yard.json").read_text())
        cls.left, cls.top, *_ = scene["bounds"]
        cls.tiles = scene["tiles"]
        with Image.open(ROOT / "public/map/vehicle-yard/base.webp") as image:
            cls.base = image.getchannel("A")

    def test_delivery_lanes_and_the_wangener_strasse_stay_clear(self):
        for location in (
            (630, -1779),
            (680, -1795),
            (702.4, -1770),
            (716, -1771),
            (728, -1880),
        ):
            u, v = pixel(location)
            x, y = round((u - self.left) * 2), round((v - self.top) * 2)
            self.assertIsNone(
                self.base.crop((x - 2, y - 2, x + 2, y + 2)).getbbox(), location
            )

    def test_isolated_wagon_retains_its_size_and_shadow(self):
        # The grey estate west of the PV hall. Measure the painted body
        # without the shadow, allowing half a sample of edge antialiasing.
        x, y = 7084, 4607
        u, v = 2 * (x - self.left), 2 * (y - self.top)
        base = self.base.crop((u, v, u + 40, v + 28))
        detail = Image.new("L", (160, 112))
        for tile in self.tiles:
            if (
                tile["left"] <= x + 20
                and tile["left"] + tile["width"] >= x
                and tile["top"] <= y + 14
                and tile["top"] + tile["height"] >= y
            ):
                with Image.open(ROOT / "public/map" / tile["path"]) as patch:
                    detail.paste(
                        patch.getchannel("A"),
                        (round((tile["left"] - x) * 8), round((tile["top"] - y) * 8)),
                    )
        for density, image in ((2, base), (8, detail)):
            alpha = np.asarray(image)
            ys, xs = np.nonzero(alpha > 150)
            self.assertAlmostEqual((np.ptp(xs) + 1) / density, 17.08, delta=0.3)
            self.assertAlmostEqual((np.ptp(ys) + 1) / density, 10.8, delta=0.3)
            self.assertGreater(
                np.count_nonzero((alpha > 20) & (alpha < 100)) / density**2, 6
            )
