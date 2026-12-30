"""Street widths and clearances in the ground pass shared by the two maps."""

import gzip
import json
import unittest

import numpy as np
import road_details
import side_streets
from regional_traffic import RESERVATION_SOURCES
from shapely import LineString, Point, Polygon, contains_xy, get_parts, union_all
from skatepark import PAD
from sources import ROOT
from tree_vegetation import vegetation


class StreetGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            cls.axes = {
                tags["osm_id"]: LineString(parts[0])
                for tags, parts in json.load(source)
                if tags.get("highway") and len(parts[0]) > 1
            }
        # Go through the index consumed by both rasterizers. A missing
        # registration would leave grass in several of the samples below.
        records, _ = road_details.paint()

        def layer(*kinds):
            return union_all(
                [
                    Polygon(rings[0])
                    for key, rings in records
                    if key.removeprefix("road-") in kinds
                ]
            )

        cls.paving = layer("local", "shared")
        cls.kerbs = layer("curb")
        cls.grass = layer("island-grass")
        cls.sidewalk = layer("sidewalk")
        cls.shoulder = layer("sealed")
        cls.marks = layer("mark")

    def test_paved_shoulders_stop_before_the_adjoining_gardens_and_garages(self):
        # Paired DOP20 observations, one in the widening and one beyond it.
        for street, inside, outside in (
            ("Achweg", (165, -105), (161, -101)),
            ("Stifterweg", (440, -129), (435, -132)),
            ("Buchenweg", (1019, -225), (1024, -229)),
            ("Eichenweg", (759, -342), (759, -346)),
            ("Felix-Uhl-Weg", (-122, -633), (-122, -628)),
            ("Hochgratweg", (-260, -889), (-259, -893)),
            ("Sperberweg", (889, 126), (883, 132)),
            ("Max-Planck-Weg", (315, 527), (320, 530)),
            ("Alpenstraße", (-506, 164), (-508, 169)),
            ("Fürst-Erich-Straße", (-716, 110), (-720, 111)),
            ("Paul-Moser-Straße", (146, -339), (154, -339)),
        ):
            with self.subTest(street=street):
                self.assertTrue(self.paving.covers(Point(inside).buffer(0.7)))
                self.assertGreater(self.paving.distance(Point(outside)), 1.5)

    def test_alpenstrasse_south_apron_meets_the_bend(self):
        # A continuous strip of paving north of the two parked cars on
        # DOP20. The lane turns away from this edge towards the north.
        beds, _ = side_streets.road_beds([{"ways": [35172590]}])
        surface = union_all([beds[35172590], self.paving, self.kerbs, self.shoulder])
        strip = LineString([(-501.5, 156.25), (-496.2, 157.05)])
        self.assertTrue(surface.covers(strip.buffer(0.35, cap_style="flat")))
        self.assertGreater(surface.distance(Point(-499, 153)), 0.5)

    def test_no_new_kerb_across_a_road_mouth_or_path(self):
        for way, half_width in (
            (74564949, 2.4),  # Achweg and the onward footway
            (74564942, 0.7),
            (116634230, 0.7),  # Buchenweg diagonal
            (35172590, 2.4),  # Alpenstraße bend
            (365552780, 1.4),  # Emmelhofer Straße boarding loop
            (110310963, 0.7),
            (79326775, 1.4),  # School approach and parking aisles
            (993479000, 1.4),
            (342128073, 1.4),
            (342128074, 1.4),
            (342128076, 1.4),
        ):
            with self.subTest(way=way):
                lane = self.axes[way].buffer(half_width, cap_style="flat")
                self.assertLess(lane.intersection(self.kerbs).area, 0.01)
                self.assertLess(lane.intersection(self.grass).area, 0.01)

    def test_stop_approaches_do_not_paint_over_the_main_roads(self):
        self.assertTrue(self.shoulder.covers(Point(917, -1110).buffer(1)))
        self.assertTrue(self.sidewalk.covers(Point(900, -1123).buffer(0.4)))
        work = union_all([self.paving, self.sidewalk, self.shoulder, self.marks])
        for way, half_width in (
            (32596471, 3.65),  # Wangener Straße
            (1353100945, 3.4),  # Emmelhofer Straße, both ends of the loop
            (995805568, 3.4),
            (995805569, 3.4),
        ):
            with self.subTest(way=way):
                lane = self.axes[way].buffer(half_width, cap_style="flat")
                self.assertTrue(lane.disjoint(work))

    def test_the_stolzenseeweg_tree_sits_inside_a_continuous_turning_loop(self):
        tree = Point(565.5, 808.7)
        self.assertTrue(self.grass.covers(tree.buffer(3.2)))
        lane = tree.buffer(11.5) - tree.buffer(7.5)
        self.assertTrue(self.paving.covers(lane))
        self.assertTrue(lane.disjoint(self.grass))
        self.assertGreater(self.paving.distance(Point(561, 824)), 2)

    def test_school_stop_and_planting_keep_the_boarding_and_skating_space(self):
        furniture = json.loads((ROOT / "data/osm/street-furniture.json").read_text())
        pole = next(Point(row[2:4]) for row in furniture if row[0] == 926443765)
        self.assertTrue(self.sidewalk.covers(pole.buffer(0.6)))
        self.assertGreater(self.paving.distance(pole), 0.8)
        self.assertGreater(self.paving.distance(PAD), 0.2)
        self.assertTrue(self.paving.covers(Point(808, -80).buffer(1.5)))
        self.assertTrue(self.paving.covers(Point(257, 132.5).buffer(1)))
        self.assertGreater(self.marks.area, 20)
        self.assertTrue(self.paving.covers(self.marks))
        for y in (-95, -105, -115):
            across = LineString([(807, y), (869, y)])
            beds = get_parts(across.intersection(self.grass))
            np.testing.assert_allclose(
                [bed.length for bed in beds], [6, 6, 2, 2.7], atol=0.6
            )

    def test_wide_bed_ends_keep_the_surveyed_school_trees_off_the_paving(self):
        # Trunk positions from the regional tree survey. Straight dividers
        # miss the groups at the ends, even when their midpoints line up.
        for root in (
            (830.5, -82.5),
            (827.5, -86.5),
            (848.5, -85.9),
            (861.5, -86.3),
            (816.1, -126.5),
            (843.5, -126.5),
            (850, -125.8),
            (864, -125.6),
            (868.4, -126.2),
        ):
            with self.subTest(root=root):
                self.assertTrue(self.grass.covers(Point(root).buffer(0.35)))

    def test_new_verges_are_backed_by_infrared_and_clear_of_reserved_traffic(self):
        green, surveyed = vegetation(565, 5292)
        obstacles = []
        for kind, points in side_streets.paint():
            area = Polygon(points)
            if kind in ("kerb-light", "dry-grass"):
                obstacles.append(area)
            if kind != "island-grass":
                continue
            x, y, east, north = map(round, area.bounds)
            i, j = np.meshgrid(np.arange(x, east), np.arange(y, north))
            inside = contains_xy(area, i + 0.5, j + 0.5)
            cells = (j[inside] + 1000, i[inside] + 1000)
            with self.subTest(bounds=area.bounds):
                self.assertTrue(surveyed[cells].all())
                self.assertGreater(green[cells].mean(), 0.55)

        verges = union_all(obstacles)
        for path in RESERVATION_SOURCES:
            with np.load(path) as data, self.subTest(traffic=path.stem):
                blocked = verges.buffer(float(data["radius"].max()))
                positions = data["xy"].reshape(-1, 2)
                self.assertFalse(contains_xy(blocked, *positions.T).any())
