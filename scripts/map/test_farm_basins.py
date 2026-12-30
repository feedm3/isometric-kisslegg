"""Published heights, outlines and illumination of low farm structures."""

import unittest
import zipfile

import numpy as np
from facades import STORAGE
from farm_basins import SITES, model
from landscape import draw_buildings, model_points, survey_models
from raster import project
from region_scene import SpatialIndex, Terrain
from region_sources import BOUNDS, filepath
from shapely import MultiPoint, Point, Polygon, contains_xy
from sources import ORIGIN, canopy_grid
from venue_survey import foreground

TILES = ((561, 5290), (563, 5290), (563, 5292), (565, 5288))


def circle(seed, diameter, terrain):
    """Construct a level 9 m survey roof without the local LGL archives."""
    angle = np.arange(72) * np.pi / 36
    xy = np.column_stack((np.cos(angle), np.sin(angle))) * (diameter / 2)
    roof = np.column_stack((xy, np.full(len(angle), 9.0)))
    shadows = SpatialIndex()
    obj = model((seed, [(2, [roof])], 0, 9), terrain, shadows)
    return obj, Polygon(shadows.items[0][1])


class FarmBasins(unittest.TestCase):
    def test_painted_scale_and_recess_at_base_and_close_zoom(self):
        for seed, diameter, size, drop in (
            (1861776444, 12.32, (46.8, 29.3), 0.0),
            (1594144562, 16.30, (61.9, 42.2), 1.1),
        ):
            obj, _ = circle(seed, diameter, lambda x, y: np.zeros_like(x))
            for d in (2, 16):
                with self.subTest(seed=seed, density=d):
                    depth = np.full((64 * d, 72 * d), -10000, np.float32)
                    rgb = np.zeros((*depth.shape, 3), np.uint8)
                    draw_buildings(rgb, depth, [obj], offset=(2012, 1504), density=d)
                    y, x = np.where(depth > -10000)
                    extent = (np.ptp(x) + 1) / d, (np.ptp(y) + 1) / d
                    np.testing.assert_allclose(extent, size, atol=0.5)
                    centre = depth[32 * d, 36 * d]
                    self.assertAlmostEqual(depth.max() - centre, drop, delta=0.1)

    def test_shadow_shortens_on_the_uphill_side(self):
        def slope(x, y):
            return x * 0.06 + y * 0.03

        _, cast = circle(1594144562, 16.3, slope)
        # A 1.3 m edge on flat ground reaches east to 8.86 m. Here the
        # exposed east wall is only about 0.81 m tall.
        for x, covered in ((8.40, True), (8.75, False), (-8.25, False)):
            self.assertEqual(cast.covers(Point(project(x, 0, slope(x, 0)))), covered)

    @unittest.skipUnless(
        all(
            filepath(product, *tile).exists()
            for tile in TILES
            for product in ("terrain", "buildings", "canopy")
        ),
        "requires the local LGL DGM1, LoD2 and nDOM1 archives",
    )
    def test_only_low_storage_objects_keep_their_exact_survey_ring(self):
        terrain = Terrain(TILES)
        seen = set()
        for e, n in TILES:
            terrain.add(e, n)
            with zipfile.ZipFile(filepath("canopy", e, n)) as source:
                heights = canopy_grid(source, e, n)
            offset = np.array([e, n]) * 1000 - ORIGIN[:2]
            with zipfile.ZipFile(filepath("buildings", e, n)) as source:
                for survey in survey_models(source, BOUNDS):
                    seed, faces, *_ = survey
                    if seed not in SITES:
                        continue
                    seen.add(seed)
                    with self.subTest(seed=seed):
                        self.assertIn(faces.function, STORAGE)
                        ring = next(r[0][:, :2] for kind, r in faces if kind == 2)
                        obj = model(survey, terrain.at, SpatialIndex())
                        hull = MultiPoint(model_points(obj)[:, :2]).convex_hull
                        self.assertTrue(hull.equals(Polygon(ring)))
                        inside = Polygon(ring - offset).buffer(-0.45)
                        l, b, r, t = np.rint(inside.bounds).astype(int)
                        y, x = np.mgrid[b:t, l:r]
                        samples = heights[y, x][contains_xy(inside, x + 0.5, y + 0.5)]
                        self.assertLessEqual(np.percentile(samples, 90), 2)
        self.assertEqual(seen, SITES.keys())

    def test_published_depth_at_flat_covers_and_open_centres(self):
        # Fixed projected witnesses in the delivered cells. DGM1 + nDOM1
        # elevations above the 640 m camera datum, rounded to decimetres.
        for u, v, height in (
            (-5807, 6177, 19.1),  # Unterriedgarten, west of the dome
            (-5735, 6115, 16.6),
            (-6458, 6372, 15.4),
            (-5474, 9661, 9.4),  # Ried, visible side beside the crown
            (-5441, 9676, 8.8),
            (7151, 8246, 2.8),  # Waffenried
            (-128, 9487, 13.0),  # Au
            (9555, 7939, 11.0),  # Unterhorgen
            (9505, 7968, 12.0),
            (9545, 7989, 11.2),
            (6041, 12248, 14.4),  # Feld
        ):
            with self.subTest(u=u, v=v):
                field = foreground(u, v, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(field, height, atol=0.4)

    def test_rear_rims_stand_above_the_open_centres(self):
        # Heights sampled around the DOP20 ring, independent of the bed.
        for u, v, height in (
            (-128, 9465, 13.7),
            (9555, 7916, 12.2),
            (9505, 7946, 12.8),
            (6041, 12226, 16.3),
        ):
            with self.subTest(u=u, v=v):
                rim = foreground(u, v, np.array([-0.5, 0, 0.5]), np.array([0]))
                np.testing.assert_allclose(rim, height, atol=0.25)
