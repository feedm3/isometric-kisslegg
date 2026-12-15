"""Check painted actor shadows against the sun of the baked ground."""

import unittest

import numpy as np
import sun
from figures import figure
from neighbourhood_art import AX, AY, CORAL, INK, LINEN, SIZE, Paint
from PIL import ImageColor
from raster import SCALE, A, B, C, project
from venue_models import artwork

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
        lit = np.asarray(p.lit(grade=False)).astype(int)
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

    def test_grade_softens_ink_and_shades_the_side_away_from_the_sun(self):
        p = Paint(DENSITY)
        p.ground()
        p.poly([(-8, 2), (-2, 2), (-2, 4), (-8, 4)], RUG)
        p.ground(0)
        p.poly([(0, 0), (2, 0), (2, -6), (0, -6)], CORAL)
        p.line([(5, 0), (5, -6)], INK, 1 / DENSITY)
        plain = np.asarray(p.image)
        art = np.asarray(sun.graded(p.image, p.stand, DENSITY))
        np.testing.assert_array_equal(art[:, :, 3], plain[:, :, 3])
        coral = (plain[:, :, :3] == ImageColor.getrgb(CORAL)).all(axis=2)
        lit, shaded = sun.tones(CORAL)
        columns = np.nonzero(coral.any(axis=0))[0]
        rim = max(1, round(DENSITY * sun.SIDE))
        slab = art[coral.any(axis=1)][:, :, :3]
        self.assertTrue((slab[:, columns[:-rim]] == lit).all())
        self.assertTrue((slab[:, columns[-rim:]] == shaded).all())
        self.assertLess(sum(shaded), 0.9 * sum(lit))
        # A hairline cue and flat ground cover keep one tone.
        for colour in (INK, "#%02x%02x%02x" % RUG):
            mask = (plain[:, :, :3] == ImageColor.getrgb(colour)).all(axis=2)
            self.assertGreater(mask.sum(), 5 * DENSITY)
            self.assertEqual(
                {tuple(v) for v in art[mask][:, :3]}, {sun.tones(colour)[0]}
            )
        # Poster ink moves up to the darkest tones of the baked town, white
        # warms, and strong colour loses a little saturation.
        ink, white = sun.tones(INK)[0], sun.tones("#ffffff")[0]
        self.assertGreater(min(ink), max(ImageColor.getrgb(INK)) + 8)
        self.assertLess(max(ink), 100)
        self.assertTrue(white[0] > white[1] > white[2] > 235)
        self.assertLess(np.ptp(lit), 0.95 * np.ptp(ImageColor.getrgb(CORAL)))
        self.assertGreater(np.ptp(lit), 0.75 * np.ptp(ImageColor.getrgb(CORAL)))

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

    def test_ellipsoid_figures_cast_along_the_same_sun_at_any_heading(self):
        cell, anchor = 20 * DENSITY, 8 * DENSITY
        for heading in (0, 1.1, 4):
            centres = []
            for height in (1, 2, 3):
                pixels, depth, oval = figure(
                    heading, cell, DENSITY, anchor, anchor + 4 * DENSITY, ["808080"]
                )
                oval((0, 0, height), (0.2, 0.2, 0.2), "808080")
                rows, cols = np.nonzero(pixels == 1)
                # The ball is in the air: its shadow is a separate patch.
                body = np.nonzero(pixels > 1)
                self.assertGreater(rows.min(), body[0].max())
                self.assertTrue(np.all(depth[rows, cols] < 0.05))
                centres.append(
                    metres(
                        cols.mean() + 0.5 - anchor,
                        rows.mean() + 0.5 - anchor - 4 * DENSITY,
                    )
                )
            np.testing.assert_allclose(
                centres,
                [(h * sun.EAST, h * sun.NORTH) for h in (1, 2, 3)],
                atol=0.03,
                err_msg=f"heading {heading}",
            )

    def test_standing_figure_keeps_its_shadow_at_the_feet_and_can_opt_out(self):
        cell, anchor = 20 * DENSITY, 8 * DENSITY
        for cast in (True, False):
            pixels, _, oval = figure(
                0, cell, DENSITY, anchor, anchor + 4 * DENSITY, ["808080"], shadow=cast
            )
            oval((0, 0, 0.9), (0.2, 0.2, 0.9), "808080")
            rows, cols = np.nonzero(pixels == 1)
            self.assertEqual(len(rows) > 0, cast)
            if cast:
                tip = np.argmin(rows)
                east, north = metres(
                    cols[tip] + 0.5 - anchor, rows[tip] + 0.5 - anchor - 4 * DENSITY
                )
                self.assertAlmostEqual(east, 1.8 * sun.EAST, delta=0.12)
                self.assertAlmostEqual(north, 1.8 * sun.NORTH, delta=0.12)
                # Body and shadow meet at the ground contact.
                body = np.nonzero(pixels > 1)
                self.assertLess(rows.max() - body[0].max(), 2)
                self.assertGreater(rows.max() - body[0].max(), -DENSITY)

    def test_venue_miniatures_use_the_same_offset_and_tone(self):
        density = 8
        rgba, z = artwork("parasol", 0, 0, 0, density)
        alpha = rgba[:, :, 3]
        shade = alpha == sun.TONE[3]
        self.assertTrue(np.all(rgba[shade][:, :3] == 0))
        self.assertEqual(set(np.unique(alpha)), {0, sun.TONE[3], 255})
        canopy = np.nonzero(z > 1.9)
        # The rim is 1.97 m above the ground and nothing else is that wide.
        reach = np.nonzero(shade)[1].max() - canopy[1].max()
        self.assertAlmostEqual(reach, 1.97 * sun.RIGHT * density, delta=1.5)
        drop = np.nonzero(shade)[0].max() - canopy[0].max()
        self.assertAlmostEqual(drop, 1.97 * (sun.RISE - sun.BACK) * density, delta=2.5)


if __name__ == "__main__":
    unittest.main()
