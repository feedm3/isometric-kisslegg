"""Exercise the same roof fixtures in the colour, depth and shadow painters."""

import json
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from facades import SurveyFaces
from landscape import (
    draw_buildings,
    model_points,
    shadow_faces,
    survey_models,
    triangulate,
)
from raster import project
from region_sources import BOUNDS, cells, filepath
from roof_arrays import array_meshes
from roof_fixtures import CAMERA, CAST, SOURCE, Cap, Dormer, Roof, register, solids
from roof_inlays import SOURCE as INLAYS
from roof_inlays import quads
from roof_materials import assignments
from roof_observations import observed_meshes
from shapely import MultiPoint, Polygon, box
from sources import ORIGIN

SURVEY = [filepath("buildings", e, n) for e, n in cells()]


def survey():
    p = np.array([[-4, -3, 3.2], [4, -3, 3.2], [4, 3, 6.8], [-4, 3, 6.8]])
    return p, Roof(p[0], np.array([0, -0.6, 1]), [p])


class RoofFixtures(unittest.TestCase):
    @unittest.skipUnless(
        all(path.exists() for path in SURVEY),
        "needs the LoD2 survey archives in .cache/sources",
    )
    def test_registered_footprints_and_shadows_against_the_real_slopes(self):
        pending = set(register())
        for path in SURVEY:
            with ZipFile(path) as archive:
                for seed, faces, *_ in survey_models(archive, BOUNDS):
                    if seed not in pending:
                        continue
                    pending.remove(seed)
                    slopes = [r for k, r in faces if k == 2]
                    for index, items in register()[seed].items():
                        with self.subTest(seed=seed, face=index):
                            self.check_slope(seed, index, slopes[index], items)
        self.assertFalse(pending)

    def check_slope(self, seed, index, rings, items):
        p, _, n = triangulate(rings)
        roof = Roof(p[0], n, rings)
        fields = [Polygon(v[:, :2]) for v, *_ in quads(seed, index, p[0], n)]
        footprints = list(fields)
        for fixture in solids(items, roof):
            bottom = getattr(fixture, "flashing", fixture.foot)
            footprints.append(Polygon(bottom[:, :2]))
            for points, indices, _ in roof.shade(fixture.top):
                xy = (points - 0.035 * CAMERA)[:, :2]
                for tri in indices:
                    for field in fields:
                        self.assertTrue(field.disjoint(Polygon(xy[tri])))
        for i, shape in enumerate(footprints):
            self.assertTrue(roof.shape.covers(shape))
            self.assertGreaterEqual(shape.distance(roof.shape.boundary), 0.22)
            for other in footprints[:i]:
                self.assertGreaterEqual(shape.distance(other), 0.59)

    def test_rejects_flat_caps_overhangs_and_uphill_dormers(self):
        p, roof = survey()
        level = Roof(p[0], np.array([0, 0, 1]), [p])
        with self.assertRaisesRegex(ValueError, "pitched"):
            Cap(level, 1, 0, 0.54, 1.25)
        # The shaft fits, the wider flashing would hang over the edge.
        with self.assertRaisesRegex(ValueError, "edge"):
            Cap(roof, 3.68, 0, 0.54, 1.25)
        with self.assertRaisesRegex(ValueError, "edge"):
            list(solids([["pale", 3, 1, 5, 1, 5, 2]], roof))
        with self.assertRaisesRegex(ValueError, "high edge"):
            Dormer(roof, 1, -2, -1, -2, -1, 2)

    def test_edge_on_slope_keeps_the_raised_lid_without_coplanar_ink(self):
        # The roof plane nearly contains the view ray. Rounding the packed
        # coordinates to 0.01 can reverse its order with the shade.
        p, _ = survey()
        roof = Roof(p[0], np.array([0, -0.99 / CAMERA[1], 1]), [p])
        cap = Cap(roof, 0, 0, 0.65, 1.25)
        self.assertEqual(list(roof.shade(cap.top)), [])
        faces = [v for v, _, _ in cap.faces()]
        self.assertTrue(any(np.array_equal(v, cap.top) for v in faces))
        self.assertFalse(
            any(np.allclose(v, cap.flashing + 0.07 * CAMERA) for v in faces)
        )

    def test_sites_stay_in_their_observed_crops_and_clear_of_existing_art(self):
        existing = array_meshes().keys() | observed_meshes().keys()
        existing.update(seed for seed, *_ in json.loads(INLAYS.read_text())["checks"])
        data = json.loads(SOURCE.read_text())
        for seed, face, crop, items in data["checks"]:
            self.assertNotIn(seed, existing)
            material = assignments()[str(seed)][face]
            self.assertEqual(len(material), 1, (seed, face))
            bounds, _ = data["crops"][crop]
            frame = box(*bounds)
            polygons = []
            for kind, *params in items:
                if kind == "cap":
                    x, y, width, rise = params
                    self.assertTrue(0.5 <= width < 0.8 and 0.9 <= rise <= 1.6)
                    # Enclose the cap and its flashing at any rotation.
                    span = (width + 0.19) / 2**0.5
                    shape = box(x - span, y - span, x + span, y + span)
                else:
                    a, b, c = np.array(params).reshape(3, 2)
                    shape = Polygon([a, b, c, a + c - b])
                    self.assertTrue(shape.is_valid and shape.area > 0.2)
                self.assertTrue(
                    frame.covers(Polygon(np.array(shape.exterior.coords) + ORIGIN[:2]))
                )
                for other in polygons:
                    self.assertTrue(shape.disjoint(other), (seed, face))
                polygons.append(shape)

    def test_cap_uses_the_plane_and_keeps_shade_off_the_far_side_of_the_eave(self):
        p, roof = survey()
        cap = Cap(roof, 3.25, 0.25, 0.65, 1.25)
        np.testing.assert_allclose(cap.top[:, 2], 5 + 0.6 * 0.25 + 1.25)
        np.testing.assert_allclose(cap.foot[:, 2], 5 + 0.6 * cap.foot[:, 1])
        visible = Polygon(np.column_stack(project(*p.T)))
        ink = list(roof.shade(cap.top))
        self.assertTrue(ink)
        for points, triangles, _ in ink:
            screen = np.column_stack(project(*points.T))
            for idx in triangles:
                self.assertTrue(visible.covers(Polygon(screen[idx])))
            self.assertGreater(points[:, 0].max(), cap.top[:, 0].max())
        # A hole in the receiving roof must also stay clear.
        slot = roof.surface(np.array([[0.4, -1], [0.6, -1], [0.6, 1], [0.4, 1]]))
        pierced = Roof(p[0], np.array([0, -0.6, 1]), [p, slot])
        cover = Polygon(np.column_stack(project(*slot.T)))
        ink = list(pierced.shade(Cap(pierced, 0, 0, 0.54, 1.25).top))
        self.assertTrue(ink)
        for points, indices, _ in ink:
            screen = np.column_stack(project(*points.T))
            for tri in indices:
                self.assertTrue(cover.disjoint(Polygon(screen[tri])))

    def test_dormer_keeps_the_high_edge_low_and_opens_towards_the_eave(self):
        _, roof = survey()
        dormer = Dormer(roof, -1.7, 2, 1.7, 2, 1.7, -1)
        lift = dormer.top[:, 2] - dormer.foot[:, 2]
        self.assertTrue(np.all(lift[:2] < 0.2))
        self.assertTrue(np.all(lift[2:] > 1.4))
        self.assertTrue(np.all(dormer.top[:2, 2] > dormer.top[2:, 2]))
        glazing = [p for p, _, c in dormer.faces() if np.array_equal(c, [66, 89, 101])]
        self.assertEqual(len(glazing), 3)
        for points in glazing:
            self.assertTrue(np.all(points[:, 1] < -1))
            self.assertGreater(points[:, 2].min(), dormer.foot[-1, 2])
            self.assertLess(points[:, 2].max(), dormer.top[-1, 2])

    def test_raised_cap_enters_both_depth_and_shadow_bounds(self):
        p, roof = survey()
        seed = -145
        model = (seed, SurveyFaces([(2, [p])], "31001_1010"), 0.0, 6.8)
        cap = Cap(roof, 0.2, 2.1, 0.65, 1.55)

        def paint():
            depth = np.full((420, 480), -1.0, np.float32)
            draw_buildings(
                np.zeros((*depth.shape, 3), np.uint8),
                depth,
                [model],
                offset=(2018, 1493),
                density=8,
            )
            return depth

        bare = paint()
        with patch.dict(register(), {seed: {0: [["cap", 0.2, 2.1, 0.65, 1.55]]}}):
            full = paint()
            points = model_points(model)
            self.assertGreater(points[:, 2].max(), model[3] + 1)
            self.assertTrue(np.any((full > 7.7) & (bare < 0)))
            outlines = shadow_faces(model)

            def projection(v):
                return v[:, :2] + v[:, 2:] * CAST

            cast = Polygon(projection(outlines[-1][1][0]))
            for panel in [cap.foot, cap.top]:
                self.assertTrue(
                    cast.buffer(0.001).covers(MultiPoint(projection(panel)))
                )
            np.testing.assert_array_equal(model[1][0][1][0], p)
