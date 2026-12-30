"""Clearances and surface heights in Zaisenhofen and at Berghof."""

import gzip
import json
import math
import unittest
from itertools import combinations

import numpy as np
from raster import draw_face, project
from region_scene import Terrain
from region_sources import filepath, inverse
from roads import surfaces
from roof_observations import observed_meshes
from shapely import MultiPoint, Point, Polygon, box, union_all
from shapely.affinity import rotate, translate
from sources import ROOT
from test_industry_details import floor_panels
from test_realschule import patch
from venue_survey import elevation, foreground
from works_east import automarket, coachworks, dome, stock

TERRAIN = ((565, 5290), (567, 5290))


def paving(model):
    """Sample every level-3 pavement pixel before foreground objects hide it."""
    paint = {"b8b6aa", "a49f91", "b3b2a5"}
    faces = [f for f in model.faces if bytes(map(int, f[2])).hex() in paint]
    x, y = project(*np.vstack([f[0] for f in faces]).T)
    left, top = math.floor(x.min()), math.floor(y.min())
    shape = (2 * (math.ceil(y.max()) - top), 2 * (math.ceil(x.max()) - left))
    depth = np.full(shape, -10000, np.float32)
    rgb = np.zeros((*shape, 3), np.uint8)
    for face in faces:
        draw_face(rgb, depth, *face, offset=(left, top), density=2)
    rows, cols = np.where(depth > -10000)
    return left + (cols + 0.5) / 2, top + (rows + 0.5) / 2, depth[rows, cols]


def curb(way):
    features = json.loads(
        gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
    )
    return union_all(
        [
            Polygon(outline)
            for tags, parts in features
            if tags.get("osm_id") == way
            for kind, outline in surfaces(tags, parts[0])
            if kind == "curb"
        ]
    )


