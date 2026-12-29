"""The dressed football scenes: timing, scale and site."""

import gzip
import json
import unittest

import encounters
import ground_marks
import keeper_dressing
import kickabout_dressing
import numpy as np
import town_scenes
from dressing_checks import CENTRE, SITES, feet, size, track
from neighbourhood_art import AX, HONEY, LINEN, SKINS, Paint, person
from PIL import Image
from raster import SCALE, D
from scene_dressing import metres
from shapely import Point, Polygon
from sources import ROOT
from test_scene_dressing import painted, tint
from vector_region import OUT, SPAN, paths
from venue_survey import pixel


def facing_right(act):
    """The keeper story as it is painted, before it is mirrored for its goal."""
    return lambda p, t: act(p.mirrored(0), t)


class Pitches(unittest.TestCase):
    def test_overview_tiles_show_both_crossbars_and_the_halfway_line(self):
        detail = json.loads((ROOT / "src/data/region.json").read_text())["detail"]

        def patch(zoom, point):
            # Sample pale paint against the grass, allowing for antialiasing and
            # WebP compression. Floor also selects the right tile west of town.
            u, v = np.floor(np.asarray(point) * 2 ** (zoom - 2)).astype(int)
            path = ROOT / f"public/map/region/{zoom}/{u // 512}/{v // 512}.webp"
            with Image.open(path) as tile:
                i, j = u % 512, v % 512
                return np.asarray(tile.crop((i - 2, j - 2, i + 3, j + 3)), float)[:, :, 2]

        for key, field in ground_marks.PITCHES.items():
            centre, _, across = ground_marks.frame(key)
            for end in (-1, 1):
                foot, _, _ = ground_marks.goal_line(key, end)
                x, y = pixel(foot)
                bar = (x, y - field["goal"][1] * SCALE * D)
                line = pixel(centre + end * across * field["size"][1] * 0.26)
                with self.subTest(pitch=key, end=end):
                    # The tile selector falls back to zoom 1 outside these bounds.
                    columns = detail["rows"][str(int(y // detail["span"]))]
                    self.assertTrue(
                        any(l <= x / detail["span"] < r for l, r in columns)
                    )
                    for zoom in (1, 2, 3):
                        self.assertGreater(patch(zoom, bar).max(), 135 + 15 * zoom)
                        chalk = patch(zoom, line)
                        self.assertGreater(chalk.max() - np.median(chalk), 4)

    def test_the_chalk_fits_the_surveyed_outline(self):
        for key in ground_marks.PITCHES:
            field = Polygon(ground_marks.outline(key))
            chalk = ground_marks.lines(key)
            self.assertTrue(field.buffer(0.5).contains(chalk), key)
            # Goals stand at the ends, not across the sides.
            _, along, _ = ground_marks.frame(key)
            a, b = (ground_marks.goal_line(key, end)[0] for end in (-1, 1))
            self.assertAlmostEqual(
                float(np.dot(b - a, along)), ground_marks.PITCHES[key]["size"][0], 6
            )

    def test_the_keeper_waits_on_the_line_before_the_middle_of_the_goal(self):
        # His gloves hang beside his feet before the shot: see town_scenes.keeper.
        x, _ = tint(painted(town_scenes.keeper, 0), "#fcea59")
        feet = np.add(SITES["glanzparade"], metres(x.mean(), 1.23))
        middle, out, across = min(
            (ground_marks.goal_line("glanzparade", end) for end in (-1, 1)),
            key=lambda goal: np.hypot(*np.subtract(feet, goal[0])),
        )
        gap = feet - middle
        self.assertLess(abs(gap @ across), 0.6)
        self.assertTrue(0 < -gap @ out < 0.8, -gap @ out)

    def test_the_marks_are_published_in_every_cell_they_touch(self):
        for col, row in ground_marks.cells(SPAN):
            path = OUT / f"{col}/{row}.pack"
            if not path.exists():
                continue  # outside the published footprint
            pack = json.loads(gzip.decompress(path.read_bytes()))
            cover, shade, solids = ground_marks.additions(col, row, SPAN, paths)
            for mark in cover:
                self.assertIn(mark, pack[0], (col, row))
            self.assertIn(shade, pack[1], (col, row))
            for solid in solids:
                self.assertIn(solid, pack[3], (col, row))

    def test_both_squads_stand_on_their_mapped_pitch(self):
        for key, margin in (("glanzparade", 1.5), ("doppelpass", 4)):
            (pitch,) = [
                Polygon(points)
                for tags, points, _ in CENTRE
                if tags.get("leisure") == "pitch"
                and Polygon(points).contains(Point(SITES[key]))
            ]
            for name, point in feet(key):
                if name == "bank":
                    # The bench waits off the field, behind the goal line.
                    self.assertFalse(pitch.contains(point), name)
                    self.assertLess(pitch.distance(point), 5, name)
                    continue
                behind = key == "glanzparade" and name == "ground"
                if behind and not pitch.contains(point):
                    # Shots that missed roll a few metres past the goal.
                    self.assertLess(pitch.distance(point), 6, name)
                    continue
                self.assertTrue(pitch.contains(point), (key, name))
                # Metres to the touchline: nobody stands on the line itself.
                if not behind:
                    self.assertGreater(
                        pitch.exterior.distance(point), margin, (key, name)
                    )

    def test_the_bench_celebrates_once_the_keeper_holds_the_ball(self):
        # The story's ball is at the gloves from pose 17: see town_scenes.keeper.
        held = []
        for frame in range(48):
            story = painted(facing_right(town_scenes.keeper), frame / 48)
            bx, by = tint(story, "#fffdf9")
            gx, gy = tint(story, "#fcea59")
            near = np.hypot(bx.mean() - gx.mean(), by.mean() - gy.mean()) < 1.0
            held.append(bool(near))
        first = held.index(True)
        self.assertEqual(first / 48, keeper_dressing.SAVE)
        # Arms of the left substitute, in the skin of figure 3.
        arms = track(
            keeper_dressing.substitutes, SKINS[3][0], (-8.5, -9, -3.8, 1), np.mean
        )
        rest = arms[0]
        self.assertTrue(np.allclose(arms[: first + 1], rest, atol=0.05))
        # Both arms are over the head once the ball is held, and down again
        # before it is back at the shooter's feet at pose 42.
        up = np.nonzero(arms < rest - 0.9)[0]
        self.assertGreater(len(up), 6)
        self.assertTrue(held[up.min()])
        self.assertLess(up.max(), 40)
        self.assertAlmostEqual(arms[-1], rest, delta=0.05)

    def test_the_first_in_line_clutches_his_head_at_the_save(self):
        hands = track(keeper_dressing.queue, SKINS[3][0], (2, -9, 6, 1), np.mean)
        save = round(keeper_dressing.SAVE * 48)
        self.assertTrue(np.allclose(hands[:save], hands[0], atol=0.1))
        self.assertLess(hands[save + 4 : save + 10].max(), hands[0] - 0.5)

    def test_bench_ball_and_kit_are_life_size(self):
        p = Paint(12)
        keeper_dressing.bench(p, -4.2, 4.2, 0)
        x, y = tint(p, HONEY)
        # The board is 2.2 m long, 0.45 m up and 0.24 m deep.
        self.assertAlmostEqual((np.ptp(x) - 0.55) / 3.8, 2.2, delta=0.06)
        self.assertAlmostEqual(-y.max() / 2.99, 0.45, delta=0.04)
        # The spare balls are the story's ball.
        story = painted(facing_right(town_scenes.keeper), 0)
        own = Paint(12)
        keeper_dressing.ball(own, 0, 0)
        widths = [np.ptp(tint(p, "#fffdf9")[0]) for p in (story, own)]
        self.assertAlmostEqual(widths[0], widths[1], delta=0.1)
        self.assertAlmostEqual(
            size(keeper_dressing.ball, 0, 0)[0] / 3.8, 0.27, delta=0.03
        )
        width, height = size(keeper_dressing.kit_bag, 0, 0, "#000000")
        self.assertAlmostEqual(width / 3.8, 0.68, delta=0.05)
        self.assertLess(height / 2.99, 0.5)

    def test_heads_at_the_bolzplatz_follow_the_storys_ball(self):
        linen = tuple(bytes.fromhex(LINEN[1:]))
        frames = []
        for frame in range(48):
            p = painted(encounters.pass_ball, frame / 48)
            frames.append((np.asarray(p.image)[..., :3] == linen).all(axis=2))
        # The cones' stripes stay put. What moves in linen is the ball.
        still = np.logical_and.reduce(frames)
        for frame, mask in enumerate(frames):
            _, x = np.nonzero(mask & ~still)
            ball = x.mean() / 12 - AX
            t = frame / 48
            self.assertAlmostEqual(kickabout_dressing.ball_x(t), ball, delta=0.15)
            if abs(ball) < 2:
                continue
            # The dog's muzzle points to the side the ball is on.
            watching = painted(kickabout_dressing.onlookers, t)
            muzzle, _ = tint(watching, LINEN, (0.5, -1.65, 3.6, -1.0))
            head, _ = tint(watching, kickabout_dressing.FUR, (0.5, -2.1, 3.6, -1.2))
            self.assertGreater((muzzle.mean() - head.mean()) * ball, 0, frame)

    def test_the_dog_is_smaller_than_the_children_it_sits_with(self):
        _, dog = size(kickabout_dressing.sitting_dog, 0, 0, 1, 0)
        _, adult = size(lambda p: person(p, 0, 0, 3))
        # 0.73 m to the ears: a mongrel of medium size on its haunches.
        self.assertAlmostEqual(dog / 2.99, 0.73, delta=0.06)
        self.assertLess(dog, 0.4 * adult)


if __name__ == "__main__":
    unittest.main()
