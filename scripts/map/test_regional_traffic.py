"""Regressions on the exported road poses and their spatial pack seams."""

import gzip
import hashlib
import itertools
import json
import struct
import unittest
from collections import defaultdict

import numpy as np
from PIL import Image
from rail_crossings import crossing_windows
from raster import project
from regional_traffic import OUT, load_reservations, reservation_digest
from road_itineraries import FPS, TRAFFIC_DENSITY, travel_positions
from scipy.spatial import cKDTree
from world_time import WORLD_LOOP_SECONDS

SCHLOSSSTRASSE_CROSSINGS = {
    322788565: (183.37, 112.77),
    2287200665: (200.72, 120.30),
}


def shipped_poses():
    index = json.loads((OUT / "index.json").read_text())
    mask_sizes = index["maskBytes"]
    for name, *_ in index["patches"]:
        raw = gzip.decompress((OUT / f"{name}.pack").read_bytes())
        header_size = struct.unpack_from("<I", raw)[0]
        header = json.loads(raw[4 : 4 + header_size])
        start = 4 + header_size
        poses = np.frombuffer(
            raw, dtype="<i2", count=header["poses"] * 3, offset=start
        ).reshape(-1, 3)
        xy = poses[:, :2].astype(float) / index["positionScale"] + header["origin"]
        clips = [None, *((i, None) for i in range(len(mask_sizes)))]
        offset = start + len(poses) * 6
        while offset < len(raw):
            base = raw[offset]
            size = mask_sizes[base]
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
        raw = gzip.decompress(schedule)
        start = 4 + struct.unpack_from("<I", raw)[0]
        entries = json.loads(raw[4:start])
        rows = np.frombuffer(raw, np.uint8, offset=start).reshape(24, -1).T
        triples = np.frombuffer(rows.tobytes(), "<f8").reshape(-1, 3)
        cls.schedules = {}
        cursor = 0
        for key, metadata in entries:
            end = cursor + metadata["pace"]
            cls.schedules[key] = {**metadata, "pace": triples[cursor:end]}
            cursor = end
        if cursor != len(triples):
            raise ValueError("Unexpected pace length in road schedule")

    def test_mask_record_sizes_match_the_shipped_sprite_alpha(self):
        index = json.loads((OUT / "index.json").read_text())
        cell = index["cell"]
        with Image.open(OUT / "vehicles.webp") as sheet:
            alpha = np.asarray(sheet.convert("RGBA"))[:, :, 3]
        frames = alpha.reshape(-1, cell, 16, cell).transpose(0, 2, 1, 3)
        sizes = (np.count_nonzero(frames, axis=(2, 3)).ravel() + 7) // 8
        self.assertEqual(index["maskBytes"], sizes.tolist())

    def test_camera_index_locates_every_exported_road_section(self):
        manifest = json.loads((OUT / "index.json").read_text())
        for name, lane, *_ in self.segments:
            first = lane["first"]
            end = first + lane["length"] - 1
            owners = [
                manifest["patches"][patch][0]
                for a, b, patch in manifest["coursePatches"][lane["course"]]
                if a <= first and end <= b
            ]
            self.assertEqual(owners, [name])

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

        for key, slices in courses.items():
            slices.sort(key=lambda part: part[0])
            schedule = self.schedules[key]
            self.assertEqual(
                round(schedule["pace"][-1][0] * schedule["laps"]), WORLD_LOOP_SECONDS
            )
            for before, after in itertools.pairwise(slices):
                if before[1] == after[0]:
                    np.testing.assert_array_equal(before[3], after[2])
                    self.assertEqual(before[5], after[4])
                    cross_pack += before[-1] != after[-1]
                else:
                    self.assertLess(before[1], after[0], key)
            # Both ends of the trip must be outside all visible pose packs.
            self.assertGreater(slices[0][0], 0)
            self.assertLess(slices[-1][1], schedule["pace"][-1][1])
        self.assertGreater(cross_pack, 30)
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

    def test_through_traffic_stays_on_main_roads_and_reflects_counted_sections(self):
        for _, lane, *_ in self.segments:
            if self.schedules[lane["course"]]["purpose"] == "through":
                self.assertRegex(lane["ref"], r"^[ABLK] [0-9]+$")

        # Surveyed counter positions in native pixels. The search radius includes
        # both right-hand lanes and the station's lateral offset from the line.
        from traffic_counts import OUTPUT

        counts = {s["station"]: s for s in json.loads(OUTPUT.read_text())["stations"]}
        anchors = {
            "82251403": (3225, 146),
            "82251401": (4600, 6949),
            "82251202": (6615, 2151),
            "82251206": (277, 160),
            # Published road sections carrying the observation of a counter
            # outside the illustrated footprint.
            "82241208": (-4386, 487),
            "81251206": (-3597, -1991),
            "82251402": (4311, 12347),
            "82241201": (-727, 6575),
        }
        on_map = {"82251403", "82251401", "82251202", "82251206"}
        observed = []
        for station, anchor in anchors.items():
            source = counts[station]
            # Count separate passes, including a return along the same road.
            nearby = defaultdict(set)
            for _, lane, xy, *_ in self.segments:
                if lane["ref"] == source["ref"]:
                    nearby[lane["course"]].update(
                        lane["first"]
                        + np.flatnonzero(np.linalg.norm(xy - anchor, axis=1) < 45)
                    )
            passages = 0
            for key, poses in nearby.items():
                visits = sum(i - 1 not in poses for i in poses)
                passages += visits * len(self.schedules[key]["phases"])
            expected = source["daily"] * WORLD_LOOP_SECONDS / 86400 * TRAFFIC_DENSITY
            with self.subTest(station=station):
                # Fit relative volumes. A timetable can lose feasible slots at
                # shared junctions, while connected roads share indivisible trips.
                # Outside counters represent the wider section and can lie
                # kilometres beyond an intervening junction.
                deviation = 0.25 if station in on_map else 0.4
                self.assertAlmostEqual(passages, expected, delta=deviation * expected)
            observed.append((source["daily"], passages))
        # A materially busier counted road must also look busier on the map.
        for quiet, busy in itertools.permutations(observed, 2):
            if busy[0] >= 2 * quiet[0]:
                self.assertGreater(busy[1], quiet[1])

    def test_household_drives_park_visibly_then_leave_on_a_longer_drive(self):
        homes = {k: v for k, v in self.schedules.items() if v["purpose"] == "home"}
        self.assertGreaterEqual(len(homes), 3)
        for key, schedule in homes.items():
            with self.subTest(course=key):
                self.assertEqual(len(schedule["phases"]), 1)
                pace = np.asarray(schedule["pace"])
                stops = np.flatnonzero(np.diff(pace[:-1, 1]) == 0)
                self.assertEqual(len(stops), 1)
                i = stops[0]
                pose = int(pace[i, 1])
                self.assertGreaterEqual(pace[i + 1, 0] - pace[i, 0], 60)
                self.assertGreater(
                    min(pose, pace[-1, 1] - pose) * schedule["step"], 800
                )
                lanes = sorted(
                    [
                        (l["first"], l, visible)
                        for _, l, _, _, _, visible in self.segments
                        if l["course"] == key
                    ],
                    key=lambda entry: entry[0],
                )
                self.assertTrue(
                    any(
                        not l["ref"]
                        and first <= pose < first + len(vis)
                        and vis[pose - first]
                        for first, l, vis in lanes
                    )
                )
                # Both journeys join the main roads, with one continuous local
                # stretch for the home's approach and departure.
                groups = [
                    main
                    for main, _ in itertools.groupby(
                        bool(l["ref"]) for _, l, _ in lanes
                    )
                ]
                self.assertEqual(groups, [True, False, True])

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

    def test_published_traffic_respects_the_level_crossing_windows(self):
        fps = FPS * 4
        times = np.arange(WORLD_LOOP_SECONDS * fps) / fps
        crossings = {
            crossing["osm"]: closed for crossing, closed in crossing_windows(fps)
        }
        # All four surveyed crossings used by the regional road fleet.
        # The last two are on the Wangen approach, south of the town.
        anchors = {
            **SCHLOSSSTRASSE_CROSSINGS,
            333129908: (1398.47, 5107.96),
            255328110: (5658.06, 10839.34),
        }
        for osm, anchor in anchors.items():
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
