"""Fit the works to existing traffic, terrain and the published map."""

import gzip
import json
import unittest

import numpy as np
from industry_motor import dealership, forecourt
from PIL import Image
from roads import surfaces
from shapely import MultiPoint, Point, Polygon, union_all
from sources import ROOT
from test_fire_drill import sample, tile
from test_realschule import patch
from vehicle_yard import panels
from venue_survey import foreground


def regional_sample(zoom, x, y):
    """Railway and town-edge views take priority over both town art and geometry."""
    span = 128 if zoom == 4 else 64
    col, u = divmod(x, span)
    row, v = divmod(y, span)
    rgb = tile(f"inspection-region/{zoom}", col, row)
    density = len(rgb) // span
    i, j = u * density, v * density
    return rgb[j - 2 : j + 3, i - 2 : i + 3].mean((0, 1))


class Works(unittest.TestCase):
    def test_pumps_and_columns_clear_both_mapped_drives(self):
        features = json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        drives = [
            Polygon(p)
            for tags, parts in features
            if str(tags.get("osm_id")) in ("365550083", "365550084")
            for colour, p in surfaces(tags, parts[0])
            if colour == "curb"
        ]
        self.assertEqual(len(drives), 2)
        # Inspect the geometry up to 3.8 m above the forecourt. Cars can
        # pass under the fascia. A solid survey box would close both lanes.
        obstacles = union_all(
            [
                MultiPoint(p[:, :2]).convex_hull
                for p, *_ in forecourt().faces
                if p[:, 2].min() < 16.08 + 3.8
            ]
        )
        for drive in drives:
            gap = drive.distance(obstacles)
            self.assertTrue(0.35 < gap < 1.1, gap)

    def test_new_roof_strips_do_not_paint_over_the_car_park_overlay(self):
        # vehicle_yard supplies eight of the fields as a separate layer.
        installed = union_all([Polygon(p[:, :2]) for p, _ in panels()])
        extra = union_all(
            [
                Polygon(p[:, :2])
                for p, _, _, kind, *_ in dealership().faces
                if kind == 19
            ]
        )
        self.assertGreater(extra.distance(installed), 0.08)

    def test_four_missing_tank_tops_reach_the_measured_height(self):
        # nDOM1 gives about 34 m above datum, versus 19–22 m for the
        # neighbouring short vessels in the original LoD2 tile.
        for x, y in ((6685, 2402), (6675, 2394), (6665, 2387), (6654, 2379)):
            with self.subTest(x=x):
                lid = foreground(x, y, np.array([-0.5, 0, 0.5]))
                self.assertTrue(np.all((lid > 33.7) & (lid < 34.8)), lid)

    def test_fitted_arrays_and_lights_keep_their_roof_depth(self):
        # The NL annex is missing in LoD2. Its level is higher than the
        # original 19.07 m roof. Stengele has two banks of pale lights.
        for x, y, z in ((7670, 3591, 19.72), (7292, 3342, 23.844), (8581, 4525, 28.39)):
            with self.subTest(x=x):
                roof = foreground(x, y, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(roof, z, atol=0.02)
                for level in (2, 3):
                    red, _, blue = patch(level, x, y).mean((0, 1))
                    self.assertGreater(blue - red, 25)
        for level in (2, 3):
            glass = patch(level, 7292, 3342).mean()
            light = patch(level, 7293, 3354).mean()
            self.assertGreater(light - glass, 85)

    def test_town_and_regional_art_have_the_fitted_materials(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                red, _, blue = sample(level, 2328.4, 1250.5)
                self.assertGreater(red - blue, 28)  # Wenzler sign
        # Schneider sits in the southern strip of regional inspection tiles.
        red, _, blue = sample(3, 3106, 2993)
        self.assertGreater(blue - red, 14)
        for zoom in (4, 5, 6):
            red, _, blue = regional_sample(zoom, 3106, 2993)
            self.assertGreater(blue - red, 18)
        for level in (2, 3):
            red, green, _ = patch(level, 4844, 1396).mean((0, 1))
            self.assertGreater(red - green, 25)  # Speidel fascia
            red, _, blue = patch(level, 8371, 4862).mean((0, 1))
            self.assertGreater(red - blue, 75)  # red south slope at Cafésito

    def test_krumbach_loading_area_is_reachable_and_clear_of_fog(self):
        data = json.loads((ROOT / "src/data/footprint.json").read_text())
        camera = Polygon(data["camera"])
        west, north, east, south = data["cloudBounds"]
        with Image.open(ROOT / "public/map/clouds.webp") as clouds:
            alpha = clouds.getchannel("A")
        for x, y in ((-8511, 3101), (-8545, 3181), (-8215, 2831)):
            self.assertTrue(camera.contains(Point(x, y)))
            u = int((x - west) * alpha.width / (east - west))
            v = int((y - north) * alpha.height / (south - north))
            self.assertEqual(alpha.getpixel((u, v)), 0)
        # The six tank lids approach the L 330 traffic cut. Even the two
        # closest to the cut must still show through the margin of the fog.
        for x, y in (
            (-8151, 2781),
            (-8115, 2789),
            (-8079, 2796),
            (-8043, 2804),
            (-8007, 2812),
            (-7972, 2820),
        ):
            u = int((x - west) * alpha.width / (east - west))
            v = int((y - north) * alpha.height / (south - north))
            self.assertLessEqual(alpha.getpixel((u, v)), 144, (x, y))
        # Across the road above the tanks the fully opaque handoff used to
        # form a white rectangle with both sides fading in just two texels.
        x0 = int((-8320 - west) * alpha.width / (east - west))
        x1 = int((-7680 - west) * alpha.width / (east - west))
        y0 = int((2560 - north) * alpha.height / (south - north))
        y1 = int((2784 - north) * alpha.height / (south - north))
        road = np.asarray(alpha.crop((x0, y0, x1, y1)), dtype=int)
        self.assertLessEqual(np.abs(np.diff(road, axis=1)).max(), 80)
        tower = foreground(-8215, 2831, np.array([-1, 0, 1]))
        self.assertTrue(np.all((tower > 21.7) & (tower < 22.5)), tower)
        # Two groups east of x=-8192 used to fall back to the soft overview.
        # Check a dark panel strip on each side of the y=3072 boundary.
        for level in (2, 3):
            for x, y in ((-8175, 2940), (-8095, 3150)):
                with self.subTest(level=level, x=x):
                    pixels = patch(level, x, y)
                    self.assertGreater(
                        np.count_nonzero(pixels[..., 2] - pixels[..., 0] > 14), 5
                    )
