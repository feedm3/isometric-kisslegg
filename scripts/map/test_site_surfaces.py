"""Location and size checks for the non-animated ground illustration."""

import gzip
import json
import unittest

import ground_surfaces
import numpy as np
import site_surfaces
from landscape import GroundWindow
from PIL import Image, ImageColor
from shapely import Point, Polygon, box, union_all
from shapely.affinity import rotate, translate
from sources import ROOT


class Sites(unittest.TestCase):
    def test_bay_surfaces_and_dividers_stop_at_the_lot(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            lots = [
                Polygon(r[0], r[1:])
                for t, r in json.load(source)
                if t.get("amenity") == "parking"
            ]
        rows = list(site_surfaces.parking())
        for point in [(-905, -1289), (1, -313)]:
            (lot,) = [p for p in lots if p.contains(Point(point))]
            marks = [(k, p) for k, p in rows if p.distance(lot) < 14]
            self.assertGreater(sum(k == "bay-stripe" for k, p in marks), 0)
            if point == (-905, -1289):
                self.assertGreater(sum(k == "bay-stripe" for k, p in marks), 150)
            self.assertTrue(lot.covers(union_all([p for k, p in marks])))
            self.assertLess(union_all([p for k, p in marks]).area, lot.area * 0.8)

    def test_ground_never_restripes_an_animated_shopping_row(self):
        from shopping import BAY_PITCH, SITES

        rows = list(site_surfaces.parking())
        ink = union_all([p for k, p in rows if k in {"bay-stripe", "bay-divider"}])
        concrete = union_all([p for k, p in rows if k == "bay-concrete"])
        for key, site in SITES.items():
            for x, y, mask in site["rows"]:
                # Include visitor spaces and the full approach side of each car.
                area = box(
                    x - 2.4, y - 1.4, x + 2.4, y + (len(mask) - 1) * BAY_PITCH + 1.4
                )
                area = translate(
                    rotate(area, site["angle"], origin=(0, 0)), *site["origin"]
                )
                self.assertFalse(area.intersects(ink), (key, area.bounds))
                if key == "feneberg":
                    self.assertTrue(concrete.covers(area), area.bounds)

    def test_tennis_clearance_and_the_grass_inside_the_outdoor_ring(self):
        layers = list(site_surfaces.courts())
        tennis = next(p for k, p in layers if k == "tennis")
        self.assertTrue(tennis.contains(Point(-130, -230)))
        self.assertAlmostEqual(tennis.area, 23.77 * 10.97, places=3)
        loop = next(p for k, p in layers if k == "sand-track")
        self.assertFalse(loop.intersects(Point(-2339, -183).buffer(10)))
        self.assertTrue(loop.exterior.distance(Point(-2339, -183)) > 20)

    def test_friedrich_list_strasse_has_one_uninterrupted_loading_apron(self):
        # A continuous 58 m transect in DOP20, across eight former bands.
        # Check the ground before objects and shadows, down to fine joints.
        window = GroundWindow(1070, -1968, 1128, -1966, 16)
        image = Image.new("RGB", (58 * 16, 2 * 16))
        ground_surfaces.paint(image, window)
        ground_surfaces.paint(
            image, window, site_surfaces.surfaces, site_surfaces.COLORS
        )
        asphalt = ImageColor.getrgb(ground_surfaces.COLORS["hardstanding"])
        self.assertEqual(image.getcolors(), [(image.width * image.height, asphalt)])

    def test_exported_asphalt_keeps_the_grade_without_dark_stripes(self):
        from test_realschule import patch
        from venue_survey import pixel

        # These points in alternating dark and light strips have comparable
        # measured slopes. Allow for compression and the change in grade.
        for zoom in (2, 3):
            samples = [
                patch(zoom, *pixel((x, -1967))).mean((0, 1))
                for x in (1071, 1079, 1095, 1103, 1119, 1127)
            ]
            self.assertLess(np.ptp(samples, axis=0).max(), 5, (zoom, samples))
