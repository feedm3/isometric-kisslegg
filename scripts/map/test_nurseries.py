"""Plant rows, views down the growing tunnel and canopy reconciliation."""

import gzip
import json
import unittest
from unittest.mock import patch

import numpy as np
import nurseries
from farm_bays import Yard, axes
from landscape import draw_buildings, model_points
from nursery_survey import aligned, centres, sample
from raster import project
from region_scene import SpatialIndex
from roads import ROAD
from shapely import LineString, MultiPoint, Polygon, STRtree, box
from sources import ORIGIN, ROOT
from tree_mesh import SILVER, Tree, screen_bounds, tree_faces


def slope(x, y):
    return 17.0 + x * 0.032 - y * 0.021


class GrowingStock(unittest.TestCase):
    def test_isolated_highlights_and_neighbouring_aisles_are_not_rows(self):
        tips = np.array([[0, 0], [0.2, 1.8], [0, 6], [3, 5], [2, 4], [4, 6]])
        self.assertEqual(
            aligned(tips, 90, 0.5).tolist(), [True, True, False, False, False, False]
        )

    def test_a_neighbour_outside_the_bed_cannot_establish_a_row(self):
        middle = np.asarray(nurseries.TILE) * 1000 + 50
        x, y = middle - ORIGIN[:2]
        site = {
            "angle": 0,
            "centre": [x, y],
            "image": [[middle[0] - 10, 0, 0, middle[1] + 10], ""],
            "boundary": box(x - 8, y - 8, x + 8, y + 8).exterior.coords,
        }
        # Both pairs line up, but the second tip lies 40 cm off the bed.
        tips = np.array([[13, 15, 4], [22, 13, 4], [34, 15, 4], [43, 15, 4]])
        plot = [0, 0, 10, 6, 0, 20, 0.54, [0], 0.25]
        with patch("nursery_survey.centres", return_value=tips):
            stock = sample(
                site, plot, np.zeros((100, 100, 3), np.uint8), np.zeros((100, 100))
            )
        self.assertEqual(stock, [[1.8, 0, 4], [3.6, 0, 4]])

    def test_a_blue_reflection_and_a_low_patch_do_not_become_trees(self):
        photo = np.zeros((60, 90, 3), np.uint8)
        height = np.zeros((60, 90), np.float32)
        allowed = np.ones((60, 90), bool)
        for x in (10, 30, 50, 70):
            photo[18:23, x - 2 : x + 3] = [93, 132, 156]
        height[18:23, 8:13] = 4.7
        height[18:23, 28:33] = 19
        height[18:23, 48:53] = 0.9
        height[18:23, 68:73] = 3.5
        allowed[:, 60:] = False
        np.testing.assert_allclose(centres(photo, height, allowed, 30), [[10, 20, 4.7]])

    def test_measured_trees_and_mature_crowns_win_over_new_tips(self):
        # The third tip refines an inferred young crown. Leave a fourth
        # low tree beyond the plantation at its original width and position.
        site = {
            "angle": 0,
            "centre": [0, 0],
            "stock": [[0, 0, 3], [8, 0, 4], [20, 2, 5]],
        }
        measured = [Tree(0, 0, 17, 5, 1, 1, 4)]
        mature = Tree(9, 0, 17, 13, 3, 3, 6)
        other = Tree(41, 0, 17, 3, 1, 1, 5)
        coarse = Tree(20.7, 3, 17, 5, 2, 2, 4)
        with patch.object(nurseries, "register", return_value=[site]):
            result = list(
                nurseries.plant_rows(measured, [coarse, mature, other], slope)
            )
        self.assertEqual(len(result), 3)
        self.assertIn(mature, result)
        self.assertIn(other, result)
        new = next(tree for tree in result if tree.variant >= SILVER)
        self.assertEqual((new.x, new.y, new.height), (20, 2, 5))
        self.assertAlmostEqual(new.z, 17.598)

    def test_tree_tips_fit_their_survey_bounds_and_mobile_budget(self):
        for kind in (SILVER, SILVER + 1):
            tree = Tree(100, 200, 300, 6, 1, 1, kind)
            left, top, right, bottom = screen_bounds(tree)
            faces = tree_faces(kind)
            self.assertLessEqual(sum(len(indices) for _, indices, _ in faces), 24)
            points = np.vstack([v for v, _, _ in faces]) * [1, 1, 6] + [100, 200, 300]
            x, y = project(*points.T)
            self.assertTrue(
                np.all((x >= left) & (x <= right) & (y >= top) & (y <= bottom))
            )
            np.testing.assert_allclose(np.ptp(points, axis=0), [2, 2, 6])

    def test_one_sapling_cannot_erase_a_broad_or_off_centre_tree(self):
        trees = [
            Tree(0, 0, 0, 5, 3, 2, 4),  # insufficient crown area
            Tree(10, 0, 0, 6, 1, 3, 4),  # outside the narrow axis
            Tree(20, 0, 0, 4, 1, 1, 1),  # woodland
            Tree(30, 0, 0, 8, 1, 1, 4),  # rounded mature height
        ]
        xy = np.array([[0, 0], [11.2, 0], [20, 0], [30, 0]])
        removed, keep = nurseries.replacements([], trees, xy, np.ones(4))
        self.assertFalse(removed)
        self.assertFalse(keep.any())

    def test_a_tip_excluded_by_a_preserved_neighbour_no_longer_replaces_a_tree(self):
        small = Tree(0, 0, 0, 5, 2, 2, 4)
        broad = Tree(4, 0, 0, 6, 3, 3, 4)
        xy = np.array([[1.1, 0], [11, 0]])
        for trees in ([small, broad], [broad, small]):
            removed, keep = nurseries.replacements([], trees, xy, np.ones(2))
            self.assertFalse(removed)
            self.assertEqual(keep.tolist(), [False, True])

    def test_stock_keeps_off_roads_and_inside_the_photographed_parcel(self):
        roads = []
        with gzip.open(ROOT / "data/osm/region.json.gz") as stream:
            for tags, curves in json.load(stream):
                if "highway" in tags:
                    width = ROAD.get(tags["highway"], 3)
                    roads.append(LineString(curves[0]).buffer(width / 2))
        index = STRtree(roads)
        for site in nurseries.register():
            points = nurseries.world(site, np.asarray(site["stock"])[:, :2])
            stand = MultiPoint(points)
            self.assertTrue(
                box(*site["image"][0]).contains(MultiPoint(points + ORIGIN[:2]))
            )
            self.assertTrue(Polygon(site["boundary"]).buffer(-1).contains(stand))
            for lane in site["lanes"]:
                self.assertGreater(
                    stand.distance(LineString(nurseries.world(site, lane))), 1.25
                )
            for outline in nurseries.clearings(site):
                self.assertGreater(stand.distance(Polygon(outline)), 1)
            self.assertGreater(
                stand.distance(index.geometries[index.nearest(stand)]), 1
            )


