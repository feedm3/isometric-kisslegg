"""Pass detection, calm scheduling and the published reaction windows."""

import json
import math
import unittest

import numpy as np
import world_events
from resident_reactions import KINDS, PERIODS, REACTIONS, SHAPE, fitted_period
from sources import ROOT
from world_events import (
    COOL_DOWN,
    LINGER,
    LOOP,
    MAX_PER_LOOP,
    PX_EAST,
    PX_NORTH,
    PX_UP,
    READY,
    SHORTEST,
    STEP,
    Pass,
    Passer,
    active,
    attentive,
    passes,
    schedule,
    window,
)

TIMES = np.arange(0, LOOP, STEP)


def crossing(at, speed, *, offset=0.0, name="test", event="walker", parts=(0.0,)):
    """A mover on a straight east-west line, metres per second towards the east.

    It crosses x = 0 at `at` seconds, `offset` metres south of the origin, and
    travels a 240 m beat so that it returns only once per loop.
    """
    along = ((TIMES - at + LOOP / 2) % LOOP - LOOP / 2) * speed
    xs = (along[:, None] + np.array(parts)[None, :]) * PX_EAST
    ys = np.full_like(xs, offset * PX_NORTH)
    return Passer(name, event, np.stack([xs, ys], axis=-1))


class PassTests(unittest.TestCase):
    def test_a_walker_is_found_once_at_its_closest_moment_and_distance(self):
        walker = crossing(100, 1.25, offset=6)
        (found,) = passes(np.array([0.0, 0.0]), walker, 16)
        self.assertAlmostEqual(found.distance, 6, delta=0.05)
        # "Closest" opens 1.5 m before the minimum: 6 → 7.5 m is 4.5 m of travel.
        self.assertAlmostEqual(found.time, 100 - 4.5 / 1.25, delta=2 * STEP)
        self.assertEqual(found.side, -1)  # heading east, it arrives from the left

    def test_the_arrival_side_follows_the_direction_of_travel(self):
        westbound = crossing(300, -1.25, offset=-6)
        (found,) = passes(np.array([0.0, 0.0]), westbound, 16)
        self.assertEqual(found.side, 1)

    def test_a_pass_outside_the_radius_is_ignored(self):
        self.assertEqual(
            passes(np.array([0.0, 0.0]), crossing(100, 1.25, offset=17), 16), []
        )

    def test_a_visit_across_the_seam_of_the_loop_is_one_pass(self):
        walker = crossing(719.5, 1.25, offset=3)
        (found,) = passes(np.array([0.0, 0.0]), walker, 16)
        self.assertGreater(found.time, 700)
        self.assertLess(found.time, 720)

    def test_a_train_counts_from_its_leading_cab(self):
        # 100 m long at 20 m/s: the centre is abreast at 200 s, the cab 2.5 s earlier.
        train = crossing(
            200, 20, offset=8, event="train", parts=np.linspace(-50, 50, 26)
        )
        (found,) = passes(np.array([0.0, 0.0]), train, 45)
        self.assertAlmostEqual(found.distance, 8, delta=0.3)
        self.assertAlmostEqual(found.time, 197.5, delta=0.5)

    def test_a_glider_overhead_counts_only_while_low_enough_to_be_seen(self):
        low = crossing(100, 25, event="glider")
        anchor = np.array([0.0, 0.0])
        for height, expected in ((40, 1), (300, 0), (0, 0)):
            aircraft = Passer(
                "g", "glider", low.points, np.full(len(TIMES), float(height))
            )
            self.assertEqual(len(passes(anchor, aircraft, 70)), expected, height)

    def test_a_permanent_neighbour_is_no_event(self):
        still = Passer("statue", "walker", np.zeros((len(TIMES), 1, 2)))
        self.assertEqual(passes(np.array([4.0, 0.0]), still, 16), [])


