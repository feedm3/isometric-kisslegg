"""Verify that each supermarket bay has one permanent vehicle owner."""

import unittest

from shopping import parked_spaces


class ParkingRelocation(unittest.TestCase):
    def test_two_parked_cars_cannot_relocate_to_the_same_empty_bay(self):
        site = {
            "name": "Test forecourt",
            "angle": 0,
            "rows": [(0, 0, "120")],
            "visitor_bays": {},
            "relocated": {(0, 0): (0, 2), (0, 1): (0, 2)},
        }
        with self.assertRaisesRegex(ValueError, "two parked cars claim bay 0/2"):
            list(parked_spaces(site))
