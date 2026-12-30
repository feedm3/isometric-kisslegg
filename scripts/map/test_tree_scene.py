import math
import unittest
import zipfile
from unittest.mock import patch

import numpy as np
from countryside import waterways
from landscape import survey_models
from raster import project
from region_scene import survey_sprites
from region_sources import BOUNDS, filepath, inverse
from scipy.spatial import cKDTree
from shapely import MultiPoint, Point, Polygon, STRtree, box, union_all
from sources import ORIGIN
from test_fire_drill import sample
from tree_inventory import TreeRecord
from tree_mesh import Tree, draw_trees, model_variant, screen_bounds, tree_faces
from tree_scene import anchor_records, merge_boundary_trees, survey_trees
from vector_region import SPAN, tile_coords
from venue_survey import cell


class TreeReconciliation(unittest.TestCase):
    def test_roof_clearings_stay_on_the_neighbouring_lod2_roof(self):
        reviewed = {r["building"]: r for r in anchor_records()["roofClearings"]}
        for tile in ((565, 5286), (565, 5290), (565, 5292)):
            path = filepath("buildings", *tile)
            if not path.is_file():
                self.skipTest("needs the pinned LGL LoD2 archives")
            with zipfile.ZipFile(path) as archive:
                for seed, faces, *_ in survey_models(archive, BOUNDS):
                    if seed not in reviewed:
                        continue
                    record = reviewed.pop(seed)
                    self.assertNotEqual(tile, tuple(record["tile"]))
                    x, y = np.array(record["tile"]) * 1000 - ORIGIN[:2]
                    sheet = box(x, y, x + 2000, y + 2000)
                    roof = union_all(
                        [
                            Polygon(r[0][:, :2], [h[:, :2] for h in r[1:]])
                            for kind, r in faces
                            if kind == 2
                        ]
                    )
                    for ring in record["rings"]:
                        p = Polygon(ring)
                        self.assertTrue(p.is_valid and sheet.covers(p), seed)
                        # The committed intersections are rounded to millimetres.
                        self.assertTrue(roof.buffer(0.002).covers(p), seed)
        self.assertFalse(reviewed)

    def test_prefers_planted_centre_and_rejects_non_tree_height_peaks(self):
        canopy = np.zeros((64, 64), np.float32)
        forest = np.zeros_like(canopy, bool)
        water = np.zeros_like(canopy, bool)
        farmland = np.zeros_like(canopy, bool)
        vegetation = np.zeros_like(canopy, bool)
        water[9:12, 41:44] = True
        canopy[10, [10, 14, 23, 33, 42, 54]] = (5, 9, 7, 11, 12, 0.6)
        vegetation[10, [10, 14, 23, 33, 42, 54]] = True
        canopy[9:12, 22:25] += 4
        vegetation[9:12, 22:25] = True
        farmland[37:49, 37:49] = True
        vegetation[39:47, 39:47] = True
        canopy[39:47, 39:47] = 3.1
        vegetation[23:37, 43:57] = True
        canopy[23:37, 43:57] = 2.8
        canopy[30, 50] = 3.0
        roof = np.array([(31, 8, 11), (35, 8, 11), (35, 13, 11), (31, 13, 11)])
        buildings = [("roof", [(2, [roof])], 0, 11)]
        tile = (566, 5293)
        records = (
            TreeRecord(1, 11.1, 10.5, 4.8, 3.2, 3.4, "Tilia", 0.82),
            TreeRecord(2, 14.5, 10.5, 9, 4, 6, "Other Deciduous", 0.75),
            TreeRecord(3, 33.5, 10.5, 11, 4, 4, "Other Deciduous", 0.90),
            TreeRecord(4, 42.5, 10.5, 12, 3, 4, "Other Deciduous", 0.90),
            TreeRecord(5, 54.5, 10.5, 8, 3, 4, "Other Deciduous", 0.90),
        )
        anchor = {"x": 10.5, "y": 10.5, "height": 2.1, "width": 2, "length": 2}

        with (
            patch("tree_scene.SIDE", 64),
            patch(
                "tree_scene.cover_mask",
                side_effect=lambda cover, *_: {
                    "forest": forest,
                    "water": water,
                    "farmland": farmland,
                }[cover],
            ),
            patch(
                "tree_scene.vegetation",
                return_value=(vegetation, np.ones_like(vegetation)),
            ),
            patch("tree_scene.read_inventory", return_value={tile: records}),
            patch("tree_scene.anchor_records", return_value={"points": [anchor]}),
        ):
            trees = survey_trees(tile, canopy, lambda x, y: 3 + x / 100, buildings)

        # A recent planting replaces one ambiguous crown. The neighbouring
        # 2024 crown and the later vegetation-supported detection stay distinct.
        by_x = {tree.x: tree for tree in trees}
        self.assertCountEqual([tree.x for tree in trees], [10.5, 14.5, 23.5])
        self.assertAlmostEqual(by_x[10.5].height, 2, delta=0.25)
        self.assertIn(
            by_x[10.5].variant, [model_variant("OtherDeciduous", seed) for seed in range(2)]
        )
        self.assertEqual((by_x[14.5].radius_x, by_x[14.5].radius_y), (2, 3))
        self.assertAlmostEqual(by_x[23.5].z, 3.235)

    def test_regional_sprite_preserves_anisotropic_crown_and_ground_offset(self):
        # A centre on the half-pixel lattice isolates the sprite transform
        # from rounding the regional renderer intentionally performs.
        u, v, elevation = 2018.5, 1553.5, 13.0
        x, y = inverse(u, v, elevation)
        pine = Tree(x, y, elevation, 21, 1.5, 6, model_variant("Coniferous", 1))
        # Otherwise identical trees must not share a cached upright trunk.
        upright = self.check_sprite(pine)
        leaning = self.check_sprite(pine._replace(root_offset=(0.85, -2.35, -0.3)))
        self.assertGreater(np.count_nonzero(leaning != upright), 10)

    def check_sprite(self, pine):
        bounds = (1960, 1450, 2080, 1640)
        left, top, right, bottom = bounds
        direct = np.full((2 * (bottom - top), 2 * (right - left)), -10_000.0, np.float32)
        direct_rgb = np.zeros((*direct.shape, 3), np.uint8)
        draw_trees(direct_rgb, direct, [pine], offset=(left, top), density=2)

        [(sprite_x, sprite_y, base, colors, heights)] = survey_sprites([pine])
        row, col = 2 * (sprite_y - top), 2 * (sprite_x - left)
        height, width = heights.shape
        visible = heights > -10_000
        composited = np.full_like(direct, -10_000.0)
        composited[row : row + height, col : col + width] = np.where(
            visible, heights + base, -10_000
        )
        self.assertGreater(np.count_nonzero(visible), 700)
        np.testing.assert_array_equal(composited > -10_000, direct > -10_000)
        np.testing.assert_allclose(composited, direct, atol=0.001)
        np.testing.assert_array_equal(
            colors[visible], direct_rgb[row : row + height, col : col + width][visible]
        )
        return composited

    def test_inferred_peak_does_not_duplicate_a_measured_crown_at_a_tile_join(self):
        canopy = model_variant("woodland", 0)
        trees = [
            Tree(999.5, 892.5, 6, 16, 5, 5, canopy),
            Tree(1000.5, 892.5, 6, 15, 5, 5, canopy),
            Tree(1006.5, 892.5, 6, 15, 5, 5, canopy),
            Tree(994.5, 914.5, 6, 17.5, 7, 5, canopy),
            Tree(1000.5, 916.5, 6, 16, 1.5, 5, canopy),
        ]
        measured = TreeRecord(1, 1000.5, 892.5, 15, 10, 10, "OtherDeciduous", 0.7)
        wide = TreeRecord(2, 994.5, 914.5, 17.5, 14, 10, "OtherDeciduous", 0.7)
        with (
            patch("tree_scene.anchor_records", return_value={}),
            patch(
                "tree_scene.read_inventory",
                return_value={(565, 5292): (wide,), (567, 5292): (measured,)},
            ),
        ):
            reconciled = merge_boundary_trees(trees)
        self.assertEqual(
            [(tree.x, tree.y) for tree in reconciled],
            [(1000.5, 892.5), (1006.5, 892.5), (994.5, 914.5)],
        )


