"""A north-up source seam and an open courtyard must survive roof sampling."""

import unittest
from unittest.mock import patch

import numpy as np
from roof_materials import assign_tones, assignments, fill_missing_faces, samples, tone


class RoofSampling(unittest.TestCase):
    def test_flat_school_edges_follow_the_measured_grey_roof(self):
        # Native DOP20 at E 566328–566408, N 5293106–5293164. The three
        # strips are neutral grey in the image. A metre of inward sampling on
        # either side removes them entirely and formerly yielded red bands.
        self.assertEqual(assignments()["4166169783"], [[6]] * 7)

    def test_edge_between_two_real_coverings_is_not_assigned_across_the_join(self):
        def plane(left, right):
            return [
                np.array([[left, 0, 4], [right, 0, 4], [right, 12, 4], [left, 12, 4]])
            ]

        planes = [plane(0, 8), plane(8, 9), plane(9, 17), plane(17, 18)]
        roofs = [[2], None, [6], None]
        fill_missing_faces(planes, roofs, set())
        self.assertEqual(roofs, [[2], None, [6], [6]])

    def test_light_and_dark_sides_leave_neutral_roof_between_them(self):
        def plane(left, right, height=4):
            return [
                np.array(
                    [
                        [left, 0, height],
                        [right, 0, height],
                        [right, 12, height],
                        [left, 12, height],
                    ]
                )
            ]

        # A cool narrow joint abuts both dark grey and a larger, pale face.
        # A wide unsampled annex is near the pale face but on another level.
        planes = [plane(0, 7), plane(7, 8), plane(8, 24), plane(24, 31, 8)]
        roofs = [[4], None, [7], None]
        fill_missing_faces(planes, roofs, set())
        self.assertEqual(roofs, [[4], [7], [7], [7]])

        # An independently measured clay wing keeps the local grey joint,
        # but prevents inferring the colour of the remote, wide annex.
        roofs = [[4], None, [7], None, [2]]
        fill_missing_faces([*planes, plane(60, 70)], roofs, set())
        self.assertEqual(roofs, [[4], [7], [7], None, [2]])
        unknown = [None] * len(planes)
        fill_missing_faces(planes, unknown, set())
        self.assertEqual(unknown, [None] * len(planes))

    def test_shadow_on_the_plaza_hip_does_not_change_the_roof_covering(self):
        # LGL DOP20, small hipped building south of the Mariensäule. The east
        # and north-west medians straddle the original red/neutral threshold.
        # Coefficients from neighbouring gables map surface orientation to log
        # source illumination. A cool sunward array is a material difference.
        model = np.array([[0.60, 0.61, 0.49], [-0.25, -0.27, -0.23]])
        normals = np.array([[0.60, -0.41], [-0.62, 0.40]])
        rgb = np.array([[232, 201, 185], [103, 84.5, 96]])
        roofs = [[tone(v)] for v in rgb]
        self.assertNotEqual(roofs[0], roofs[1])
        assign_tones([(0, 1)], normals, rgb, roofs, model)
        self.assertEqual(roofs, [[2], [2]])
        rgb[0] = [70, 80, 95]
        roofs = [[tone(v)] for v in rgb]
        assign_tones([(0, 1)], normals, rgb, roofs, model)
        self.assertNotEqual(roofs[0], roofs[1])

    def test_plaza_roofs_keep_the_independently_visible_coverings(self):
        # Independently reviewed in the north-up DOP. The two hipped buildings
        # and the palace are tiled. The gable to their southeast is pale grey.
        atlas = assignments()
        for seed, faces in [
            (833432896, [0, 1, 2, 3]),
            (1215403492, [0, 2, 3, 4]),
            (845990012, range(6)),
        ]:
            with self.subTest(seed=seed):
                colours = {atlas[str(seed)][i][0] for i in faces}
                self.assertEqual(len(colours), 1)
                self.assertLess(next(iter(colours)), 4)
        pale = [part[0] for part in atlas["1931457836"]]
        self.assertEqual(pale[0], pale[1])
        self.assertIn(pale[0], (5, 6, 7))

    def test_north_south_tile_seam_and_courtyard(self):
        # The local origin is the south-west corner of DOP cell 566-5293.
        outer = np.array([[10, -8, 4], [22, -8, 4], [22, 8, 4], [10, 8, 4]])
        court = np.array([[14, -2, 4], [18, -2, 4], [18, 2, 4], [14, 2, 4]])
        south = np.zeros((2000, 2000, 3), np.uint8)
        north = np.zeros_like(south)
        south[:16, 20:44] = [120, 80, 65]
        north[-16:, 20:44] = [90, 92, 130]
        cells = {(566, 5292): south, (566, 5293): north}
        with patch("roof_materials.tile", side_effect=lambda e, n: cells[e, n]):
            image, valid, left, top = samples([outer, court], cells.keys())
        self.assertEqual((left, top), (10, 8))
        np.testing.assert_array_equal(image[4, 5], [90, 92, 130])
        np.testing.assert_array_equal(image[28, 5], [120, 80, 65])
        self.assertTrue(valid[4, 5] and valid[28, 5])
        self.assertFalse(valid[15, 11])  # sky over the courtyard
        self.assertFalse(valid[0, 0])  # roof edge with possible relief displacement
