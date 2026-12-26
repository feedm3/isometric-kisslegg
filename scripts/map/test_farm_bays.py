"""Clearance, relief and geometry checks for the open farm structures."""

import gzip
import itertools
import json
import unittest

import farm_bays as bays
import numpy as np
import site_surfaces
from building_supplement import by_tile
from landscape import draw_buildings, model_points
from raster import project, triangle
from region_scene import SpatialIndex
from region_sources import cells, inverse
from roads import ROAD
from shapely import LineString, MultiPoint, Point, Polygon, STRtree, box
from sources import ORIGIN, ROOT
from vector_region import index_building
from venue_survey import SPAN, cell


def slope(x, y):
    return 0.06 * x + 0.03 * y


class FarmBays(unittest.TestCase):
    def test_disconnected_walls_overlapping_lanes_and_double_fills_are_invalid(self):
        for neighbour in [[0, 20, 7, 16, 1], [21, 32, 8, 16, 1], [22, 38, 0, 8, 1]]:
            with self.subTest(neighbour=neighbour), self.assertRaises(ValueError):
                bays.validate({"runs": [[0, 20, 0, 8, 2], neighbour]})
        with self.assertRaises(ValueError):
            bays.validate(
                {
                    "runs": [[0, 20, 0, 8, 2, 4, 17, ["sage"]]],
                    "bales": [2, 5, 2, 5, 1, [2, 2]],
                }
            )
        apron = list(box(-1, -2, 25, 30).exterior.coords)
        for centre in (4, 12, 29):
            with self.subTest(centre=centre), self.assertRaises(ValueError):
                bays.validate(
                    {
                        "apron": apron,
                        "runs": [[0, 20, 0, 8, 2, 1, 19, ["sage"]]],
                        "bales": [8, 12, 10, 14, 1, [2, 2]],
                        "mounds": [[2, centre, 18, centre, 4, 1, "sage"]],
                    }
                )

    def test_paved_loading_areas_and_green_verges_are_distinct(self):
        # Local DOP20 witnesses in areas that the old solid hid from view.
        paving = STRtree(
            [Polygon(p[0]) for name, p in bays.floor_marks() if name == "hardstanding"]
        )
        for seed, paved, unpaved in [
            (3279461114, (7, 13), (-28.5, 11)),
            (1525336487, (-8, -15), (-14, 11)),
            (4110704295, (23, 4), (-24, 17)),
            (3934422576, (18.5, -4), (7, 5)),
        ]:
            site = next(r for r in bays.register() if seed in r.get("replaces", []))
            for xy, expected in [(paved, True), (unpaved, False)]:
                with self.subTest(seed=seed, xy=xy):
                    point = Point(xy @ bays.axes(site) + site["centre"])
                    self.assertEqual(
                        bool(len(paving.query(point, predicate="within"))), expected
                    )

    def test_generic_paving_bands_stop_outside_storage_lanes(self):
        marks = STRtree([shape for _, shape in site_surfaces.yards()])
        for site in bays.register():
            for points in bays.clearings([site]):
                pad = Polygon(points).buffer(-0.02)
                self.assertEqual(len(marks.query(pad, predicate="intersects")), 0)

    def test_released_crowns_stay_beside_the_pads_in_published_cells(self):
        # Include the once-obscured trees at way 653790696 and the two
        # false canopy peaks on the entrance and middle wall of 859345093.
        storage = STRtree([Polygon(p) for p in bays.clearings(bays.register())])
        trees = {}
        for site in bays.register():
            u, v = project(*site["centre"], 0)
            for col in range(int((u - 250) // SPAN), int((u + 250) // SPAN) + 1):
                for row in range(int((v - 480) // SPAN), int((v + 480) // SPAN) + 1):
                    for x, y, base, height, *_ in cell(col, row)[1]:
                        east, north = inverse(x + col * SPAN, y + row * SPAN, base)
                        trees[round(east, 1), round(north, 1)] = height
        self.assertGreater(trees[1100.5, -3627.5], 19)
        self.assertNotIn((1409.5, -1741.5), trees)
        self.assertNotIn((1423.5, -1717.5), trees)
        self.assertEqual(
            len(storage.query(MultiPoint(list(trees)), predicate="intersects")), 0
        )

    def test_buildings_stay_inside_the_photographed_ground_and_clear_of_roads(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            roads = [
                LineString(parts[0]).buffer(ROAD[tags["highway"]] / 2)
                for tags, parts in json.load(source)
                if tags.get("highway") in ROAD
            ]
        occupied = STRtree(
            roads
            + [
                Polygon(item["rings"][0], item["rings"][1:])
                for item in itertools.chain.from_iterable(by_tile().values())
            ]
        )
        for site in bays.register():
            with self.subTest(centre=site["centre"]):
                result = bays.model(site, slope, SpatialIndex())
                if result is None:
                    continue
                points = model_points(result)
                xy = points[:, :2]
                self.assertTrue(
                    box(*site["image"][0]).covers(MultiPoint(xy + ORIGIN[:2]))
                )
                self.assertLessEqual(np.max(points[:, 2] - slope(*xy.T)), 3.1)
                for lane in [
                    *site["runs"],
                    *([site["bales"]] if "bales" in site else []),
                ]:
                    x0, x1, y0, y1 = lane[:4]
                    local = np.asarray(box(x0, y0, x1, y1).exterior.coords)
                    pad = Polygon(local @ bays.axes(site) + site["centre"])
                    self.assertFalse(
                        occupied.query(pad.buffer(0.35), predicate="intersects").size
                    )

    def test_yards_crossing_a_survey_corner_require_the_surrounding_cells(self):
        # The crop crosses 565000 east and 5294000 north. The ground
        # interpolator needs adjacent samples at the northern edge.
        site = next(r for r in bays.register() if r.get("way") == 653593398)
        self.assertNotIn(site, bays.selected({(565, 5292)}))
        south = {(563, 5292), (565, 5292)}
        self.assertNotIn(site, bays.selected(south))
        self.assertIn(site, bays.selected(south | {(563, 5294), (565, 5294)}))
        self.assertEqual(list(bays.selected(set(cells()))), bays.register())

    def test_open_reitplatz_has_only_poles_inside_the_existing_riding_surface(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            tags, parts = next(
                (t, p) for t, p in json.load(source) if t.get("osm_id") == 454012489
            )
        self.assertEqual(tags["sport"], "equestrian")
        riding_area = Polygon(parts[0], parts[1:])
        marks = [
            Polygon(rings[0])
            for name, rings in bays.floor_marks()
            if name == "court-line"
        ]
        self.assertGreater(len(marks), 1)
        for pole in marks:
            self.assertTrue(riding_area.buffer(-3).contains(pole))
        site = next(r for r in bays.register() if 25938004 in r.get("replaces", []))
        self.assertIsNone(bays.model(site, slope, SpatialIndex()))

    def test_divider_is_shared_and_the_top_follows_the_terrain(self):
        site = {
            "way": 1,
            "angle": 27,
            "centre": [230, -800],
            "runs": [[-22, 22, 0.2, 6, 2], [-15, 15, -8, -0.2, 1.5]],
        }
        shadows = SpatialIndex()
        model = bays.model(site, slope, shadows)
        _, yard, _, _ = model
        local = []
        for vertices, indices, _ in yard.faces:
            height = vertices[:, 2] - slope(*vertices[:, :2].T)
            if np.ptp(height) < 1e-8:
                local.append((vertices[:, :2] - site["centre"]) @ bays.axes(site).T)
        self.assertEqual(len(local), 3)
        middle = next(points for points in local if abs(points[:, 1].mean()) < 0.01)
        self.assertAlmostEqual(np.ptp(middle[:, 0]), 44)
        self.assertAlmostEqual(np.ptp(middle[:, 1]), 0.26)
        self.assertGreater(len(shadows.items), 0)

    def test_baked_and_packed_straps_and_rims_have_the_expected_height_and_colour(self):
        site = {
            "way": 1,
            "angle": 0,
            "centre": [0, 0],
            "runs": [[0, 20, 0, 6, 2, 0, 20, ["sage", "cream"]]],
        }
        model = bays.model(site, lambda x, y: np.zeros_like(x), SpatialIndex())
        packed = SpatialIndex()
        index_building(packed, model)
        for x, y, z, colour in [
            (5, 3, 2.36, [132, 155, 151]),  # first sheet
            (10, 3, 2.36, [149, 146, 133]),  # join
            (15, 3, 2.36, [227, 223, 203]),  # second sheet
            (12, 0, 2, [232, 225, 205]),  # near concrete rim
        ]:
            with self.subTest(x=x, y=y):
                offset = np.array(project(x, y, z)) - 8.5 / 16
                direct = np.zeros((17, 17, 3), np.uint8)
                depth = np.full((17, 17), -np.inf)
                draw_buildings(direct, depth, [model], offset, 16)
                close = np.zeros_like(direct)
                height = np.full_like(depth, -np.inf)
                for _, (points, indices, rgb, kind, *_) in packed.items:
                    vertices = points.copy()
                    vertices[:, :2] = (vertices[:, :2] - offset) * 16
                    for ids in np.reshape(indices, (-1, 3)):
                        triangle(close, height, vertices[ids], np.array(rgb), kind)
                for image, heights in [(direct, depth), (close, height)]:
                    self.assertAlmostEqual(heights[8, 8], z)
                    np.testing.assert_allclose(image[8, 8], colour, atol=6)
