"""Check the illustration against the road survey, traffic and camera."""

import gzip
import json
import math
import unittest

import numpy as np
import street_models
import street_scene
import street_survey
from hiking_trail import FURNITURE
from raster import project
from region_scene import SpatialIndex
from region_sources import inverse
from regional_pack import STREET_MATERIAL
from road_details import CROSSINGS, ISLANDS, zebra
from roads import ROAD, surfaces
from shapely import (
    LineString,
    MultiPoint,
    Point,
    Polygon,
    STRtree,
    box,
    make_valid,
    union_all,
)
from shapely.affinity import translate
from site_surfaces import parking
from sources import ROOT
from vector_region import omit_baked
from venue_survey import solid_faces


class StreetScene(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            cls.features = json.load(source)
        cls.nodes = json.loads(street_survey.OUTPUT.read_text())
        _, cls.obstacles, cls.traffic = street_survey.streets()

    def test_stripes_span_only_the_road_even_at_a_way_split(self):
        roads = [
            (tags["highway"], LineString(rings[0]))
            for tags, rings in self.features
            if tags.get("highway") in ROAD and len(rings[0]) > 1
        ]
        index = STRtree([line for _, line in roads])
        for row in CROSSINGS:
            node, x, y, _, kind, length = row
            with self.subTest(node=node):
                lines = [
                    roads[i][1]
                    for i in index.query(
                        Point(x, y).buffer(0.15), predicate="intersects"
                    )
                    if roads[i][0] == kind
                ]
                asphalt = union_all([line.buffer(ROAD[kind] / 2) for line in lines])
                bars = [Polygon(p) for k, p in zebra(*row) if k == "zebra"]
                ink = union_all(bars)
                self.assertTrue(asphalt.covers(ink))
                self.assertGreater(len(bars), 2)
                self.assertEqual(len(ink.geoms), len(bars))
                self.assertGreater(ink.convex_hull.area, ROAD[kind] * length * 0.65)
                self.assertLess(ink.area, ROAD[kind] * length * 0.57)

    def test_closed_carriageways_have_no_grass_wedge_at_the_first_join(self):
        for x, y, _, radius, _, _ in ISLANDS:
            ((tags, axis),) = [
                (tags, rings[0])
                for tags, rings in self.features
                if tags.get("junction") == "roundabout"
                and Polygon(rings[0]).contains(Point(x, y))
            ]
            for order in [axis, axis[::-1]]:
                lane = union_all(
                    [
                        make_valid(Polygon(ring))
                        for kind, ring in surfaces(tags, order)
                        if kind in {"local", "arterial"}
                    ]
                )
                # The moving lane must remain continuous on both sides
                # of the seam while leaving the planted disc clear.
                self.assertTrue(lane.covers(LineString(order).buffer(1.7)))
                self.assertTrue(lane.disjoint(Point(x, y).buffer(radius)))

    def test_parked_models_fit_the_lot_and_clear_paint_and_traffic(self):
        lots = union_all(
            [
                Polygon(rings[0], rings[1:])
                for tags, rings in self.features
                if tags.get("amenity") == "parking"
            ]
        ).buffer(0.20)
        ink = union_all([shape for kind, shape in parking() if kind == "bay-stripe"])
        claimed = []
        for (x, y), angle, tone, wagon in street_scene.parked():
            mesh = street_models.vehicle(angle, tone, wagon)
            body = translate(
                Polygon(np.vstack([v for v, _, _ in mesh.faces])[:, :2]).convex_hull,
                x,
                y,
            )
            with self.subTest(x=x, y=y):
                self.assertTrue(lots.covers(body))
                self.assertTrue(body.disjoint(ink))
                self.assertFalse(
                    self.obstacles.query(body, predicate="intersects").size
                )
                self.assertTrue(all(body.disjoint(other) for other in claimed))
            claimed.append(body)
        # A small surveyed building occupies the north three bays at the station.
        self.assertTrue(union_all(claimed).disjoint(box(228, 697, 232, 703)))
        self.assertGreater(len(claimed), 60)

    def test_furniture_preserves_routes_and_existing_trail_stops(self):
        prior = [Point(x, y).buffer(2) for x, y, _ in FURNITURE]
        for node, kind, x, y, heading in self.nodes:
            body = street_survey.base(kind, x, y, heading)
            with self.subTest(node=node):
                self.assertFalse(
                    self.obstacles.query(body, predicate="intersects").size
                )
                self.assertTrue(all(body.disjoint(other) for other in prior))
            prior.append(body)

    def test_posts_in_front_of_a_road_leave_moving_traffic_visible(self):
        for node, kind, x, y, angle in self.nodes:
            model = street_models.furniture(kind, math.radians(angle))
            samples = np.vstack([v for v, _, _ in model.faces])
            samples = samples[samples[:, 2] >= 0]
            sx, sy = project(*(samples + [x, y, 0]).T)
            footprint = MultiPoint(np.column_stack(inverse(sx, sy, 0))).convex_hull
            self.assertFalse(
                self.traffic.query(footprint, predicate="intersects").size, node
            )
        # A platform where the pole clears the kerb but the sign overlaps
        # a passing vehicle, and the bench under the market dressing.
        self.assertTrue({330304748, 5673185151}.isdisjoint(r[0] for r in self.nodes))

    def test_standalone_stage_and_school_artwork_keep_their_clearance(self):
        scenes = street_survey.active_scenes()
        # The park lamp at (66.41, 211.20) clears the nearest path but
        # projects through the stage deck. There are no walkers at its foot.
        self.assertTrue(scenes.query(Point(1937.54, 997.57)).size)
        self.assertNotIn(13703800635, {r[0] for r in self.nodes})
        # Also check the corners of the cycling school and schoolyard
        # where no actor's own path can protect the painted background.
        for u, v in [(-124, 261), (3223, 951)]:
            self.assertTrue(scenes.query(Point(u, v)).size)
        self.assertFalse(scenes.query(Point(6996, 2954)).size)

    def test_thin_pole_on_a_pixel_boundary_survives_except_behind_roofs(self):
        x, y = map(int, project(0, 0, 0))
        objects = SpatialIndex()
        for face in street_models.furniture("lamp", 0).faces:
            u, v = project(*face[0].T)
            objects.add((u.min(), v.min(), u.max(), v.max()), face)
        for scale in (1, 2):
            image = np.full((24 * scale, 72 * scale, 3), 255, np.uint8)
            depth = np.zeros(image.shape[:2], np.float32)
            depth[12 * scale : 15 * scale] = 12.0
            street_scene.draw_regional(
                image, depth, objects, x - 64, y - 20, 72, 24, scale
            )
            pixels = np.min(image, axis=(1, 2))
            self.assertTrue(np.all(pixels[8 * scale : 12 * scale] < 253))
            self.assertTrue(np.all(pixels[12 * scale : 15 * scale] == 255))
            self.assertTrue(np.all(pixels[15 * scale : 20 * scale] < 253))

    def test_inspection_pruning_retains_an_exposed_edge_and_can_be_reversed(self):
        def face(x, material):
            return [
                [x, 1, 1, 0, x + 2, 1, 1, 0, x + 2, 3, 1, 0],
                [0, 1, 2],
                [20, 80, 40],
                material,
                0,
                0,
            ]

        roof, post, edge = (
            face(31, 0),
            face(33, STREET_MATERIAL),
            face(126, STREET_MATERIAL),
        )
        raw = gzip.compress(json.dumps([[], "", "", [roof, post, edge]]).encode())
        masked = omit_baked(raw, 128, {(0, 0)})
        self.assertEqual(json.loads(gzip.decompress(masked))[3], [roof, edge])
        self.assertEqual(omit_baked(raw, 128, set()), raw)

    def test_end_on_signs_still_have_a_visible_face(self):
        for node, kind, _, _, heading in self.nodes:
            if kind not in {"guidepost", "map", "board", "stop"}:
                continue
            mesh = street_models.furniture(kind, math.radians(heading))
            faces = [Polygon(np.column_stack(project(*p.T))) for p, _, _ in mesh.faces]
            # At close zoom a recognisable face needs several CSS pixels
            # across. Project real polygons, including directions near 65°.
            self.assertGreater(max(p.area for p in faces) * 64, 24, node)

    def test_packed_illustration_does_not_become_a_house_in_actor_masks(self):
        with gzip.open(ROOT / "public/map/regional-geometry/9/2.pack") as source:
            faces = json.load(source)[3]
        structure = list(solid_faces(faces))
        self.assertTrue(structure)
        self.assertTrue(any(f[3] == STREET_MATERIAL for f in faces))
        self.assertFalse(any(f[3] == STREET_MATERIAL for f in structure))
