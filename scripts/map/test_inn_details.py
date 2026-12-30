"""Published restaurant artwork, furniture scale and unobstructed approaches."""

import json
import unittest

import numpy as np
from dressing_checks import CENTRE, feet
from inn_courtyards import swagat
from inn_details import BUILDINGS, REPLACEMENTS
from inn_fronts import BRASS, STONE, wall
from inn_ochsen import ochsen
from inn_park import sontags
from inn_station import entrance, terrace
from inn_villages import burgermoos, salvatore
from pose_stream import read_poses
from raster import project
from shapely import LineString, MultiPoint, Point, Polygon, union_all
from sources import ROOT
from test_fire_drill import sample, tile
from test_industry_details import regional_sample
from test_realschule import patch
from test_scene_dressing import CELLS, VIEWS, solid
from venue_survey import elevation, foreground, world


def obstructions(model, low, high):
    """Conservative ground footprints of surfaces at pedestrian height."""
    return union_all(
        [
            MultiPoint(points[:, :2]).convex_hull
            for points, *_ in model.faces
            if points[:, 2].min() < high and points[:, 2].max() > low
        ]
    )


def station_sample(zoom, x, y):
    # The inspection strips take priority over the regional base at the station.
    if zoom == 3:
        return patch(zoom, x, y).mean((0, 1))
    return regional_sample(zoom, x, y)


def silhouette(m):
    return union_all(
        [MultiPoint(np.column_stack(project(*p.T))).convex_hull for p, *_ in m.faces]
    )


