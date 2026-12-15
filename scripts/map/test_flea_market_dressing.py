"""The dressed children's flea market: timing, scale and site."""

import json
import unittest

import flea_market_dressing as market
import numpy as np
import town_scenes
from dressing_checks import CENTRE, feet, size, track
from neighbourhood_art import GOLD, SKINS, WOOD, Paint
from pose_stream import read_poses
from shapely import LineString, Polygon
from sources import ROOT
from test_scene_dressing import CELLS, VIEWS, painted, solid, tint

KEY = "baerenexpress"


class FleaMarket(unittest.TestCase):
    def test_the_lawn_jumps_up_when_the_paddle_gives_the_all_clear(self):
        paddle = track(town_scenes.flea_market, "#0e9167", None, np.mean)
        clear = paddle < paddle.min() + 0.1
        rest = paddle > paddle.max() - 0.1
        self.assertGreaterEqual(clear.sum(), 5)
        # The toddler leaves the ground only while the paddle is up.
        shoes = track(market.family, "#413c39", (1.5, -2.5, 4.5, 1.2), np.max)
        self.assertGreater(np.ptp(shoes[clear]), 0.4)
        self.assertLess(np.ptp(shoes[rest]), 0.05)
        # The girl's rabbit dances a third of a metre above its resting place.
        rabbit = track(
            market.cuddly_toys, market.PLUSH[2][0], (2.8, -7, 7.5, 2), np.mean
        )
        self.assertLess(rabbit[clear].max(), rabbit[rest].mean() - 0.8)

    def test_the_price_is_agreed_before_money_changes_hands(self):
        offer, refuse, better, deal = np.array(
            [market.haggle(frame / 48) for frame in range(48)]
        ).T
        order = [act.argmax() for act in (offer, refuse, better, deal)]
        self.assertEqual(order, sorted(order))

        # Both hands meet over the blanket at the deal and not before.
        def gap(frame):
            p = painted(market.books, frame / 48)
            box = (3.0, -2.2, 7.0, 2.6)
            hands = [tint(p, SKINS[shade][0], box) for shade in (1, 3)]
            if any(len(x) == 0 for x, _ in hands):
                return 9.0
            return hands[1][0].min() - hands[0][0].max()

        self.assertLess(gap(int(deal.argmax())), 1.0)
        self.assertGreater(gap(0), 1.5)

    def test_every_stall_stands_on_the_open_park_lawn(self):
        park = [
            Polygon(points)
            for tags, points, _ in CENTRE
            if tags.get("leisure") == "park" and points[0] == points[-1]
        ]
        ways = [
            LineString(points)
            for tags, points, _ in CENTRE
            if tags.get("highway") and len(points) > 1
        ]
        for name, point in feet(KEY):
            self.assertTrue(any(area.contains(point) for area in park), name)
            self.assertGreater(min(way.distance(point) for way in ways), 10, name)

    def test_no_walker_crosses_the_market(self):
        walks = json.loads((ROOT / "src/data/walks.json").read_text())
        walkers = read_poses(ROOT / "public/map/walkers.bin")[:, :2]
        x, y = (walkers / walks["positionScale"]).T
        left, top, right, bottom = VIEWS[KEY]["sceneryBounds"]
        inside = (x > left - 8) & (x < right + 8) & (y > top - 8) & (y < bottom + 8)
        self.assertFalse(inside.any())

    def test_stalls_leave_the_toy_train_in_the_open(self):
        left, top, right, bottom = VIEWS[KEY]["bounds"]
        for name in CELLS[KEY]:
            x, y = solid(KEY, name)
            over = (x > left + 1) & (x < right - 1) & (y > top + 1) & (y < bottom - 1)
            self.assertFalse(over.any(), name)

    def test_stall_props_are_life_size(self):
        def metres(artist, *args):
            width, height = size(artist, *args)
            return width / 3.8, height / 2.99

        width, height = metres(market.pram, 0, 0)
        self.assertAlmostEqual(width, 1.2, delta=0.1)
        self.assertAlmostEqual(height, 1.08, delta=0.08)
        _, height = metres(market.rail, 0, 0, 0)
        self.assertAlmostEqual(height, 1.3, delta=0.1)
        width, _ = metres(market.book, 0, 0, GOLD)
        self.assertAlmostEqual(width, 0.33, delta=0.05)
        # Table top, from the ground to the laid cloth.
        p = painted(market.cake_table, 0)
        x, y = tint(p, "#fff6e0")
        self.assertAlmostEqual(np.ptp(x) / 3.8, 2.6, delta=0.15)
        _, legs = tint(p, WOOD, (-5, 0, 5, 3))
        self.assertAlmostEqual((legs.max() - y.max()) / 2.99, 0.8, delta=0.12)
        toy = Paint(12)
        market.robot(toy.scaled(0.8), 0, 0)
        self.assertAlmostEqual(
            np.ptp(np.array(toy.image.getbbox())[[1, 3]]) / 12 / 2.99, 0.5, delta=0.05
        )


if __name__ == "__main__":
    unittest.main()
