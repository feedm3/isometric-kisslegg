"""Measure the jump, the stolen flower and the scale of both encounters."""

import unittest

import numpy as np
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, GOLD, INK, Paint
from PIL import ImageColor
from raster import SCALE, D
from sheep_scenes import BLOOM, CHASSIS, CLOVER, MUZZLE, SCENES, meadow, mower
from world_time import WORLD_LOOP_SECONDS


def pose(draw, phase):
    art = Paint(CLOSE)
    draw(art, phase)
    return np.asarray(art.image)


def points(image, colour=None):
    if colour:
        mask = np.all(image[:, :, :3] == ImageColor.getrgb(colour), axis=2)
    else:
        mask = image[:, :, 3] > 0
    return np.argwhere(mask)[:, ::-1] / CLOSE - (AX, AY)


class SheepScenes(unittest.TestCase):
    def test_painted_animals_and_mower_share_the_map_scale(self):
        # The upper left ewe and lower left lamb both look to the right.
        x, y = points(pose(meadow, 0)).T
        ewe = (x < -4) & (y < 0) & (y > -5)
        lamb = (x < -6) & (x > -10) & (y > 1)
        for mask, length, height in ((ewe, 1.3, 1.0), (lamb, 0.84, 0.66)):
            self.assertAlmostEqual(
                (np.ptp(x[mask]) + 1 / CLOSE) / SCALE, length, delta=0.07
            )
            self.assertAlmostEqual(
                (np.ptp(y[mask]) + 1 / CLOSE) / (SCALE * D), height, delta=0.07
            )
        x = points(pose(mower, 0))[:, 0]
        self.assertAlmostEqual((np.ptp(x[x > 4]) + 1 / CLOSE) / SCALE, 0.74, delta=0.04)

    def test_lamb_clears_the_daisy_in_both_directions(self):
        for frame in (0, 9, 15, 33, 39):
            image = pose(meadow, frame / 48)
            ink = points(image, INK)
            feet = ink[(ink[:, 0] < 1) & (ink[:, 1] > 1)]
            flowers = points(image, GOLD)
            daisy = flowers[(flowers[:, 0] < 0) & (flowers[:, 1] > 3.5)]
            if frame in (9, 33):
                self.assertLess(feet[:, 1].max(), daisy[:, 1].min())
                self.assertAlmostEqual(feet[:, 0].mean(), daisy[:, 0].mean(), delta=0.6)
            else:
                self.assertAlmostEqual(feet[:, 1].max(), 4.7, delta=0.1)
                if frame == 15:
                    self.assertGreater(feet[:, 0].min(), daisy[:, 0].max())
                else:
                    self.assertLess(feet[:, 0].max(), daisy[:, 0].min())

    def test_sheep_gets_the_flower_before_the_robot(self):
        start, bite, recoil, eaten, back = [
            pose(mower, t / 48) for t in (0, 17, 24, 33, 47)
        ]

        def gap(image):
            mouth = points(image, MUZZLE)
            blades = points(image, CLOVER)
            return np.linalg.norm(mouth[:, None] - blades, axis=2).min()

        self.assertGreater(gap(start), 0.6)
        self.assertLess(gap(bite), 0.17)
        self.assertLess(gap(recoil), 0.17)
        self.assertLess(
            points(recoil, MUZZLE)[:, 1].mean(), points(bite, MUZZLE)[:, 1].mean() - 1
        )
        self.assertGreater(len(points(recoil, "#fff369")), 100)
        self.assertGreater(len(points(recoil, BLOOM)), 10)
        self.assertEqual(len(points(eaten, BLOOM)), 0)
        np.testing.assert_array_equal(points(back, BLOOM), points(start, BLOOM))

        def bumper(image):
            return points(image, CHASSIS)[:, 0].min()

        self.assertGreater(bumper(start) - bumper(bite), 4)
        self.assertGreater(bumper(bite), points(bite, BLOOM)[:, 0].max())
        self.assertGreater(bumper(recoil), bumper(bite))

    def test_no_visible_reset_across_world_wrap(self):
        def change(before, after):
            return np.abs(np.subtract(before, after, dtype=int)).sum()

        for key, _, _, _, period, draw in SCENES:
            with self.subTest(scene=key):
                before = pose(draw, ((WORLD_LOOP_SECONDS - 0.01) % period) / period)
                after = pose(draw, 0.01 / period)
                lift = pose(draw, 0.25 - 0.01 / period)
                raised = pose(draw, 0.25 + 0.01 / period)
                self.assertLessEqual(change(before, after), change(lift, raised))
