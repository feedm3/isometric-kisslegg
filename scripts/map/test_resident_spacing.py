"""Cross-layer spacing at the boundary between the authored gardens and atlas."""

import unittest

from resident_spacing import annotate_household_spacing


class ResidentSpacingTest(unittest.TestCase):
    def test_published_garden_and_other_cells_take_part_in_clone_spacing(self):
        music = [272, 8, 9, 20]
        flowers = [254, 8, 1, 200]
        other_music = [282, 20, 9, 79]
        wildlife = [275, 9, 14, 222]
        rows = {(0, 0): [flowers], (1, 0): [music, wildlife, other_music]}
        authored = [
            {"activity": "gartenmusik", "point": [250, 8]},
            {"activity": "blumendusche", "point": [254, 2]},
        ]
        annotate_household_spacing(rows, [{"point": music[:2]}], authored)
        # Shared music link leads this group. The adjacent unlinked player is
        # only 15.62px from it; a different activity can still use its near side.
        self.assertEqual(music[4], 22)
        self.assertEqual(other_music[4], 15)
        self.assertEqual(flowers[4], 6)
        self.assertEqual(len(wildlife), 4)


if __name__ == "__main__":
    unittest.main()
