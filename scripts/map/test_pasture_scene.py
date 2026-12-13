"""Ground clearance and animal contact on the Oberriedgarten pasture."""

import gzip
import json
import unittest

import numpy as np
from neighbourhood import CLOSE
from neighbourhood_art import AX, Paint
from pasture_scene import BREAST, FRAMES, SCENES, SNOUT
from PIL import ImageColor
from shapely import Point, Polygon
from sources import ROOT


class PastureTests(unittest.TestCase):
    def test_pasture_has_room_for_both_animals(self):
        # Identify OSM way 1222562119 by an independent point on the grass
        # north-east of the barn. The regional extract retains landuse only.
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            meadows = [
                Polygon(rings[0], rings[1:])
                for tags, rings in json.load(source)
                if tags.get("landuse") == "meadow"
            ]
        (pasture,) = [p for p in meadows if p.contains(Point(-2280, -352))]
        self.assertTrue(pasture.covers(Point(SCENES[0][3]).buffer(10)))

    def test_bird_rides_the_moving_muzzle_then_springs_clear(self):
        def centre(image, colour):
            y, x = np.where(np.all(image == ImageColor.getrgb(colour), axis=2))
            if colour == SNOUT:
                # Only the calf is to the right of the gap between the animals.
                calf = x > (AX + 1) * CLOSE
                y, x = y[calf], x[calf]
            self.assertGreater(len(y), 2 if colour == BREAST else 5)
            return np.array([x.mean(), y.mean()]) / CLOSE

        centres = []
        draw = SCENES[0][-1]
        for i in range(FRAMES):
            p = Paint(CLOSE)
            draw(p, i / FRAMES)
            rgb = np.asarray(p.image)[:, :, :3]
            centres.append([centre(rgb, BREAST), centre(rgb, SNOUT)])
        bird, nose = np.array(centres).transpose(1, 0, 2)
        offset = bird - nose
        perched = np.flatnonzero(
            (abs(offset[:, 0]) < 0.45) & (offset[:, 1] < -0.30) & (offset[:, 1] > -0.65)
        )
        self.assertEqual(len(perched), 11)
        self.assertTrue(np.all(np.diff(perched) == 1))
        self.assertGreater(np.ptp(nose[perched, 1]), 0.3)
        sneeze = perched[-1]
        self.assertGreater(nose[sneeze + 2, 1] - nose[sneeze, 1], 1)
        self.assertLess(bird[sneeze + 2, 1] - bird[sneeze, 1], -2)
        self.assertLess(np.linalg.norm(bird[-1] - bird[0]), 0.12)
        self.assertLess(np.linalg.norm(np.diff(bird, axis=0), axis=1).max(), 1.6)
