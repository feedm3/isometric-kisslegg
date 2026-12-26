"""Fit facade details without changing survey meshes or foreground depth."""

import unittest

import numpy as np
from facades import SurveyFaces
from landscape import draw_buildings
from raster import project


def front(width, eaves, ridge=None):
    wall = [[width, 0, eaves], [0, 0, eaves], [0, 0, 0], [width, 0, 0]]
    if ridge:
        wall.insert(1, [width / 2, 0, ridge])
    return np.array(wall, float)


def render(points, function, *, seed=3):
    faces = SurveyFaces([(1, [points])], function)
    depth = np.full((480, 700), -1.0, np.float32)
    image = np.zeros((*depth.shape, 3), np.uint8)
    model = (seed, faces, 0.0, points[:, 2].max())
    draw_buildings(image, depth, [model], offset=(2048, 1480), density=8)

    def colour(x, z):
        u, v = project(x, 0, z)
        return image[int((v - 1480) * 8), int((u - 2048) * 8)].astype(int)

    return colour, depth


class Facades(unittest.TestCase):
    def test_upper_windows_stop_at_the_eaves_even_on_an_unsplit_gable(self):
        paint, depth = render(front(9.9, 5.2, 9.0), "31001_1010")
        # A second row would be cut by the eaves. The gable stays plain.
        self.assertLess(paint(1.3, 1.6)[0], paint(1.3, 4.6)[0] * 0.6)
        np.testing.assert_array_equal(paint(1.3, 4.6), paint(4.7, 7.6))
        # Painting glass, frames and shutters must not alter actor visibility.
        _, plain = render(front(9.9, 5.2, 9.0), "31001_2523")
        np.testing.assert_array_equal(depth, plain)

    def test_shutters_clear_door_frames_and_narrow_bays(self):
        paint, _ = render(front(9.9, 6), "31001_1010")
        shutter = paint(0.55, 1.55)
        self.assertGreater(shutter[1], shutter[0] + 15)
        self.assertGreater(paint(3.85, 1.55)[0], shutter[0] * 2)
        self.assertLess(paint(4.95, 1.55)[0], paint(3.85, 1.55)[0] * 0.6)
        narrow, _ = render(front(8.4, 6), "31001_1010")
        np.testing.assert_array_equal(narrow(0.3, 1.55), narrow(0.3, 2.7))

    def test_gate_braces_and_rolling_slats_follow_the_recorded_use(self):
        barn, _ = render(front(10, 7), "31001_2721")
        garage, _ = render(front(10, 7), "31001_2463")
        # Compare points either side of the sloping brace at one height.
        self.assertGreater(barn(6.02, 2)[0], barn(5.5, 2)[0] + 20)
        np.testing.assert_array_equal(garage(6.02, 2), garage(5.5, 2))
        self.assertLess(garage(5.5, 1.75)[0], garage(5.5, 2)[0])

    def test_light_strip_is_above_the_gate_and_away_from_hall_corners(self):
        paint, _ = render(front(12, 8), "31001_2120")
        self.assertLess(paint(6.05, 7)[0], paint(6.05, 5)[0] * 0.65)
        np.testing.assert_array_equal(paint(0.2, 7), paint(6.05, 5))

    def test_tanks_have_bands_but_no_residential_windows(self):
        tank, _ = render(front(10, 6), "51003_1205")
        np.testing.assert_array_equal(tank(1.4, 1.8), tank(5.2, 1.8))
        self.assertLess(tank(1.4, 1.4)[0], tank(1.4, 1.8)[0] * 0.9)

    def test_only_complete_vents_fit_below_the_eaves(self):
        tall, _ = render(front(10, 7), "31001_2721")
        low, _ = render(front(10, 4.65, 8), "31001_2721")
        self.assertLess(tall(1.2, 4.48)[0], low(1.2, 4.48)[0] * 0.65)
        np.testing.assert_array_equal(tall(5.5, 2), low(5.5, 2))
        np.testing.assert_array_equal(tall(5.5, 4.22), low(5.5, 4.22))

    def test_flower_box_clears_the_door_and_top_of_the_sill(self):
        wall, _ = render(front(9.9, 6), "31001_1010", seed=1)
        box = wall(1.65, 0.73)
        self.assertGreater(box[0], box[1] + 30)
        self.assertGreater(wall(1.65, 1.17)[0], box[0])
        self.assertLess(wall(4.95, 0.73)[0], box[0] - 25)

    def test_only_a_full_shared_eave_receives_an_attic_window(self):
        wall = front(8, 6)
        upper = np.array([[8, 0, 6], [4, 0, 9], [0, 0, 6]], float)

        def sample(width, triangle, use="31001_1010"):
            faces = SurveyFaces([(1, [triangle]), (1, [front(width, 6)])], use)
            depth = np.full((480, 700), -1.0, np.float32)
            image = np.zeros((*depth.shape, 3), np.uint8)
            draw_buildings(
                image, depth, [(3, faces, 0.0, 9.0)], offset=(2048, 1480), density=8
            )

            def pixel(x, z):
                px, py = project(x, 0, z)
                return image[int((py - 1480) * 8), int((px - 2048) * 8)].astype(int)

            return pixel, depth

        paint, depth = sample(8, upper)
        plain, original = sample(8, upper, "31001_2523")
        np.testing.assert_array_equal(depth, original)
        self.assertLess(paint(3.75, 7.2)[0], paint(3, 7.2)[0] * 0.6)
        self.assertGreater(paint(4, 7.2)[0], paint(3.75, 7.2)[0] * 1.7)
        self.assertTrue(np.all(plain(3.75, 7.2) > paint(3.75, 7.2)))
        for width, triangle in [
            (9, upper),
            (8, upper + np.array([0.3, 0, 0])),
            (8, np.array([wall[0], [5.3, 0, 9], wall[1]])),
        ]:
            fragment, _ = sample(width, triangle)
            np.testing.assert_array_equal(fragment(3.75, 7.2), fragment(3, 7.2))
        timber, _ = sample(8, upper, "31001_2721")
        self.assertLess(timber(3.65, 7.19)[0], timber(3.51, 7.19)[0] * 0.8)
