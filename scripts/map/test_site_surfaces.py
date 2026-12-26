"""Location and size checks for the non-animated ground illustration."""

import gzip
import json
import unittest

import site_surfaces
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

    def test_paved_joints_do_not_enter_a_building_or_hole_in_the_source(self):
        from ground_surfaces import surfaces

        records, index = surfaces()
        for kind, piece in site_surfaces.yards():
            if piece.is_empty:
                continue
            self.assertTrue(
                any(
                    Polygon(records[i][1][0], records[i][1][1:])
                    .buffer(0.001)
                    .covers(piece)
                    for i in index.query(piece)
                    if records[i][0] in {"hardstanding", "light-paving"}
                ),
                (kind, piece.bounds),
            )
