"""The dressed ice-cream terrace: timing, scale and site."""

import unittest

import cafe_dressing
import numpy as np
import village_scenes
from dressing_checks import CENTRE, feet, size, track
from neighbourhood_art import SKINS, Paint
from shapely import LineString
from test_scene_dressing import VIEWS, painted, solid, tint


class Cafe(unittest.TestCase):
    def test_the_second_table_notices_the_pink_nose(self):
        pink = village_scenes.STRAWBERRY
        # The mother leans furthest towards the cone when the scoop lands.
        hair = []
        for frame in range(48):
            x, _ = tint(painted(village_scenes.ice_cream, frame / 48), SKINS[1][1])
            hair.append(x.mean())
        first = int(np.nonzero(np.array(hair) < min(hair) + 0.005)[0][0])
        self.assertEqual(first, round(cafe_dressing.DAB * 48))
        paper = track(cafe_dressing.second_table, "#efe9d8", None, np.mean)
        self.assertTrue(np.allclose(paper[: first + 1], paper[0], atol=0.05))
        # The newspaper sinks by 0.3 m while the guest laughs.
        self.assertGreater(paper[first + 6 : first + 14].min(), paper[0] + 0.8)
        # The sundae slides along the dipping tray and is caught again.
        box = (-6.5, -5.5, -3.0, -2.0)
        sundae = track(cafe_dressing.second_table, pink, box, np.mean)
        self.assertTrue(np.allclose(sundae[: first + 1], sundae[0], atol=0.05))
        self.assertGreater(sundae.max(), sundae[0] + 0.5)
        self.assertAlmostEqual(sundae[-1], sundae[0], delta=0.05)

    def test_the_second_table_is_the_cafes_own_furniture(self):
        story = Paint(12)
        village_scenes.terrace(story)
        table = painted(cafe_dressing.second_table, 0)
        widths = [np.ptp(tint(p, village_scenes.CANOPY)[0]) for p in (story, table)]
        self.assertAlmostEqual(widths[0], widths[1], delta=0.1)
        # A second parasol must not cover the story: its rim ends south of it.
        _, canopy = solid("eisnase", "tisch")
        story_bottom = VIEWS["eisnase"]["bounds"][3]
        self.assertGreater(canopy.min(), story_bottom)

    def test_the_terrace_keeps_off_the_pedestrian_street(self):
        (street,) = [
            LineString(points)
            for tags, points, _ in CENTRE
            if tags.get("highway") == "pedestrian"
            and tags.get("name") == "Dr.-Franz-Reich-Straße"
        ]
        for name, point in feet("eisnase"):
            # The lane is paved 2.5 m to either side of its centre line.
            self.assertGreater(street.distance(point), 2.5, name)

    def test_board_and_tubs_are_life_size(self):
        width, height = size(cafe_dressing.menu_board, 0, 0)
        self.assertAlmostEqual(height / 2.99, 1.0, delta=0.05)
        self.assertAlmostEqual(width / 3.8, 0.55, delta=0.05)
        p = Paint(12)
        cafe_dressing.tub(p, 0, 0, ("#ff0000",))
        x, y = tint(p, cafe_dressing.TERRACOTTA)
        self.assertAlmostEqual(np.ptp(x) / 3.8, 0.5, delta=0.05)
        self.assertAlmostEqual(np.ptp(y) / 2.99, 0.35, delta=0.05)


if __name__ == "__main__":
    unittest.main()
