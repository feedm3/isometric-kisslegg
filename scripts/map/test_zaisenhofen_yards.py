"""Scale, yard access, terrain contact and delivered depth at Zaisenhofen."""

import gzip
import json
import math
import unittest
import zipfile
from itertools import combinations

import numpy as np
from landscape import draw_buildings, model_points
from raster import project
from region_scene import SpatialIndex, Terrain, visit_survey
from region_sources import filepath
from roads import ROAD, surfaces
from shapely import (
    LineString,
    MultiPoint,
    Point,
    Polygon,
    box,
    contains_xy,
    make_valid,
    union_all,
)
from shapely.affinity import rotate, scale, translate
from shopping import BAY_PITCH, SITES
from sources import ORIGIN, ROOT, canopy_grid
from vehicle_yard import places
from venue_survey import foreground
from works_east import stock
from zaisenhofen_yards import models, parking

TILES = ((565, 5290), (567, 5290))


def silhouette(model, density):
    """Native pixel extent of one painted body, excluding cast shadow."""
    x, y = project(*model_points(model).T)
    l, t = math.floor(x.min()) - 2, math.floor(y.min()) - 2
    shape = (math.ceil(y.max()) - t + 2, math.ceil(x.max()) - l + 2)
    depth = np.full(tuple(n * density for n in shape), -10000, np.float32)
    rgb = np.zeros((*depth.shape, 3), np.uint8)
    draw_buildings(rgb, depth, [model], offset=(l, t), density=density)
    rows, cols = np.nonzero(depth > -10000)
    return (np.ptp(cols) + 1) / density, (np.ptp(rows) + 1) / density


def broad_surface_height(model):
    """Measure a lid, load or visible floor without straps, rims or heap tips."""
    face = max(
        (xyz[ids] for xyz, faces, _ in model[1].faces for ids in faces),
        key=lambda triangle: Polygon(triangle[:, :2]).area,
    )
    return face[:, 2].mean()


