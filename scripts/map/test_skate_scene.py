"""Measure the board and both tricks on the delivered close-up sheet."""

import unittest

import numpy as np
from raster import SCALE, D
from skate_scene import DECK, HELMET, PAWS, RIM, STEEL
from test_encounter_art import LOOPS, frames, painted


class SkateScene(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        loop = LOOPS["skatepark"]
        cls.density = loop["density"] * loop["details"][-1]["scale"]
        cls.art = list(frames("skatepark"))

    def points(self, index, colour):
        return np.argwhere(painted(self.art[index], colour))[:, ::-1] / self.density

    def test_scale_matches_a_street_board_and_medium_dog(self):
        for colour, axis, metres in (
            (DECK, 0, 0.86),
            ("#752d41", 1, 0.90),
            (STEEL, 0, 2.4),
        ):
            span = np.ptp(self.points(4, colour)[:, axis]) + 1 / self.density
            self.assertAlmostEqual(
                span / (SCALE if axis == 0 else SCALE * D), metres, delta=0.07
            )
        height = self.points(4, PAWS)[:, 1].max() - self.points(4, HELMET)[:, 1].min()
        self.assertAlmostEqual(height / (SCALE * D), 0.81, delta=0.06)

    def test_trucks_slide_between_the_ends_of_the_rail(self):
        rail = self.points(0, STEEL)
        wheels = np.stack([self.points(i, RIM).mean(axis=0) for i in range(10, 15)])
        self.assertGreater(np.diff(wheels[:, 0]).min(), 1.3)
        self.assertGreater(wheels[0, 0], rail[:, 0].min() + 1)
        self.assertLess(wheels[-1, 0], rail[:, 0].max() - 1)
        np.testing.assert_allclose(wheels[:, 1], rail[:, 1].min(), atol=0.16)
        self.assertAlmostEqual(
            (self.points(4, RIM)[:, 1].mean() - wheels[2, 1]) / (SCALE * D),
            0.44,
            delta=0.04,
        )

    def test_board_turns_under_the_paws_and_lands_upright(self):
        for i in (32, 40):
            deck = self.points(i, DECK)
            self.assertLess(
                abs(self.points(i, PAWS)[:, 1].max() - deck[:, 1].mean()), 0.13
            )
            self.assertGreater(self.points(i, RIM)[:, 1].mean(), deck[:, 1].mean())
        underside = self.points(36, "#f4495a")
        wheels = self.points(36, RIM)
        self.assertLess(wheels[:, 1].max(), underside[:, 1].min())
        self.assertLess(self.points(36, PAWS)[:, 1].max(), wheels[:, 1].min() - 0.7)
