"""Verify the shipped camera and actor assets against each other and the atlas."""

import gzip
import json
import unittest

from shapely.geometry import Point, Polygon
from sources import ROOT


class GliderDeliveryTests(unittest.TestCase):
    def test_follow_track_matches_fleet_and_fits_visible_land(self):
        manifest = json.loads((ROOT / "src/data/gliders.json").read_text())
        pack = json.loads(
            gzip.decompress((ROOT / "public/map/gliders/flight.bin").read_bytes())
        )
        self.assertEqual(
            [m["name"] for m in manifest["fleet"]], [m["name"] for m in pack["models"]]
        )
        self.assertEqual(len(manifest["track"]), len(pack["attitudes"]))
        outline = json.loads((ROOT / "src/data/footprint.json").read_text())["outline"]
        land = Polygon(outline)
        for x, y in manifest["track"]:
            self.assertTrue(land.contains(Point(x, y)), (x, y))
            self.assertTrue(
                any(
                    l <= x - 38 and t <= y - 38 and r >= x + 38 and b >= y + 38
                    for l, t, r, b in manifest["bounds"]
                ),
                (x, y),
            )
