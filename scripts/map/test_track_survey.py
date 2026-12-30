"""Ground-level checks on farm tracks in the regional and town extracts."""

import gzip
import json
import math
import unittest
from functools import lru_cache

import numpy as np
from regional_pack import shadow_rings
from roads import COLORS, surfaces, trail_material
from shapely import LineString, Point, Polygon, union_all
from sources import ROOT
from test_fire_drill import sample, tile
from track_survey import OUTPUT, grass_sections, height_bends
from venue_survey import PACKS, SPAN


def cross_section(points, width=4):
    a, b = np.asarray(points, dtype=float)
    normal = (b - a)[::-1] * [-1, 1] / np.linalg.norm(b - a)
    centre = (a + b) / 2
    cross = LineString([centre - normal * width / 2, centre + normal * width / 2])
    return Point(centre), cross


def painted(tags, points):
    shapes = {}
    for kind, ring in surfaces(tags, points):
        shapes.setdefault(kind, []).append(Polygon(ring))
    return {tone: union_all(pieces) for tone, pieces in shapes.items()}


def marks_across(layers, cut):
    for kind, ring in layers:
        mark = Polygon(ring).intersection(cut)
        if not mark.is_empty:
            yield kind, mark


class Tracks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            cls.ways = {
                t["osm_id"]: (t, r[0])
                for t, r in json.load(source)
                if t.get("highway") == "track"
            }

    def test_field_centre_and_margins_show_through_the_two_wheel_paths(self):
        # Independent cuts from west to east. These stretches cross open
        # grass in DOP20, including ways explicitly tagged with fine gravel.
        for key, segment, expected in (
            (973549847, ((-1982.7, -3316.2), (-1896, -3362.9)), "field-wheel"),
            (778628912, ((959.7, 1055.2), (1000.4, 993.3)), "gravel"),
            (105932308, ((1493.4, -1724.6), (1491.9, -1736.9)), "gravel"),
            (171029471, ((2372.4, -345.9), (2348.1, -389.8)), "gravel"),
        ):
            with self.subTest(way=key):
                centre, cut = cross_section(segment)
                marks = list(marks_across(surfaces(*self.ways[key]), cut))
                self.assertEqual([kind for kind, _ in marks], [expected] * 2)
                for _, stripe in marks:
                    self.assertTrue(0.33 < stripe.length < 0.51)
                    self.assertTrue(0.47 < centre.distance(stripe) < 0.63)
                self.assertAlmostEqual(
                    marks[0][1].distance(marks[1][1]), 1.1, delta=0.15
                )

    def test_berghof_keeps_the_loading_end_and_the_last_field_turn(self):
        # The wide hard surface by the farm gives way to grass just
        # beyond the storage yard. Its path still reaches the final bend.
        layers = list(surfaces(*self.ways[105932308]))
        stone = union_all([Polygon(r) for k, r in layers if k == "gravel"])
        start, _ = cross_section(((1457.7, -1649), (1480, -1665.1)))
        self.assertTrue(stone.covers(start.buffer(1.05)))
        last, cut = cross_section(((1496.5, -1757.4), (1535.6, -1806.3)))
        self.assertGreater(stone.distance(last), 0.45)
        self.assertAlmostEqual(stone.intersection(cut).length, 0.85, delta=0.14)

    def test_field_tracks_join_the_side_road_near_emmelhofen(self):
        # A separate track (234990079) joins 80294770 at this vertex.
        # Keep the full support at the branch and expose grass on both sides.
        layers = list(surfaces(*self.ways[80294770]))
        bed = union_all([Polygon(r) for k, r in layers if k == "track-grass"])
        join = Point(710.4, 1264.6)
        self.assertTrue(bed.covers(join.buffer(1.1)))
        self.assertEqual(LineString(self.ways[234990079][1]).distance(join), 0)
        for segment in (
            ((713.9, 1285.8), (710.4, 1264.6)),
            ((710.4, 1264.6), (718.3, 1234.5)),
        ):
            mid, cut = cross_section(segment)
            # The grass bed tapers away in the first few metres after the join.
            self.assertGreater(bed.distance(mid), 4)
            marked = list(marks_across(layers, cut))
            self.assertEqual([k for k, _ in marked], ["field-wheel"] * 2)
            for _, mark in marked:
                self.assertAlmostEqual(mark.length, 0.38, delta=0.06)

    def test_only_the_surveyed_stretch_changes_colour_and_width(self):
        # A long, ordinary approach at Schindbühl precedes both field stretches.
        tags, axis = self.ways[80294770]
        road = LineString(axis)
        _, cut = cross_section([road.interpolate(d).coords[0] for d in (3, 5)])
        marks = list(marks_across(surfaces(tags, axis), cut))
        by_kind = {
            k: union_all([s for kind, s in marks if kind == k]) for k, _ in marks
        }
        self.assertEqual(set(by_kind), {"curb", "track-grass", "track-wheel"})
        for kind, width in (
            ("curb", 2.90),
            ("track-grass", 2.50),
            ("track-wheel", 1.16),
        ):
            self.assertAlmostEqual(by_kind[kind].length, width, delta=0.05)

    def test_explicit_finishes_bridges_and_footways_keep_their_full_bed(self):
        # Change only the tags on the real surveyed axis, so an override
        # based on an ID or location alone would split these roads as well.
        tags, axis = self.ways[171029471]
        for edit, expected in (
            ({"surface": "asphalt"}, "sealed"),
            ({"surface": "mixed", "tracktype": "grade2"}, "gravel"),
            ({"bridge": "yes"}, "gravel"),
            ({"tunnel": "yes"}, "gravel"),
            ({"ford": "yes"}, "gravel"),
            ({"highway": "cycleway"}, "gravel"),
            ({"highway": "path"}, "gravel"),
            ({"highway": "footway"}, "gravel"),
            ({"area": "yes"}, "gravel"),
            ({"surface": "sett"}, "sidewalk"),
            ({"osm_id": 1}, "gravel"),
        ):
            with self.subTest(tags=edit):
                layers = list(surfaces({**tags, **edit}, axis))
                self.assertEqual([k for k, _ in layers], ["curb", expected])
        for key in (339607575, 1504248481):
            with self.subTest(bridge=key):
                layers = list(surfaces(*self.ways[key]))
                self.assertEqual(len(layers), 2)
                self.assertNotIn("track-wheel", {k for k, _ in layers})

    def test_anonymous_town_tracks_match_the_region_in_both_directions(self):
        town = json.loads((ROOT / "data/osm/centre.json").read_text())
        for key in (80294770, 235379096, 235379097, 376167487, 522969281, 778628912):
            tags, axis = self.ways[key]
            expected = painted(tags, axis)
            local = next(
                t
                for t, points, _ in town
                if points == axis and t.get("highway") == "track"
            )
            for way in (axis, axis[::-1]):
                with self.subTest(way=key, start=way[0]):
                    actual = painted(local, way)
                    self.assertEqual(expected.keys(), actual.keys())
                    for kind, surface in expected.items():
                        self.assertLess(
                            surface.symmetric_difference(actual[kind]).area, 0.001
                        )

    def test_both_wheel_paths_are_continuous_across_bends_and_changes_of_finish(self):
        # Includes the mapped hiking trails through Arrisrieder Moos and
        # to Rötsee, as well as the Immenried cross-country ski route.
        for key, *_ in json.loads(OUTPUT.read_text())["tracks"]:
            tags, axis = self.ways[key]
            with self.subTest(way=key):
                gravel = trail_material(tags) == "gravel"
                ink = [
                    Polygon(r)
                    for k, r in surfaces(tags, axis)
                    if k in {"gravel", "field-wheel", "track-wheel"}
                ]
                self.assertTrue(all(track.is_valid for track in ink))
                corridor = LineString(axis).buffer(1.4, join_style="mitre")
                for track in ink:
                    self.assertTrue(corridor.covers(track))
                joined = ink if gravel else list(union_all(ink).geoms)
                self.assertEqual(len(joined), 2)
                for track in joined:
                    self.assertLess(track.distance(Point(axis[0])), 1)
                    self.assertLess(track.distance(Point(axis[-1])), 1)


