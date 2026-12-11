"""Verify the painted skyline against independent LGL nDOM1 and DGM1 samples."""

import unittest
import zlib

import numpy as np
from landscape import draw_buildings, shadow_faces
from raster import project
from shapely import Point, Polygon


class OldCastle(unittest.TestCase):
    def test_surveyed_roofs_have_independent_depths_and_the_courtyard_stays_open(self):
        # Stand in for the two unbroken roof planes of LoD2. Dispatch must
        # replace those planes for both the camera and the shadow caster.
        seed = zlib.crc32(b"DEBW_001000dhiHI")
        model = (seed, [], 5.94, 27.16)
        depth = np.full((800, 880), -100, np.float32)
        rgb = np.zeros((*depth.shape, 3), np.uint8)
        draw_buildings(rgb, depth, [model], offset=(2090, 1610), density=4)
        footprints = [Polygon(rings[0][:, :2]) for _, rings in shadow_faces(model)]
        # Pixel centres of the pinned 1 m survey in local coordinates.
        for x, y, z in [
            (-4.5, -118.5, 35.86),  # asymmetric ridge
            (-26.5, -111.5, 19.22),  # lake wing
            (12.5, -82.5, 13.32),  # street wing
            (8.5, -125.5, 24.11),  # southeast turret
        ]:
            with self.subTest(x=x, y=y):
                u, v = project(x, y, z)
                sample = depth[round((v - 1610) * 4), round((u - 2090) * 4)]
                self.assertAlmostEqual(sample, z, delta=1.5)
                self.assertTrue(any(f.covers(Point(x, y)) for f in footprints))
        self.assertFalse(any(f.covers(Point(-5, -93)) for f in footprints))
