"""Look for the two sports clubs, their painted props and contact poses."""

import unittest

import numpy as np
import tennis_club
from civic_models import Model
from club_games import CANOPY, FELT
from raster import SCALE
from scipy.ndimage import binary_fill_holes, distance_transform_edt
from shapely import LineString, Point, union_all
from test_encounter_art import LOOPS, frames, painted, sheet_frames
from test_realschule import patch, pixels
from venue_survey import SPAN, cell, elevation


class Clubs(unittest.TestCase):
    def test_tennis_south_path_ends_under_the_lower_roof(self):
        # Follow the DOP20 walk from parking to cover, clear of the east lawn.
        paths = union_all(
            [area for kind, area in tennis_club.surfaces() if kind == "club-path"]
        )
        walk = LineString([(-559.6, 601.5), (-558.4, 609.2), (-558.2, 613)])
        self.assertTrue(paths.contains(walk))
        self.assertFalse(paths.contains(Point(-551.5, 612.5)))

        # nDOM1 measures the smaller roof above the path. Do not infer a
        # particular flight of steps or upper doorway behind its leading edge.
        building = Model(tennis_club.ORIGIN, tennis_club.ANGLE)
        tennis_club.clubhouse(building)
        cover = []
        for points, *_ in building.faces:
            x, y, z = ((points - building.origin) @ building.axes.T).T
            if y.mean() < -5 and x.mean() < 0 and np.ptp(x) > 1:
                self.assertGreater(z.min(), 4.5)
                cover.extend(x)
            if y.mean() < -4.08 and x.mean() < -0.5 and z.max() > 5:
                self.assertFalse(2.8 < z.min() < 3.4)
        self.assertGreater(len(cover), 0)
        self.assertAlmostEqual(np.ptp(cover), 5.8, delta=0.5)

    def test_backstops_reach_the_rendered_ground_along_the_forest_edge(self):
        bases = []
        for points, _, tint, *_ in cell(-2, 1)[0]:
            if tint != [71, 103, 85]:
                continue
            vertices = np.reshape(points, (-1, 4))
            u, v, z, _ = vertices[np.argmin(vertices[:, 2])]
            x, y = u - 2 * SPAN, v + SPAN
            if y < 600:
                bases.append(z - elevation(x, y))
        self.assertGreater(len(bases), 4)
        self.assertLessEqual(max(bases), 0.05)

    def test_six_playing_surfaces_by_the_terrace(self):
        for level in (2, 3):
            with self.subTest(level=level):
                # Inside each southern service half, clear of the white lines.
                for xy in [(-987, 703), (-918, 685), (-854, 670), (-937, 782)]:
                    red, green, _ = patch(level, *xy).mean((0, 1))
                    self.assertGreater(red - green, 65)
                for xy in [(-787, 653), (-720, 637)]:
                    red, green, blue = patch(level, *xy).mean((0, 1))
                    self.assertTrue(15 < red - green < 38)
                    self.assertGreater(blue, 125)
                # The white roof projects beyond the original western footprint.
                self.assertGreater(patch(level, -896, 711).mean(), 185)

    def test_six_nets_have_two_low_halves_with_a_drop_at_the_centre(self):
        # Each white tape descends from a post to a common centre strap.
        # The west tip of the first net lies across the edge of this cell.
        halves = {}
        for points, _, tint, *_ in cell(-2, 1)[0]:
            if tint != [252, 241, 216]:
                continue
            vertices = np.reshape(points, (-1, 4))
            post, strap = vertices.reshape(2, 2, 4).mean(axis=1)[:, :3]
            self.assertAlmostEqual(post[2] - strap[2], 0.156, delta=0.02)
            self.assertAlmostEqual(np.linalg.norm((strap - post)[:2]), 23.3, delta=0.18)
            key = tuple(np.round(strap[:2], 1))
            halves.setdefault(key, set()).add(np.sign(post[0] - strap[0]))
        self.assertEqual(len(halves), 6)
        for directions in halves.values():
            self.assertEqual(directions, {-1, 1})

    def test_all_three_lime_wings_and_both_solar_roofs_by_the_pitch(self):
        for level in (2, 3):
            with self.subTest(level=level):
                for xy in [(-1478, 439), (-1417, 432), (-1382, 419)]:
                    red, green, blue = patch(level, *xy).mean((0, 1))
                    self.assertGreater(green - red, 10)
                    self.assertGreater(green - blue, 28)
                for xy in [(-1421, 416), (-1388, 402)]:
                    red, _, blue = patch(level, *xy).mean((0, 1))
                    self.assertGreater(blue - red, 20)
                    self.assertLess(red, 110)


class ClubGames(unittest.TestCase):
    def test_one_racket_return_then_seven_separate_canopy_contacts(self):
        hits = []
        for i, frame in enumerate(frames("ballregen")):
            balls = painted(frame, FELT)
            if i in (7, 8, 9):
                # The first serve crosses the strings only at contact.
                rim = painted(frame, "#283d62")
                self.assertEqual((balls & binary_fill_holes(rim)).any(), i == 8)
            if i < 17:
                continue
            umbrella = np.logical_or.reduce([painted(frame, tint) for tint in CANOPY])
            if umbrella.any() and distance_transform_edt(~umbrella)[balls].min() < 3:
                hits.append(i)
                width = (np.ptp(np.where(umbrella)[1]) + 1) / (12 * SCALE)
                self.assertTrue(1.86 < width < 2.12)
        self.assertEqual(len(hits), 7)
        self.assertGreaterEqual(np.diff(hits).min(), 2)

    def test_sausage_lands_in_the_other_roll_and_returns(self):
        track = []
        for frame in frames("la-ola"):
            x, y = pixels("la-ola", frame, "#be4d2d")
            gap = distance_transform_edt(~painted(frame, "#edbc56"))
            track.append(
                (x.mean(), y.mean(), gap[painted(frame, "#be4d2d")].min() / 12)
            )
        x, y, gap = np.array(track).T
        self.assertLess(x[0], -3)
        self.assertGreater(x[24], 3)
        self.assertAlmostEqual(x[-1], x[0], delta=0.1)
        self.assertLess(gap[[0, 6, 18, 24, 30, 42, 47]].max(), 0.2)
        for apex in (12, 36):
            self.assertGreater(gap[apex], 7)
            self.assertAlmostEqual(x[apex], 0, delta=0.1)
            self.assertGreater(y[apex - 6] - y[apex], 5.5)

    def test_proportions_at_the_same_zoom(self):
        for key in ("ballregen", "la-ola"):
            for detail in (None, LOOPS[key]["details"][-1]):
                with self.subTest(scene=key, base=detail is None):
                    opening = next(sheet_frames(key, detail))
                    x, y = pixels(key, opening, base=detail is None)
                    # Exclude the handheld props, keep shoes and headwear.
                    body = y[(x < -4.85) if key == "la-ola" else (x > -6) & (x < -4.25)]
                    self.assertTrue(5.35 < np.ptp(body) < 6.8)
                    if key == "ballregen":
                        self.assertTrue(3.2 < np.ptp(y[x > 3]) < 4.45)
