"""Physical continuity of the shipped close-up garden gestures."""

import unittest

import numpy as np
from neighbourhood import CLOSE, COLS, DIRECTORY, FRAMES
from neighbourhood_art import CORAL, INK, LINEN, rally, tabletop
from PIL import Image, ImageColor
from region_sources import inverse


def frames(key):
    with Image.open(DIRECTORY / key / "garden-0.rgba.webp") as sheet:
        rows = np.split(np.array(sheet), FRAMES // COLS)
    for row in rows:
        yield from np.split(row, COLS, axis=1)


def pixels(frame, colour):
    return np.where(np.all(frame[:, :, :3] == ImageColor.getrgb(colour), axis=2))


class NeighbourhoodTests(unittest.TestCase):
    def test_paper_plane_returns_without_teleporting_at_the_seam(self):
        x = np.array(
            [pixels(frame, LINEN)[1].mean() for frame in frames("papierflieger")]
        )
        self.assertGreater(np.ptp(x), 5 * CLOSE)
        self.assertLess(np.abs(x - np.roll(x, 1)).max(), 1.5 * CLOSE)

    def test_skipping_rope_clears_the_shoes_while_the_shadow_stays_on_the_ground(self):
        shoes, rope, shadows = [], [], []
        for frame in frames("seilspringen"):
            shoes.append(pixels(frame, INK)[0].max())
            rope.append(pixels(frame, CORAL)[0].max())
            # The close sheet has opaque clothing and translucent shadows.
            alpha = frame[:, :, 3]
            shadows.append(np.where((alpha >= 30) & (alpha < 255))[0].max())
        self.assertGreater(np.ptp(shoes), CLOSE / 2)
        peak = np.argmin(shoes)
        self.assertLess(shoes[peak], rope[peak])
        self.assertLess(rope[peak], max(shoes))
        # The projected shadow starts at the same ground row all the time:
        # under the soles on landing, clear below them at the top of a jump.
        self.assertLessEqual(np.ptp(shadows), CLOSE / 4)
        landed = np.argmax(shoes)
        self.assertLessEqual(shadows[landed], shoes[landed])
        self.assertGreater(shadows[peak], shoes[peak] + CLOSE / 2)

    def test_table_is_full_size_and_each_return_clears_the_net_before_bouncing(self):
        def metres(a, b):
            return np.linalg.norm(np.subtract(inverse(*a, 0), inverse(*b, 0)))

        self.assertAlmostEqual(metres(tabletop(-1, 0), tabletop(1, 0)), 2.74, delta=0.1)
        self.assertAlmostEqual(
            metres(tabletop(0, -1), tabletop(0, 1)), 1.525, delta=0.1
        )
        for start in (0, 0.5):
            shots = [rally(start + i / FRAMES) for i in range(FRAMES // 2)]
            self.assertTrue(all(height >= 0 for _, height in shots))
            self.assertGreater(min(h for end, h in shots if abs(end) < 0.1), 0.55)
            bounces = [end for end, h in shots if h == 0]
            self.assertEqual(len(bounces), 1)
            self.assertLess(bounces[0] * shots[0][0], 0)