class InnDetails(unittest.TestCase):
    def test_solid_planters_do_not_open_up_when_the_wall_turns(self):
        # A solid box covers the entire projected hull of its eight corners
        # even when the façade faces west or the opposite garden faces east.
        for end in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            with self.subTest(bearing=end):
                m = wall((0, 0), end, 0)
                m.block(0, 0, 0, 0.62, 0.61, 0.92, "333333", "666666", "888888")
                corners = np.array(
                    [(x, y, z) for x in (0, 0.62) for y in (0, 0.61) for z in (0, 0.92)]
                )
                xy = np.column_stack(project(*(corners @ m.axes).T))
                opening = MultiPoint(xy).convex_hull.difference(silhouette(m))
                self.assertLess(opening.area, 0.001)

    def test_thresholds_belong_to_the_photographed_walls(self):
        # Independent points on the LoD2 edges in local survey metres.
        # Include the three hidden Herrenstraße fronts and the east-facing
        # butcher's shop. No matching evidence means no threshold.
        thresholds = {
            209041559: [(96.0, 88.8, 7.1, "S"), (121.2, 91.5, 7.2, "S")],  # Ochsen
            2129726615: [(51.2, 707.0, 9.8, "S"), (53.9, 706.9, 9.8, "S")],  # station
            813689354: [(-82.8, 582.5, 8.6, "E")],  # Schloßmetzgerei
            502119066: [(238.0, 17.0, 7.2, "S")],  # Metzgerei Sontag
            3256114184: [(30.2, 147.7, 7.9, "N")],  # Dolomiti
            2392015415: [(95.8, 75.4, 6.9, "N"), (92.9, 69.4, 6.9, "W")],  # bakery
            4187255457: [(103.3, 75.8, 7.1, "N")],  # coffee house
            1743841026: [(67.1, 73.1, 6.8, "N")],  # La Dolce Vita
            2068164642: [(96.8, -343.9, 11.5, "W")],  # care home vestibule
            1784474657: [(958.1, -1700.3, 14.2, "S")],  # Kegelstüble
            3380921156: [(-1050.7, -1327.5, 18.0, "S")],  # Bärenweiler west house
        }
        bearings = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}
        models = BUILDINGS | REPLACEMENTS
        self.assertTrue(thresholds.keys() <= models.keys())
        for seed, make in models.items():
            with self.subTest(building=make.__name__):
                # Distinguish the horizontal stone thresholds from vertical
                # window sills and the small square parasol feet.
                found = [
                    p
                    for p, _, tint, *_ in make().faces
                    if np.array_equal(tint, list(bytes.fromhex(STONE)))
                    and np.ptp(p[:, 2]) < 0.001
                    and np.linalg.norm(p[1] - p[0]) > 1
                ]
                expected = thresholds.get(seed, [])
                self.assertEqual(len(found), len(expected))
                for x, y, z, direction in expected:
                    edge = min(
                        found, key=lambda p: np.linalg.norm(p.mean(0) - [x, y, z])
                    )
                    np.testing.assert_allclose(edge.mean(0), [x, y, z], atol=0.28)
                    outward = edge[0, :2] - edge[3, :2]
                    self.assertGreater(
                        outward @ bearings[direction] / np.linalg.norm(outward), 0.89
                    )

    def test_dolomiti_timber_only_on_square_front(self):
        # The long beams sit on the nine-metre gable by the tree.
        # The opposite one meets two flat roofs.
        front = LineString([(35, 149.8), (26.52, 146.04)]).buffer(0.15)
        beams = [
            p
            for p, *_ in BUILDINGS[3256114184]().faces
            if 0.05 < np.ptp(p[:, 2]) < 0.18
            and p[:, 2].min() > 10.7
            and np.linalg.norm(p[1, :2] - p[0, :2]) > 3
        ]
        self.assertGreaterEqual(len(beams), 3)
        for beam in beams:
            self.assertTrue(front.covers(MultiPoint(beam[:, :2])))

    def test_bakery_seating_leaves_the_west_opening_clear(self):
        approach = LineString([(88.93, 69.01), (92.07, 69.30)])
        fittings = obstructions(BUILDINGS[2392015415](), 6.91, 8.98)
        self.assertGreater(fittings.distance(approach), 0.50)

    def test_bakery_white_door_and_west_tables(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # Yellow canopy, exposed table end, pale single door and
                # bakery window on the long west face.
                red, green, blue = sample(level, 2243.49, 1264.61)
                self.assertGreater(red - blue, 60)
                self.assertGreater(green, 196)
                red, _, blue = sample(level, 2238.74, 1269.45)
                self.assertGreater(red - blue, 70)
                self.assertGreater(min(sample(level, 2255.69, 1270.78)), 163)
                self.assertLess(sample(level, 2250.42, 1266.22)[0], 157)

    def test_heimat_railing_on_low_link(self):
        edge = LineString([(-1039.85, -1321.49), (-1031.92, -1318.02)]).buffer(0.15)
        rails = [
            p
            for p, *_ in BUILDINGS[3380921156]().faces
            if 21.60 < p[:, 2].min()
            and p[:, 2].max() < 21.90
            and np.ptp(p[:, 0]) > 7.5
            and edge.covers(MultiPoint(p[:, :2]))
        ]
        self.assertTrue(rails)

    def test_ochsen_bracket_is_perpendicular_to_the_west_gable(self):
        # The small gilt figure hangs from the bracket left of the hotel
        # entrance. A round plaque on the middle wall would face the camera.
        gold = np.vstack(
            [
                p
                for p, _, tint, *_ in ochsen().faces
                if np.array_equal(tint, list(bytes.fromhex(BRASS)))
                and p[:, 2].min() > 10
            ]
        )
        along = np.array([0.994, 0.107])
        across = np.array([0.107, -0.994])
        xy = gold[:, :2] - [88.38, 88.03]
        self.assertAlmostEqual((xy @ along).mean(), 6.1, delta=0.24)
        self.assertLess(np.ptp(xy @ along), 0.15)
        self.assertGreater(np.ptp(xy @ across), 0.68)
        self.assertLess((xy @ across).max(), 1.4)

    def test_ochsen_twin_attics_and_centre_roof_lights(self):
        # Three windows and one upper light under the large gable.
        # The smaller gable has a pair. The central plaster stays plain.
        for level in (3, 5, "inspection"):
            for x, y in (
                (2231.05, 1209.44),
                (2237.39, 1203.55),
                (2303.27, 1181.31),
                (2267.81, 1207.78),
            ):
                with self.subTest(level=level, plaster=x):
                    self.assertGreater(sample(level, x, y)[0], 193)
            for x, y in (
                (2225.39, 1211.18),
                (2235.24, 1207.58),
                (2246.86, 1203.41),
                (2237.16, 1200.49),
                (2297.51, 1183.36),
                (2308.86, 1179.14),
            ):
                with self.subTest(level=level, pane=x):
                    self.assertLess(sample(level, x, y)[0], 173)
            for x, y in ((2257.64, 1191.7), (2270.81, 1186.8)):
                with self.subTest(level=level, roof_light=x):
                    red, _, blue = sample(level, x, y)
                    self.assertGreater(blue - red, 24)

    def test_schlossgarten_parasols_span_about_three_metres(self):
        # Follow the horizontal diameter of each warm canopy over the lawn.
        # The octagons are viewed slightly off axis. Allow one base sample
        # at either edge for the dark valance, compression and foliage.
        for level, density, side in (
            (3, 2, 512),
            (5, 8, 512),
            ("inspection", 16, 1024),
        ):
            for x, y in ((2075.97, 1128.94), (2099.89, 1120.2)):
                with self.subTest(level=level, parasol=x):
                    col, u = divmod(int(x * density), side)
                    row, v = divmod(int(y * density), side)
                    half = 7 * density
                    strip = tile(level, col, row)[v, u - half : u + half]
                    red, green, blue = strip.astype(int).T
                    cloth = np.flatnonzero(
                        (red > 196) & (green > 160) & (blue > 95) & (red > green + 7)
                    )
                    self.assertGreater(len(cloth), 7 * density)
                    metres = (np.ptp(cloth) + 1) / (density * 3.8)
                    self.assertAlmostEqual(metres, 3.0, delta=0.36)

    def test_park_glazing_and_unmarked_town_facades(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # The fan of green copper over the round corner.
                for x, y in ((1372.53, 709.51), (1372.79, 706.49)):
                    red, green, _ = sample(level, x, y)
                    self.assertGreater(green - red, 20)
                # Plain plaster replacing the lime, scales, blossom, cup
                # and cleaver. Check the actual shipped artwork.
                for x, y in (
                    (1880.71, 1187.09),
                    (1121.24, 610.02),
                    (1026.65, 526.79),
                    (1843.01, 1366.61),
                ):
                    red, green, _ = sample(level, x, y)
                    self.assertGreater(min(red, green), 184, (x, y))
                red, green, _ = sample(level, 2840.52, 1231.47)
                self.assertLess(abs(red - green), 21)
                self.assertTrue(130 < green < 189)
                # The small tiled roof at Sontag and the glass beneath.
                red, _, blue = sample(level, 2840.78, 1236.39)
                self.assertGreater(red - blue, 60)
                red, _, blue = sample(level, 2839.22, 1242.02)
                self.assertGreater(blue - red, 12)
                # Plain render from the shop surround to the drainpipe.
                red, green, _ = sample(level, 2855.0, 1238.48)
                self.assertGreater(red, 143)
                self.assertLess(abs(red - green), 12)
                # The windows at Zappa, Swagat and La Dolce Vita.
                for x, y in ((2139.74, 1252.72), (1748.92, 1080.11), (2172, 1325.35)):
                    red, _, blue = sample(level, x, y)
                    self.assertLess(red, 163, (x, y))
                    self.assertGreater(blue, red, (x, y))
                # Both red window boxes remain at Herrenstraße 7.
                for x, y in ((1834.71, 1374.36), (1848.27, 1368.56)):
                    red, green, _ = sample(level, x, y)
                    self.assertLess(green, 146)
                    self.assertGreater(red - green, 10)

    def test_dolomiti_rear_link_has_no_counter_or_entrance(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # White infill where the cone was, a small window instead
                # of the striped awning and a light wall at the former door.
                for x, y in (
                    (1943.65, 1176.82),
                    (1944.03, 1170.98),
                    (1950.51, 1166.42),
                ):
                    self.assertGreater(min(sample(level, x, y)), 202)
                self.assertLess(sample(level, 1918.35, 1189.25)[0], 136)
                self.assertGreater(sample(level, 1941.01, 1200.23)[0], 163)
                for x, y in ((1933.19, 1189.60), (1938.24, 1186.04)):
                    red, _, blue = sample(level, x, y)
                    self.assertGreater(blue - red, 5)

    def test_schlossmetzgerei_and_lieblings_cafe_keep_both_roof_levels(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # The lower service roof exposes the red gable above two
                # blue vents. The long ridge in LoD2 hides all three.
                for x, y in ((773.81, 382.78), (761.29, 374.94)):
                    red, _, blue = sample(level, x, y)
                    self.assertGreater(blue - red, 12)
                for x, y in ((783.47, 350.95), (790.68, 352.72)):
                    red, green, blue = sample(level, x, y)
                    self.assertGreater(red - green, 55)
                    self.assertLess(abs(green - blue), 18)

                # The low slope and raised flat roof now differ in tone.
                flat = sample(level, 2941.41, 2077.52)
                slope = sample(level, 2960.74, 2113.69)
                self.assertGreater(slope[0] - flat[0], 24)
                # The wings of the care home partly screen both the west
                # entrance and the garden tables. Inspect the remaining gap.
                red, _, blue = sample(level, 2931.05, 2125.5)
                self.assertGreater(blue - red, 7)
                # The near end of the left planter used to show pavement.
                self.assertLess(max(sample(level, 2928.50, 2130.75)), 110)
                for x, y in ((3012.07, 2105.88), (3006.21, 2098.17)):
                    red, green, _ = sample(level, x, y)
                    self.assertGreater(min(red, green), 200)

    def test_station_terrace_and_entrance_across_regional_layers(self):
        for zoom in (3, 4, 5, 6):
            with self.subTest(zoom=zoom):
                # Three pale sunshades and two distinct entrances below the clock.
                for x, y in ((1141, -84), (1168, -91), (1189, -96)):
                    red, green, _ = station_sample(zoom, x, y)
                    self.assertGreater(min(red, green), 194)
                plaster = station_sample(zoom, 1094, -47)[0]
                self.assertGreater(plaster, 177)
                for x, y in ((1090, -45), (1098, -47)):
                    self.assertGreater(plaster - station_sample(zoom, x, y)[0], 58)

    def test_station_tables_fit_the_garden_and_clear_the_reunion(self):
        garden = next(
            Polygon(points)
            for tags, points, _ in CENTRE
            if tags.get("amenity") == "biergarten"
            and Polygon(points).contains(Point(78, 711))
        )
        m = terrace()
        plan = MultiPoint(np.vstack([p[:, :2] for p, *_ in m.faces])).convex_hull
        self.assertTrue(garden.covers(plan))
        key = "endlich-da"
        people = MultiPoint([point for _, point in feet(key)])
        self.assertGreater(people.distance(obstructions(m, 9.3, 11.6)), 2)
        self.assertGreater(people.distance(obstructions(entrance(), 9.1, 11.6)), 11)

        # A clear path in plan can still project a sunshade onto a traveller.
        # Include every pose of both waiting groups and the family bounds.
        projected = silhouette(m)
        family = Polygon.from_bounds(*VIEWS[key]["bounds"])
        self.assertGreater(projected.distance(family), 3)
        for role in CELLS[key]:
            pixels = MultiPoint(np.column_stack(solid(key, role)))
            self.assertGreater(projected.distance(pixels), 3, role)

    def test_swagat_tables_leave_room_for_the_produce_stall(self):
        m = swagat()
        key = "apfel-im-hut"
        market = MultiPoint([point for _, point in feet(key)])
        self.assertGreater(market.distance(obstructions(m, 7.7, 9.5)), 0.8)
        # A chair and a parasol used to merge with the stall. Keep the
        # canopies away from the crates and every pose of the vendor.
        self.assertGreater(market.distance(obstructions(m, 7.7, 10.8)), 0.6)
        produce = MultiPoint(np.column_stack(solid(key, "gemuese")))
        self.assertGreater(silhouette(m).distance(produce), 3)

    def test_walkers_keep_room_on_the_two_closest_pavements(self):
        book = json.loads((ROOT / "src/data/walks.json").read_text())
        poses = read_poses(ROOT / "public/map/walkers.bin")
        for key, model, gap in (
            ("herrenstrasse-east", ochsen(), 2.68),
            ("schlossstrasse-north", sontags(), 1.50),
        ):
            with self.subTest(walk=key):
                route = next(r for r in book["routes"] if r["id"] == key)
                start = route["offset"]
                path = (
                    poses[start : start + route["length"], :2] / book["positionScale"]
                )
                walk = LineString([world(p) for p in path])
                heights = [elevation(*p) for p in path]
                fittings = obstructions(model, min(heights), max(heights) + 2.1)
                # The published path is quantised, then unprojected using
                # the regional ground grid. Compare with the original survey.
                self.assertAlmostEqual(walk.distance(fittings), gap, delta=0.35)

    def test_village_details_in_the_regional_pyramid(self):
        for zoom in (2, 3):
            with self.subTest(zoom=zoom):
                # Upper windows on the pizzeria replace a red emblem.
                # The skittle alley has a tiled shelter over seating.
                red, _, blue = patch(zoom, 7833.38, 3899.89).mean((0, 1))
                self.assertLess(red, 173)
                self.assertLess(red - blue, 69)
                red, _, blue = patch(zoom, 8043, 4142).mean((0, 1))
                self.assertGreater(red - blue, 69)
                # The veranda at Oberriedgarten and the strip of dormer
                # windows on the west house at Bärenweiler.
                red, _, blue = patch(zoom, -4917.17, 4739.46).mean((0, 1))
                self.assertGreater(blue - red, 12)
                red, _, blue = patch(zoom, 567.24, 5305.88).mean((0, 1))
                self.assertLess(red - blue, 70)
                # Glazing and two timber table tops in front of the link.
                red, _, blue = patch(zoom, 594.48, 5305.44).mean((0, 1))
                self.assertGreater(blue - red, 3)
                for x, y in ((601.76, 5311.17), (611.35, 5304.46)):
                    red, _, blue = patch(zoom, x, y).mean((0, 1))
                    self.assertGreater(red - blue, 53)
                # No invented pair of sunshades outside the low link.
                for x, y in ((603.82, 5307.92), (616.46, 5299.09)):
                    red, _, _ = patch(zoom, x, y).mean((0, 1))
                    self.assertLess(red, 222)

    def test_close_regional_geometry_preserves_the_roof_slopes(self):
        # The close renderer replaces the regional WebP with triangles.
        # Probe the veranda, the high pizzeria eave, the skittle alley
        # shelter and the two different dormer runs at Bärenweiler.
        for x, y, height in (
            (-4917.97, 4742.07, 27.71),
            (-4918.23, 4736.25, 28.13),
            (7812.89, 3896.13, 19.12),
            (7843.21, 3894.82, 19.12),
            (8039.44, 4148.28, 17.72),
            (8043.81, 4143.01, 18.21),
            # Both tables should be 78 cm above the Bärenweiler deck.
            (601.76, 5311.17, 18.71),
            (611.35, 5304.46, 18.71),
            (608.94, 5311.35, 17.93),
            (535.42, 5319.97, 27.60),
            (557.41, 5304.55, 27.60),
            (577.04, 5290.79, 27.60),
            (659.71, 5271.13, 27.51),
            (695.65, 5245.85, 27.51),
            (731.58, 5220.57, 27.51),
        ):
            with self.subTest(x=x):
                samples = foreground(x, y, np.array([-0.45, 0, 0.45]))
                np.testing.assert_allclose(samples, height, atol=0.11)

    def test_pizza_driver_starts_on_a_clear_apron(self):
        book = json.loads((ROOT / "src/data/venues/pizza-express.json").read_text())
        route = next(r for r in book["routes"] if r["id"] == "pizza-express-driver")
        poses = read_poses(ROOT / "public/map/pizza-express/actors.bin")
        start = route["offset"]
        path = poses[start : start + route["length"], :2] / book["positionScale"]
        u, v = path.T
        loading = path[(7800 < u) & (u < 7860) & (3880 < v) & (v < 3940)]
        ground = np.array(
            [[*world(p), elevation(*p)] for p in np.unique(loading, axis=0)]
        )
        self.assertGreater(np.ptp(ground[:, 0]), 3)
        # The runner starts less than one metre from the wall. A low awning,
        # a planter on the wrong side or a second set of tables can block him.
        low = ground[:, 2].min()
        high = ground[:, 2].max() + 2.1
        m = salvatore()
        clearance = MultiPoint(ground[:, :2]).distance(obstructions(m, low, high))
        self.assertGreater(clearance, 0.45)

        # The animated handover point is on the apron. It cannot establish
        # a door position. Check its location relative to the surveyed wall.
        wall_line = LineString([(936.6, -1576.34), (947.53, -1580.53)])
        pickup = Point(world(path[0]))
        self.assertAlmostEqual(wall_line.distance(pickup), 0.95, delta=0.17)
        self.assertAlmostEqual(wall_line.project(pickup), 7.21, delta=0.18)

    def test_burgermoos_veranda_keeps_a_walkable_central_aisle(self):
        m = burgermoos()
        # Leave space for a person between the covered and open tables.
        aisle = LineString(
            [(8.53, y) @ m.axes[:2, :2] + m.origin[:2] for y in (-3.7, -0.9)]
        )
        floor = 24.727
        self.assertGreater(
            aisle.distance(obstructions(m, floor + 0.1, floor + 2.1)), 0.57
        )
