"""Verify the shipped loading pause and the mixer's routes through the yard."""

import json
import math
import unittest

import cv2
import numpy as np
from authored_traffic import RELATIVE_ANCHOR_ERROR
from concrete_plant import SILO_HALL, Steelwork, administration, retained_faces
from concrete_yard import (
    CREW,
    CYCLE,
    DETAIL,
    OUT,
    START_DEPARTURE,
    START_LOADING,
    START_REVERSE,
    journey,
    mixer_journey,
)
from facades import SurveyFaces
from landscape import draw_buildings
from PIL import Image
from pose_stream import read_poses
from raster import project
from shapely import LineString, Point, box
from shapely.affinity import rotate, translate
from sources import OSM, ROOT


class MixerJourney(unittest.TestCase):
    def test_both_rinninger_signs_keep_two_separate_dots_at_close_zoom(self):
        # Render the two wordmarks at the shipped density. On the curved
        # casing the western i is much narrower than the one in the centre.
        for tower, centre in ((True, (22, 864, 32)), (False, (-9.6, 791.4, 8.94))):
            with self.subTest(tower=tower):
                offset = np.floor(project(*centre)) - [25, 9]
                depth = np.full((30 * DETAIL, 50 * DETAIL), -99, np.float32)
                rgb = np.zeros((*depth.shape, 3), np.uint8)
                if tower:
                    Steelwork(rgb, depth, offset, DETAIL, 0).tower()
                else:
                    administration(rgb, depth, offset, DETAIL, 0)
                ink = (depth > (30 if tower else 8.44)) & (rgb.max(axis=2) < 65)
                _, _, stats, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8))
                marks = stats[1:]
                dots = marks[marks[:, 3] < DETAIL]
                letters = marks[marks[:, 3] >= DETAIL]
                self.assertEqual(len(letters), len("Rinninger"))
                self.assertEqual(len(dots), 2)
                for x, y, w, h, _ in dots:
                    self.assertTrue(
                        any(
                            left < x + w / 2 < left + width and y + h < top
                            for left, top, width, *_ in letters
                        )
                    )

    def test_dark_tower_letters_follow_the_southwest_drum(self):
        # The works photos show the name on the curved casing above the
        # loading bay. A flat sign aimed due south misses its western end.
        ink = []
        tower = Steelwork(None, None, (0, 0), 1, 0)

        def collect(points, colour):
            if min(z for _, _, z in points) > 29 and max(bytes.fromhex(colour)) < 90:
                ink.extend(points)

        tower.face = collect
        tower.tower()
        self.assertTrue(ink)
        x, y, _ = np.asarray(ink).T
        self.assertTrue(np.all((x < 0) & (y < 0)))
        self.assertLess(x.min(), -4.8)
        self.assertLess(y.min(), -4.8)
        np.testing.assert_allclose(np.hypot(x, y), 5, atol=0.1)

    def test_tower_cutout_leaves_the_east_wing_unchanged(self):
        wing = np.array([[32, 0, 5], [44, 0, 5], [44, 6, 8], [32, 6, 8]])
        tower = wing - [26, 0, 0]
        faces = SurveyFaces([(2, [wing]), (2, [tower])], "31001_2112")
        model = (SILO_HALL, faces, 0, 8)

        def materials(models):
            result = []

            def collect(_rgb, _depth, p, _indices, tint, kind, *args, **kwargs):
                result.append((p.tobytes(), tint.tolist(), kind))

            draw_buildings(None, None, models, emit=collect)
            return result

        original = materials([model])
        self.assertEqual(len(original), 2)
        self.assertEqual(materials(retained_faces(model)), original[:1])

    def test_workers_have_no_detached_hands_during_inspection_or_walking(self):
        poses = read_poses(OUT / "actors.bin")
        codes = np.fromfile(OUT / "models/frames.bin", dtype="<i2")
        frames = poses[CYCLE * 8 :, 2]
        for model in np.unique(np.abs(codes[frames])):
            with Image.open(OUT / f"models/{model - 1}.rgba.webp") as sheet:
                alpha = np.asarray(sheet)[:, :, 3]
            _, _, areas, _ = cv2.connectedComponentsWithStats(alpha)
            # Ignore background and single-sample aliasing flecks. A detached
            # hand covers well over 100 samples at inspection density.
            self.assertEqual(
                np.count_nonzero(areas[1:, cv2.CC_STAT_AREA] > 10), 1, model
            )

    def test_worker_paths_clear_the_mixer_at_any_phase(self):
        mixer = list(mixer_journey())
        truck = np.array([xy for xy, _ in mixer])
        heading = np.array([key[1] * math.tau / 32 for _, key in mixer])
        co, si = np.cos(heading)[:, None], np.sin(heading)[:, None]

        def half_step(points):
            return np.linalg.norm(points - np.roll(points, 1, axis=0), axis=1).max() / 2

        for role, stops in enumerate(CREW):
            with self.subTest(role=role):
                walk = np.array([xy for xy, _ in journey(stops, role)])
                d = walk[None, :, :] - truck[:, None, :]
                along = d[:, :, 0] * co + d[:, :, 1] * si
                side = -d[:, :, 0] * si + d[:, :, 1] * co
                clearance = np.hypot(
                    np.maximum(abs(along) - 3.5, 0), np.maximum(abs(side) - 1.2, 0)
                ).min()
                # The renderer uses the nearest pose's heading and interpolates
                # each anchor, so either anchor may move at most half a step.
                tolerance = half_step(truck) + half_step(walk) + RELATIVE_ANCHOR_ERROR
                self.assertGreater(clearance, 0.35 + tolerance)

    def test_mixer_path_clears_the_three_parked_cars_on_the_apron(self):
        mixer = list(mixer_journey())
        truck = np.array([xy for xy, _ in mixer])
        half_step = np.linalg.norm(truck - np.roll(truck, 1, axis=0), axis=1).max() / 2
        tolerance = half_step + RELATIVE_ANCHOR_ERROR
        with np.load(ROOT / "data/road-reservations/venues.npz") as pack:
            fixed = np.all(pack["xy"] == pack["xy"][:, :1], axis=(1, 2))
            centres = pack["xy"][fixed, 0, :]
            angles = pack["angles"][fixed, 0]
        x, y = centres.T
        apron = (abs(x) < 15) & (780 < y) & (y < 798)
        self.assertEqual(int(apron.sum()), 3)
        car = box(-2.2, -0.92, 2.2, 0.92)
        lorry = box(-3.5, -1.2, 3.5, 1.2)
        for centre, angle in zip(centres[apron], angles[apron], strict=True):
            parked = translate(rotate(car, angle, use_radians=True), *centre)
            near = np.flatnonzero(np.linalg.norm(truck - centre, axis=1) < 10)
            self.assertGreater(len(near), 0)
            for i in near:
                xy, (_, heading, _) = mixer[i]
                moving = translate(rotate(lorry, heading * 360 / 32), *xy)
                self.assertGreater(moving.distance(parked), tolerance)

    def test_return_uses_the_westbound_lane_on_stolzenseeweg(self):
        road = next(
            LineString(points)
            for tags, points, *_ in json.loads(OSM.read_text())
            if tags.get("name") == "Stolzenseeweg"
            and LineString(points).distance(Point(0, 779)) < 1
        )
        poses = list(mixer_journey())
        packed = read_poses(OUT / "actors.bin")[: CYCLE * 8]
        for tick in range((CYCLE - 20) * 8, (CYCLE - 8) * 8):
            (x, y), _ = poses[tick]
            at = Point(x, y)
            center = road.interpolate(road.project(at))
            self.assertLess(1.35, y - center.y)
            self.assertLess(at.distance(road), 2.4)
            self.assertLess(x, poses[tick - 1][0][0])
            # East-west screen projection is independent of terrain elevation.
            self.assertAlmostEqual(packed[tick, 0] / 4, project(x, y, 0)[0], delta=0.13)

    def test_forward_turns_have_room_for_the_truck(self):
        xy = np.array([p for p, _ in mixer_journey()])
        for leg in (xy[: START_REVERSE * 8], xy[START_DEPARTURE * 8 :]):
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(leg, axis=0), axis=1))]
            d = np.arange(0, arc[-1], 1.0)
            points = np.column_stack([np.interp(d, arc, axis) for axis in leg.T])
            heading = np.unwrap(np.arctan2(*np.diff(points, axis=0).T[::-1]))
            self.assertLess(np.max(np.abs(np.diff(heading))), 1 / 7)

    def test_discharge_position_hides_part_of_the_waiting_mixer(self):
        track = read_poses(OUT / "actors.bin")
        np.testing.assert_array_equal(
            track[START_LOADING * 8, :2], track[(START_DEPARTURE - 1) * 8, :2]
        )
        with Image.open(OUT / "actors.rgba.webp") as sheet:

            def coverage(second):
                frame = track[second * 8, 2]
                col, row = frame % 16, frame // 16
                return np.count_nonzero(
                    np.array(
                        sheet.crop((col * 76, row * 76, (col + 1) * 76, (row + 1) * 76))
                    )[:, :, 3]
                )

            self.assertGreater(coverage(0), 150)
            self.assertGreater(coverage(START_LOADING + 4), 0)
            self.assertLess(coverage(START_LOADING + 4), coverage(START_REVERSE - 1))
