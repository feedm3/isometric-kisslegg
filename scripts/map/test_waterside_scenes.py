"""Check the habitat and the contact beats in the three water stories."""

import gzip
import json
import unittest

import numpy as np
from neighbourhood import CLOSE
from neighbourhood_art import Paint
from PIL import ImageColor
from shapely import Point, Polygon
from sources import ROOT
from venue_survey import pixel, world
from waterside_scenes import SCENES, angling, frog_escape, stick_tug
from wetlands import stands


def positions(draw, *colours):
    """Measure painted details in native pixels, including across the loop boundary."""
    markers = [ImageColor.getrgb(c) for c in colours]
    for i in range(48):
        p = Paint(CLOSE)
        draw(p, i / 48)
        rgb = np.asarray(p.image)[:, :, :3]
        yield [np.argwhere((rgb == c).all(axis=2))[:, ::-1] / CLOSE for c in markers]


class WatersideTests(unittest.TestCase):
    def test_sites_fit_the_right_lake_and_avoid_other_actors(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            lakes = [
                Polygon(r[0], r[1:])
                for tags, r in json.load(source)
                if tags.get("natural") == "water"
            ]
        actors = [
            row[:2]
            for path in (ROOT / "public/map/atlas-residents/cells").glob("*.json")
            for row in json.loads(path.read_text())
        ]
        self.assertTrue(actors)
        outline = Polygon(
            json.loads((ROOT / "src/data/footprint.json").read_text())["outline"]
        )
        # Independent points inside the Zellersee, Lautersee and pond by Burg.
        witnesses = {
            angling: (-274, -169),
            frog_escape: (-1053, -1544),
            stick_tug: (-1628, 1155),
        }
        for key, _, _, site, _, draw in SCENES:
            with self.subTest(scene=key):
                (lake,) = [
                    lake for lake in lakes if lake.contains(Point(witnesses[draw]))
                ]
                self.assertTrue(lake.contains(Point(site).buffer(8)))
                self.assertGreater(stands().distance(Point(site)), 8)
                uv = pixel(site)
                self.assertTrue(outline.contains(Point(uv).buffer(30)))
                self.assertGreater(
                    np.linalg.norm(actors - np.array(uv), axis=1).min(), 40
                )

    def test_published_grebes_swim_clear_of_reeds(self):
        birds = [
            site
            for site in json.loads(
                (ROOT / "src/data/resident-discoveries.json").read_text()
            )
            if site["id"].startswith("haubentaucher-")
        ]
        self.assertTrue(
            {"haubentaucher-0-0", "haubentaucher-0-2"} <= {b["id"] for b in birds}
        )
        for bird in birds:
            with self.subTest(site=bird["id"]):
                self.assertGreater(stands().distance(Point(world(bird["point"]))), 3.5)

    def test_fish_jumps_past_the_float_and_back_into_the_water(self):
        flight = []
        for fish, bobber in positions(angling, "#c5e0dc", "#e64230"):
            self.assertTrue(len(bobber))
            if len(fish):
                centre = fish.mean(axis=0)
                self.assertGreater(np.linalg.norm(centre - bobber.mean(axis=0)), 1.5)
                flight.append(centre)
        self.assertGreater(len(flight), 5)
        self.assertLess(len(flight), 15)
        flight = np.array(sorted(flight, key=lambda xy: -xy[0]))
        self.assertGreater(np.ptp(flight[:, 0]), 7)
        self.assertLess(
            flight[len(flight) // 2, 1], min(flight[0, 1], flight[-1, 1]) - 2.5
        )

    def test_bill_hits_the_old_leaf_after_the_frog_has_jumped(self):
        poses = list(positions(frog_escape, "#b7d748", "#e5ab37"))
        leaf = poses[-7][0].mean(axis=0)
        frog, bill = max(poses, key=lambda pose: pose[1][:, 1].max())
        self.assertLess(np.linalg.norm(bill - leaf, axis=1).min(), 0.39)
        self.assertGreater(frog[:, 0].min() - leaf[0], 1.24)
        self.assertLess(frog[:, 1].mean(), leaf[1] - 0.73)

    def test_twig_follows_both_muzzles_until_the_kit_slips(self):
        held = []
        released = []
        for noses, branch in positions(stick_tug, "#352c2a", "#be8e51"):
            left, right = noses[:, 0].min(), noses[:, 0].max()
            self.assertLess(abs(left - branch[:, 0].min()), 0.6)
            if right - left > 4:
                gap = right - branch[:, 0].max()
                if gap < 0.6:
                    held.append(left)
                elif gap > 3:
                    released.append(right)
        self.assertGreater(len(held), 10)
        self.assertGreater(np.ptp(held), 1.2)
        self.assertGreater(len(released), 5)
