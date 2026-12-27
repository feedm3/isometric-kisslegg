"""Check both municipal buildings and their visitors in the published artwork."""

import unittest

import numpy as np
from lion_scene import FUR, MANE
from test_encounter_art import LOOPS, frames, sheet_frames
from test_fire_drill import sample
from test_realschule import pixels
from town_hall_scene import HOOF, SEAL


class TownHall(unittest.TestCase):
    def test_south_windows_half_round_dormer_and_bell_roof(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # The narrow left bay has a window only on the upper floor.
                plaster = sample(level, 1679.74, 1157.97)[0]
                self.assertGreater(plaster, 190)
                for x, y in (
                    (1679.06, 1149.63),
                    (1687.28, 1147),
                    (1700.63, 1142.7),
                    (1687.34, 1163.97),
                    (1700.75, 1159.62),
                ):
                    self.assertGreater(plaster - sample(level, x, y)[0], 55)
                tile = sample(level, 1679.6, 1106)
                self.assertGreater(tile[0] - tile[2], 55)
                for x, y in ((1692.7, 1131), (1679.6, 1100)):
                    self.assertGreater(tile[0] - sample(level, x, y)[0], 60)

    def test_horse_is_about_three_metres_from_tail_to_muzzle(self):
        key = "amtsschimmel"
        for detail, step in ((None, 0.5), (LOOPS[key]["details"][-1], 1 / 12)):
            pose = next(sheet_frames(key, detail))
            x, y = pixels(key, pose, base=detail is None)
            # At rest only the horse stands to the left of the stool. Its
            # muzzle reaches over the forms, well clear of the counter.
            horse = (x < -1) | ((x < 2) & (y < -2.25))
            self.assertAlmostEqual((np.ptp(x[horse]) + step) / 3.8, 2.8, delta=0.25)

    def test_hoof_lands_on_the_page_before_the_clerk_shows_the_horseshoe(self):
        key = "amtsschimmel"
        poses = list(frames(key))
        marks = [pixels(key, image, SEAL) for image in poses]
        hit = next(i for i, (x, _) in enumerate(marks) if len(x))
        hoof_x, hoof_y = pixels(key, poses[hit], HOOF)
        x, y = marks[hit]
        self.assertAlmostEqual(hoof_x.mean(), x.mean(), delta=0.2)
        self.assertAlmostEqual(hoof_y.max(), y.mean(), delta=0.2)
        self.assertLess(pixels(key, poses[hit - 3], HOOF)[1].mean(), y.mean() - 1)
        # Ink stays on the page as the hoof returns to the lawn.
        self.assertAlmostEqual(marks[hit + 6][0].mean(), x.mean(), delta=0.2)
        self.assertLess(pixels(key, poses[hit + 6], HOOF)[0].max(), x.min())
        raised_x, raised_y = marks[32]
        self.assertLess(raised_y.mean(), y.mean() - 2.5)
        self.assertGreater(np.ptp(raised_x), 1.65)
        # A horseshoe has two separated ends and a continuous toe.
        centre = np.abs(raised_x - raised_x.mean()) < 0.3
        self.assertFalse(np.any(centre & (raised_y < raised_y.mean())))
        self.assertTrue(np.any(centre & (raised_y > raised_y.mean() + 0.55)))
        self.assertEqual(len(marks[-1][0]), 0)


class CommunityHouse(unittest.TestCase):
    def test_five_green_shutters_and_the_open_bay_above_the_steps(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                for x, y in (
                    (2051.09, 1286.97),
                    (2059.73, 1283.69),
                    (2070.99, 1279.42),
                    (2081.56, 1275.41),
                    (2090.46, 1272.03),
                    (2077.42, 1267.99),
                ):
                    red, green, _ = sample(level, x, y)
                    self.assertGreater(green - red, 19)
                red, _, blue = sample(level, 2082.69, 1278.6)
                self.assertGreater(red - blue, 55)  # larch between floors
                self.assertLess(sample(level, 2074.38, 1269.08).mean(), 85)

    def test_mane_flies_clear_then_lands_crooked_and_is_straightened(self):
        key = "loewenmaehne"
        poses = list(frames(key))
        centre = LOOPS[key]["routes"][0]["point"]
        fur = [pixels(key, pose, FUR) for pose in poses]
        mane = [pixels(key, pose, MANE) for pose in poses]
        # Compare the face to the aperture in the underlying static tiles.
        face = np.array([axis.mean() for axis in fur[0]]) + centre
        self.assertLess(np.linalg.norm(face - [2074.38, 1269.08]), 0.35)
        apex = np.argmin([y.mean() for _, y in mane])
        x, y = mane[apex]
        self.assertLess(y.max(), fur[apex][1].min() - 2)
        self.assertGreater(np.ptp(x), 4.1)
        self.assertLess(np.ptp(x), 5.2)
        self.assertGreater(np.hypot(x - x.mean(), y - y.mean()).min(), 0.65)
        self.assertGreater(mane[29][0].mean() - fur[29][0].mean(), 0.75)
        self.assertAlmostEqual(mane[-1][0].mean(), fur[-1][0].mean(), delta=0.18)
