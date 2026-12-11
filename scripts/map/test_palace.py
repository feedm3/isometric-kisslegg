"""Read the three-storey Schloßstraße elevation back from the shipped WebPs."""

import unittest
from functools import cache

import numpy as np
from PIL import Image
from raster import project
from sources import ROOT


class Palace(unittest.TestCase):
    def test_six_bays_and_three_floors_on_west_elevation(self):
        # The west photograph shows six openings on each floor. The third
        # opening is the only wide arch, on the middle storey.
        @cache
        def tile(x, y):
            with Image.open(ROOT / f"public/map/inspection/{x}/{y}.webp") as image:
                return np.array(image)

        # Sample parallel to the LoD2 west wall, using metre positions in
        # the survey. Merge adjacent panes across the narrow white bars.
        t = np.linspace(0, 1, 500)
        x, y = 28.86 + t * 6.28, 191.36 - t * 23.19
        for height in (3.15, 7.37, 12.79):
            u, v = project(x, y, 7.99 + height)
            pixels = np.array(
                [
                    tile(i // 1024, j // 1024)[j % 1024, i % 1024]
                    for i, j in zip(
                        (u * 16).astype(int), (v * 16).astype(int), strict=True
                    )
                ]
            )
            panes = np.flatnonzero(pixels.max(axis=1) < 145)
            bays = np.split(panes, np.where(np.diff(panes) > 6)[0] + 1)
            self.assertEqual(len(bays), 6, height)
            widths = np.array([np.ptp(bay) for bay in bays])
            wide = np.flatnonzero(widths > np.median(widths) * 1.5)
            self.assertEqual(wide.tolist(), [2] if height == 7.37 else [])
