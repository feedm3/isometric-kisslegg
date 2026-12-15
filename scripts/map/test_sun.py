"""Check painted actor shadows against the sun of the baked ground."""

import unittest

import numpy as np
import sun
from neighbourhood_art import AX, AY, CORAL, INK, LINEN, SIZE, Paint
from raster import SCALE, A, B, C, project

DENSITY = 12
RUG = (200, 150, 100)


def metres(dx, dy):
    """Ground offset, east and north, of a screen offset in work samples."""
    screen = np.array([dx, -dy]) / (DENSITY * SCALE)
    return np.linalg.solve([[A, -B], [C * B, C * A]], screen)


def shadow(p):
    """Rows and columns of ground that the artwork darkens but does not cover."""
    cover = np.asarray(p.outline()) > 0
    return np.nonzero(cover & (np.asarray(p.image)[:, :, 3] == 0))


def post(height):
    p = Paint(DENSITY)
    p.ground(0)
    p.line([(0, 0), (0, -height * sun.RISE)], INK, 0.17)
    return p


class Sun(unittest.TestCase):
    def test_screen_offsets_follow_the_camera_for_the_baked_shadow_vector(self):
        foot, top = np.array(project(0, 0, 0)), np.array(project(0, 0, 1))
        tip = np.array(project(sun.EAST, sun.NORTH, 0))
        np.testing.assert_allclose(tip - foot, (sun.RIGHT, -sun.BACK))
        np.testing.assert_allclose(top - foot, (0, -sun.RISE))

    def test_two_metre_post_reaches_as_far_as_a_two_metre_eave(self):
        for height in (1, 2):
            with self.subTest(height=height):
                rows, cols = shadow(post(height))
                tip = np.argmin(rows)
                east, north = metres(cols[tip] - AX * DENSITY, rows[tip] - AY * DENSITY)
                # One painted sample is 2 cm; the post is 5 cm wide.
                self.assertAlmostEqual(east, height * sun.EAST, delta=0.08)
                self.assertAlmostEqual(north, height * sun.NORTH, delta=0.08)
                # The shadow starts at the foot and runs up and to the right.
                self.assertLessEqual(abs(rows.max() - AY * DENSITY), 1)
                self.assertGreater(np.corrcoef(cols, -rows)[0, 1], 0.95)

    def test_level_top_casts_its_own_outline_at_the_offset_of_its_height(self):
        p = Paint(DENSITY)
        p.ground(0, rise=3)
        p.oval(-4, -6, 2.5, 1, CORAL)
        painted = np.asarray(p.image)[:, :, 3] > 0
        cover = np.asarray(p.outline()) > 0
        dx = round(3 * DENSITY * sun.RIGHT / sun.RISE)
        dy = round(3 * DENSITY * (1 - sun.BACK / sun.RISE))
        np.testing.assert_array_equal(cover, np.roll(painted, (dy, dx), axis=(0, 1)))
        self.assertGreater(dx, 0)
        self.assertGreater(dy, 0)

    def test_shadow_of_a_ball_leaves_it_as_it_rises(self):
        gaps, tips = [], []
        for lift in (0, 2, 4, 6):
            p = Paint(DENSITY)
            p.ground(0)
            p.oval(0, -0.5 - lift, 0.5, 0.5, CORAL)
            rows, cols = shadow(p)
            ball = np.nonzero(np.asarray(p.image)[:, :, 3])
            gaps.append(rows.min() - ball[0].max())
            tips.append((cols.mean(), rows.mean()))
        # On the ground the ball hides the near end of its shadow.
        self.assertLess(gaps[0], 0)
        self.assertGreater(gaps[1], DENSITY / 2)
        self.assertGreater(gaps[2], gaps[1] + DENSITY)
        # Each native pixel of lift moves the free shadow by the same offset.
        step = np.diff(tips[1:], axis=0) / (2 * DENSITY)
        np.testing.assert_allclose(
            step,
            [[sun.RIGHT / sun.RISE, -sun.BACK / sun.RISE]] * 2,
            atol=0.03,
        )

    def test_ground_cover_darkens_with_the_ground_and_upright_parts_stay_lit(self):
        p = Paint(DENSITY)
        p.ground()
        p.poly([(0, -2), (6, -2), (6, 1), (0, 1)], RUG)
        p.ground(0)
        p.line([(0, 0), (0, -9)], INK, 2)
        p.ground(-1)
        p.line([(2, -1), (2, -5)], LINEN, 0.5)
        self.assertFalse(np.asarray(self.rug().outline()).any())
        lit = np.asarray(p.lit()).astype(int)
        cover = np.asarray(p.shade()[0])
        plain = np.asarray(p.image)
        rug = (plain[:, :, :3] == RUG).all(axis=2)
        dark = rug & (cover == 255)
        self.assertGreater(dark.sum(), 8 * DENSITY)
        keep = 1 - sun.TONE[3] / 255
        np.testing.assert_allclose(
            lit[dark][:, :3], np.tile(RUG, (dark.sum(), 1)) * keep, atol=1
        )
        # The same darkening as bare ground under the black shadow layer.
        bare = (plain[:, :, 3] == 0) & (cover == 255)
        self.assertGreater(bare.sum(), DENSITY)
        self.assertEqual({tuple(v) for v in lit[bare]}, {sun.TONE})
        sunny = rug & (cover == 0)
        self.assertGreater(sunny.sum(), DENSITY**2)
        np.testing.assert_array_equal(lit[sunny], plain[sunny])
        # The second post stands inside the shadow of the first.
        linen = (plain[:, :, :3] == (247, 233, 201)).all(axis=2)
        self.assertGreater((linen & (cover == 255)).sum(), DENSITY)
        np.testing.assert_array_equal(lit[linen], plain[linen])

    def rug(self):
        p = Paint(DENSITY)
        p.ground()
        p.poly([(0, -2), (6, -2), (6, 1), (0, 1)], RUG)
        return p

    def test_glass_water_and_roof_scenes_cast_nothing(self):
        glass = Paint(DENSITY)
        glass.ground(0)
        glass.oval(0, -4, 1, 1, (255, 255, 255, 96))
        self.assertFalse(np.asarray(glass.outline()).any())
        pond = Paint(DENSITY)
        pond.afloat()
        pond.ground(0)
        pond.scaled(0.8).ground(0)
        pond.line([(0, 0), (0, -6)], INK)
        self.assertFalse(np.asarray(pond.outline()).any())

    def test_shadow_is_as_dark_as_its_neighbours_and_hidden_with_its_site(self):
        self.assertEqual(sun.TONE[:3], (0, 0, 0))
        self.assertLessEqual(sun.TREE, sun.TONE[3])
        self.assertLessEqual(sun.TONE[3], sun.BUILDING)
        p = post(2)
        cover, flat = p.shade()
        self.assertLessEqual(len(set(np.unique(cover))), sun.STEPS + 1)
        behind = np.ones((SIZE * DENSITY,) * 2, bool)
        behind[:, AX * DENSITY + DENSITY :] = False
        clipped = np.asarray(sun.shaded(p.image, cover, flat, behind))[:, :, 3]
        whole = np.asarray(p.lit())[:, :, 3]
        self.assertGreater(whole[:, AX * DENSITY + DENSITY :].sum(), 0)
        post_only = np.asarray(p.image)[:, :, 3]
        np.testing.assert_array_equal(
            clipped[:, AX * DENSITY + DENSITY :],
            post_only[:, AX * DENSITY + DENSITY :],
        )
        np.testing.assert_array_equal(
            clipped[:, : AX * DENSITY + DENSITY], whole[:, : AX * DENSITY + DENSITY]
        )

    def test_shadow_that_would_be_cut_by_the_work_area_is_an_error(self):
        p = Paint(DENSITY)
        p.ground(0)
        p.line([(SIZE - AX - 2, 0), (SIZE - AX - 2, -12)], INK)
        with self.assertRaisesRegex(ValueError, "leaves the work area"):
            p.outline()


if __name__ == "__main__":
    unittest.main()