class Evidence(unittest.TestCase):
    def test_no_ruts_on_uniform_gravel_or_below_a_tree_canopy(self):
        green = np.ones((100, 7), bool)
        neutral = np.zeros_like(green)
        open_land = np.ones(100, bool)
        # Upright shoots in the verges alone do not establish a grass strip.
        green[:, 2:5] = False
        neutral[:, 2:5] = True
        self.assertFalse(grass_sections(open_land, np.ones_like(green), green, neutral))
        # Even an unbroken infrared return cannot stand in for low ground.
        self.assertFalse(
            grass_sections(
                open_land,
                np.zeros_like(green),
                np.ones_like(green),
                np.zeros_like(green),
            )
        )

    def test_short_break_at_a_crossing_must_not_be_filled(self):
        available = np.ones(120, bool)
        available[61:68] = False
        green = np.ones((120, 7), bool)
        green[:8, 3] = False
        green[20:27, 3] = False
        result = grass_sections(
            available, np.ones_like(green), green, np.zeros_like(green)
        )
        self.assertEqual(result, [[8, 61], [68, 120]])

    def test_only_vertical_bends_need_more_samples_on_a_straight(self):
        path = LineString([(0, 0), (200, 0)])
        self.assertFalse(height_bends(path, [(0, 200)], lambda x, y: 1 + x / 10))

        def profile(x, y):
            return 10 - abs(x - 100) / 10

        marks = [0, *height_bends(path, [(0, 200)], profile), 200]
        self.assertLess(len(marks), 8)
        x = np.arange(201)
        heights = np.interp(x, marks, profile(np.asarray(marks), 0))
        np.testing.assert_allclose(heights, profile(x, 0), atol=0.11)


