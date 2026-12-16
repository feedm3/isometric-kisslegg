"""Measure the press conference and the replacement lectern in the shipped poses."""

import unittest

import numpy as np
from beaver_interview import HI_VIS, beaver, lectern, press_van, speaker
from neighbourhood_art import Paint, person
from raster import SCALE
from test_encounter_art import LOOPS, frames, painted

KEY = "der-biber-sitzt-am-laengeren-hebel"


class ConferenceTests(unittest.TestCase):
    def test_scale_against_standing_garden_adult(self):
        def extent(draw, *args):
            p = Paint(16)
            draw(p, *args)
            left, top, right, bottom = p.image.getbbox()
            return (right - left) / p.d, (bottom - top) / p.d

        adult = extent(person, 0, 0, 3)[1]
        self.assertAlmostEqual(extent(speaker, 0)[1] / adult, 1, delta=0.07)
        self.assertTrue(0.43 < extent(beaver, 3)[1] / adult < 0.55)
        self.assertTrue(0.6 < extent(lectern, 0, 0)[1] / adult < 0.75)
        self.assertTrue(3.6 < extent(press_van)[0] / SCALE < 4.8)

    def test_teeth_reach_the_cut_and_the_worker_replaces_the_fallen_lectern(self):
        loop = LOOPS[KEY]
        route = loop["routes"][0]
        self.assertEqual(route["period"], 12)
        density = loop["density"] * loop["details"][-1]["scale"]
        poses = list(frames(KEY))

        def ink(second, colour):
            frame = poses[round(second * len(poses) / route["period"])]
            return np.argwhere(painted(frame, colour)) / density

        for t in (2, 3, 4, 5, 5.5):
            teeth = ink(t, "#fff8d7").mean(axis=0)
            cut = ink(t, "#ffdb89")
            self.assertLess(np.linalg.norm(cut - teeth, axis=1).min(), 0.4, t)

        # The leftmost gooseneck mic marks the working lectern, the others
        # belong to spares on the right. It falls left and down, then resets.
        def mic(second):
            points = ink(second, "#171f27")
            return points[points[:, 1].argmin()]

        y, x = mic(0)
        fallen_y, fallen_x = mic(6.83)
        self.assertGreater(fallen_y - y, 3)
        self.assertGreater(x - fallen_x, 3)
        self.assertGreater(mic(8.5)[1] - x, 2)
        np.testing.assert_allclose(mic(10), (y, x), atol=0.1)
        worker = [ink(t, HI_VIS)[:, 1].mean() for t in (0, 9.75, 11.83)]
        self.assertGreater(worker[0] - worker[1], 6)
        self.assertAlmostEqual(worker[0], worker[2], delta=0.3)
