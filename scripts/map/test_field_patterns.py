"""Witnesses for curved mowing runs, tall fields and wooded field edges."""

import unittest
from unittest.mock import patch

import countryside
import numpy as np
from field_patterns import measure
from garden_cover import field_gaps, woodland_parts
from raster import project
from shapely import Point, Polygon, STRtree, box, union_all


class FieldPatterns(unittest.TestCase):
    def setUp(self):
        self.corner = np.array([-230, 975])
        self.field = box(-230, 975, -60, 1185)
        self.y, self.x = np.indices((210, 170)) + 0.5
        self.green = np.ones(self.x.shape, bool)
        self.height = np.zeros(self.x.shape, np.float32)
        # A bright ridge lies at x=70 in the middle and x=80 near both ends.
        self.bend = np.cos(2 * np.pi * (self.x - 0.0016 * (self.y - 105) ** 2) / 14)

    def sample(self, signal):
        rgb = np.uint8([90, 122, 78] + signal[:, :, None] * 13)
        return measure(self.field, self.green, rgb, self.height, self.corner, 122, None)

    def test_runs_follow_both_bends_instead_of_extending_a_single_bearing(self):
        stands, rows = self.sample(self.bend)
        self.assertFalse(stands)
        light = union_all([p for sign, p in rows if sign > 0])
        dark = union_all([p for sign, p in rows if sign < 0])
        for y, peak in [(25, 80), (105, 70), (185, 80)]:
            self.assertTrue(light.contains(Point(self.corner + [peak, y])))
            self.assertTrue(dark.contains(Point(self.corner + [peak - 7, y])))

    def test_rows_stop_for_internal_holes_and_bare_ground(self):
        self.field = self.field.difference(box(-208, 1006, -126, 1101))
        self.green[:, 65:80] = False
        _, rows = self.sample(self.bend)
        artwork = union_all([shape for _, shape in rows])
        self.assertGreater(artwork.area, 2000)
        self.assertTrue(self.field.buffer(-2).covers(artwork))
        self.assertFalse(artwork.intersects(box(-165, 975, -150, 1185)))

    def test_a_lone_edge_tree_shadows_and_speckle_are_not_rows(self):
        for name, signal in {
            "edge": self.x - 0.25 * self.y > 70,
            "path": np.exp(-((self.x - 0.25 * self.y - 48) ** 2) / 5),
            "shadows": -np.float32(np.hypot(self.x % 24 - 12, self.y % 22 - 11) < 3),
            "speckle": np.random.default_rng(42).standard_normal(self.x.shape),
        }.items():
            with self.subTest(name=name):
                self.assertEqual(self.sample(signal), ([], []))
        self.green[:] = False
        self.assertEqual(self.sample(self.bend), ([], []))

    def test_height_alone_can_reveal_rows_within_a_tall_green_plot(self):
        self.height[:] = 2.4 + 0.22 * self.bend
        stands, rows = self.sample(np.zeros_like(self.bend))
        self.assertEqual(len(stands), 1)
        height, plot = stands[0]
        self.assertAlmostEqual(height, 2.4, delta=0.1)
        self.assertTrue(plot.contains(Point(-150, 1000)))
        self.assertTrue(self.field.contains(plot))
        self.assertGreater(len(rows), 8)
        for _, row in rows:
            self.assertTrue(plot.covers(row))

    def test_only_the_stand_loses_wood_tones_and_tree_crowns_remain(self):
        self.height[:] = 2.65
        self.height[40:80, 40:80] = 8
        stand = box(-195, 995, -140, 1150)
        survey = {
            "fields": [[100, 8, None, [self.field.exterior.coords]]],
            "stands": [[0, 2.6, [stand.exterior.coords]]],
        }
        gaps = field_gaps(survey, self.green, self.height, self.corner)
        remote = box(220, 1250, 425, 1260)
        woods = [self.field, remote]
        result = union_all(list(woodland_parts(woods, STRtree(list(gaps)))))
        self.assertFalse(result.contains(Point(-180, 1100)))
        self.assertTrue(result.contains(Point(-175, 1030)))  # higher crown
        self.assertTrue(result.contains(Point(-125, 1100)))  # same field, outside stand
        self.assertTrue(result.covers(remote))

    def test_wood_cut_keeps_the_grove_without_a_detached_sliver(self):
        grove = box(0, 0, 50, 20)
        edge = box(0.2, -1, 23, 24)
        parts = list(woodland_parts([grove], STRtree([edge])))
        self.assertEqual(len(parts), 1)
        self.assertTrue(parts[0].equals(box(23, 0, 50, 20)))

    def test_a_row_stays_on_the_projected_top_through_a_dip_in_the_field(self):
        outline = [list(box(0, 0, 100, 90).exterior.coords)]
        survey = {
            "fields": [[120, 10, None, outline]],
            "stands": [[0, 2.4, outline]],
            "patches": [],
            "rows": [[0, 1, list(box(40, 0, 48, 62).exterior.coords)]],
        }

        def slope(ring):
            x, y = np.asarray(ring).T
            z = -3 * np.sin(np.pi * x / 100)
            return Polygon(np.column_stack(project(x, y, z)))

        with patch.object(countryside, "survey", return_value=survey):
            layers = {key: slope(rings[0]) for key, rings in countryside.fields()}
        row = layers["stand-light"]
        self.assertGreater(row.area, 3800)
        self.assertTrue(layers["stand"].covers(row))
