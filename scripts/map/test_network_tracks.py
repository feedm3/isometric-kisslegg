"""Close-zoom witnesses for the sparse railway artwork."""

import unittest

import numpy as np
from PIL import Image
from sources import ROOT


class NetworkArtwork(unittest.TestCase):
    def test_western_turnout_ballast_has_no_transparent_seam(self):
        # This small area crosses the shared end of three beds on the open ballast
        # edge. Each scan line enters the bed once, with no foreground object.
        tile = ROOT / "public/map/network-tracks/5/2/1.webp"
        with Image.open(tile) as image:
            opacity = np.asarray(image.convert("RGBA").crop((240, 880, 305, 890)))[
                :, :, 3
            ]
        for row in opacity:
            painted = np.flatnonzero(row)
            self.assertGreater(len(painted), 24)
            self.assertTrue(row[painted[0] : painted[-1] + 1].all())
