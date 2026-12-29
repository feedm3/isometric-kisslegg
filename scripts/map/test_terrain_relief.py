import unittest

import numpy as np
import site_surfaces
from countryside import FIELDS
from dgm025 import Dgm025Grid
from ground_surfaces import COLORS as PAVING
from inspection_ground import TownGround
from landscape import PALETTE
from PIL import ImageColor
from raster import project
from roads import COLORS
from terrain_relief import relief_material, terrain_relief
from town_ground import TownProjection


class TerrainRelief(unittest.TestCase):
    def test_steep_bank_projects_onto_its_slope_instead_of_the_upper_terrace(self):
        # On this 120% grade a guess at 8 m alternates between the flats
        # on either side of the bank. Visible points are on the slope.
        levels = np.clip(7 + 1.2 * (np.arange(2000) - 999.5), 5, 9)
        height = np.broadcast_to(levels[:, None], (2000, 2000))
        east, north = np.meshgrid([-4, 0, 4], [-0.2, 0, 0.2])
        z = 7 + 1.2 * north
        u, v = project(east, north, z)
        projection = TownProjection(height)
        e, n, depth, _ = projection.project(u, v)
        np.testing.assert_allclose(e, east, atol=0.001)
        np.testing.assert_allclose(n, north, atol=0.001)
        np.testing.assert_allclose(depth, z, atol=0.001)
        # Ordinary zooms process a scan line with a scalar screen y.
        _, _, line, _ = projection.project(u[1, 1:2], v[1, 1])
        self.assertAlmostEqual(line[0], 7, places=3)

    def test_receding_bank_converges_even_when_estimates_do_not_alternate(self):
        # The camera ray crosses this 68% downslope exactly once.
        levels = np.clip(11 - 0.68 * (np.arange(2000) - 999.5), 4, 14)
        projection = TownProjection(np.broadcast_to(levels[:, None], (2000, 2000)))
        north = np.array([-2.0, 0, 2])
        z = 11 - 0.68 * north
        east, n, depth, _ = projection.project(*project(0, north, z))
        np.testing.assert_allclose(east, 0, atol=0.001)
        np.testing.assert_allclose(n, north, atol=0.001)
        np.testing.assert_allclose(depth, z, atol=0.001)

    def test_foreground_bank_hides_a_level_road_on_the_far_side(self):
        levels = np.clip(10 - 2 * (np.arange(2000) - 999.5), 8, 12)
        projection = TownProjection(np.broadcast_to(levels[:, None], (2000, 2000)))
        # A ray to the 8 m road also intersects the top of a 12 m bank
        # towards the camera. The two flats are separated by a 200% grade.
        u, v = project(np.array([0.0]), np.array([2.0]), 8)
        _, north, depth, _ = projection.project(u, v)
        self.assertLess(north[0], -2.0)
        self.assertAlmostEqual(depth[0], 12, places=3)

    def test_a_ridge_between_grid_edges_blocks_the_road_behind_it(self):
        # A saddle over the centre metre. The ray from the viewer clears
        # both edges but crosses the raised diagonal twice near 12 m.
        height = np.full((2000, 2000), 8.0)
        height[999:1001, 999:1001] = [[11.2, 13.7], [12.84, 10.34]]
        u, v = project(np.array([0.0]), np.array([0.0]), 12.0)
        east, north, depth, _ = TownProjection(height).project(u, v)
        self.assertTrue(12.07 < depth[0] < 12.09)
        self.assertTrue(-0.5 < north[0] < 0)
        np.testing.assert_allclose(project(east, north, depth), (u, v), atol=0.001)

    def test_a_common_grade_and_height_offset_produce_no_detail(self):
        axes = -8 + (np.arange(64) + 0.5) * 0.25
        east, north = np.meshgrid(axes, axes)

        def base(x, y):
            return 0.18 * x - 0.08 * y

        survey = Dgm025Grid(base(east, north) + 0.24, -8, -8)
        query = np.array([-3.5, 0, 3.5])
        np.testing.assert_array_equal(terrain_relief(survey, base, query, 0), 0)

    def test_a_submetre_ditch_shows_faces_and_a_darker_bottom(self):
        axes = -8 + (np.arange(64) + 0.5) * 0.25
        east, _ = np.meshgrid(axes, axes)
        survey = Dgm025Grid(-0.4 * np.exp(-((east / 0.40) ** 2)), -8, -8)
        light = terrain_relief(survey, lambda x, y: 0, np.array([-0.65, 0, 0.65]), 0)
        self.assertLess(light[0], -0.015)
        self.assertLess(light[1], -0.015)
        self.assertGreater(light[2], 0.04)

    def test_centimetre_variation_on_a_flat_field_is_suppressed(self):
        axes = -8 + (np.arange(64) + 0.5) * 0.25
        east, north = np.meshgrid(axes, axes)
        survey = Dgm025Grid(0.02 * np.sin(7 * east) * np.sin(4 * north), -8, -8)
        samples = np.linspace(-4, 4, 128)
        np.testing.assert_array_equal(
            terrain_relief(survey, lambda x, y: 0, *np.meshgrid(samples, samples)), 0
        )

    def test_survey_boundary_and_missing_samples_fall_back_to_base_light(self):
        axes = -8 + (np.arange(64) + 0.5) * 0.25
        east, north = np.meshgrid(axes, axes)
        heights = 0.5 * east
        heights[(east > -1) & (east < 1) & (north > -1) & (north < 1)] = np.nan
        survey = Dgm025Grid(heights, -8, -8)
        light = terrain_relief(survey, lambda x, y: 0, np.array([-4, 0, 6, 8]), 0)
        self.assertGreater(light[0], 0.07)
        self.assertEqual(light[1], 0)
        self.assertGreater(light[2], 0)
        self.assertLess(light[2], light[0] / 2)
        self.assertEqual(light[3], 0)

    def test_relief_respects_the_actual_water_and_pavement_palette(self):
        def colours(values):
            return np.array([ImageColor.getrgb(value) for value in values], np.uint8)

        protected = [PALETTE["water"], PALETTE["parking"], "#85bdb6", "#8d8c7c"]
        protected.extend(site_surfaces.COLORS.values())
        np.testing.assert_array_equal(
            relief_material(colours([*protected, *PAVING.values(), *COLORS.values()])),
            0,
        )
        land = [PALETTE[key] for key in ("grass", "farmland", "wood", "meadow")]
        np.testing.assert_array_equal(
            relief_material(colours([*land, *FIELDS.values()])), 1
        )

    def test_filtered_edges_between_track_and_meadow_keep_a_gradual_fade(self):
        track, meadow = map(
            ImageColor.getrgb, (COLORS["track-grass"], PALETTE["meadow"])
        )
        mixed = np.linspace(track, meadow, 17).round().astype(np.uint8)
        fade = relief_material(mixed)
        self.assertTrue(np.all(np.diff(fade) >= 0))
        self.assertGreater(np.count_nonzero((fade > 0) & (fade < 1)), 1)

    def test_padded_relief_keeps_the_unpadded_occlusion_depth(self):
        x = np.arange(2000, dtype=np.float32) - 1000
        heights = np.broadcast_to(8 + x * 0.06, (2000, 2000))
        survey = Dgm025Grid(np.full((64, 64), 8, np.float32), -8, -8)
        ground = TownGround(heights, [], [], [], survey)
        _, depth = ground.render(2040, 1504, 16, 2)
        _, detailed_depth = ground.render(2040, 1504, 16, 2, (128, 128, 3968, 2944))
        self.assertGreater(float(np.ptp(depth)), 0.1)
        np.testing.assert_array_equal(detailed_depth, depth)
