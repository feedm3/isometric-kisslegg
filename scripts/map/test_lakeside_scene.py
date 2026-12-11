"""Location, clearance and animated water contact at the Obersee."""

import gzip
import json
import unittest

import numpy as np
from lakeside_scene import SCENES, at
from neighbourhood_art import Paint
from pose_stream import read_poses
from shapely import Point, Polygon
from sources import ROOT
from venue_survey import pixel, world


class LakesideTests(unittest.TestCase):
    def test_platform_stays_on_the_surveyed_deck_and_clear_of_swimmers(self):
        # The WMS image has a pixel size of 20 cm and a north-west corner
        # at (565692, 5294208). The platform centre is at (405, 305).
        deck = Point(world(np.add(pixel(SCENES[0][3]), at(0, 0))))
        self.assertLess(deck.distance(Point(-227, 1147)), 1)
        # Allow room for the entire jump, the wave and the ring.
        water = deck.buffer(9)
        region = json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        self.assertTrue(
            any(
                Polygon(rings[0], rings[1:]).contains(water)
                for tags, rings in region
                if tags.get("natural") == "water"
            )
        )
        beach = json.loads((ROOT / "src/data/venues/strandbad.json").read_text())
        poses = read_poses(ROOT / "public/map/strandbad/actors.bin")
        swimmers = [
            route for route in beach["routes"] if route["id"].startswith("swimmer-")
        ]
        self.assertTrue(swimmers)
        for route in swimmers:
            start = route["offset"]
            path = poses[start : start + route["length"], :2] / beach["positionScale"]
            self.assertGreater(min(water.distance(Point(world(v))) for v in path), 2)

    def test_swimmer_resurfaces_at_splash_before_returning_to_the_ladder(self):
        draw = SCENES[0][-1]
        caps = []
        foam = []
        for i in range(48):
            painter = Paint(6)
            draw(painter, i / 48)
            rgb = np.asarray(painter.image)[:, :, :3]
            y, x = np.where((rgb == [252, 102, 63]).all(axis=2))
            caps.append(np.array([x.mean(), y.mean()]) / painter.d if len(x) else None)
            foam.append(np.count_nonzero((rgb == [244, 255, 255]).all(axis=2)))
        below = [i for i, cap in enumerate(caps) if cap is None]
        self.assertGreater(len(below), 1)
        self.assertEqual(len(below), below[-1] - below[0] + 1)
        self.assertIn(np.argmax(foam), below)
        entry = caps[below[0] - 1]
        surface = caps[below[-1] + 1]
        self.assertLess(np.linalg.norm(surface - entry), 2.5)
        # From the water the swimmer has to travel across to the ladder
        # and climb up onto the deck before taking the next jump.
        back = np.array(caps[below[-1] + 1 :])
        self.assertGreater(back[:, 0].max() - surface[0], 10)
        self.assertGreater(surface[1] - back[:, 1].min(), 9)
