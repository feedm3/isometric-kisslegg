"""Measure the actors and the handoff in the published dam sequence."""

import unittest

import numpy as np
from beaver_interview import PAW, RED, builder, mayor, reporter
from neighbourhood_art import Paint, person
from test_encounter_art import LOOPS, frames, painted

KEY = "der-biber-sitzt-am-laengeren-hebel"


class InterviewTests(unittest.TestCase):
    def test_scale_against_standing_garden_adult(self):
        def height(draw, *args):
            p = Paint(16)
            draw(p, *args)
            _, top, _, bottom = p.image.getbbox()
            return bottom - top

        adult = height(person, 0, 0, 3)
        for size in (height(mayor, 0), height(reporter, 0, 0)):
            self.assertAlmostEqual(size / adult, 1, delta=0.07)
        helmet = height(builder, 0, 0, 1, 0, (0.89, -1.67), 0)
        self.assertTrue(0.58 < helmet / adult < 0.7)

    def test_microphone_meets_muzzle_then_stays_in_dam_until_retrieved(self):
        route = LOOPS[KEY]["routes"][0]
        fps = route["length"] / route["period"]
        close = LOOPS[KEY]["details"][-1]
        density = LOOPS[KEY]["density"] * close["scale"]
        trail = []
        for i, frame in enumerate(frames(KEY)):
            red = np.argwhere(painted(frame, RED))
            self.assertGreater(len(red), 0, i)
            centre = red.mean(axis=0) / density
            trail.append(centre)
            if i == 25 * fps:
                muzzle = np.argwhere(painted(frame, "#d69864")) / density
                self.assertLess(np.linalg.norm(muzzle - centre, axis=1).min(), 0.7)
            if 25.25 <= i / fps <= 26.7:
                paw = np.argwhere(painted(frame, PAW)) / density
                self.assertLess(np.linalg.norm(paw - centre, axis=1).min(), 0.8, i)
            if i == 28 * fps:
                sticks = np.argwhere(painted(frame, "#a56636")) / density
                self.assertLess(np.linalg.norm(sticks - centre, axis=1).min(), 0.9)
        self.assertGreater(trail[0][1] - trail[int(25 * fps)][1], 3)
        self.assertGreater(trail[int(28 * fps)][0] - trail[int(25 * fps)][0], 1)
        np.testing.assert_allclose(trail[int(28 * fps)], trail[int(31 * fps)])
        np.testing.assert_allclose(trail[-1], trail[0])
