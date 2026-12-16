"""Measure the shipped wall against the gate locations and regional depths."""

import json
import unittest

import numpy as np
from PIL import Image
from sources import ROOT
from spital_wall import RING
from venue_survey import pixel


class Enclosure(unittest.TestCase):
    def test_three_gate_centres_remain_open_with_a_visible_wall_on_each_side(self):
        manifest = json.loads((ROOT / "src/data/spital-wall.json").read_text())
        left, top, *_ = manifest["bounds"]
        with Image.open(ROOT / "public/map/spital-wall/base.webp") as image:
            mask = np.asarray(image)[:, :, 3] > 150
        for index in (8, 12, 20):
            u, v = pixel(RING[index])
            x, y = round(2 * (u - left)), round(2 * (v - top))
            self.assertFalse(mask[y - 2 : y + 2, x - 2 : x + 2].any(), index)
            if index == 20:  # The eastern gate is behind the gatehouse roof.
                continue
            for sign in (-1, 1):
                a = np.array(RING[index])
                delta = np.array(RING[index + sign]) - a
                u, v = pixel(a + delta * 3.25 / np.linalg.norm(delta))
                x, y = round(2 * (u - left)), round(2 * (v - top))
                self.assertTrue(mask[y - 10 : y + 1, x - 2 : x + 2].any(), index)
