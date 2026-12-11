"""Placement and handoffs for the market game."""

import json
import unittest

import numpy as np
from market_scene import APPLE, FRAMES, RIBBON, SITE, market
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, Paint
from PIL import ImageColor
from region_sources import inverse
from roads import ROAD
from shapely import LineString, Polygon
from sources import OSM, ROOT


def poses():
    for frame in range(FRAMES):
        p = Paint(CLOSE)
        market(p, frame / FRAMES)
        yield np.asarray(p.image)


class MarketTests(unittest.TestCase):
    def test_entire_miniature_fits_market_paving_and_leaves_the_footpaths_open(self):
        y, x = np.where(np.logical_or.reduce([pose[:, :, 3] > 0 for pose in poses()]))
        # Project the entire sprite's bounding rectangle to the ground. This
        # deliberately reserves more room than just the stall's footings.
        offsets = [
            inverse(u / CLOSE - AX, v / CLOSE - AY, 0)
            for u, v in (
                (x.min(), y.min()),
                (x.max(), y.min()),
                (x.max(), y.max()),
                (x.min(), y.max()),
            )
        ]
        patch = Polygon(np.array(offsets) - inverse(0, 0, 0) + SITE)
        paving = json.loads((ROOT / "data/forecourts.json").read_text())
        square = next(p["rings"] for p in paving if p["name"] == "Rathausplatz")
        self.assertTrue(Polygon(square[0], square[1:]).covers(patch))
        ways = json.loads(OSM.read_text())
        self.assertTrue(
            any(
                tags.get("amenity") == "marketplace" and Polygon(pts).covers(patch)
                for tags, pts, _ in ways
            )
        )
        for tags, pts, _ in ways:
            if tags.get("highway") in ROAD:
                self.assertGreater(
                    LineString(pts).distance(patch), ROAD[tags["highway"]] / 2
                )

    def test_apple_crosses_to_the_hat_stays_in_it_and_returns_before_the_loop(self):
        # Measure actual painted pixels, independently of the motion curves.
        def centre(image, colour):
            y, x = np.where(
                np.all(image[:, :, :3] == ImageColor.getrgb(colour), axis=2)
            )
            self.assertGreater(len(y), 5)
            return np.array([x.mean(), y.mean()]) / CLOSE

        centres = [(centre(image, APPLE), centre(image, RIBBON)) for image in poses()]
        apple, ribbon = np.array(centres).transpose(1, 0, 2)
        caught = np.linalg.norm(apple - ribbon, axis=1) < 0.65
        self.assertGreaterEqual(caught.sum(), 6)
        self.assertTrue(np.all(np.diff(np.flatnonzero(caught)) == 1))
        self.assertGreater(apple[caught, 0].min() - apple[0, 0], 3.5)
        self.assertLess(np.linalg.norm(apple[0] - apple[-1]), 0.12)
        self.assertLess(np.abs(np.diff(apple[:, 0])).max(), 0.8)
