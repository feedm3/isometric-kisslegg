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
    def test_both_resolutions_leave_the_old_billboard_faces_clear(self):
        # Native atlas coordinates in the middle of the old two-post panels.
        for key, x, y in (
            ("aldi", 7184.49, 4075.29),
            ("netto", 5076.39, 1128.97),
            ("edeka", 4703.77, 1102.10),
            ("feneberg", 2546.54, 2231.44),
        ):
            manifest = json.loads((ROOT / f"src/data/shopping-{key}.json").read_text())
            base = dict(manifest["decor"], path=f"shopping-{key}/forecourt.rgba.webp")
            for tile in [base, *manifest["decorTiles"]]:
                dx, dy = x - tile["left"], y - tile["top"]
                if 0 <= dx < tile["width"] and 0 <= dy < tile["height"]:
                    with (
                        self.subTest(asset=tile["path"]),
                        Image.open(ROOT / "public/map" / tile["path"]) as image,
                    ):
                        scale = image.width / tile["width"]
                        self.assertLess(
                            image.convert("RGBA").getpixel(
                                (int(dx * scale), int(dy * scale))
                            )[3],
                            8,
                        )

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
                self.assertAlmostEqual(max(glass), foot, delta=0.2)
                self.assertAlmostEqual(max(glass) - min(glass), 8.68, delta=0.25)