class GrowingTunnel(unittest.TestCase):
    def test_curved_roof_shadow_reaches_only_just_past_the_sunlit_footprint(self):
        site = next(site for site in nurseries.register() if "shelter" in site)
        yard = Yard(site, lambda x, y: np.zeros_like(x))
        nurseries.shelter(yard, site["shelter"], True)
        x, _, y, width, *_ = site["shelter"]
        end = nurseries.world(site, [[x, y - width / 2], [x, y + width / 2]])
        edge = max(project(*end.T, 0)[0])
        outer = max(rect[2] for rect, _ in yard.shadows)
        # Halfway up the arch the shoulder sits 0.17 m in from the edge.
        # It casts 0.28 m past the foot. A box at ridge height casts 0.89 m.
        self.assertAlmostEqual((outer - edge) / 3.8, 0.28, delta=0.02)

    def test_ridge_and_hoops_follow_sloping_terrain(self):
        shadows = SpatialIndex()
        (model,) = nurseries.shelters(slope, shadows)
        xyz = model_points(model)
        altitude = xyz[:, 2] - slope(*xyz[:, :2].T)
        self.assertAlmostEqual(altitude.min(), 0)
        self.assertAlmostEqual(altitude.max(), 2.595)
        self.assertTrue(shadows.items)
        site = next(site for site in nurseries.register() if "shelter" in site)
        self.assertTrue(Polygon(site["boundary"]).contains(MultiPoint(xyz[:, :2])))
        pos = (xyz[:, :2] - site["centre"]) @ axes(site).T
        top = pos[altitude > 2.5]
        self.assertAlmostEqual(np.ptp(top[:, 0]), 63.53)
        self.assertLess(np.ptp(top[:, 1]), 0.01)

    def test_the_ribs_draw_at_both_survey_scales(self):
        (model,) = nurseries.shelters(slope, SpatialIndex())
        site = next(site for site in nurseries.register() if "shelter" in site)
        centre = nurseries.world(site, [-6.7, -59.8])
        x, y = project(*centre, slope(*centre))
        for scale in (1, 8):
            rgb = np.zeros((64 * scale, 64 * scale, 3), np.uint8)
            depth = np.full(rgb.shape[:2], -np.inf)
            draw_buildings(rgb, depth, [model], (x - 32, y - 32), scale)
            cross = np.flatnonzero(rgb[32 * scale, :, 0] > 0)
            self.assertAlmostEqual(len(cross) / scale, 5.6 * 3.8, delta=1)
            self.assertGreater(np.unique(rgb[32 * scale, cross], axis=0).shape[0], 3)
