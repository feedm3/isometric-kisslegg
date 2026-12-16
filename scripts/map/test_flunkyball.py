"""Check the throw, recovery and change of ends on the published artwork."""

import unittest

import numpy as np
from flunkyball import BALL, BOTTLE, CAN
from neighbourhood_art import SKINS
from test_encounter_art import LOOPS, frames, painted


class Flunkyball(unittest.TestCase):
    def test_six_cans_and_a_return_throw_after_each_reset(self):
        poses = list(frames("flunkyball"))
        loop = LOOPS["flunkyball"]
        density = loop["density"] * loop["details"][-1]["scale"]
        for i in (0, 48):
            standing = poses[i]
            rows = np.where(painted(standing, CAN).any(axis=1))[0]
            self.assertEqual(len(np.where(np.diff(rows) > 12)[0]), 2)
            for row in np.split(rows, np.where(np.diff(rows) > 12)[0] + 1):
                cols = np.where(painted(standing[row], CAN).any(axis=0))[0]
                self.assertGreater(np.ptp(cols), 20 * density)

            def extent(frame):
                y, x = np.where(painted(frame, BOTTLE))
                return np.ptp(y) - np.ptp(x)

            self.assertGreater(extent(standing), 0)
            self.assertLess(extent(poses[i + 17]), 0)
            self.assertGreater(extent(poses[i + 35]), 0)
            x = [
                np.where(painted(poses[(i + step) % len(poses)], BALL))[1].mean()
                for step in (0, 12, 48)
            ]
            self.assertGreater(abs(x[0] - x[-1]), 20 * density)
            self.assertAlmostEqual(x[1], (x[0] + x[-1]) / 2, delta=4)

    def test_returning_thrower_lowers_the_hand_before_each_change_of_ends(self):
        poses = list(frames("flunkyball"))
        for player, end in ((3, 48), (0, 96)):

            def arm(index, player=player):
                return painted(poses[index % len(poses)], SKINS[player][0])

            self.assertGreater(np.count_nonzero(arm(end - 5) != arm(end)), 15)
            np.testing.assert_array_equal(arm(end - 1), arm(end))
