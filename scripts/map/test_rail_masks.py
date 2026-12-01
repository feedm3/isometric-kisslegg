"""Check spatial registration and packed lookup at a known foreground wall."""

import gzip
import unittest

import numpy as np
from rail_masks import BLOCK, CELL, SLOTS, section
from raster import project
from shapely import LineString


class RuralRailVisibilityTests(unittest.TestCase):
    def test_coach_passes_behind_projected_wall(self):
        # The synthetic railway is outside the town atlas. Its local origin is
        # at distance -128 m, exercising signed page indices in the export.
        line = LineString([(-1500, 0), (-1372, 0)])
        xy = np.array(line.coords)
        x, y = project(xy[:, 0], xy[:, 1], 0)
        rail = np.column_stack(([-128, 0], x, y, [0, 0]))
        left = round((x[0] + x[1]) / 2)
        right = left + 140

        def tile(bx, by):
            start = bx * BLOCK
            cols = start + (np.arange(2 * BLOCK) + 0.5) / 2
            # The wall is taller than every part of the 3D coach.
            depth = np.broadcast_to(
                np.where((cols >= left) & (cols < right), 12, -10000),
                (2 * BLOCK, 2 * BLOCK),
            )
            return depth, start, by * BLOCK

        raw = gzip.decompress(
            section(tile, (None, None), "ice", -1, rail, line, 128, 0)
        )
        poses = np.frombuffer(raw, "<u2", 3 * SLOTS).reshape(3, SLOTS)
        self.assertEqual(poses[0, 0], 0)  # clear track
        self.assertEqual(poses[0, 82 * 4], 1)  # whole coach behind the wall
        index = int(poses[0, 64 * 4])
        self.assertGreater(index, 1)
        offset = 3 * SLOTS * 2
        for record in range(2, index + 1):
            l, _, w, h = raw[offset : offset + 4]
            n = (w * h + 7) // 8
            if record == index:
                mask = np.unpackbits(
                    np.frombuffer(raw, np.uint8, n, offset + 4), bitorder="little"
                )[: w * h].reshape(h, w)
                _, cols = np.where(mask)
                # With the centre on the near wall edge only the right half
                # of the train disappears. Any origin or bit-order mismatch
                # in the pack would shift the cut across the cab.
                self.assertGreaterEqual(l + cols.min(), CELL // 2 - 2)
                self.assertGreater(l + cols.max(), CELL // 2 + 20)
            offset += 4 + n