class ZaisenhofenYards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flat = list(models(TILES, lambda x, y: np.zeros_like(x), SpatialIndex()))
        cls.pads = [MultiPoint(model_points(m)[:, :2]).convex_hull for m in cls.flat]
        cls.yards = union_all(cls.pads)

    def near(self, x, y):
        match = [m for m in self.flat if math.dist((x, y), m[1].centre) < 1]
        self.assertEqual(len(match), 1)
        return match[0]

    def test_painted_sizes_at_two_and_sixteen_samples_per_pixel(self):
        # DOP20 roof centres. Camera foreshortening is especially large
        # on the diagonal trailers, even though both beds are 13.55 m long.
        for x, y, length, width, height in (
            (1014, -1989, 18.5, 70.2, 27.1),  # truck and drawbar trailer
            (1008, -1996, 16.4, 62.8, 24.7),  # tractor and semitrailer
            (1136, -2025, 13.6, 36.4, 39.1),
            (1136, -2029, 13.6, 36.3, 31.2),  # open trailer
            (1143, -2001, 10.0, 28.4, 32.2),
            (1116, -2024.5, 10.0, 35.7, 24.5),  # low delivery cab
            (1031, -2056, 6.0, 15.7, 20.6),  # panel van
            (903, -2035, 13.55, 27.9, 41.1),  # south of the roastery
            (892, -2045, 4.60, 18.6, 11.5),
            (892, -2048, 4.60, 18.6, 11.5),
            (893, -2051, 5.55, 22.2, 13.4),
            (1102, -1962, 6.1, 24.8, 21.9),  # supported body
            (928, -2027.5, 7.0, 17.9, 25.4),  # two western lids
            (932, -2027.5, 7.0, 17.9, 24.6),
            (943, -2028, 7.0, 18.3, 23.8),  # open skip
            (962, -2029.5, 7.0, 18.2, 20.7),  # low eastern load
            (944, -2048.5, 6.3, 16.7, 23.7),  # separate southern lid
            (949, -2056, 7.0, 17.9, 25.3),  # taller open skip in the south
            (955.5, -2052.5, 6.1, 16.7, 18.3),  # shallow skips beside it
            (958.5, -2052.5, 6.1, 16.7, 17.8),
            (726, -1831.5, 5.9, 16.1, 21.5),  # full western bin
            (868, -1839, 5.2, 14.0, 19.0),  # northern stock group
            (872, -1836, 5.1, 19.6, 16.6),
            (876, -1836, 5.2, 13.7, 19.1),
            (871, -1843, 5.4, 21.6, 15.4),
            (876, -1840, 6.2, 24.4, 15.7),
            (883.5, -1840, 6.4, 25.1, 16.9),
            (883, -1843, 6.3, 24.8, 17.2),
            (890, -1843, 7.2, 16.4, 25.2),
            (892, -1843, 6.8, 15.8, 24.2),
            (894.5, -1843, 6.1, 15.2, 20.6),
            (903, -1858, 5.1, 13.8, 16.9),  # southern stock group
            (906, -1857, 5.5, 14.1, 20.3),
            (908, -1857.5, 5.1, 14.3, 20.4),
            (911, -1857, 4.4, 13.3, 19.3),
            (792, -1876, 4.4, 11.4, 13.3),  # estate car
        ):
            with self.subTest(x=x, y=y):
                m = self.near(x, y)
                hull = MultiPoint(model_points(m)[:, :2]).minimum_rotated_rectangle
                edges = np.diff(np.asarray(hull.exterior.coords), axis=0)
                self.assertAlmostEqual(
                    max(np.linalg.norm(edges, axis=1)), length, delta=0.15
                )
                for density in (2, 16):
                    np.testing.assert_allclose(
                        silhouette(m, density), (width, height), atol=0.6
                    )

    def test_shadow_falls_to_the_north_east_of_the_long_side(self):
        _, trailer, *_ = self.near(1008, -1996)
        shadow = union_all([Polygon(xy) for _, xy in trailer.shadows])
        self.assertTrue(shadow.covers(Point(project(1008.2, -1993.9, 0))))
        self.assertFalse(shadow.covers(Point(project(1007.1, -1998.5, 0))))

    def test_aldi_bays_and_shopper_aisles_belong_to_the_shopping_scene(self):
        # The shopping layer supplies parked cars, two drivers and a shopper.
        # Keep even temporarily empty bays and their approaches clear.
        site = SITES["aldi"]
        rows = site["rows"]
        court = box(
            min(x for x, _, _ in rows) - 2.45,
            min(y for _, y, _ in rows) - BAY_PITCH / 2,
            max(x for x, _, _ in rows) + 2.45,
            max(y + (len(mask) - 0.5) * BAY_PITCH for _, y, mask in rows),
        )
        apron = translate(rotate(court, site["angle"], origin=(0, 0)), *site["origin"])
        self.assertTrue(self.yards.disjoint(apron))

    @unittest.skipUnless(
        all(filepath("canopy", *tile).exists() for tile in TILES),
        "requires the local LGL nDOM1 archives",
    )
    def test_parked_cars_stock_and_skips_match_the_height_survey(self):
        grids = []
        for tile in TILES:
            with zipfile.ZipFile(filepath("canopy", *tile)) as archive:
                grids.append(canopy_grid(archive, *tile))
        heights = np.hstack(grids)
        west, south = np.array(TILES[0]) * 1000 - ORIGIN[:2]

        def median_under(model):
            # Sample only 1 m cells whose centres fall inside the painted body.
            pad = MultiPoint(model_points(model)[:, :2]).convex_hull
            x0, y0, x1, y1 = map(round, pad.bounds)
            rows, cols = np.mgrid[y0:y1, x0:x1]
            inside = contains_xy(pad, cols + 0.5, rows + 0.5)
            return np.median(heights[rows[inside] - south, cols[inside] - west])

        for x, y, *_ in parking():
            with self.subTest(x=x, y=y):
                self.assertGreater(median_under(self.near(x, y)), 0.3)

        yard = box(864, -1865, 915, -1830)
        bundles = [m for m, pad in zip(self.flat, self.pads) if yard.covers(pad)]
        self.assertEqual(len(bundles), 14)
        for model in bundles:
            with self.subTest(bundle=model[1].centre):
                self.assertAlmostEqual(
                    broad_surface_height(model), median_under(model), delta=0.01
                )

        for x, y in (
            (726, -1831.5),
            (928, -2027.5),
            (932, -2027.5),
            (962, -2029.5),
            (944, -2048.5),
            (955.5, -2052.5),
            (958.5, -2052.5),
        ):
            with self.subTest(x=x, y=y):
                model = self.near(x, y)
                measured = median_under(model)
                self.assertAlmostEqual(
                    broad_surface_height(model), measured, delta=0.15
                )
                self.assertLess(model_points(model)[:, 2].max(), measured + 0.3)

    def test_open_skips_keep_their_deep_interiors(self):
        # DOP20 shows dark interiors even where the 1 m grid bridges the rims.
        for x, y in ((943, -2028), (951, -2029), (949, -2056)):
            with self.subTest(x=x, y=y):
                model = self.near(x, y)
                self.assertLess(broad_surface_height(model), 0.3)
                self.assertGreater(model_points(model)[:, 2].max(), 2.0)

    def test_stock_follows_the_edges_of_the_pale_bundles(self):
        # DOP20 shows white wrapping at the west of both groups and
        # bare paving beyond x = 895.3 m in the north (one pixel tolerance).
        self.assertTrue(self.yards.covers(Point(867.7, -1841.4)))
        self.assertTrue(self.yards.covers(Point(902.0, -1856.8)))
        stacks = [
            pad for pad in self.pads if pad.intersects(box(888, -1847, 898, -1839))
        ]
        self.assertEqual(len(stacks), 3)
        self.assertAlmostEqual(max(pad.bounds[2] for pad in stacks), 895.3, delta=0.2)

    def test_keep_drives_roads_and_existing_fleets_clear(self):
        self.assertGreater(
            min(a.distance(b) for a, b in combinations(self.pads, 2)), 0.45
        )
        area = box(695, -2090, 1220, -1530)
        data = json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        roads = union_all(
            [
                make_valid(Polygon(outline))
                for tags, parts in data
                if tags.get("highway") in ROAD and area.intersects(LineString(parts[0]))
                for layer, outline in surfaces(tags, parts[0])
                if layer in {"curb", "sidewalk"}
            ]
        )
        self.assertGreater(self.yards.distance(roads), 0.7)
        existing = [(x, y) for x, y, *_ in stock()] + [xy for xy, *_ in places()]
        self.assertGreater(self.yards.distance(MultiPoint(existing)), 10)
        # South access across the open space in front of mbk and the
        # turning aisle between the hall and the haulier's parked fleet.
        self.assertTrue(self.yards.disjoint(box(992, -1957, 1019, -1941)))
        self.assertTrue(self.yards.disjoint(box(981, -2044, 1026, -2028)))
        # The two cars next to the low cab are in adjacent bays. Empty
        # pavement starts directly south of the pair.
        self.assertTrue(self.yards.disjoint(box(1116, -2034, 1120, -2032)))
        # Clearance between the east-facing vans and the detached trailer.
        self.assertTrue(self.yards.disjoint(box(896, -2053, 901, -2042)))
        # Leave a gap behind the vans at the south end of the canopy.
        self.assertGreater(self.yards.distance(box(882, -2052.6, 888.7, -2041)), 1)

    def test_partial_surveys_only_touch_loaded_terrain(self):
        for tile, start, stop in ((TILES[0], -1000, 990), (TILES[1], 1000, 2990)):

            def ground(x, y, start=start, stop=stop):
                self.assertGreaterEqual(np.min(x), start)
                self.assertLess(np.max(x), stop)
                return np.zeros_like(x)

            self.assertTrue(list(models([tile], ground, SpatialIndex())))
        self.assertFalse(list(models([(565, 5292)], None, None)))

    @unittest.skipUnless(
        all(
            filepath(product, *tile).exists()
            for tile in TILES
            for product in ("terrain", "buildings", "canopy")
        ),
        "requires the local LGL DGM1, LoD2 and nDOM1 archives",
    )
    def test_surveyed_stands_clear_roofs_and_crowns(self):
        terrain = Terrain(TILES)
        for tile in TILES:
            terrain.add(*tile)

        def building(model):
            for kind, rings in model[1]:
                if kind != 2:
                    continue
                xy = rings[0][:, :2]
                if 680 < xy[0, 0] < 1240 and -2160 < xy[0, 1] < -1530:
                    self.assertGreater(
                        self.yards.distance(make_valid(Polygon(xy))), 0.9
                    )

        def crown(tree):
            if 685 < tree.x < 1210 and -2100 < tree.y < -1540:
                shade = scale(
                    Point(tree.x, tree.y).buffer(1), tree.radius_x, tree.radius_y
                )
                self.assertTrue(self.yards.disjoint(shade), tree)

        visit_survey(terrain, SpatialIndex(), TILES, building, crown)
        for obj in models(TILES, terrain.at, SpatialIndex()):
            x, y, z = model_points(obj).T
            clearance = z - terrain.at(x, y)
            self.assertLessEqual(clearance.min(), 0.04)
            self.assertGreater(clearance.min(), -0.13)

    def test_published_depth_of_freight_skips_and_parked_cars(self):
        # Independent anchors in the delivered cells, in metres above 640.
        # nDOM1 resolves four high bodies and three low decks in sequence.
        for u, v, height in (
            (8724, 4709, 20.9),
            (8803, 4855, 20.7),
            (8994, 4541, 21.3),
            (8613, 4593, 20.0),
            (8594, 4837, 18.5),
            (7998, 4517, 16.4),
            (7787, 4679, 17.3),
            (7816, 4115, 14.4),
            (8426, 4898, 20.2),  # trailer and the three lower white roofs
            (8405, 4937, 17.7),
            (8411, 4944, 17.8),
            (8418, 4949, 18.1),
            (9138, 4662, 21.7),  # box, lower cab, then two adjacent cars
            (9156, 4657, 20.6),
            (9155, 4670, 19.3),
            (9161, 4675, 19.3),
            (8597, 4907, 18.7),  # four skips, third open to the floor
            (8609, 4904, 18.7),
            (8619, 4902, 16.3),
            (8630, 4898, 18.9),
            (9211, 4641, 21.9),
            (9220, 4656, 19.3),
            (9229, 4656, 21.9),
            (9237, 4664, 21.8),
            (9246, 4679, 19.3),
            (9254, 4687, 19.2),
            (9263, 4687, 21.8),
        ):
            with self.subTest(x=u, y=v):
                field = foreground(u, v, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(field, height, atol=0.35)
