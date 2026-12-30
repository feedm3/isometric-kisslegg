"""Published portraits and two stories inspired by the Musikverein."""

import json
import unittest

import numpy as np
from atlas_resident_art import ART, HIGH, LEFT, TOP
from brass_scene import FOAM
from festival_scene import NAVY, SCORE
from neighbourhood_art import INK
from PIL import Image
from raster import SCALE
from scipy.ndimage import binary_fill_holes
from sources import ROOT
from test_encounter_art import frames, painted
from test_fire_drill import sample
from test_realschule import patch, pixels
from venue_survey import elevation, foreground


class BandHall(unittest.TestCase):
    def test_plain_gable_and_shelter_over_the_cut_back_corner(self):
        # A plain LoD2 gable leaves the south-east corner open to the sky.
        for zoom in (2, 3):
            with self.subTest(zoom=zoom):
                red, green, blue = patch(zoom, 7741, 3269).mean((0, 1))
                self.assertGreater(min(red, green, blue), 140)
                self.assertLess(abs(green - red), 20)
        # Also check the close geometry. The measured eave is about 18.5 m
        # above the atlas datum, the ground beneath is at 13.6 m.
        overhang = foreground(7766, 3258, np.array([-0.5, 0, 0.5]))
        self.assertTrue(np.all((overhang > 18) & (overhang < 19)))

    def test_instrument_case_and_musicians_clear_the_new_overhang(self):
        data = ROOT / "src/data"
        sites = json.loads((data / "resident-discoveries.json").read_text())
        site = next(s for s in sites if s["id"] == "musikheim-probenpause")
        style, (x, y) = site["styleIndex"], site["point"]
        cells = json.loads((ART.parent / "cells.json").read_text())
        self.assertIn([x, y, style], [r[:3] for rows in cells.values() for r in rows])
        # Combine every close pose and ignore the translucent ground shadows.
        info = json.loads((data / "resident-art.json").read_text())
        left, top, width, height = info["crops"][str(HIGH)][style]
        with Image.open(ART / f"{style}-{HIGH}.rgba.webp") as sheet:
            alpha = np.asarray(sheet.getchannel("A"))
        body = alpha.reshape(height, -1, width).max(axis=1) > 160
        dx = LEFT + (left + np.arange(width) + 0.5) / HIGH
        dy = TOP + (top + np.arange(height) + 0.5) / HIGH
        # The eave is almost five metres up, above even the tallest musician.
        self.assertLess(foreground(x, y, dx, dy)[body].max(), elevation(x, y) + 2.2)

    def test_tuba_bell_and_hound_fit_the_garden_scale(self):
        first = next(frames("tubablasen"))
        bell, _ = pixels("tubablasen", first, "#ffdf84")
        coat, _ = pixels("tubablasen", first, "#c17a3d")
        self.assertTrue(0.42 < np.ptp(bell) / SCALE < 0.65)
        self.assertTrue(0.75 < np.ptp(coat) / SCALE < 1.1)

    def test_bubble_encloses_the_puppys_nose_at_the_top_of_the_jump(self):
        heights, inside = [], []
        for frame in frames("tubablasen"):
            # Dark ink on the right is the eye and nose. A closed contour of
            # soap around both distinguishes a catch from a near miss.
            face = painted(frame, INK)
            face[:, : frame.shape[1] // 2] = False
            self.assertTrue(face.any())
            heights.append(np.where(face)[0].mean() / 12)
            rim = np.logical_or.reduce([painted(frame, tint) for tint in FOAM])
            inside.append(binary_fill_holes(rim)[face].all())
        self.assertGreater(heights[0] - min(heights), 1.4)
        self.assertLess(abs(heights[0] - heights[-1]), 0.1)
        self.assertTrue(inside[np.argmin(heights)])
        self.assertFalse(any(inside[:8] + inside[-8:]))


class Musikball(unittest.TestCase):
    def test_two_skylights_on_the_foyer_beside_the_schoolyard(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                felt = sample(level, 3056.85, 956.3)
                for x, y in ((3059.6, 958.65), (3054.05, 951.93)):
                    self.assertGreater(sample(level, x, y)[2] - felt[2], 28)

    def test_skis_lift_clear_then_land_on_the_mat_before_the_return_jump(self):
        track = []
        for frame in frames("trockenspringen"):
            x, y = pixels("trockenspringen", frame, NAVY)
            # The right-hand scorecard has the same dark edge as the skis.
            left = x < 5.7
            track.append((x[left].min(), y[left].max()))
            self.assertTrue(1.50 < np.ptp(x[left]) / SCALE < 1.93)
        tail, base = np.array(track).T
        self.assertGreater(tail[24] - tail[0], 8)
        self.assertLess(abs(tail[0] - tail[-1]), 0.1)
        self.assertTrue(np.all(base[16:34] > -1.6))
        for flight in (base[:16], base[34:]):
            self.assertLess(flight.min(), -3)

    def test_judge_turns_the_ten_right_side_up(self):
        # The zero is the only digit with an enclosed white centre. It
        # changes sides when the judge notices the upside-down score.
        positions = []
        for frame in frames("trockenspringen"):
            digits = painted(frame, SCORE)
            zero = np.where(binary_fill_holes(digits) & ~digits)[1]
            if len(zero) > 60:
                ink = np.where(digits)[1]
                positions.append((zero.mean() - ink.min()) / np.ptp(ink))
        self.assertGreaterEqual(len(positions), 10)
        self.assertLess(max(positions[:3]), 0.35)
        self.assertGreater(min(positions[-3:]), 0.65)
