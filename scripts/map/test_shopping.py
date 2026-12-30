"""Check supermarket parking and the exported scenery."""

import json
import math
import unittest

from PIL import Image
from pose_stream import read_poses
from shapely import LineString, Point, box
from shopping import SITES, parked_spaces
from sources import ROOT
from venue_survey import world


class ParkingRelocation(unittest.TestCase):
    def test_feneberg_charger_clears_parked_cars_and_both_visits(self):
        site = SITES["feneberg"]
        x, y = site["station"]
        # Include the projecting terminal. The parking rows here are due north.
        cabinet = box(x, y - 0.08, x + 1, y + 0.65)
        for folder in ("shopping-feneberg", "venues/einkaufsfahrt"):
            book = json.loads((ROOT / f"src/data/{folder}.json").read_text())
            directory = ROOT / "public/map" / folder.split("/")[-1]
            poses = read_poses(directory / "actors.bin")
            for route in book["routes"]:
                with self.subTest(actor=route["id"]):
                    start = route["offset"]
                    route_poses = poses[start : start + route["length"], :2]
                    path = [
                        world(uv / book["positionScale"]) - site["origin"]
                        for uv in route_poses
                    ]
                    swept = Point(path[0]) if len(path) == 1 else LineString(path)
                    walking = route["id"].endswith(("-driver", "-shopper"))
                    radius = 0.35 if walking else math.hypot(2.2, 0.92)
                    self.assertGreater(swept.distance(cabinet) - radius, 0.15)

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

    def test_feneberg_charger_between_the_two_blue_bays_on_the_west(self):
        # The white top and dark display of the unit seen from the aisle.
        for detail in (False, True):
            with self.subTest(detail=detail):
                top = self.sample("feneberg", 2531.1, 2203.72, detail=detail)
                display = self.sample("feneberg", 2531.83, 2206.31, detail=detail)
                self.assertGreater(min(top), 205)
                self.assertGreater(display[3], 245)
                self.assertTrue(display[0] < display[1] < display[2] < 105)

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

    def test_erlenweg_fronts_match_the_operator_photos(self):
        # Native atlas samples from the west entrance at no. 5, the south
        # vestibule at no. 1 and the unmarked rear of the drugstore.
        for detail in (False, True):
            with self.subTest(detail=detail):
                for x, y in ((5176.35, 1249.46), (5000.30, 1110.55)):
                    r, g, b, alpha = self.sample("edeka", x, y, detail=detail)
                    self.assertEqual(alpha, 255)
                    self.assertGreater(b - r, 20)  # Glazed leaves
                for x, y in (
                    (5181.95, 1249.85),  # Plain wall beside the drinks entrance
                    (4974.92, 1099.11),  # Wall from the bakery canopy to the roof
                    (5015.85, 1104.48),  # Blank wall east of the main door
                    (5119.61, 1311.17),  # No rear gate on Buchenweg
                ):
                    r, g, b, alpha = self.sample("edeka", x, y, detail=detail)
                    self.assertEqual(alpha, 255)
                    self.assertGreater(min(r, g, b), 180)
                    self.assertLess(max(r, g, b) - min(r, g, b), 25)
                for x, y in ((4978.99, 1112.56), (5009.07, 1102.54)):
                    r, g, b, alpha = self.sample("edeka", x, y, detail=detail)
                    self.assertEqual(alpha, 255)
                    self.assertTrue(45 < r < g < b < 95)  # Charcoal canopy

    def test_all_four_shoppers_reach_the_south_vestibule(self):
        for folder, actors in (
            ("shopping-edeka", ("edeka-driver", "edeka-shopper")),
            ("besorgung-edeka", ("besorgung-edeka-driver",)),
            ("besorgung-netto", ("besorgung-netto-driver",)),
        ):
            root = ROOT / "src/data"
            if folder.startswith("besorgung"):
                root /= "venues"
            book = json.loads((root / f"{folder}.json").read_text())
            poses = read_poses(ROOT / "public/map" / folder / "actors.bin")
            for actor in actors:
                with self.subTest(actor=actor):
                    route = next(r for r in book["routes"] if r["id"] == actor)
                    start = route["offset"]
                    path = (
                        poses[start : start + route["length"], :2]
                        / book["positionScale"]
                    )
                    # The last two metres from the south and the centre
                    # of the sliding leaves, independent of the path builder.
                    for target in ((5005.4, 1118.1), (5001.8, 1114.0)):
                        self.assertLess(min(math.dist(p, target) for p in path), 0.6)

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