class EasternWorks(unittest.TestCase):
    def test_workshop_doors_face_the_north_yard_and_not_the_south_apron(self):
        # The operator's open-day photograph looks into the north yard.
        # The two vehicle bays lie on the surveyed return x = 22 m.
        gates = floor_panels(coachworks(), 22, west=True)
        self.assertAlmostEqual(gates.min(), 56.5, delta=0.8)
        self.assertAlmostEqual(gates.max(), 62.5, delta=0.8)
        self.assertEqual(len(floor_panels(coachworks())), 0)
        self.assertEqual(len(floor_panels(automarket())), 0)
        for zoom in (2, 3):
            # The two former shutter positions are now light cladding.
            for x, y in ((8358, 4508), (8382, 4502)):
                self.assertGreater(patch(zoom, x, y).mean(), 185)

    def test_paving_clears_the_interpolated_ground_across_each_site(self):
        # A terrain test at the corners alone misses the crest in front of
        # the dealership. Require coverage as well as a low kerb height.
        for model, minimum in ((automarket, 5100), (coachworks, 5500), (dome, 3500)):
            with self.subTest(site=model.__name__):
                u, v, z = paving(model())
                ground = np.array([elevation(x, y) for x, y in zip(u, v)])
                self.assertGreater(len(z), minimum)
                self.assertGreater((z - ground).min(), 0.015)
                self.assertLess((z - ground).max(), 0.24)

    @unittest.skipUnless(
        all(filepath("terrain", *tile).exists() for tile in TERRAIN),
        "needs the DGM1 archives in .cache/sources",
    )
    def test_paving_clears_the_ten_metre_survey_grid(self):
        terrain = Terrain(TERRAIN)
        for tile in TERRAIN:
            terrain.add(*tile)
        for model in (automarket, coachworks, dome):
            with self.subTest(site=model.__name__):
                u, v, z = paving(model())
                ground = terrain.at(*inverse(u, v, z))
                self.assertGreater((z - ground).min(), 0.015)

    def test_published_paving_reaches_the_west_corner_canopy_and_tank(self):
        # Screen-space depths in the actual packs. A half-pixel sample
        # starts at a quarter of a native pixel inside the requested point.
        for x, y in ((7856, 4551), (7908, 4535), (8434, 4508), (9476, 3744)):
            with self.subTest(x=x):
                height = foreground(x, y, np.array([0]))[0, 0]
                gap = height - elevation(x + 0.25, y + 0.25)
                self.assertTrue(0.02 < gap < 0.13, gap)

    def test_base_clears_the_older_tank_and_gravel_track(self):
        footprint = MultiPoint(
            np.vstack([p[:, :2] for p, *_ in dome().faces])
        ).convex_hull
        # LGL DEBW_001000dhky8, circumscribed around all 70 survey vertices.
        neighbour = Point(1344.64, -1714.03).buffer(9.27)
        self.assertGreater(footprint.distance(neighbour), 1.95)
        self.assertGreater(footprint.distance(curb(1436142968)), 0.75)

    def test_dome_rises_above_the_original_tanks_at_both_detail_levels(self):
        # A flat lid would miss the peak by nearly six metres. The nDOM1
        # profile falls away towards the skirt in both directions.
        for x, y, height in (
            (9530, 3691, 54.7),
            (9483, 3712, 50.4),
            (9570, 3705, 51.6),
            (9432, 3704, 45.65),  # existing lid
        ):
            with self.subTest(x=x):
                samples = foreground(x, y, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(samples, height, atol=0.35)
        for zoom in (2, 3):
            crown = patch(zoom, 9530, 3694).mean()
            self.assertGreater(crown - patch(zoom, 9530, 3752).mean(), 50)

    def test_raised_bays_leave_the_two_surveyed_roof_lights_clear(self):
        openings = union_all(
            [
                Polygon(outline)
                for points, _, _, lift in observed_meshes()[641072255][1]
                if lift == 0.06
                for outline in points.reshape(-1, 4, 2)
            ]
        )
        shoulders = union_all(
            [
                MultiPoint(p[:, :2]).convex_hull
                for p, *_ in coachworks().faces
                if p[:, 2].max() > 23
            ]
        )
        self.assertGreater(openings.distance(shoulders), 0.04)

    def test_gomm_workshop_and_two_box_bodies_match_the_surface_survey(self):
        for x, y, height in (
            (8330, 4446, 23.3),
            (8331, 4386, 23.3),
            (8267, 4415, 24.4),
            (8425, 4494, 21.6),
            (8407, 4566, 19.5),
            (8428, 4565, 19.8),
        ):
            with self.subTest(x=x):
                samples = foreground(x, y, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(samples, height, atol=0.32)

    def test_parked_cars_clear_each_other_and_follow_the_slope(self):
        footprints, gaps = [], []
        for x, y, z, angle, *_ in stock():
            car = rotate(box(-2.2, -0.91, 2.2, 0.91), angle, use_radians=True)
            footprints.append(translate(car, x, y))
            c, s = math.cos(angle), math.sin(angle)
            for axle in (-1.34, 1.32):
                for side in (-0.9, 0.9):
                    u, v = project(x + axle * c - side * s, y + axle * s + side * c, z)
                    gaps.append(z - elevation(u, v))
        np.testing.assert_allclose(gaps, 0, atol=0.09)
        self.assertGreater(
            min(a.distance(b) for a, b in combinations(footprints, 2)), 0.5
        )
        self.assertGreater(union_all(footprints).distance(curb(75297953)), 1.5)

    def test_wagon_roof_crosses_the_pack_boundary_and_solar_banks_stay_blue(self):
        # A 1.54 m estate car on the front row straddles the 8/9 seam.
        roof = foreground(7866, 4608, np.array([-1, 0, 1]), np.array([-0.5, 0, 0.5]))
        np.testing.assert_allclose(roof, 17.05, atol=0.08)
        for zoom in (2, 3):
            for x, y in ((7852, 4510), (7902, 4493)):
                red, _, blue = patch(zoom, x, y).mean((0, 1))
                self.assertGreater(blue - red, 22)
