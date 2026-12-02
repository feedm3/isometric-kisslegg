"""Check published paving against independently surveyed land uses and clear yards."""

import gzip
import json
import unittest

from ground_surfaces import surfaces
from PIL import Image
from shapely import LineString, Point, Polygon, box, union_all
from sources import ROOT


class ForecourtWitnesses(unittest.TestCase):
    def test_paved_forecourts_and_palace_lawn(self):
        # Native ground coordinates use DGM1 elevation. The shoulder sample
        # at the Rathaus is under parked vehicles in the orthophoto.
        samples = {
            "Rathausplatz centre": (1765.6, 1134.6, True),
            "Rathausplatz roadside shoulder": (1802.6, 1105.0, True),
            "Fire station west apron": (2415.9, 686.8, True),
            "Palace lawn": (1779.4, 1013.7, False),
        }
        for folder, span, density in [("3", 256, 2), ("inspection", 64, 16)]:
            for name, (x, y, paved) in samples.items():
                with self.subTest(tier=folder, site=name):
                    path = (
                        ROOT
                        / f"public/map/{folder}/{int(x // span)}/{int(y // span)}.webp"
                    )
                    with Image.open(path) as tile:
                        red, green, blue = tile.getpixel(
                            (int((x % span) * density), int((y % span) * density))
                        )
                    if paved:
                        self.assertLess(green - blue, 24)
                        self.assertGreater(red, green)
                    else:
                        self.assertGreater(green - blue, 30)
                        self.assertGreater(green, red)


class ResidentialGroundWitnesses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records, cls.index = surfaces()

    def yards_at(self, extent):
        return [
            Polygon(rings[0], rings[1:])
            for i in self.index.query(extent)
            for kind, rings in [self.records[i]]
            if kind in {"hardstanding", "light-paving"}
        ]

    def test_l330_overpass_does_not_leave_a_second_road_on_the_ground(self):
        # The DOP20 shows the 7.5 m carriageway above the railway here.
        deck = LineString([(-1991.3, 913.6), (-2038.7, 876.4)]).buffer(
            3.75, cap_style="flat"
        )
        self.assertLess(union_all(self.yards_at(deck)).intersection(deck).area, 1)

    def test_inferred_paving_respects_both_cemetery_boundaries(self):
        features = json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        cemeteries = [
            Polygon(rings[0], rings[1:])
            for tags, rings in features
            if tags.get("landuse") == "cemetery" or tags.get("amenity") == "grave_yard"
        ]
        for site in [Point(-448, 443), Point(2682, -3296)]:
            with self.subTest(site=site):
                boundary = next(shape for shape in cemeteries if shape.covers(site))
                self.assertLess(
                    union_all(self.yards_at(boundary)).intersection(boundary).area, 1
                )

    def test_residential_gardens_and_paved_approaches(self):
        extent = box(540, 60, 990, 610)
        yards = self.yards_at(extent)
        coverage = union_all(yards)
        # Clear vegetation in the CIR and colour photographs around four
        # detached houses. All four gardens previously formed one paved block
        # or lay within its nearby companion polygons.
        for point in [(810, 312), (763, 161), (867, 393), (624, 193)]:
            with self.subTest(garden=point):
                disk = Point(point).buffer(2)
                self.assertLess(coverage.intersection(disk).area, disk.area * 0.05)
        # The same neighbourhood contains wide paved approaches. These
        # two-metre disks lie within the sunlit or shaded hardstanding.
        for point in [(615, 391), (720, 493), (647, 449)]:
            with self.subTest(paving=point):
                disk = Point(point).buffer(2)
                self.assertGreater(coverage.intersection(disk).area, disk.area * 0.7)

    def test_large_work_yards_and_parking_areas(self):
        # Four-metre disks on visible hardstanding in the colour orthophoto.
        # These sites include a dairy farm, a public car park and works yards
        # inside larger OSM residential areas.
        sites = [
            (-563, 82),
            (-334, 864),
            (777, -157),
            (714, -167),
            (359, 112),
            (381, 322),
            (670, -2932),
            (2074, 2122),
            (-236, -4953),
        ]
        for point in sites:
            with self.subTest(paving=point):
                disk = Point(point).buffer(4)
                surface = union_all(self.yards_at(disk))
                self.assertGreater(surface.intersection(disk).area, disk.area * 0.9)
