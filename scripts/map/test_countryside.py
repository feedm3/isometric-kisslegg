"""Hydrology, survey and raster witnesses in local metres and native pixels."""

import unittest
import xml.etree.ElementTree as ET

import countryside as land
import numpy as np
import wetlands
from countryside_survey import field_patches, field_tone, records
from PIL import Image
from shapely import LineString, Point, Polygon, box, union_all
from sources import ROOT


class CountryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paint = [(group, Polygon(x[0], x[1:])) for group, x in land.channels()]

    def test_four_surface_arms_meet_lautersee_under_the_leaves(self):
        lake = land.lautersee()
        drains = union_all(
            [p for k, p in self.paint if k == "drain" and p.intersects(lake)]
        )
        mouths = drains.intersection(lake.boundary)
        # Intersections of the LGL axes with the OSM bank, independently of
        # the more variable outline of the summer vegetation.
        for point in [
            (-1012.86, -1574.96),
            (-1083.27, -1486.75),
            (-1043.81, -1476.43),
            (-1098, -1626.36),
        ]:
            self.assertLess(mouths.distance(Point(point)), 0.2, point)
        self.assertFalse(
            any(k == "brook" and p.distance(lake) < 100 for k, p in self.paint)
        )
        self.assertLess(drains.intersection(lake).area, 0.01)

    def test_no_channel_crosses_open_water(self):
        water = union_all(land.bodies().geometries).difference(wetlands.stands())
        # Allow the 28 cm simplification tolerance on long edges.
        interior = water.buffer(-0.3)
        for group, p in self.paint:
            self.assertFalse(interior.intersects(p), (group, p.bounds))

    def test_no_synthetic_connector_or_buried_pipe(self):
        ids = {row[0] for row in land.survey()["water"]}
        self.assertNotIn("DEBWB0010000R0m8", ids)  # ebene -1
        self.assertNotIn("DEBWB0010001b6NG", ids)  # virtual connector
        # A field head tapers to zero. A culvert holds its width to the portal.
        strip = land.ribbon(LineString([(0, 0), (60, 0)]), 1, [True, False])
        self.assertFalse(strip.contains(Point(1, 0.5)))
        self.assertTrue(strip.contains(Point(59, 0.5)))

    def test_no_cyan_spokes_in_lautersee_meadows(self):
        # Native-pixel windows across four former ditch strokes in the
        # regional raster fallback, well outside the wet fringe.
        for x, y in [(550, 5721), (1022, 5580), (1173, 5646), (1271, 5765)]:
            with Image.open(
                ROOT / f"public/map/region/3/{x // 256}/{y // 256}.webp"
            ) as tile:
                i, j = x % 256 * 2, y % 256 * 2
                rgb = np.asarray(tile, dtype=int)[j - 21 : j + 22, i - 21 : i + 22]
                self.assertLess((rgb[:, :, 2] - rgb[:, :, 0]).max(), 35, (x, y))

    def test_direction_requires_vegetation_and_repeated_contrast(self):
        field = box(0, 0, 96, 96)
        rgb = np.full((96, 96, 3), [80, 140, 63], np.uint8)
        green = np.ones((96, 96), bool)
        origin = np.zeros(2, int)
        self.assertIsNone(field_tone(field, rgb, green, origin)[2])
        rgb[:, ::6] = [65, 103, 54]
        self.assertEqual(field_tone(field, rgb, green, origin)[2], 0)
        self.assertEqual(
            abs(field_tone(field, rgb.transpose(1, 0, 2), green, origin)[2]), 90
        )
        green[:, :60] = False
        self.assertIsNone(field_tone(field, rgb, green, origin))

    def test_in_field_colour_stays_clear_of_tree_shadows_and_a_bare_yard(self):
        plot = box(300, -100, 440, 0)
        origin = np.array([300, -100])
        image = np.full((100, 140, 3), [92, 116, 67], np.uint8)
        green = np.ones((100, 140), bool)
        image[15:80, 10:50, 1] = 135
        image[15:80, 60:90, 1] = 55
        image[15:80, 98:130] = 145
        green[15:80, 98:130] = False
        patches = [
            (sign, Polygon(r))
            for sign, r in field_patches(plot, 116, image, green, origin)
        ]
        self.assertTrue(
            any(sign == 1 and p.contains(Point(330, -60)) for sign, p in patches)
        )
        for _, patch in patches:
            self.assertTrue(plot.contains(patch))
            self.assertFalse(patch.intersects(box(360, -85, 430, -20)))

    def test_swaths_stop_at_the_headland_and_at_an_internal_hole(self):
        field = box(12, 4, 125, 92).difference(box(60, 33, 75, 65))
        marks = [(k, Polygon(r[0], r[1:])) for k, r in land.swaths(field, -19, 3)]
        self.assertGreater(sum(k.startswith("rut-") for k, _ in marks), 4)
        for _, mark in marks:
            self.assertTrue(field.buffer(-4.3).covers(mark))

    def test_inland_brush_marks_leave_the_island_dry(self):
        water = land.pool_at(976, -3096)
        island = Polygon(water.interiors[0])
        glints = []
        for name, r in land.small_waters():
            if name in {"water-glint", "water-blue", "water-glass"}:
                paint = Polygon(r[0], r[1:])
                self.assertFalse(island.intersects(paint))
                if name == "water-glint" and water.intersects(paint):
                    glints.append(paint)
        self.assertTrue(glints)
        self.assertTrue(water.buffer(-2).covers(union_all(glints)))

    def test_partial_wfs_page_cannot_replace_the_survey(self):
        page = ET.fromstring(
            '<FeatureCollection numberMatched="2"><member/></FeatureCollection>'
        )
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            records("fiona", page)