def packed_crowns(points):
    cells = set()
    for x, y in points:
        u, v = project(x, y, 0)
        cells.update(tile_coords((u - 3, v - 200, u + 3, v + 200)))

    # A crown may be written to more than one cell when its canopy
    # crosses a boundary. Deduplicate after restoring the native origin.
    crowns = set()
    for col, row in cells:
        _, instances, _ = cell(col, row)
        for u, v, base, height, rx, ry, _ in instances:
            x, y = inverse(col * SPAN + u, row * SPAN + v, base)
            crowns.add((round(x, 2), round(y, 2), height, rx, ry))
    return crowns


class PublishedTreeWitnesses(unittest.TestCase):
    def test_school_shelter_keeps_one_overhanging_crown_off_the_platform(self):
        # The nDOM1 profile rises continuously towards HeiGIT 15766289.
        # Masking the shelter clips the profile at the edge of the footway.
        crowns = packed_crowns([(816.3, -67.3), (819.5, -73.5)])
        self.assertTrue(
            any(
                math.hypot(x - 816.3, y + 67.3) < 0.5 and h > 10
                for x, y, h, *_ in crowns
            )
        )
        self.assertFalse(
            any(math.hypot(x - 819.5, y + 73.5) < 1 for x, y, *_ in crowns)
        )

    def test_roof_peaks_at_survey_boundaries_leave_nearby_trees_intact(self):
        # Windows around false peaks seen through the solar array, low
        # planted roofs and roof slopes. Check real off-roof trees too.
        for bounds, neighbour in (
            ((1029, -1895, 1040, -1886), (1045, -1838.2)),
            ((1030, -1735, 1058, -1724), (1039.5, -1715.5)),
            ((1000, -1802, 1009, -1792), (1029.3, -1804.7)),
            ((1010, -1808, 1019, -1798), (1029.3, -1804.7)),
            ((1000, -293, 1001.7, -281.4), (1006.7, -299.1)),
            ((-247.5, -4998, -244, -4994), (-245.4, -4978.7)),
        ):
            with self.subTest(roof=bounds):
                roof = box(*bounds)
                crowns = packed_crowns((*roof.exterior.coords, neighbour))
                roots = MultiPoint([(x, y) for x, y, *_ in crowns])
                self.assertLess(roots.distance(Point(neighbour)), 0.5)
                self.assertTrue(roots.disjoint(roof), roots.intersection(roof))

    def test_overhanging_crowns_keep_their_shape_and_meet_dry_ground(self):
        # Pre-correction crown measurements and independent local planes
        # through DGM1 samples (east, north, elevation, east/north slopes).
        banks = (
            (
                Tree(72.5, -19.1, 1.60, 18.5, 7.5, 7.5, 4),
                (73.13, -17.20, 2.51, 0.05, 0.55),
            ),
            (Tree(-242.6, 111.5, 2.06, 23, 11, 15, 5), (-247, 111.6, 2.34, -0.12, 0)),
            (
                Tree(-237.5, 86.5, 2, 17.5, 5.5, 5, 4),
                (-240.23, 85.26, 2.31, -0.17, -0.15),
            ),
        )
        brooks = STRtree(
            [Polygon(r[0], r[1:]) for key, r in waterways()[0] if key == "brook"]
        )
        for tree, bank in banks:
            with self.subTest(centre=(tree.x, tree.y)):
                self.check_bank(tree, bank, brooks)

    def check_bank(self, tree, bank, brooks):
        # A crown or even a trunk can cross a geometry cell boundary.
        # Restore the local survey coordinates of the published triangles.
        centre = np.array([tree.x, tree.y, tree.z])
        scale = np.array([tree.radius_x, tree.radius_y, tree.height])
        faces = []
        for col, row in tile_coords(screen_bounds(tree)):
            packed, instances, _ = cell(col, row)
            for u, v, z, *_ in instances:
                x, y = inverse(u + col * SPAN, v + row * SPAN, z)
                self.assertGreater(math.hypot(x - tree.x, y - tree.y), 0.1)
            for coords, *_ in packed:
                u, v, z, _ = np.asarray(coords).reshape(-1, 4).T
                x, y = inverse(u + col * SPAN, v + row * SPAN, z)
                faces.append(np.column_stack((x, y, z)))

        # Include the four upper trunk corners in the unchanged silhouette.
        template = np.vstack([p for p, *_ in tree_faces(tree.variant)])
        expected = template[template[:, 2] > 0] * scale + centre
        distances, _ = cKDTree(np.vstack(faces)).query(expected)
        self.assertLess(distances.max(), 0.02)  # centimetre pack rounding

        # Intersect the actual sloping trunk edges with the bank plane.
        bx, by, bz, east, north = bank
        contacts = []
        for face in faces:
            if len(face) != 4 or np.ptp(face[:, 2]) < tree.height * 0.3:
                continue
            lower, upper = face[:2], face[3:1:-1]
            if np.linalg.norm(upper[:, :2] - centre[:2], axis=1).max() > 1:
                continue
            depth = (face - [bx, by, bz]) @ [-east, -north, 1]
            self.assertLess(depth[:2].max(), 0)
            self.assertGreater(depth[2:].min(), 0)
            fraction = depth[:2] / (depth[:2] - depth[3:1:-1])
            contacts.append(lower + fraction[:, None] * (upper - lower))

        # Ignore duplicate copies across cells and sub-millimetre differences
        # from adding back their different origins. All four sides must join.
        sides = np.unique(np.round(contacts, 4), axis=0)
        self.assertEqual(len(sides), 4)
        ring, counts = np.unique(np.vstack(sides), axis=0, return_counts=True)
        self.assertEqual(len(ring), 4)
        self.assertTrue(np.all(counts == 2))
        footprint = MultiPoint(ring[:, :2]).convex_hull
        self.assertLess(footprint.centroid.distance(Point(bx, by)), 0.4)
        self.assertGreater(
            len(brooks.query(Point(tree.x, tree.y), predicate="within")), 0
        )
        channel = brooks.geometries[brooks.nearest(footprint)]
        self.assertGreater(footprint.distance(channel), 0.15)

    def test_water_is_visible_below_the_overhang_at_base_and_close_zoom(self):
        # Paired native map points on the leaning trunk and in the channel
        # where its upright predecessor used to meet the water.
        for trunk, water in (
            ((2327.9, 1492.1), (2328.2, 1499)),
            ((1019, 1534), (1033.3, 1532.2)),
            ((1084.8, 1583.8), (1090.9, 1580.8)),
        ):
            for zoom in (3, 5, "inspection"):
                with self.subTest(trunk=trunk, zoom=zoom):
                    red, green, blue = sample(zoom, *trunk)
                    self.assertLess(green, 125)
                    self.assertGreater(red - blue, 20)
                    red, green, blue = sample(zoom, *water)
                    self.assertGreater(min(green, blue) - red, 30)

    def test_schlossallee_plantings_and_known_false_crowns_in_regional_assets(self):
        # Local metre coordinates of the young trees visible on the 9 August
        # 2025 TrueDOP and 2025 nDOM1. The separate station and school points
        # are paved or covered by the school metal canopy on that imagery.
        planted = (
            (118.5, 242.5),
            (120.5, 253.5),
            (115.5, 256.5),
            (123.5, 262.5),
            (117.5, 264.5),
            (126.5, 271.5),
            (119.5, 273.5),
            (127.5, 282.5),
            (120.5, 291.5),
        )
        clear = (
            (-3.31, 741.34),
            (47.2, 686.04),
            (356, 114),
            (355, 130),
            (354.5, 105.5),
            (354.5, 112.5),
            (356.5, 118.5),
            (356.5, 126.5),
            (354.5, 133.5),
        )
        crowns = packed_crowns((*planted, *clear))

        for x, y in planted:
            with self.subTest(planting=(x, y)):
                nearby = [
                    (height, rx, ry)
                    for east, north, height, rx, ry in crowns
                    if math.hypot(x - east, y - north) < 0.75
                ]
                self.assertEqual(len(nearby), 1)
                [(height, rx, ry)] = nearby
                self.assertTrue(1.75 <= height <= 6.25)
                self.assertTrue(0.45 <= rx <= 1.55)
                self.assertTrue(0.45 <= ry <= 1.55)
        for x, y in clear:
            with self.subTest(non_tree=(x, y)):
                self.assertFalse(
                    any(math.hypot(x - east, y - north) < 1.5 for east, north, *_ in crowns)
                )
