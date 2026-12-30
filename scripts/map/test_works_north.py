"""Clearances and visible stock on both sides of the Kißlegg railway."""

import gzip
import json
import unittest

import numpy as np
from roads import surfaces
from roof_observations import observed_meshes
from shapely import LineString, MultiPoint, Polygon, union_all
from sources import ROOT
from test_industry_details import floor_panels, regional_sample
from test_realschule import patch
from venue_survey import foreground
from works_north import SOLAR, precast, solar_hall


class Stolzenseeweg(unittest.TestCase):
    def test_railway_close_views_keep_both_sides_of_the_line(self):
        # A plain wall over the precast stock on the north side and the
        # large solar bank south of the railway.
        for zoom in (4, 5, 6):
            with self.subTest(zoom=zoom):
                wall = regional_sample(zoom, 2361, -680)
                self.assertGreater(wall.min(), 180)
                glass = regional_sample(zoom, 2466, -220)
                self.assertGreater(glass[2] - glass[0], 28)

    def test_paved_yards_do_not_imply_doors(self):
        # Short end towards the road, casting bay and long south wall.
        for plane, grade in ((0, 0.1), (35.5, 0.6), (49.7, 0.6)):
            self.assertEqual(len(floor_panels(precast(), plane, grade=grade)), 0)

    def test_precast_stock_leaves_the_pavement_and_railway_clear(self):
        features = json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        path = union_all(
            [
                Polygon(points)
                for tags, parts in features
                if str(tags.get("osm_id")) == "42887687"
                for kind, points in surfaces(tags, parts[0])
                if kind == "sidewalk"
            ]
        )
        railway = union_all(
            [
                LineString(line)
                for tags, parts in features
                if tags.get("railway") == "rail"
                for line in parts
                if len(line) > 1
            ]
        )
        works = union_all(
            [MultiPoint(p[:, :2]).convex_hull for p, *_ in precast().faces]
        )
        self.assertGreater(works.distance(path), 1.5)
        self.assertGreater(works.distance(railway), 30)

    def test_rear_silos_and_higher_casting_bay(self):
        # nDOM1 puts the back row above the roofline. The raised casting
        # span is about 2.8 m higher than the neighbouring 20.23 m roof.
        for x, y, height in (
            (2021, -764, 31),
            (2069, -777, 30.5),
            (2291, -841, 29),
            (2325, -844, 27),
            (2354, -754, 23),
            (2384, -710, 17.7),
        ):
            with self.subTest(x=x):
                roof = foreground(x, y, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(roof, height, atol=0.36)

    def test_castings_are_open_across_the_geometry_cell_boundary(self):
        # A DN 2000 opening reveals its far inner wall about 0.78 m below
        # the rim at the centre of the screen ellipse. The second stack
        # straddles the y=-512 seam between two regional geometry packs.
        for x, y, level in ((2243.5, -590.8, 12.41), (2193.23, -511.68, 12.19)):
            with self.subTest(y=y):
                depth = foreground(
                    x, y, np.array([-0.5, 0, 0.5]), np.array([-2.5, 0, 2.5])
                )
                np.testing.assert_allclose(depth[[0, 2]], level, atol=0.08)
                np.testing.assert_allclose(depth[1], level - 0.78, atol=0.1)

    def test_solar_banks_leave_the_existing_roof_and_two_light_strips_intact(self):
        installed = union_all(
            [
                Polygon(p)
                for fields in observed_meshes()[SOLAR].values()
                for points, _, _, lift in fields
                if lift == 0.06
                for p in points.reshape(-1, 4, 2)
            ]
        )
        extra = union_all([Polygon(p[:, :2]) for p, *_ in solar_hall().faces])
        self.assertGreater(extra.distance(installed), 0.25)
        for x, y, level in (
            (2466, -220, 16.39),
            (2607, -182, 16.42),
            (2482, -305, 16.37),
            (2404, -187, 16.39),
        ):
            with self.subTest(x=x):
                roof = foreground(x, y, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(roof, level, atol=0.02)
                for zoom in (2, 3):
                    glass = patch(zoom, x, y).mean((0, 1))
                    self.assertGreater(glass[2] - glass[0], 22)
                    self.assertGreater(
                        patch(zoom, 2444, -208).mean() - glass.mean(), 80
                    )
