"""Measure contacts and clearances on the exported school scenes."""

import json
import unittest

import numpy as np
from keeper_dressing import BALL
from neighbourhood_art import AY, INK, SKINS, Paint, person
from pose_stream import read_poses
from realschule import LEMON, PAPER, ROPE
from shapely import Point, Polygon
from sources import OSM, ROOT
from test_encounter_art import LOOPS, frames, painted, sheet_frames
from venue_survey import cell, elevation, world


def pixels(key, frame, colour=None, *, base=False):
    """Native coordinates relative to the feet, independent of sheet cropping."""
    loop = LOOPS[key]
    detail = loop["details"][-1]
    crop = loop["frame"] if base else detail["groups"][0]["frame"]
    scale = 1 if base else detail["scale"]
    y, x = np.where(frame[..., 3] > 160 if colour is None else painted(frame, colour))
    return tuple(
        ((coords + crop[edge]) / scale - loop[anchor]) / loop["density"]
        for coords, edge, anchor in ((x, "left", "anchorX"), (y, "top", "anchorY"))
    )


class School(unittest.TestCase):
    def test_paper_lands_on_hair_before_flying_back(self):
        poses = list(frames("realschule"))
        x, y = pixels("realschule", poses[21], PAPER)
        hx, hy = pixels("realschule", poses[21], SKINS[3][1])
        self.assertAlmostEqual(x.mean(), hx.mean(), delta=0.55)
        self.assertAlmostEqual(y.max(), hy.min(), delta=0.35)
        self.assertLess(y.min(), -6.2)
        for i in (0, -1):
            self.assertLess(pixels("realschule", poses[i], PAPER)[0].max(), -4)
        for i in (12, 36):
            self.assertLess(pixels("realschule", poses[i], PAPER)[1].mean(), -7)

        # After release the plane climbs immediately, without dipping first.
        x, y = np.array(
            [
                [axis.mean() for axis in pixels("realschule", pose, PAPER)]
                for pose in poses[33:38]
            ]
        ).T
        self.assertTrue(np.all(np.diff(y) < 0))
        self.assertLess(np.abs(np.diff(x)).max(), 1.05)

    def test_runner_masks_cover_both_passes_behind_the_west_net(self):
        folder = ROOT / "public/map/sportplatzrunde"
        poses = read_poses(folder / "actors.bin")
        codes = np.fromfile(folder / "models/frames.bin", dtype="<i2")
        for lap in np.split(poses, 2):
            # Negative model codes apply the clipped base silhouette at close zoom.
            masked = lap[codes[lap[:, 2]] < 0]
            west = [world(pt[:2] / 4) for pt in masked]
            self.assertGreater(sum(644 < x < 649 and -23 < y < -8 for x, y in west), 40)

    def test_glazing_above_the_sloping_schoolyard(self):
        panes = 0
        for coords, _, colour, *_ in cell(9, 1)[0]:
            if colour != [97, 123, 133]:
                continue
            panes += 1
            for u, v, z, _ in np.array(coords).reshape(-1, 4):
                self.assertGreater(z, elevation(9 * 512 + u, 512 + v))
        self.assertGreater(panes, 40)

    def test_rope_clears_the_shoes_on_three_jumps(self):
        poses = list(frames("pausenaufsicht"))
        heights = []
        for i in (0, 16, 32):
            x, y = pixels("pausenaufsicht", poses[i], ROPE)
            sx, sy = pixels("pausenaufsicht", poses[i], INK)
            sole = sy[abs(sx) < 2].max()
            heights.append(-sole)
            self.assertGreater(y[abs(x) < 0.3].mean(), sole)
            self.assertLess(pixels("pausenaufsicht", poses[i + 8], ROPE)[1].min(), -6.5)
        self.assertGreater(heights[-1], 2 * max(heights[:2]))

    def test_return_pass_clears_the_teachers_head(self):
        poses = list(frames("beinschuss"))
        x, y = pixels("beinschuss", poses[12], BALL)
        sx, sy = pixels("beinschuss", poses[12], INK)
        shoes = sx[(abs(sx) < 2) & (sy > -0.5)]
        self.assertLess(shoes.min(), x.min())
        self.assertGreater(shoes.max(), x.max())
        self.assertGreater(y.mean(), -0.8)
        x, y = pixels("beinschuss", poses[36], BALL)
        self.assertAlmostEqual(x.mean(), 0, delta=0.12)
        self.assertLess(y.max(), pixels("beinschuss", poses[36], SKINS[3][1])[1].min())

    def test_volleyball_touches_the_middle_pupil_twice(self):
        poses = list(frames("sandkoepfe"))
        for i in (12, 36):
            x, y = pixels("sandkoepfe", poses[i], LEMON)
            hx, hy = pixels("sandkoepfe", poses[i], SKINS[2][1])
            self.assertAlmostEqual(x.mean(), hx.mean(), delta=0.3)
            self.assertAlmostEqual(y.max(), hy.min(), delta=0.25)
            for neighbour in (i - 6, i + 6):
                self.assertLess(
                    pixels("sandkoepfe", poses[neighbour], LEMON)[1].max(), -9
                )

    def test_sports_groups_fit_inside_their_own_pitches(self):
        for key, surface in (("beinschuss", "grass"), ("sandkoepfe", "sand")):
            centre = Point(world(LOOPS[key]["routes"][0]["point"]))
            self.assertTrue(
                any(
                    Polygon(points).contains(centre.buffer(3.0))
                    for tags, points, _ in json.loads(OSM.read_text())
                    if tags.get("leisure") == "pitch" and tags.get("surface") == surface
                )
            )

    def test_child_and_teacher_match_the_shared_figure_at_both_densities(self):
        for density in (2, 12):
            reference = Paint(density)
            person(reference, 0, 0, 3)
            _, top, _, _ = reference.image.getbbox()
            adult = AY - top / density
            for key, scale in (("beinschuss", 1), ("sandkoepfe", 0.80)):
                base = density == LOOPS[key]["density"]
                detail = None if base else LOOPS[key]["details"][-1]
                frame = next(sheet_frames(key, detail))
                x, y = pixels(key, frame, base=base)
                self.assertAlmostEqual(-y[abs(x) < 1].min(), adult * scale, delta=0.5)
