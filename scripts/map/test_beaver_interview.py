"""Measure the press conference and the replacement lectern in the shipped poses."""

import unittest

import numpy as np
from beaver_interview import (
    FRAMES,
    HI_VIS,
    LIGHT,
    PERIOD,
    beaver,
    lectern,
    press_van,
    repairs,
    speaker,
)
from neighbourhood_art import Paint, person
from raster import SCALE
from test_encounter_art import LOOPS, frames, painted

KEY = "der-biber-sitzt-am-laengeren-hebel"


class ConferenceTests(unittest.TestCase):
    def test_scale_against_standing_garden_adult(self):
        def extent(draw, *args):
            p = Paint(16)
            draw(p, *args)
            box = p.image.getbbox()
            if box is None:
                return 0, 0
            left, top, right, bottom = box
            return (right - left) / p.d, (bottom - top) / p.d

        adult = extent(person, 0, 0, 3)[1]
        self.assertAlmostEqual(extent(speaker, 0)[1] / adult, 1, delta=0.07)
        self.assertTrue(0.43 < extent(beaver, 4)[1] / adult < 0.55)
        # Include the raised head and the paddle at full stride, before the
        # hedge can hide an oversized silhouette.
        for i in range(FRAMES):
            t = i * PERIOD / FRAMES
            width, height = extent(beaver, t)
            self.assertLess(height / adult, 0.7, t)
            self.assertLess(width / adult, 1.12, t)
        self.assertTrue(0.6 < extent(lectern, 0, 0)[1] / adult < 0.75)
        self.assertTrue(3.6 < extent(press_van)[0] / SCALE < 4.8)

    def test_glasses_remain_visible_as_the_speaker_steps_aside(self):
        loop = LOOPS[KEY]
        density = loop["density"] * loop["details"][-1]["scale"]
        centres = []
        for i, frame in enumerate(frames(KEY)):
            rows, columns = np.where(painted(frame, "#161c29"))
            # The frames must span both eyes, even with a hand at the temple.
            self.assertGreater(len(rows), 0, i)
            self.assertGreater(np.ptp(columns) / density, 1.6, i)
            self.assertLess(np.ptp(rows) / density, 0.85, i)
            centres.append(columns.mean() / density)
        self.assertGreater(centres[0] - min(centres), 2)
        self.assertAlmostEqual(centres[0], centres[-1], delta=0.1)

    def test_lifted_spare_clears_its_shadow(self):
        def clearance(t):
            p = Paint(16)
            repairs(p, t)
            # Isolate the front spare, excluding the worker's boots.
            box = (*p.xy(5, -6), *p.xy(7.5, 3))
            foot = p.image.crop(box).getbbox()[3]
            shadow = p.outline().crop(box).getbbox()[3]
            return (shadow - foot) / p.d

        self.assertLessEqual(clearance(0), 0)
        self.assertGreater(clearance(4), 0.2)

    def test_knocks_spare_and_glasses_in_the_published_poses(self):
        loop = LOOPS[KEY]
        detail = loop["details"][-1]
        crop = detail["groups"][0]["frame"]
        density = loop["density"] * detail["scale"]
        poses = list(frames(KEY))
        fps = len(poses) / loop["routes"][0]["period"]

        def rows(t, colour, left, right):
            y, x = np.where(painted(poses[round(t * fps)], colour))
            x = (x + crop["left"]) / density - loop["anchorX"] / loop["density"]
            y = (y + crop["top"]) / density - loop["anchorY"] / loop["density"]
            return y[(left < x) & (x < right)]

        # Two separate contacts with the lip, with daylight between strokes.
        lip = rows(0, LIGHT, 1, 1.5).min()
        for t in (1, 1.5):
            self.assertAlmostEqual(rows(t, "#f3b280", 1, 1.5).max(), lip, delta=0.16)
        for t in (0.75, 1.25, 1.75):
            self.assertLess(rows(t, "#f3b280", 1, 1.5).max(), lip - 1)

        # The spare microphone rises before the first bite and stays up.
        resting = rows(0, "#171f27", 5, 7).mean()
        for t in (3.25, 5, 7):
            self.assertLess(rows(t, "#171f27", 5, 7).mean(), resting - 0.65)

        # The rims rise while the speaker is still standing beside the desk.
        slipped = rows(10.25, "#161c29", -3, 0).mean()
        self.assertLess(rows(10.625, "#161c29", -3, 0).mean(), slipped - 0.2)
        self.assertFalse(rows(10.5, "#993e30", -3, 0).size)
        self.assertTrue(rows(10.75, "#993e30", -3, 0).size)

    def test_surprise_entrance_and_head_first_escape(self):
        poses = list(frames(KEY))
        fps = len(poses) / LOOPS[KEY]["routes"][0]["period"]
        teeth, paddle, fur = "#fff8d7", "#4e302a", "#763818"

        def columns(t, colour):
            return np.where(painted(poses[round(t * fps)], colour))[1]

        # No telltale paw or tail during the speech or the reset.
        for i, pose in enumerate(poses):
            if i / fps <= 1.5 or i / fps >= 8.5:
                for colour in (teeth, paddle, fur):
                    self.assertFalse(painted(pose, colour).any(), (i, colour))
        self.assertTrue(len(columns(2, teeth)))
        self.assertFalse(len(columns(2, paddle)))
        self.assertFalse(len(columns(3.5, "#ffdb89")))
        self.assertGreater(columns(2, teeth).min(), columns(3.25, teeth).max())
        self.assertLess(columns(4, teeth).max(), columns(4, paddle).min())
        self.assertGreater(columns(7.5, teeth).min(), columns(7.5, paddle).max())
        self.assertGreater(columns(7.75, teeth).min(), columns(7.5, teeth).max())
        self.assertFalse(len(columns(8, teeth)))
        self.assertTrue(len(columns(8, paddle)))

    def test_teeth_reach_the_cut_and_the_worker_replaces_the_fallen_lectern(self):
        loop = LOOPS[KEY]
        route = loop["routes"][0]
        self.assertEqual(route["period"], 12)
        density = loop["density"] * loop["details"][-1]["scale"]
        poses = list(frames(KEY))

        def ink(second, colour):
            frame = poses[round(second * len(poses) / route["period"])]
            return np.argwhere(painted(frame, colour)) / density

        for t in (4, 4.5, 5, 5.5, 5.875):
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