@lru_cache(maxsize=2)
def cell_paths(col, row):
    with gzip.open(PACKS / str(col) / f"{row}.pack") as source:
        pack = json.load(source)
    return [
        (tone, [Polygon(r) for r in shadow_rings(path, pack[6]) if len(r) > 2])
        for tone, width, path, *_ in reversed(pack[0])
        if width == 0 and path.endswith("Z")
    ]


def ground_colour(x, y):
    # Topmost filled path, including holes. RegionalGeometry uses even-odd.
    col, u = divmod(x, SPAN)
    row, v = divmod(y, SPAN)
    probe = Point(u, v)
    for tone, rings in cell_paths(int(col), int(row)):
        if sum(r.contains(probe) for r in rings) % 2:
            return tone
    return None


def overview_colour(zoom, x, y):
    col, u = divmod(math.floor(x * 2 ** (zoom - 2)), 512)
    row, v = divmod(math.floor(y * 2 ** (zoom - 2)), 512)
    return tile(f"region/{zoom}", col, row)[v, u].astype(int)


class PublishedTracks(unittest.TestCase):
    def test_town_grass_passes_between_the_wheels(self):
        # South-east of town, surface=grass. The old uniform green bed was
        # visibly darker here than the meadow at the northern shoulder.
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                red, green, _ = sample(level, 3090.40, 1946.79)
                self.assertGreater(green - red, 13)
                self.assertGreater(green, 186)
                self.assertAlmostEqual(
                    green, sample(level, 3090.35, 1943.05)[1], delta=10
                )
                for x, y in ((3090.43, 1948.53), (3090.37, 1944.94)):
                    self.assertLess(sample(level, x, y)[1], green - 3)

    def test_regional_rasters_keep_the_grass_between_both_gravel_lines(self):
        # Centres and both tyre positions projected with regional DGM1.
        for zoom in (2, 3):
            for middle, left, right in (
                ((9979.98, 3612.63), (9977.51, 3613.38), (9982.44, 3611.88)),
                ((10769.52, -158.09), (10766.67, -158.34), (10772.36, -157.84)),
            ):
                with self.subTest(zoom=zoom, middle=middle):
                    red, green, blue = overview_colour(zoom, *middle)
                    self.assertGreater(green - red, 7)
                    for wheel in (left, right):
                        self.assertGreater(overview_colour(zoom, *wheel)[2] - blue, 21)

    def test_close_paths_follow_the_hills_and_the_wide_yard_approach(self):
        # At Bachmühle and Wallmusried the original OSM lines run straight
        # for hundreds of metres. Ignoring relief puts a rut on the centre.
        for tone, centre, wheel, other in (
            ("field-wheel", (689.05, 10533.77), (688.89, 10535.49), (689.22, 10532.06)),
            (
                "field-wheel",
                (4317.58, 11506.81),
                (4315.59, 11505.69),
                (4319.57, 11507.93),
            ),
            ("gravel", (9979.98, 3612.63), (9977.51, 3613.38), (9982.44, 3611.88)),
            ("gravel", (3674.93, -1691.11), (3673.43, -1689.70), (3676.42, -1692.54)),
        ):
            with self.subTest(centre=centre):
                self.assertNotIn(ground_colour(*centre), COLORS.values())
                for point in (wheel, other):
                    self.assertEqual(ground_colour(*point), COLORS[tone])
        self.assertEqual(ground_colour(9822.86, 3463.65), COLORS["gravel"])
