"""Verify the settings and prop handoffs of the four northern encounters."""

import gzip
import json
import unittest

import numpy as np
from encounters import FRAMES
from forest_scenes import (
    BRASS,
    DINO,
    HAT,
    PAPER,
    SCENES,
    circus,
    dinosaurs,
    frog_prince,
    mole_post,
)
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, Paint
from PIL import ImageColor
from roads import ROAD
from shapely import LineString, Point, Polygon
from sources import ROOT


def samples(painter, frame, *colours):
    p = Paint(CLOSE)
    painter(p, frame / FRAMES)
    pixels = np.asarray(p.image)
    for shade in colours:
        solid = (pixels == ImageColor.getrgb(shade) + (255,)).all(axis=2)
        yield np.argwhere(solid)[:, ::-1] / CLOSE - (AX, AY)


class ForestScenes(unittest.TestCase):
    def test_sites_fit_woodland_water_and_pasture_and_avoid_paths(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            ways = json.load(source)
        roads = [
            (LineString(rings[0]), ROAD[tags["highway"]] / 2)
            for tags, rings in ways
            if tags.get("highway") in ROAD
        ]
        habitats = {
            dinosaurs: ("landuse", "forest"),
            frog_prince: ("natural", "water"),
            circus: ("landuse", "meadow"),
            mole_post: ("landuse", "meadow"),
        }
        for key, _, _, site, _, painter in SCENES:
            with self.subTest(scene=key):
                tag, expected = habitats[painter]
                ground = Point(site).buffer(5)
                self.assertTrue(
                    any(
                        Polygon(rings[0], rings[1:]).covers(ground)
                        for tags, rings in ways
                        if tags.get(tag) == expected
                    )
                )
                self.assertGreater(
                    min(line.distance(ground) - width for line, width in roads), 10
                )

    def test_cap_lands_on_the_taller_dinosaur_before_flying_back(self):
        first = next(samples(dinosaurs, 0, HAT))
        hat, brim, longneck = samples(dinosaurs, 24, HAT, "#993c36", DINO)
        flying = next(samples(dinosaurs, 36, HAT))
        returned = next(samples(dinosaurs, 47, HAT))
        self.assertGreater(first[:, 0].mean() - hat[:, 0].mean(), 6)
        head = longneck[longneck[:, 1] < -8]
        self.assertAlmostEqual(head[:, 0].mean(), brim[:, 0].mean(), delta=0.4)
        self.assertAlmostEqual(head[:, 1].min(), brim[:, 1].max(), delta=0.2)
        self.assertLess(flying[:, 1].max(), hat[:, 1].min() - 0.6)
        np.testing.assert_array_equal(first, returned)

    def test_frog_lifts_the_crown_only_after_the_tongue_reaches_it(self):
        waiting, tongue = samples(frog_prince, 13, BRASS, "#ee7284")
        worn, tongue_back = samples(frog_prince, 27, BRASS, "#ee7284")
        returned = next(samples(frog_prince, 47, BRASS))
        self.assertLess(tongue[:, 0].min(), -2)
        self.assertLess(np.linalg.norm(tongue[:, None] - waiting, axis=2).min(), 0.15)
        self.assertLess(worn[:, 1].max(), -5.9)
        self.assertLess(worn[:, 0].mean(), -3.8)
        self.assertEqual(len(tongue_back), 0)
        np.testing.assert_array_equal(returned, waiting)

    def test_hen_keeps_both_feet_above_egg_at_either_end_of_the_rope(self):
        for frame, direction in ((12, 1), (36, -1)):
            white, feet = samples(circus, frame, PAPER, "#c67727")
            egg = white[(white[:, 1] > -4) & (white[:, 1] < -0.5)]
            self.assertGreater(egg[:, 0].mean() * direction, 3.6)
            self.assertLess(abs(egg[:, 1].min() - feet[:, 1].max()), 0.35)
            centre = egg[:, 0].mean()
            toes = feet[feet[:, 1] > -4.1]
            self.assertLess(toes[:, 0].min(), centre - 0.45)
            self.assertGreater(toes[:, 0].max(), centre + 0.45)

    def test_letter_goes_underground_and_returns_above_both_noses(self):
        def envelope(frame):
            paper = next(samples(mole_post, frame, PAPER))
            return paper[np.abs(paper[:, 0]) < 7]

        letter = envelope(0)
        self.assertLess(letter[:, 0].mean(), -3.5)
        self.assertLess(len(envelope(16)), 10)  # Eye highlights only.
        self.assertGreater(envelope(30)[:, 0].mean(), 3.5)
        noses = next(samples(mole_post, 39, "#f48e8e"))
        self.assertGreater(np.ptp(noses[:, 0]), 6)
        self.assertLess(envelope(39)[:, 1].min(), noses[:, 1].min() - 5)
        np.testing.assert_array_equal(letter, envelope(47))
