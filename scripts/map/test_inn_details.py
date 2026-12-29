"""Published restaurant artwork, furniture scale and unobstructed approaches."""

import json
import unittest

import numpy as np
from dressing_checks import CENTRE, feet
from inn_courtyards import swagat
from inn_fronts import BRASS, wall
from inn_ochsen import ochsen
from inn_park import sontags
from inn_station import terrace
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

    def test_ochsen_twin_attics_and_centre_roof_lights(self):
        # Two separate gables with a pair of windows each. The old single
        # hip had a continuous tiled surface across both upper rooms.
        for level in (3, 5, "inspection"):
            for x, y in ((2236.06, 1204.16), (2303.07, 1179.25)):
                with self.subTest(level=level, gable=x):
                    plaster = sample(level, x, y)[0]
                    self.assertGreater(plaster, 198)
                    for side in (-1, 1):
                        pane = sample(
                            level, x + 0.99 + side * 4.16, y + 0.84 - side * 1.55
                        )
                        self.assertGreater(plaster - pane[0], 65)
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

    def test_park_glazing_and_cafe_signs_survive_town_resampling(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # The fan of green copper over the round corner.
                for x, y in ((1372.53, 709.51), (1372.79, 706.49)):
                    red, green, _ = sample(level, x, y)
                    self.assertGreater(green - red, 20)
                # Green lime tree at Linde, golden scales at the Waaghaus.
                red, green, blue = sample(level, 1880.71, 1187.09)
                self.assertGreater(green - red, 12)
                self.assertGreater(green - blue, 42)
                red, _, blue = sample(level, 1121.24, 610.02)
                self.assertGreater(red - blue, 66)
                # Both red window boxes flank the cup on Herrenstraße 7.
                for x, y in ((1834.71, 1374.36), (1848.27, 1368.56)):
                    red, green, _ = sample(level, x, y)
                    self.assertLess(green, 146)
                    self.assertGreater(red - green, 10)

    def test_dolomiti_awning_covers_the_counter_and_stays_off_the_flat_roof(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # The western service window keeps alternating pink and
                # ivory cloth. The grey link to the next house stays clear.
                for x, y in ((1918.35, 1189.25), (1920.70, 1190.55)):
                    pink = sample(level, x, y)
                    ivory = sample(level, x + 1.18, y + 0.65)
                    self.assertGreater(pink[0] - pink[1], 40)
                    self.assertGreater(ivory[1] - pink[1], 35)
                for x, y in ((1933.19, 1189.60), (1938.24, 1186.04)):
                    red, _, blue = sample(level, x, y)
                    self.assertGreater(blue - red, 5)
                self.assertLess(sample(level, 1941.01, 1200.23)[0], 150)

    def test_schlossmetzgerei_and_lieblings_cafe_keep_both_roof_levels(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                # The lower service roof exposes the red gable above two
                # blue vents. The long ridge in LoD2 hides all three.
                for x, y in ((773.81, 382.78), (761.29, 374.94)):
                    red, _, blue = sample(level, x, y)
                    self.assertGreater(blue - red, 12)
                red, green, blue = sample(level, 783.47, 350.95)
                self.assertGreater(red - green, 55)
                self.assertLess(abs(green - blue), 18)

                # The low slope and raised flat roof now differ in tone.
                flat = sample(level, 2941.41, 2077.52)
                slope = sample(level, 2960.74, 2113.69)
                self.assertGreater(slope[0] - flat[0], 24)
                # The wings of the care home partly screen both the west
                # entrance and the garden tables. Inspect the remaining gap.
                red, green, _ = sample(level, 2931.05, 2125.5)
                self.assertGreater(green - red, 10)
                # The near end of the left planter used to show pavement.
                self.assertLess(max(sample(level, 2928.50, 2130.75)), 110)
                for x, y in ((3012.07, 2105.88), (3006.21, 2098.17)):
                    red, green, _ = sample(level, x, y)
                    self.assertGreater(min(red, green), 200)

    def test_station_terrace_and_entrance_across_regional_layers(self):
        for zoom in (3, 4, 5, 6):
            with self.subTest(zoom=zoom):
                # Three pale sunshades and a green shutter beside the clock.
                for x, y in ((1141, -84), (1168, -91), (1189, -96)):
                    red, green, _ = station_sample(zoom, x, y)
                    self.assertGreater(min(red, green), 194)
                red, green, _ = station_sample(zoom, 1084, -55)
                self.assertGreater(green - red, 10)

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
            ("herrenstrasse-east", ochsen(), 2.37),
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
                # Pizza on the eastern hall, a contrasting dark field behind
                # the pins at the separate skittle alley.
                red, _, blue = patch(zoom, 7832.53, 3901.0).mean((0, 1))
                self.assertGreater(red - blue, 65)
                alley = patch(zoom, 8037.84, 4142.75)
                self.assertLess(alley[..., 0].min(), 120)
                self.assertGreater(alley[..., 0].max(), 205)
                # Blue-tinted veranda at Oberriedgarten and two cream parasols
                # between the steep roofs at Bärenweiler.
                red, _, blue = patch(zoom, -4917.17, 4739.46).mean((0, 1))
                self.assertGreater(blue - red, 12)
                for x, y in ((603.82, 5307.92), (616.46, 5299.09)):
                    red, green, _ = patch(zoom, x, y).mean((0, 1))
                    self.assertGreater(red, 219)
                    self.assertGreater(green, 199)

    def test_close_regional_geometry_preserves_the_roof_slopes(self):
        # The close renderer replaces the regional WebP with triangles.
        # Probe both edges of the veranda, the canvas over the takeaway
        # windows and the first, middle and last dormer at Bärenweiler.
        for x, y, height in (
            (-4917.97, 4742.07, 27.71),
            (-4918.23, 4736.25, 28.13),
            (7809.22, 3906.32, 15.79),
            (7845.04, 3904.77, 15.79),
            (659.71, 5271.13, 27.51),
            (695.65, 5245.85, 27.51),
            (731.58, 5220.57, 27.51),
        ):
            with self.subTest(x=x):
                samples = foreground(x, y, np.array([-0.45, 0, 0.45]))
                np.testing.assert_allclose(samples, height, atol=0.11)

    def test_pizza_driver_can_reach_the_door_under_the_canopies(self):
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

        # A clear path alone would also pass if the door moved sideways.
        # Compare its paired pulls with the first published pose at the hall.
        handles = [
            points.mean(axis=0)
            for points, _, tint, *_ in m.faces
            if np.array_equal(tint, list(bytes.fromhex(BRASS)))
            and low < points[:, 2].min() < high
        ]
        self.assertEqual(len(handles), 2)
        x, y, z = np.mean(handles, axis=0)
        self.assertLess(np.linalg.norm(world(path[0]) - (x, y)), 0.95)
        self.assertAlmostEqual(z - elevation(*path[0]), 1.1, delta=0.15)

    def test_burgermoos_veranda_keeps_a_walkable_central_aisle(self):
        m = burgermoos()
        # A person must be able to get from the step to the two door leaves
        # without walking through a table or a roof upright.
        aisle = LineString(
            [(8.53, y) @ m.axes[:2, :2] + m.origin[:2] for y in (-3.7, -0.9)]
        )
        floor = 24.727
        self.assertGreater(
            aisle.distance(obstructions(m, floor + 0.1, floor + 2.1)), 0.57
        )
