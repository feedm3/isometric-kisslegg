"""Fit facade details without changing survey meshes or foreground depth."""

import unittest
from unittest.mock import patch

import gate_approaches
import numpy as np
from civic_models import Model
from facades import SurveyFaces, house
from landscape import ADDITIONS, draw_buildings
from raster import project
from shapely import STRtree, box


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
    def test_only_a_single_clear_approach_can_receive_a_gate(self):
        south = front(6, 3)
        # Walk the north face in the opposite direction and begin on the
        # last floor vertex. Its edge crosses the end of the survey ring.
        north = np.roll(south[::-1] + [0, 7, 0], -1, axis=0)
        roof = np.array([[0, 0, 3], [6, 0, 3], [6, 7, 3], [0, 7, 3]], float)
        near = box(1, -6, 5, 0)
        far = box(1, 7, 5, 13)

        streets = (box(-6, -12, 12, -7), box(-6, 14, 12, 19))

        def gates(
            *courts,
            use="31001_2463",
            walls=(),
            blocks=(),
            roads=streets,
            parking=(),
            ground=lambda x, y: 0,
        ):
            sides = []

            def record(_rgb, _depth, p, _indices, _colour, kind=0, *args, **kwargs):
                if kind > 21 and kind % 16 in (7, 9, 11, 15):
                    sides.append(p[:, 1].mean())

            faces = SurveyFaces(
                [(1, [p]) for p in (south, north, *walls)] + [(2, [roof])], use
            )
            edge = gate_approaches.drive(
                faces,
                0,
                gate_approaches.Access(courts, roads, parking),
                STRtree(blocks),
                ground,
            )
            with patch("gate_approaches.register", return_value={3: edge}):
                draw_buildings(None, None, [(3, faces, 0, 3)], emit=record)
            return sides

        self.assertEqual(gates(far), [7])
        self.assertEqual(gates(near), [0])
        self.assertFalse(gates(near, far))
        # A tiny clipped corner, a road or a split at its kerb must not
        # make an equally plausible entrance on the far side disappear.
        self.assertFalse(gates(near, box(1, 7, 4.1, 13)))
        # A second lane fits at one end of the north wall, beside a lawn.
        self.assertFalse(gates(near, box(3.55, 7, 6, 13)))
        self.assertFalse(gates(near, box(0.33, 7, 2.74, 13)))
        self.assertFalse(gates(near, roads=(*streets, box(-6, 7, 12, 12))))
        self.assertFalse(
            gates(near, box(1, 7, 5, 10), roads=(*streets, box(-6, 10, 12, 15)))
        )
        self.assertFalse(gates(near, roads=(box(-6, -28, 12, -21),)))
        # A shared court runs behind the building to a road. Its southern
        # branch is a dead end, and a corner contact is no better.
        self.assertFalse(gates(near.union(box(4.5, -4, 9, 14)), roads=streets[1:]))
        self.assertFalse(gates(near, roads=(box(5, -12, 12, -7),)))
        self.assertFalse(gates(near, blocks=[box(0, -6.75, 6, -6.4)]))
        self.assertFalse(gates(near, parking=(far,)))
        self.assertFalse(gates())
        self.assertFalse(gates(box(2.4, -7, 3.6, 0)))  # Garden path
        self.assertFalse(gates(box(-10, -5, 20, -2)))  # Road across a verge
        self.assertFalse(gates(near, blocks=[box(0, -0.5, 7, -0.1)]))
        self.assertFalse(gates(near, blocks=[box(3.5, -4, 5, -3)]))
        self.assertFalse(gates(near, ground=lambda x, y: 0.85))  # Buried threshold
        self.assertFalse(gates(near, ground=lambda x, y: (0, 1.3)))  # Raised mesh
        self.assertFalse(gates(near, ground=lambda x, y: -y / 4))  # Steep bank
        for use in ("31001_1010", "31001_1121", "31001_2120", "31001_2723"):
            self.assertFalse(gates(near, use=use))
        # Even a low, narrow side with too little space for the illustrated
        # gate can have its own access. That makes the south wall ambiguous.
        for short in (2, 3):
            west = np.array([[0, 0, short], [0, 3, short], [0, 3, 0], [0, 0, 0]], float)
            self.assertFalse(gates(near, box(-5, 0, 0, 3), walls=[west]))

    def test_paving_along_the_long_side_does_not_make_a_shallow_garage_usable(self):
        roof = np.array([[0, 0, 3], [6, 0, 3], [6, 3, 3], [0, 3, 3]], float)
        faces = [(1, [front(6, 3)]), (2, [roof])]
        yard = gate_approaches.Access([box(0, -6, 6, 0)], [box(-6, -12, 12, -7)])
        self.assertIsNone(
            gate_approaches.drive(faces, 0, yard, STRtree([]), lambda x, y: 0)
        )

    def test_named_buildings_do_not_pick_up_an_extra_street_door(self):
        # The additions painter owns these fronts. Even a paved yard outside
        # a wide surveyed wall must leave the generic background unbroken.
        faces = SurveyFaces([(1, [front(10, 5)])], "31001_2463")
        seed = 1266
        approach = [[0, 0], [10, 0]]
        with (
            patch.dict(ADDITIONS, {seed: lambda: Model((0, 0, 0))}),
            patch("gate_approaches.register", return_value={seed: approach}),
        ):
            recorded = []
            draw_buildings(
                None,
                None,
                [(seed, faces, 0, 5)],
                emit=lambda *args, **_: recorded.append(args[5]),
            )
        self.assertEqual([code % 16 for code in recorded], [10])

    def test_upper_windows_stop_at_the_eaves_even_on_an_unsplit_gable(self):
        paint, depth = render(front(9.9, 5.2, 9.0), "31001_1010")
        # A second row would be cut by the eaves. The gable stays plain.
        self.assertLess(paint(1.3, 1.6)[0], paint(1.3, 4.6)[0] * 0.6)
        np.testing.assert_array_equal(paint(1.3, 4.6), paint(4.7, 7.6))
        # Painting glass, frames and shutters must not alter actor visibility.
        _, plain = render(front(9.9, 5.2, 9.0), "31001_2523")
        np.testing.assert_array_equal(depth, plain)

    def test_unconfirmed_house_front_keeps_the_middle_window_and_shutters(self):
        paint, _ = render(front(9.9, 6), "31001_1010")
        shutter = paint(0.55, 1.55)
        self.assertGreater(shutter[1], shutter[0] + 15)
        np.testing.assert_array_equal(paint(3.85, 1.55), shutter)
        self.assertLess(paint(4.65, 1.55)[0], paint(4.65, 0.75)[0] * 0.6)
        narrow, _ = render(front(8.4, 6), "31001_1010")
        np.testing.assert_array_equal(narrow(0.3, 1.55), narrow(0.3, 2.7))

    def test_gate_braces_and_rolling_slats_follow_the_recorded_use(self):
        with patch("gate_approaches.register", return_value={3: [[0, 0], [10, 0]]}):
            barn, _ = render(front(10, 7), "31001_2721")
            garage, _ = render(front(10, 7), "31001_2463")
        # Compare points either side of the sloping brace at one height.
        self.assertGreater(barn(6.02, 2)[0], barn(5.5, 2)[0] + 20)
        np.testing.assert_array_equal(garage(6.02, 2), garage(5.5, 2))
        self.assertLess(garage(5.5, 1.75)[0], garage(5.5, 2)[0])

    def test_light_strip_is_high_on_the_wall_and_clear_of_hall_corners(self):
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
        np.testing.assert_array_equal(wall(4.95, 0.73), box)
        # A hand-placed door still clears both shutters and planters.
        n = 2 + 32 + 64
        self.assertGreater(house(n, True, 3.85, 1.55, 9.9)[0], 0.9)
        self.assertLess(house(n, True, 4.95, 0.73, 9.9)[0], 0.6)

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
