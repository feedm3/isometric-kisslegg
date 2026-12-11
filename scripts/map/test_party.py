"""Scene regressions at the original 50-person benchmark density."""

import json
import unittest

import numpy as np
from party import (
    BAND,
    DECK_HALF_DEPTH,
    DECK_HALF_WIDTH,
    INTO_PARK,
    STAGE,
    cast,
    drum_stroke,
    position,
)
from pose_stream import read_poses
from sources import ROOT


class PartyTests(unittest.TestCase):
    def test_alternating_sticks_touch_the_skin_inside_the_drum_rim(self):
        hits = []
        for side in (-1, 1):
            tips = []
            lengths = []
            for angle in np.linspace(0, 2 * np.pi, 16, endpoint=False):
                hand, tip = drum_stroke(side, np.sin(angle))
                lengths.append(np.linalg.norm(np.subtract(hand, tip)))
                tips.append(tip)
            self.assertLess(np.ptp(lengths), 1e-5)
            heights = np.array(tips)[:, 2]
            i = np.argmin(heights)
            x, y, z = tips[i]
            self.assertLess(((x - 0.36) / 0.30) ** 2 + (y / 0.37) ** 2, 1)
            self.assertAlmostEqual(z, 1.305, delta=0.02)
            self.assertGreater(heights.max() - z, 0.25)
            hits.append(i)
        self.assertEqual(abs(hits[0] - hits[1]), 8)

    def test_audience_watches_the_stage_from_the_park_side(self):
        guests = cast()
        for guest in guests:
            for angle in np.linspace(0, 2 * np.pi, 17):
                x, y, facing = position(guest, angle)
                axis = np.array([np.cos(facing), np.sin(facing)])
                if guest.role in BAND:
                    self.assertGreater(axis @ INTO_PARK, 0.98)
                    self.assertLess(abs(guest.x), DECK_HALF_WIDTH - 0.4)
                    self.assertLess(abs(guest.y), DECK_HALF_DEPTH - 0.4)
                else:
                    towards = np.array(STAGE) - [x, y]
                    self.assertGreater((-towards) @ INTO_PARK, 9)
                    self.assertGreater(axis @ towards / np.linalg.norm(towards), 0.96)

    def test_exported_band_sits_on_the_marked_diagonal_terrace(self):
        manifest = json.loads((ROOT / "src/data/party.json").read_text())
        poses = read_poses(ROOT / "public/map/party.bin", "<i2")
        band = (
            np.array(
                [
                    poses[r["offset"], :2]
                    for r in manifest["routes"]
                    if r["role"] in BAND
                ]
            )
            / manifest["positionScale"]
        )
        self.assertEqual(len(band), 4)
        # Registration against the original screenshot yields native (1914.8,
        # 1010.5) on the ground. The deck top projects just above that point.
        x, y = np.mean(band, axis=0)
        self.assertLess(abs(x - 1914.8), 1)
        self.assertGreater(1010.5 - y, 1)
        self.assertLess(1010.5 - y, 6)
        self.assertTrue(np.all(np.diff(band[:, 0]) > 6))
        self.assertTrue(np.all(np.diff(band[:, 1]) < -2))

    def test_party_cast_stays_on_separate_ground_positions(self):
        guests = cast()
        self.assertEqual(len(guests), 50)
        for second in np.arange(0, 20, 0.25):
            spots = np.array(
                [
                    position(a, (second / a.period + a.phase) * 2 * np.pi)[:2]
                    for a in guests
                ]
            )
            distances = np.linalg.norm(spots[:, None, :] - spots[None, :, :], axis=2)
            np.fill_diagonal(distances, np.inf)
            self.assertGreater(distances.min(), 0.65)
