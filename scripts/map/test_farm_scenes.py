"""Grass clearance and contact points measured from the finished poses."""

import gzip
import json
import unittest

import numpy as np
from farm_scenes import (
    BEE,
    DOWN,
    FRAMES,
    HONEY,
    RUBBER,
    SCENES,
    STRAW,
    apiary,
    boots,
    hat_thief,
)
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, Paint
from PIL import ImageColor
from shapely import LineString, Point, Polygon
from sources import ROOT


def pose(draw, frame):
    p = Paint(CLOSE)
    draw(p, frame / FRAMES)
    return np.asarray(p.image)[:, :, :3]


def pixels(rgb, colour):
    y, x = np.where(np.all(rgb == ImageColor.getrgb(colour), axis=2))
    return x / CLOSE - AX, y / CLOSE - AY


class FarmTests(unittest.TestCase):
    def test_scenes_fit_the_open_grass_and_stay_clear_of_traffic(self):
        # Conservative rectangles read from the DOP20 windows in docs/farm-scenes.md.
        clearings = {
            "strohhutdieb": (580, -2840, 600, -2819),
            "gummistiefel": (-2434, -2226, -2423, -2213),
            "bienenbart": (2267, -1092, 2277, -1081),
        }
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            ways = json.load(source)
        hazards = [
            LineString(rings[0])
            for tags, rings in ways
            if tags.keys() & {"highway", "railway", "waterway"}
        ]
        grass = [
            Polygon(rings[0], rings[1:])
            for tags, rings in ways
            if tags.get("landuse") == "meadow"
        ]
        for key, _, _, site, _, _ in SCENES:
            with self.subTest(scene=key):
                west, south, east, north = clearings[key]
                centre = Point(site)
                self.assertGreater(
                    min(
                        site[0] - west, east - site[0], site[1] - south, north - site[1]
                    ),
                    4,
                )
                self.assertTrue(any(poly.contains(centre.buffer(5)) for poly in grass))
                self.assertGreater(min(centre.distance(line) for line in hazards), 20)

    def test_horse_moves_the_brim_in_its_mouth_and_returns_it(self):
        start = pixels(pose(hat_thief, 0), STRAW)
        carried = []
        for frame in range(9, 31):
            image = pose(hat_thief, frame)
            brim = pixels(image, STRAW)
            nose = pixels(image, "#704640")
            self.assertLess(brim[0].min(), nose[0].max())
            self.assertAlmostEqual(brim[1].mean(), nose[1].mean(), delta=0.16)
            carried.append([v.mean() for v in brim])
        self.assertGreater(start[0].mean() - np.min(carried, axis=0)[0], 2.5)
        self.assertGreater(np.ptp(carried, axis=0)[1], 1.2)
        end = pixels(pose(hat_thief, FRAMES - 1), STRAW)
        np.testing.assert_array_equal(end, start)

    def test_chick_disappears_in_both_boots_and_jumps_across_the_gap(self):
        boots_x, boots_y = pixels(pose(boots, 0), RUBBER)
        shafts = boots_x[boots_y < -0.32]
        gap = shafts[shafts < 1.1].max(), shafts[shafts > 1.1].min()
        for peek, duck in ((0, 6), (24, 19)):
            # At most the down on top of the head peeks above the cuff.
            visible = len(pixels(pose(boots, peek), DOWN)[0])
            hidden = pixels(pose(boots, duck), DOWN)
            self.assertLessEqual(len(hidden[0]), visible / 10)
            if len(hidden[1]):
                self.assertEqual(np.ptp(hidden[1]), 0)  # At most one row at the cuff.
        for frame in (12, 35):
            x, y = pixels(pose(boots, frame), DOWN)
            self.assertLess(y.max(), -1.55)
            self.assertGreater(x.mean(), gap[0])
            self.assertLess(x.mean(), gap[1])
        left = pixels(pose(boots, 0), DOWN)[0]
        right = pixels(pose(boots, 24), DOWN)[0]
        self.assertGreater(right.mean() - left.mean(), 1.1)

    def test_bees_cluster_on_the_veil_only_while_the_frame_is_out(self):
        for frame in (0, 47):
            image = pose(apiary, frame)
            self.assertGreater(np.ptp(pixels(image, BEE)[0]), 9)
            self.assertLess(np.ptp(pixels(image, HONEY)[1]), 0.25)
        for frame in range(21, 29):
            image = pose(apiary, frame)
            x, y = pixels(image, BEE)
            self.assertGreater(np.ptp(x), 2)
            self.assertLess(np.ptp(x), 2.7)
            self.assertLess(np.ptp(y), 0.8)
            self.assertLess(y.max(), -4.5)
            self.assertGreater(np.ptp(pixels(image, HONEY)[1]), 0.9)
