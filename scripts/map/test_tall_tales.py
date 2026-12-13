"""Look for motion and contact in the delivered inspection sheets."""

import unittest

import countryside
import numpy as np
import wetlands
from shapely import Point
from test_encounter_art import frames


def centres(key, colour):
    xy = []
    for frame in frames(key):
        y, x = np.where((frame == colour).all(axis=2))
        if not len(x):
            raise AssertionError(f"Missing {colour} in frame {len(xy)} of {key}")
        xy.append((x.mean(), y.mean()))
    return np.array(xy) / 12


class TaleTests(unittest.TestCase):
    def test_paper_boat_rises_clear_of_the_water_and_returns(self):
        # Even a generous circle around the moving boat clears shore plants.
        water = countryside.lautersee().difference(wetlands.stands())
        self.assertTrue(water.contains(Point(-1050, -1538).buffer(15)))
        boat = centres("seegespenst", [214, 60, 67])
        self.assertGreater(boat[0, 1] - boat[24, 1], 9)
        self.assertLess(np.linalg.norm(boat[0] - boat[-1]), 0.32)
        self.assertLess(np.linalg.norm(np.diff(boat, axis=0), axis=1).max(), 1.35)

    def test_wings_lift_the_pig_but_leave_the_windsock_in_place(self):
        height = centres("flugschwein", [72, 173, 187])[:, 1]
        self.assertGreater(height[0] - height.min(), 7.7)
        self.assertLess(abs(height[0] - height[-1]), 0.3)
        # Brown and cream are shared with the pilot. Isolate the pole at right.
        pole = []
        for image in frames("flugschwein"):
            y, x = np.where((image == [116, 82, 60]).all(axis=2))
            pole.append(y[x > image.shape[1] * 0.70].max())
        self.assertEqual(np.ptp(pole), 0)

    def test_fountain_raises_the_gnome_and_the_kite_lifts_the_dog(self):
        for key, colour, minimum in [
            ("zwergenstart", [22, 100, 145], 8),
            ("dackelflug", [177, 87, 50], 4),
        ]:
            y = centres(key, colour)[:, 1]
            self.assertGreater(y[0] - y.min(), minimum)
            self.assertLess(abs(y[-1] - y[0]), 0.3)

    def test_carrot_only_appears_after_the_rabbit_emerges(self):
        carrot = np.array(
            [
                np.sum((frame == [239, 112, 36]).all(axis=2))
                for frame in frames("zauberhase")
            ]
        )
        self.assertFalse(carrot[:21].any())
        self.assertGreater(carrot[31], 30)
        self.assertFalse(carrot[40:].any())

    def test_gnome_stays_smaller_than_the_gardener_throughout_the_flight(self):
        for image in frames("zwergenstart"):
            boots, x = np.where((image == [50, 54, 80]).all(axis=2))
            red, u = np.where((image == [214, 60, 67]).all(axis=2))
            # The lever is also red. Only the hat is above the boots.
            hat = red[(u >= x.min()) & (u <= x.max())]
            shoes, _ = np.where((image == [65, 60, 57]).all(axis=2))
            hair, _ = np.where((image == [135, 90, 55]).all(axis=2))
            ratio = (boots.max() - hat.min()) / (shoes.max() - hair.min())
            self.assertTrue(0.30 < ratio < 0.45, ratio)
