"""Measure contacts in the painted scenes and verify the four grass clearings."""

import gzip
import json
import unittest

import numpy as np
from cosmic_scenes import (
    CHEESE,
    DROPS,
    FLEECE,
    PETAL,
    SCENES,
    SHELL,
    SPACE,
    cheese_landing,
    pit_stop,
    sunflower,
    woolly_jump,
)
from encounters import FRAMES
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, GOLD, Paint
from PIL import ImageColor
from shapely import LineString, Point, Polygon
from sources import ROOT


def samples(painter, frame, *colours):
    art = Paint(CLOSE)
    painter(art, frame / FRAMES)
    rgb = np.asarray(art.image)[:, :, :3]
    for colour in colours:
        mask = np.all(rgb == ImageColor.getrgb(colour), axis=2)
        yield np.argwhere(mask)[:, ::-1] / CLOSE - (AX, AY)


class MeadowStories(unittest.TestCase):
    def test_sites_fit_the_meadows_and_stay_clear_of_lanes_and_streams(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            ways = json.load(source)
        meadows = [
            Polygon(rings[0], rings[1:])
            for tags, rings in ways
            if tags.get("landuse") == "meadow"
        ]
        lines = [
            LineString(rings[0])
            for tags, rings in ways
            if tags.keys() & {"highway", "railway", "waterway"}
        ]
        for key, _, _, site, _, _ in SCENES:
            with self.subTest(scene=key):
                anchor = Point(site)
                clearing = anchor.buffer(10)
                self.assertTrue(any(area.contains(clearing) for area in meadows))
                self.assertGreater(min(line.distance(anchor) for line in lines), 20)

    def test_saucer_lands_before_the_cheese_rises_and_returns_it(self):
        initial, airborne = samples(cheese_landing, 0, CHEESE, SPACE)
        waiting, landed = samples(cheese_landing, 13, CHEESE, SPACE)
        wedge, dome = samples(cheese_landing, 27, CHEESE, SPACE)
        returned, departing = samples(cheese_landing, 47, CHEESE, SPACE)
        self.assertLess(airborne[:, 1].max(), -8)
        self.assertAlmostEqual(landed[:, 1].max(), 0, delta=0.4)
        np.testing.assert_array_equal(initial, waiting)
        self.assertLess(abs(wedge[:, 1].max() - dome[:, 1].min()), 0.4)
        self.assertLess(abs(wedge[:, 0].mean() - dome[:, 0].mean()), 0.5)
        np.testing.assert_array_equal(initial, returned)
        self.assertLess(departing[:, 1].max(), -8)

    def test_three_pump_strokes_inflate_the_shell_before_the_sprint(self):
        shells = [
            next(samples(pit_stop, frame, SHELL)) for frame in (0, 5, 15, 25, 36, 47)
        ]
        widths = [np.ptp(points[:, 0]) for points in shells]
        # In native pixels the resting shell fits below a knee and even
        # the inflated shell is shorter than the mechanic's pump.
        self.assertTrue(0.65 < widths[0] < 1.15)
        self.assertTrue(1.7 < widths[3] < 2.3)
        self.assertGreater(min(np.diff(widths[:4])), 0.24)
        self.assertLess(widths[4], widths[3] / 2)
        head, pole = samples(pit_stop, 36, "#7dcc9f", "#74523c")
        self.assertLess(abs(head[:, 0].max() - pole[:, 0].mean()), 0.25)
        self.assertGreater(shells[4][:, 0].mean() - shells[3][:, 0].mean(), 8)
        self.assertAlmostEqual(
            shells[-1][:, 0].mean(), shells[0][:, 0].mean(), delta=0.25
        )

    def test_the_gardener_waters_the_bud_then_the_bloom_waters_the_gardener(self):
        watering, bud = samples(sunflower, 10, DROPS, PETAL)
        flower = next(samples(sunflower, 23, PETAL))
        shower, bending = samples(sunflower, 35, DROPS, PETAL)
        self.assertGreater(watering[:, 0].min(), 0)
        self.assertGreater(bud[:, 1].min() - flower[:, 1].min(), 12)
        self.assertGreater(flower[:, 0].mean() - bending[:, 0].mean(), 4)
        self.assertLess(shower[:, 0].min(), -5.5)
        self.assertLess(shower[:, 1].max(), -5.5)

    def test_fleece_catches_in_the_hoop_while_the_bell_travels_with_the_sheep(self):
        for frame in (0, 12, 21, 26, 47):
            wool, bell = samples(woolly_jump, frame, FLEECE, GOLD)
            centre = np.median(wool, axis=0)
            if frame in (0, 47):
                self.assertLess(centre[0], -4.2)
                self.assertLess(bell[:, 0].mean(), -2.8)
            else:
                self.assertLess(abs(centre[0]), 0.5)
                self.assertLess(centre[1], -3.5)
                if frame == 12:
                    self.assertLess(bell[:, 1].mean(), -2.8)
                else:
                    self.assertGreater(bell[:, 0].mean(), 2.8)
                    self.assertGreater(bell[:, 1].mean(), -1.4)
