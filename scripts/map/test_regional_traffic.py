"""Regressions on the exported road poses and their spatial pack seams."""

import gzip
import hashlib
import json
import struct
import unittest
from collections import defaultdict

import numpy as np
from PIL import Image
from rail_crossings import crossing_windows
from raster import project
from regional_traffic import OUT, load_reservations, reservation_digest
from road_itineraries import FPS, travel_positions
from scipy.spatial import cKDTree
from world_time import WORLD_LOOP_SECONDS

SCHLOSSSTRASSE_CROSSINGS = {
    322788565: (183.37, 112.77),
    2287200665: (200.72, 120.30),
}


def shipped_poses():
    index = json.loads((OUT / "index.json").read_text())
    cell = index["cell"]
    alpha = np.asarray(Image.open(OUT / "vehicles.webp").convert("RGBA"))[:, :, 3]
    frames = (
        alpha.reshape(-1, cell, 16, cell).transpose(0, 2, 1, 3).reshape(-1, cell, cell)
    )
    mask_sizes = (np.count_nonzero(frames, axis=(1, 2)) + 7) // 8
    for name, *_ in index["patches"]:
        raw = gzip.decompress((OUT / f"{name}.pack").read_bytes())
        header_size = struct.unpack_from("<I", raw)[0]
        header = json.loads(raw[4 : 4 + header_size])
        start = 4 + header_size
        poses = np.frombuffer(
            raw, dtype="<i2", count=header["poses"] * 3, offset=start
        ).reshape(-1, 3)
        xy = poses[:, :2].astype(float) / index["positionScale"] + header["origin"]
        clips = [None, *((i, None) for i in range(len(frames)))]
        offset = start + len(poses) * 6
        while offset < len(raw):
            base = raw[offset]
            size = int(mask_sizes[base])
            clips.append((base, raw[offset + 1 : offset + 1 + size]))
            offset += 1 + size
        if offset != len(raw):
            raise ValueError(f"{name}: truncated clip mask")
        for lane in header["routes"]:
            a = lane["offset"]
            b = a + lane["length"]
            indices = poses[a:b, 2]
            yield (
                name,
                lane,
                xy[a:b],
                clips[indices[0]],
                clips[indices[-1]],
                indices != 0,
            )


class RegionalTrafficTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.segments = list(shipped_poses())
        index = json.loads((OUT / "index.json").read_text())
        schedule = (OUT / index["schedule"]).read_bytes()
        if (
            index["schedule"]
            != f"schedules-{hashlib.sha256(schedule).hexdigest()[:12]}.pack"
        ):
            raise ValueError("Road schedule does not match the manifest")
        cls.schedules = json.loads(gzip.decompress(schedule))

    def test_published_courses_link_their_poses_and_masks_across_pack_boundaries(self):
        courses = defaultdict(list)
        references = set()
        for name, lane, xy, clip_start, clip_end, _ in self.segments:
            if lane["ref"]:
                references.add(lane["ref"])
            courses[lane["course"]].append(
                (
                    lane["first"],
                    lane["first"] + lane["length"] - 1,
                    xy[0],
                    xy[-1],
                    clip_start,
                    clip_end,
                    name,
                )
            )
        cross_pack = 0
        closed = 0
        for key, slices in courses.items():
            slices.sort(key=lambda part: part[0])
            schedule = self.schedules[key]
            self.assertEqual(
                round(schedule["pace"][-1][0] * schedule["laps"]), WORLD_LOOP_SECONDS
            )
            for before, after in zip(slices, slices[1:]):
                if before[1] == after[0]:
                    np.testing.assert_array_equal(before[3], after[2])
                    self.assertEqual(before[5], after[4])
                    cross_pack += before[-1] != after[-1]
                else:
                    self.assertLess(before[1], after[0], key)
            if slices[0][0] == 0 and slices[-1][1] == schedule["pace"][-1][1]:
                np.testing.assert_array_equal(slices[-1][3], slices[0][2])
                self.assertEqual(slices[-1][5], slices[0][4])
                closed += 1
        self.assertGreater(cross_pack, 30)
        self.assertGreater(closed, 20)
        self.assertTrue(
            {"L 265", "L 330", "K 7902", "K 7937", "K 8007", "K 8008", "K 8043"}
            <= references
        )

    def test_the_shipped_county_road_follows_the_painted_bridge_grade(self):
        north = np.linspace(-15, -2, 24)
        grade = np.interp(north, [-16.5, -0.8], [4.727, 4.373])
        poses = np.concatenate(
            [xy for _, lane, xy, _, _, _ in self.segments if lane["ref"] == "K 8043"]
        )
        tree = cKDTree(poses)
        for east in (14.35, 10.85):
            expected = np.column_stack(project(east, north, grade))
            self.assertLess(tree.query(expected)[0].max(), 2.3)

    def test_ordinary_traffic_reaches_the_previous_painted_roads(self):
        # Native points on the prior export, sampled at the middle of its
        # named route windows. Check the actual paintable coordinates.
        witnesses = {
            "Pfaffenweiler": (-4595.625, 4802.625),
            "Robert-Bosch-Straße": (7773.625, 3232.625),
            "Stolzenseeweg": (1928.375, -403.625),
            "Steinbeisstraße": (7930.125, 3914.125),
        }
        for road, anchor in witnesses.items():
            with self.subTest(road=road):
                visible = [
                    xy[painted]
                    for _, lane, xy, _, _, painted in self.segments
                    if lane["name"] == road and painted.any()
                ]
                self.assertTrue(visible, f"No packed vehicles on {road}")
                distance = cKDTree(np.concatenate(visible)).query(anchor)[0]
                self.assertLess(distance, 10, f"Vehicles miss the previous {road} lane")

    def test_central_l265_stretches_carry_ordinary_traffic_in_both_directions(self):
        # Centreline witnesses projected using the pinned town survey. The
        # Schloßstraße samples include both adjacent level crossings and
        # their approaches. Look at vehicle headings in actual baked poses.
        witnesses = {
            "Herrenstraße": [
                (2254.26, 1247.57),
                (2320.38, 1223.37),
                (2392.34, 1195.04),
            ],
            "Schloßstraße": [
                (146.24, 96.40),
                *SCHLOSSSTRASSE_CROSSINGS.values(),
                (294.99, 153.50),
            ],
        }
        # A foreground object covers the last centreline witness. The same
        # lanes are visible immediately east, on the same road section.
        nearby_view = {(294.99, 153.50): (316.0, 159.0)}
        for road, anchors in witnesses.items():
            road_sections = [
                (xy, painted)
                for _, lane, xy, _, _, painted in self.segments
                if lane["ref"] == "L 265" and lane["name"] == road
            ]
            for anchor in anchors:
                directions = set()
                visible_directions = set()
                view = nearby_view.get(anchor, anchor)
                for xy, painted in road_sections:
                    centre = xy[1:-1]
                    headings = xy[2:] - xy[:-2]
                    aligned = (
                        np.abs(headings[:, 0]) > np.linalg.norm(headings, axis=1) * 0.6
                    )
                    passing = aligned & (np.linalg.norm(centre - anchor, axis=1) < 11)
                    visible = (
                        aligned
                        & painted[1:-1]
                        & (np.linalg.norm(centre - view, axis=1) < 11)
                    )
                    signs = np.sign(headings[:, 0])
                    directions.update(signs[passing])
                    visible_directions.update(signs[visible])
                with self.subTest(road=road, anchor=anchor):
                    self.assertEqual(directions, {-1, 1})
                    self.assertEqual(visible_directions, {-1, 1})

    def test_published_schlossstrasse_traffic_respects_the_level_crossing_windows(self):
        fps = FPS * 4
        times = np.arange(WORLD_LOOP_SECONDS * fps) / fps
        crossings = {
            crossing["osm"]: closed for crossing, closed in crossing_windows(fps)
        }
        for osm, anchor in SCHLOSSSTRASSE_CROSSINGS.items():
            closed = crossings[osm]
            self.assertTrue(closed.any())
            close = False
            for _, lane, xy, *_ in self.segments:
                if np.linalg.norm(xy - anchor, axis=1).min() > 30:
                    continue
                schedule = self.schedules[lane["course"]]
                poses = lane["first"] + np.arange(len(xy))
                period = WORLD_LOOP_SECONDS / schedule["laps"]
                pace = np.asarray(schedule["pace"])
                for _, offset in schedule["phases"]:
                    positions = travel_positions(pace, (times + offset) % period)
                    inside = (positions >= poses[0]) & (positions < poses[-1])
                    drawn = np.column_stack(
                        [np.interp(positions[inside], poses, axis) for axis in xy.T]
                    )
                    distances = np.linalg.norm(drawn - anchor, axis=1)
                    close |= (distances < 8).any()
                    self.assertTrue((distances[closed[inside]] > 28).all(), osm)
            self.assertTrue(close, osm)

    def test_wide_view_packs_include_every_slice_of_an_eligible_course(self):
        manifest = json.loads((OUT / "index.json").read_text())
        wide_view = set(manifest["wideViewPatches"])
        expected = {
            patch
            for patch, lane, *_ in self.segments
            if self.schedules[lane["course"]]["wideView"]
        }
        self.assertEqual(wide_view, expected)
        self.assertLess(len(wide_view), len(manifest["patches"]))
        self.assertTrue(
            any(
                not lane["town"]
                and self.schedules[lane["course"]]["wideView"]
                and patch in wide_view
                for patch, lane, *_ in self.segments
            ),
            "An outward slice selected at low zoom must not depend on town styling",
        )

    def test_vehicle_and_grade_crossing_reservations_are_available_to_the_baker(self):
        reservations = load_reservations()
        self.assertEqual(
            reservation_digest(),
            json.loads((OUT / "index.json").read_text())["reservations"],
        )
        self.assertEqual(
            sum(direction is not None for _, direction, _ in reservations), 134
        )
        self.assertGreater(
            sum(direction is None for _, direction, _ in reservations), 0
        )
