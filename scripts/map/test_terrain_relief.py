import unittest

import numpy as np
import site_surfaces
from countryside import FIELDS
from dgm025 import Dgm025Grid
from ground_surfaces import COLORS as PAVING
from inspection_ground import TownGround
from landscape import PALETTE
from PIL import ImageColor
from roads import COLORS
from terrain_relief import relief_material, terrain_relief


class TerrainRelief(unittest.TestCase):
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