class WindowTests(unittest.TestCase):
    def test_a_window_enters_and_leaves_on_the_gestures_first_pose(self):
        for style, phase_byte in ((4, 0), (0, 201), (15, 77), (9, 255), (18, 3)):
            period = fitted_period(PERIODS[style], phase_byte)
            phase = phase_byte / 256
            for kind in KINDS:
                rise, relax = SHAPE[kind]
                for moment in (0.3, 123.4, 500.0, 719.9):
                    start, duration = window(moment, kind, period, phase)
                    cycles = start / period + phase
                    self.assertAlmostEqual(cycles, round(cycles), places=9)
                    self.assertAlmostEqual(
                        duration / period, round(duration / period), places=9
                    )
                    self.assertGreaterEqual(start, 0)
                    self.assertLess(start, LOOP)
                    self.assertGreaterEqual(duration, SHORTEST[kind])
                    self.assertLess(duration, 3 * max(period, SHORTEST[kind]))
                    # The raised pose is ready for the moment and outlasts it.
                    since = (moment - start) % LOOP
                    self.assertLessEqual(rise * duration, since + READY[kind] + 1e-6)
                    self.assertGreaterEqual(
                        relax * duration, since + LINGER[kind] - 1e-6
                    )

    def test_the_period_matches_the_browser_rounding(self):
        # fitWorldPeriod(4.8) → 720 / 150, and 720 / 7.5 = 96 repetitions exactly.
        self.assertEqual(fitted_period(4.8), 4.8)
        self.assertEqual(fitted_period(7.5), 7.5)
        self.assertEqual(
            fitted_period(2.9, 255), 720 / round(720 / (2.9 * (1 + 255 / 2048)))
        )


class ScheduleTests(unittest.TestCase):
    def test_frequent_passes_leave_a_calm_resident(self):
        found = [Pass(float(t), 5.0, 1, "path", "walker") for t in range(5, 720, 20)]
        busy = [
            Pass(float(t), 5.0, 1, f"train-{t}", "train") for t in range(5, 720, 20)
        ]
        for items in (found, busy):
            windows = schedule(items, 4, 0, PERIODS)
            self.assertLessEqual(len(windows), MAX_PER_LOOP)
            self.assertGreater(len(windows), 0)
            for i, (start, duration, _, _) in enumerate(windows):
                following = windows[(i + 1) % len(windows)][0]
                gap = (following - start - duration) % LOOP
                if len(windows) > 1:
                    self.assertGreaterEqual(gap, COOL_DOWN)
        # One footpath greets the same resident at most twice per loop.
        self.assertEqual(len(schedule(found, 4, 0, PERIODS)), 2)

    def test_distant_passes_are_noticed_only_now_and_then(self):
        def share(distance):
            noticed = [
                attentive(f"{i},0", Pass(float(i), distance, 1, "ice", "train"))
                for i in range(400)
            ]
            return sum(noticed) / len(noticed)

        self.assertEqual(share(5), 1)
        self.assertEqual(share(13), 1)
        self.assertAlmostEqual(share(45), 0.3, delta=0.08)
        self.assertGreater(share(30), share(45))
        # The same resident and pass always decide the same way.
        once = Pass(100.0, 40.0, 1, "ice", "train")
        self.assertEqual(attentive("1,2", once), attentive("1,2", once))

    def test_a_train_wins_the_moment_over_a_walker(self):
        found = [
            Pass(100.0, 3.0, -1, "path", "walker"),
            Pass(110.0, 30.0, 1, "ice", "train"),
        ]
        ((start, duration, kind, side),) = schedule(found, 4, 0, PERIODS)
        self.assertEqual((kind, side), ("wave", 1))
        self.assertLess((110 - start) % LOOP, duration)

    def test_animals_startle_and_people_look_up(self):
        glide = [Pass(50.0, 20.0, 1, "ask", "glider")]
        self.assertEqual(schedule(glide, 2, 0, PERIODS)[0][2], "lookup")
        self.assertEqual(schedule(glide, 15, 0, PERIODS)[0][2], "startle")
        self.assertEqual(schedule(glide, 13, 0, PERIODS), [])  # butterflies carry on

    def test_only_the_closest_gardener_waves_when_the_plane_passes_at_midnight(self):
        # The nearest two houses are under a second apart on opposite
        # sides of the world seam. Another neighbour greets the pilot later.
        houses = [
            [-8 * PX_EAST, 4 * PX_NORTH, 8, 0],
            [6 * PX_EAST, 0, 8, 0],
            [60 * PX_EAST, 0, 8, 0],
        ]
        plane = crossing(0, 20, event="biplane")
        observed = world_events.cues(houses, [plane], PERIODS)
        self.assertEqual(
            set(observed), {world_events.actor_key(*row[:2]) for row in houses[1:]}
        )

    def test_lookup_wraps_across_the_seam(self):
        windows = schedule([Pass(719.0, 5.0, -1, "bodo", "train")], 15, 0, PERIODS)
        ((start, duration, *_),) = windows
        self.assertGreater(start + duration, LOOP)
        before = active(windows, 719.99)
        after = active(windows, 0.01)
        self.assertEqual(before[:2], ("startle", -1))
        self.assertEqual(after[:2], ("startle", -1))
        self.assertAlmostEqual(after[2] - before[2], 0.02 / duration, places=9)
        self.assertIsNone(active(windows, (start + duration + 0.01) % LOOP))
        self.assertIsNone(active(windows, (start - 0.01) % LOOP))


class PublishedCueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = world_events.residents()
        cls.manifest = json.loads(
            (ROOT / "public/map/atlas-residents/cues.json").read_text()
        )

    def test_the_manifest_matches_the_shipped_timetables(self):
        result = world_events.cues(self.rows, list(world_events.passers()), PERIODS)
        self.assertEqual(json.loads(world_events.encoded(result)), self.manifest)

    def test_every_window_belongs_to_a_resident_and_rests_before_and_after(self):
        self.assertEqual(self.manifest["kinds"], KINDS)
        by_key = {world_events.actor_key(*row[:2]): row for row in self.rows}
        total = 0
        for key, flat in self.manifest["actors"].items():
            _, _, style, phase_byte, *_ = by_key[key]
            period = fitted_period(PERIODS[style], phase_byte)
            windows = [flat[i : i + 3] for i in range(0, len(flat), 3)]
            self.assertEqual(windows, sorted(windows))
            total += len(windows)
            for i, (start, duration, code) in enumerate(windows):
                kind = KINDS[code // 2]
                self.assertIn(kind, REACTIONS[style].values())
                cycles = start / period + phase_byte / 256
                self.assertAlmostEqual(cycles, round(cycles), delta=0.002 / period)
                following = windows[(i + 1) % len(windows)][0]
                if len(windows) > 1:
                    self.assertGreaterEqual(
                        (following - start - duration) % LOOP, COOL_DOWN - 0.01
                    )
        self.assertGreater(len(self.manifest["actors"]), 30)
        self.assertLess(total / len(self.manifest["actors"]), MAX_PER_LOOP)

    def test_the_passes_named_in_the_guide_are_noticed(self):
        # The fox beside the Reute branch looks up for the bodo shuttle, the
        # platform passenger greets it, and the Städle sweeper watches a glider.
        def kinds(key):
            flat = self.manifest["actors"][key]
            return {KINDS[code // 2] for code in flat[2::3]}

        self.assertEqual(kinds("-596.75,301.625"), {"startle"})
        self.assertEqual(kinds("943,-84.5"), {"wave"})
        self.assertIn("lookup", kinds("5975,9491.5"))

    def test_the_sweeper_and_photographer_notice_the_westbound_plane(self):
        # Two households just before the primary school. The pilot crosses
        # their east-west line from the right, about 1.6 seconds apart.
        for key, moment, kind in [
            ("3513.75,929.5", 675.8, "lookup"),
            ("3383,931.25", 677.4, "wave"),
        ]:
            flat = self.manifest["actors"][key]
            windows = [flat[i : i + 3] for i in range(0, len(flat), 3)]
            raised, relax = SHAPE[kind]
            self.assertTrue(
                any(
                    code == 2 * KINDS.index(kind) + 1
                    and raised <= (moment - start) % LOOP / duration <= relax
                    for start, duration, code in windows
                ),
                key,
            )

    def test_height_scale_matches_the_camera(self):
        self.assertAlmostEqual(PX_UP, 3.8 * math.cos(math.radians(38)), delta=0.01)


if __name__ == "__main__":
    unittest.main()
