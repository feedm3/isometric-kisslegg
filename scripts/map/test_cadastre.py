"""Conflation safeguards for independently updated footprint and roof surveys."""

import unittest

from cadastre import qualifies
from shapely import STRtree
from shapely.geometry import box


class CadastreTests(unittest.TestCase):
    def test_existing_shifted_or_reidentified_buildings_keep_the_survey_roof(self):
        footprints = STRtree([box(0, 0, 12, 9)])
        for ident, geometry in [
            ("known", box(50, 0, 60, 10)),
            ("new-id", box(2, 1, 15, 11)),
            ("new-id", box(13, 0, 23, 12)),
        ]:
            self.assertFalse(qualifies(ident, geometry, {"known"}, footprints))
        self.assertTrue(
            qualifies("addition", box(21, 0, 33, 14), {"known"}, footprints)
        )
