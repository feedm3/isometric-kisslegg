"""Check supermarket parking and the exported scenery."""

import json
import unittest

from PIL import Image
from shopping import parked_spaces
from sources import ROOT


class ParkingRelocation(unittest.TestCase):
    def test_two_parked_cars_cannot_relocate_to_the_same_empty_bay(self):
        site = {
            "name": "Test forecourt",
            "angle": 0,
            "rows": [(0, 0, "120")],
            "visitor_bays": {},
            "relocated": {(0, 0): (0, 2), (0, 1): (0, 2)},
        }
        with self.assertRaisesRegex(ValueError, "two parked cars claim bay 0/2"):
            list(parked_spaces(site))


class PaintedForecourts(unittest.TestCase):
    def sample(self, key, x, y, *, detail=True):
        manifest = json.loads((ROOT / f"src/data/shopping-{key}.json").read_text())
        tiles = (
            manifest["decorTiles"]
            if detail
            else [dict(manifest["decor"], path=f"shopping-{key}/forecourt.rgba.webp")]
        )
        for tile in tiles:
            dx, dy = x - tile["left"], y - tile["top"]
            if 0 <= dx < tile["width"] and 0 <= dy < tile["height"]:
                with Image.open(ROOT / "public/map" / tile["path"]) as image:
                    scale = image.width / tile["width"]
                    return image.convert("RGBA").getpixel(
                        (int(dx * scale), int(dy * scale))
                    )
        self.fail(f"{key}: no {'detail' if detail else 'base'} coverage at {x}, {y}")

    def test_both_resolutions_leave_the_old_billboard_faces_clear(self):
        # Native atlas coordinates in the middle of the old two-post panels.
        for key, x, y in (
            ("aldi", 7184.49, 4075.29),
            ("netto", 5076.39, 1128.97),
            ("feneberg", 2546.54, 2231.44),
        ):
            for detail in (False, True):
                with self.subTest(key=key, detail=detail):
                    self.assertLess(self.sample(key, x, y, detail=detail)[3], 8)

    def test_erlenweg_shops_flank_the_shared_parking_lot(self):
        # EDEKA to the north, Rossmann to the south. The former store on
        # the west side of Erlenweg should have no shopping overlay left.
        manifest = json.loads((ROOT / "src/data/shopping-edeka.json").read_text())
        for tile in [manifest["decor"], *manifest["decorTiles"]]:
            self.assertGreater(tile["left"], 4703.77)
        for x, y in ((4969.94, 1091.63), (5029.25, 1319.86)):
            for detail in (False, True):
                with self.subTest(x=x, detail=detail):
                    self.assertEqual(
                        self.sample("edeka", x, y, detail=detail), (62, 80, 97, 255)
                    )

    def test_buchenweg_parking_aisle_ends_at_the_noise_barrier(self):
        for detail in (False, True):
            with self.subTest(detail=detail):
                # The old Rossmann roof covered this aisle beside the drinks market.
                for x, y in ((5142.91, 1273.6), (5159.45, 1289.08)):
                    self.assertEqual(
                        self.sample("edeka", x, y, detail=detail), (196, 190, 174, 255)
                    )
                r, g, b, a = self.sample("edeka", 5168.48, 1296.8, detail=detail)
                self.assertEqual(a, 255)
                self.assertTrue(r < g < b < 95)
                r, _, b, a = self.sample("edeka", 5181.95, 1249.85, detail=detail)
                self.assertEqual(a, 255)
                self.assertGreater(b - r, 65)  # Blue band above the doors.

    def test_netto_gable_meets_the_roof(self):
        # Trace the formerly open wedge from the right eave towards the ridge.
        for x, y in (
            (5113.13, 1158.88),
            (5115.84, 1160.50),
            (5119.45, 1162.66),
            (5123.07, 1164.82),
        ):
            with self.subTest(x=x):
                self.assertEqual(self.sample("netto", x, y)[3], 255)

    def test_painted_entrances_fit_an_adult_and_a_transom(self):
        # Trace the blue-grey glass and framing through the middle of a
        # sliding leaf, allowing the narrow contrasting safety strip.
        for key, x, foot in (("aldi", 7188.9, 4067.2), ("netto", 5100.47, 1155.23)):
            manifest = json.loads((ROOT / f"src/data/shopping-{key}.json").read_text())
            glass = []
            for t in manifest["decorTiles"]:
                if not t["left"] <= x < t["left"] + t["width"]:
                    continue
                with Image.open(ROOT / "public/map" / t["path"]) as tile:
                    scale = tile.width / t["width"]
                    column = int((x - t["left"]) * scale)
                    pixels = tile.convert("RGBA")
                    for row in range(tile.height):
                        y = t["top"] + (row + 0.5) / scale
                        r, _, b, alpha = pixels.getpixel((column, row))
                        if foot - 11 < y < foot + 1 and alpha and b - r > 12:
                            glass.append(y)
            with self.subTest(key=key):
                # The foreground just past the threshold belongs to the paving.
                self.assertEqual(self.sample(key, x, foot + 0.5)[3], 0)
                self.assertAlmostEqual(max(glass), foot, delta=0.2)
                self.assertAlmostEqual(max(glass) - min(glass), 8.68, delta=0.25)
