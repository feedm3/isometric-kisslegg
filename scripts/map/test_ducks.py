"""Physical dimensions of the painted Schlosspark mallards."""

import unittest

import numpy as np
from ducks import DENSITY, HEADINGS, mallard
from raster import AZIMUTH, SCALE


class MallardTests(unittest.TestCase):
    def test_swimming_adults_fit_the_mallard_length_range(self):
        # Choose the pose closest to side-on so the screen width measures the
        # bill-to-tail length. The wake is indexed separately from the duck.
        direction = round(-AZIMUTH * HEADINGS / (2 * np.pi)) % HEADINGS
        for drake in (False, True):
            for detail in (1, 3):
                with self.subTest(drake=drake, detail=detail):
                    pixels, _ = mallard(drake, direction, detail)
                    _, body = np.nonzero(pixels > 1)
                    metres_per_sample = 1 / (SCALE * DENSITY * detail)
                    length = (np.ptp(body) + 1) * metres_per_sample
                    self.assertGreaterEqual(length, 0.59)
                    self.assertLessEqual(length, 0.65)
