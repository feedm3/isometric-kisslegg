"""Verify the settings and prop handoffs of the four northern encounters."""

import gzip
import json
import unittest

import numpy as np
from encounters import FRAMES
from forest_scenes import (
    BRASS,
    PAPER,
    SCENES,
    circus,
    frog_prince,
    mole_post,
)
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, Paint
from PIL import ImageColor
from raster import project
from roads import ROAD
from shapely import LineString, Point, Polygon
from sources import ROOT
from venue_survey import SPAN, cell, world


def samples(painter, frame, *colours):
    p = Paint(CLOSE)
    painter(p, frame / FRAMES)
    pixels = np.asarray(p.image)
    for shade in colours:
        solid = (pixels == ImageColor.getrgb(shade) + (255,)).all(axis=2)
        yield np.argwhere(solid)[:, ::-1] / CLOSE - (AX, AY)


class ForestScenes(unittest.TestCase):
    def test_sites_fit_water_and_pasture_and_avoid_paths(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            ways = json.load(source)
        roads = [
            (LineString(rings[0]), ROAD[tags["highway"]] / 2)
            for tags, rings in ways
            if tags.get("highway") in ROAD
        ]
        habitats = {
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

    def test_ten_walks_fit_the_woodland_and_leave_trunks_and_paths_clear(self):
        folder = ROOT / "public/map/encounters/wald-dinos"
        with gzip.open(folder / "herd.pack") as source:
            animals = json.load(source)["routes"]
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            ways = json.load(source)
        woodland = next(
            polygon
            for tags, rings in ways
            if tags.get("landuse") == "forest"
            if (polygon := Polygon(rings[0], rings[1:])).contains(Point(-1246, 1726))
        )
        paths = [
            LineString(rings[0]).buffer(ROAD[tags["highway"]] / 2)
            for tags, rings in ways
            if tags.get("highway") in ROAD
        ]
        self.assertEqual(len(animals), 10)
        self.assertGreaterEqual(
            sum(a["id"].startswith("sauropod-") for a in animals), 2
        )
        self.assertIn("t-rex", {a["id"] for a in animals})
        trails = []
        for animal in animals:
            with self.subTest(animal=animal["id"]):
                track = np.array(animal["track"])[:, :2]
                route = LineString([world(p) for p in [*track, track[0]]])
                self.assertGreater(route.length, 30)
                self.assertTrue(woodland.covers(route.buffer(2)))
                self.assertFalse(
                    any(path.intersects(route.buffer(2)) for path in paths)
                )
                self.assertTrue(all(route.distance(other) > 4 for other in trails))
                trails.append(route)
                stride = np.linalg.norm(np.diff(route.coords, axis=0), axis=1)
                self.assertLess(max(stride), 1.05 * np.mean(stride))
                for col, row in np.unique(np.floor(track / SPAN).astype(int), axis=0):
                    for x, y, *_ in cell(col, row)[1]:
                        trunk = Point(world((x + col * SPAN, y + row * SPAN)))
                        self.assertGreater(route.distance(trunk), 1.9)

    def test_walking_meshes_keep_scale_and_ground_contact(self):
        folder = ROOT / "public/map/encounters/wald-dinos"
        with gzip.open(folder / "herd.pack") as source:
            herd = json.load(source)
        for animal in herd["routes"]:
            name = animal["id"]
            with gzip.open(folder / f"{name}.pack") as source:
                detail = json.load(source)
            for mesh in (animal["base"], detail):
                with self.subTest(animal=name):
                    poses = (
                        np.array(mesh["poses"]).reshape(len(mesh["poses"]), -1, 3)
                        / 1000
                    )
                    poses[1:] += poses[0]
                    standing = (
                        poses[0] + np.array(mesh["standing"]).reshape(-1, 3) / 1000
                    )
                    soles = standing[:, 2] < 0.05
                    self.assertGreater(np.ptp(standing[soles, 1]), 0.25)
                    self.assertFalse(np.any(np.array(mesh["neck"])[soles]))
                    if name.startswith("sauropod"):
                        self.assertGreater(np.ptp(standing[soles, 0]), 3)
                        bite = np.array(mesh["bite"]).reshape(-1, 3)
                        self.assertFalse(np.any(bite[soles]))
                        self.assertGreater(np.max(bite[:, 0]), 400)
                    feet = poses[:, :, 2].min(axis=1)
                    self.assertLess(np.abs(feet).max(), 0.05)
                    # Measure the actual soles across a complete stride. Planted
                    # vertices should cancel forward travel, including at wrap.
                    ground = poses[:, :, 2] < 0.01
                    self.assertGreater(poses[:, ground.any(axis=0), 2].max(), 0.08)
                    planted = ground & np.roll(ground, -1, axis=0)
                    self.assertTrue(planted.any(axis=1).all())
                    travel = len(animal["track"]) / (
                        animal["samplesPerMetre"] * animal["cycles"] * len(poses)
                    )
                    delta = np.roll(poses[:, :, 0], -1, axis=0) - poses[:, :, 0]
                    self.assertLess(np.median(np.abs(delta[planted] + travel)), 0.002)
                    length = np.ptp(poses[:, :, 0], axis=1).mean()
                    if name == "sauropod-1":
                        self.assertAlmostEqual(length, 23, delta=0.7)
                        height = poses[:, :, 2].max(axis=1).mean()
                        self.assertAlmostEqual(height, 13.27, delta=0.45)
                        # Same upright projection as the surveyed trees.
                        rise = project(0, 0, 0)[1] - project(0, 0, height)[1]
                        self.assertAlmostEqual(rise, 40, delta=1)
                    if name == "t-rex":
                        self.assertAlmostEqual(length, 12.34, delta=0.45)

    def test_frog_lifts_the_crown_only_after_the_tongue_reaches_it(self):
        waiting, tongue = samples(frog_prince, 13, BRASS, "#ee7284")
        worn, tongue_back = samples(frog_prince, 27, BRASS, "#ee7284")
        returned = next(samples(frog_prince, 47, BRASS))
        self.assertLess(tongue[:, 0].min(), -0.5)
        self.assertLess(np.linalg.norm(tongue[:, None] - waiting, axis=2).min(), 0.15)
        self.assertLess(worn[:, 1].max(), -1.36)
        self.assertLess(worn[:, 0].mean(), -0.86)
        self.assertEqual(len(tongue_back), 0)
        np.testing.assert_array_equal(returned, waiting)

    def test_hen_keeps_both_feet_above_egg_at_either_end_of_the_rope(self):
        for frame, direction in ((12, 1), (36, -1)):
            white, feet = samples(circus, frame, PAPER, "#c67727")
            egg = white[(white[:, 1] > -1.2) & (white[:, 1] < -0.15)]
            self.assertGreater(egg[:, 0].mean() * direction, 1.04)
            self.assertLess(abs(egg[:, 1].min() - feet[:, 1].max()), 0.17)
            centre = egg[:, 0].mean()
            toes = feet[feet[:, 1] > -1.45]
            self.assertLess(toes[:, 0].min(), centre - 0.13)
            self.assertGreater(toes[:, 0].max(), centre + 0.13)

    def test_letter_goes_underground_and_returns_above_both_noses(self):
        def envelope(frame):
            paper = next(samples(mole_post, frame, PAPER))
            return paper[np.abs(paper[:, 0]) < 1.6]

        letter = envelope(0)
        self.assertLess(letter[:, 0].mean(), -0.84)
        self.assertLess(len(envelope(16)), 3)  # Eye highlights only.
        self.assertGreater(envelope(30)[:, 0].mean(), 0.84)
        noses = next(samples(mole_post, 39, "#f48e8e"))
        self.assertGreater(np.ptp(noses[:, 0]), 1.5)
        self.assertLess(envelope(39)[:, 1].min(), noses[:, 1].min() - 1.2)
        np.testing.assert_array_equal(letter, envelope(47))
