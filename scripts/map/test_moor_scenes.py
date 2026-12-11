"""Check the visual handoffs and walking clearances of the western miniatures."""

import gzip
import json
import unittest

import numpy as np
from moor_scenes import CART, DUCK, GINGER, SCENES, SOCK, laundry, peat, tabby, wheel
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, SIZE, Paint
from PIL import ImageColor
from region_sources import inverse
from roads import ROAD
from shapely import LineString, MultiPoint
from sources import ROOT


def poses(draw):
    for frame in range(48):
        p = Paint(CLOSE)
        draw(p, frame / 48)
        yield p


def motion(draw, *tones):
    """Measure painted centres in camera pixels. Missing colours stay missing."""
    rgb = [ImageColor.getrgb(c) for c in tones]
    tracks = np.full((len(tones), 48, 2), np.nan)
    for frame, p in enumerate(poses(draw)):
        left, top, right, bottom = p.image.getbbox()
        pixels = np.asarray(p.image.crop((left, top, right, bottom)))[:, :, :3]
        for i, colour in enumerate(rgb):
            y, x = np.where((pixels == colour).all(axis=2))
            if len(x):
                tracks[i, frame] = (
                    (x.mean() + left) / CLOSE - AX,
                    (y.mean() + top) / CLOSE - AY,
                )
    return tracks


class MoorScenes(unittest.TestCase):
    def test_artwork_stays_inside_sheet_and_feet_clear_every_path(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            roads = [
                (LineString(rings[0]), ROAD[tags["highway"]] / 2)
                for tags, rings in json.load(source)
                if tags.get("highway") in ROAD
            ]
        for key, _, _, site, _, draw in SCENES:
            with self.subTest(scene=key):
                contact = np.zeros((SIZE * CLOSE,) * 2, bool)
                for p in poses(draw):
                    left, top, right, bottom = p.image.getbbox()
                    self.assertGreater(
                        min(left, top, SIZE * CLOSE - right, SIZE * CLOSE - bottom),
                        CLOSE,
                    )
                    contact |= (np.asarray(p.image)[:, :, 3] > 0) & (
                        np.asarray(p.height) <= 4
                    )
                pixels = np.argwhere(contact)[:, ::-1] / CLOSE - (AX, AY)
                offsets = np.array([inverse(x, y, 0) for x, y in pixels]) - inverse(
                    0, 0, 0
                )
                patch = MultiPoint(offsets + site).convex_hull
                self.assertGreater(
                    min(path.distance(patch) - r for path, r in roads), 0.8
                )

    def test_peat_leaves_cut_is_caught_and_rides_above_the_passenger(self):
        cart, turf, nose = motion(peat, CART, "#bac955", "#fb9181")
        lift = np.flatnonzero(np.isfinite(turf[:, 0]))
        passenger = np.flatnonzero(np.isfinite(nose[:, 0]))
        self.assertLess(turf[lift[0], 0], -2)
        self.assertGreater(turf[lift[0], 1], -1)
        self.assertLess(np.nanmin(turf[: passenger[0], 1]), -6)
        self.assertGreater(len(passenger), 10)
        self.assertGreater(np.ptp(cart[passenger, 0]), 3)
        self.assertLess(np.max(np.abs(nose[passenger, 0] - cart[passenger, 0])), 0.8)
        self.assertTrue(np.all(turf[passenger, 1] < nose[passenger, 1] - 0.7))
        self.assertLess(np.linalg.norm(cart[0] - cart[-1]), 0.1)

    def test_cat_jumps_only_as_the_bale_reverses(self):
        cat, straw = motion(tabby, GINGER, "#efbb50")
        self.assertGreater(np.ptp(straw[:, 0]), 5)
        height = straw[:, 1] - cat[:, 1]
        jump = np.flatnonzero(height > 5)
        self.assertGreater(len(jump), 5)
        self.assertLess(len(jump), 12)
        self.assertTrue(np.all(np.diff(jump) == 1))
        self.assertLessEqual(abs(int(height.argmax()) - int(straw[:, 0].argmax())), 1)
        self.assertLess(np.linalg.norm(cat[-1] - cat[0]), 0.3)

    def test_duck_rises_to_the_left_splashes_to_the_right_then_returns(self):
        duck, drops = motion(wheel, DUCK, "#cefff6")
        x, y = duck.T
        splash = np.flatnonzero(np.isfinite(drops[:, 0]))
        self.assertLess(x.argmin(), y.argmin())
        self.assertGreater(np.ptp(y), 4)
        self.assertGreater(np.ptp(x), 6)
        self.assertLess(y.argmin(), splash[0])
        self.assertGreater(x[splash[0]], 2)
        self.assertLess(np.max(np.linalg.norm(np.diff(duck, axis=0), axis=1)), 1.2)
        self.assertLess(np.linalg.norm(duck[-1] - duck[0]), 0.25)

    def test_mouse_stays_with_its_sock_on_both_sides_of_the_pole(self):
        sock, ears = motion(laundry, SOCK, "#f99e99")
        self.assertLess(ears[:, 0].min(), -2.5)
        self.assertGreater(ears[:, 0].max(), 2.5)
        self.assertLess(np.abs(sock[:, 0] - ears[:, 0]).max(), 1.6)
        self.assertTrue(np.all(ears[:, 1] < sock[:, 1]))
        self.assertLess(np.linalg.norm(ears[-1] - ears[0]), 0.5)
