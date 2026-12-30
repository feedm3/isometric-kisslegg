"""Ground and foreground witnesses at the southern industrial estate."""

import gzip
import json
import math
import unittest

import ground_surfaces
import numpy as np
import site_surfaces
import vehicle_yard
import zaisenhofen_ground
import zaisenhofen_yards
from landscape import model_points
from pose_stream import read_poses
from raster import project
from region_scene import SpatialIndex
from roads import surfaces
from shapely import (
    LineString,
    MultiLineString,
    MultiPoint,
    Point,
    Polygon,
    box,
    union_all,
)
from shapely.affinity import rotate, translate
from shopping import BAY_PITCH, SITES
from sources import ROOT
from test_realschule import patch
from venue_survey import foreground, pixel, world
from works_east import stock


class Ground(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        area = box(590, -2100, 1220, -1540)
        shapes = []
        beds = []
        marks = []
        for records, tree in (ground_surfaces.surfaces(), site_surfaces.surfaces()):
            for i in tree.query(area):
                kind, rings = records[i]
                p = Polygon(rings[0], rings[1:])
                if not p.is_valid:
                    raise ValueError(f"Invalid {kind} at {p.bounds}")
                if kind in {
                    "hardstanding",
                    "works-asphalt",
                    "light-paving",
                    "loading-yard",
                    "recycling-yard",
                }:
                    shapes.append(p)
                elif kind in {"yard-verge", "bay-divider"}:
                    beds.append(p)
                elif kind == "loading-mark":
                    marks.append(p)
        cls.yard = union_all(shapes).difference(union_all(beds))
        cls.marks = union_all(marks)

    def test_equipment_stands_on_the_yard_even_across_the_survey_cut(self):
        def flat(x, _y):
            return np.zeros_like(x)

        objects = zaisenhofen_yards.models(
            ((565, 5290), (567, 5290)), flat, SpatialIndex()
        )
        footprints = [
            MultiPoint(model_points(obj)[:, :2]).convex_hull for obj in objects
        ]
        car = box(-2.2, -0.96, 2.2, 0.96)
        footprints.extend(
            translate(rotate(car, angle), *xy)
            for xy, angle, *_ in vehicle_yard.places()
        )
        footprints.extend(
            translate(rotate(car, angle, use_radians=True), x, y)
            for x, y, _, angle, *_ in stock()
        )
        gaps = [p for p in footprints if not self.yard.covers(p)]
        self.assertEqual(len(gaps), 0, [p.bounds for p in gaps[:3]])
        self.assertTrue(self.yard.covers(self.marks))
        self.assertTrue(self.marks.disjoint(union_all(footprints)))

    def test_short_bay_ends_follow_the_survey_and_leave_the_apron_clear(self):
        # Centres of high-contrast paint patches in the 20 cm RGB flight.
        # A uniform pitch gradually moves the last T into the next space.
        for x, y in (
            (1041.67, -1841.72),
            (1051.24, -1897.88),
            (1085.00, -1895.50),
            (1086.70, -1915.20),
            (1090.52, -1930.21),
            (1112.97, -1961.80),
            (1123.80, -1960.97),
            (1140.08, -1959.59),
            (1146.90, -1959.06),
            (1155.46, -1958.36),
            (1164.03, -1957.57),
        ):
            self.assertLess(self.marks.distance(Point(x, y)), 0.1, (x, y))
            self.assertGreater(self.marks.distance(Point(x, y + 2.5)), 1.5)
        # Clear crossing between the southern runs. Beyond the three
        # shaded ends there is no further paint at the respective spacing.
        self.assertTrue(self.marks.disjoint(box(1141, -1961, 1146, -1957)))
        for xy in ((1087.3, -1894.7), (1089.4, -1915.0), (1093.2, -1930.1)):
            self.assertGreater(self.marks.distance(Point(xy)), 1.3, xy)

    def test_internal_service_routes_still_have_a_surface(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            routes = {
                t["osm_id"]: (t, r[0])
                for t, r in json.load(source)
                if t.get("highway") == "service"
            }
        for way in zaisenhofen_ground.AISLES:
            tags, line = routes[way]
            if way == 32628421:
                # The OSM axis passes through the tree beside the pumps.
                # DOP20 shows the clear drive on the east side of its island.
                self.assertTrue(self.yard.disjoint(Point(772.7, -1736.6).buffer(1)))
                line = [
                    line[0],
                    [779.7, -1748],
                    [780.4, -1737],
                    [779, -1731],
                    *line[1:],
                ]
            kerbs = [
                Polygon(ring) for kind, ring in surfaces(tags, line) if kind == "curb"
            ]
            self.assertTrue(kerbs, way)
            for strip in kerbs:
                self.assertTrue(self.yard.covers(strip), way)
        # Pump lanes and their approaches form a single unkerbed apron.
        # Look up the roads independently of the list of suppressed kerbs.
        apron = box(738, -1734, 773, -1712)
        crossing = {
            way
            for way, (_, line) in routes.items()
            if apron.intersects(LineString(line))
        }
        self.assertGreaterEqual(len(crossing), 6)
        self.assertFalse(crossing - zaisenhofen_ground.AISLES)

    def test_planted_rows_clear_the_markings_and_the_two_shopping_trips(self):
        # Tree trunks on opposite sides of the through aisle in DOP20.
        for xy in [(742, -1588), (736.5, -1630.5), (757.5, -1610.5), (754.5, -1632.5)]:
            self.assertTrue(self.yard.disjoint(Point(xy).buffer(0.35)), xy)

        site = SITES["aldi"]
        for x, y, slots in site["rows"]:
            # Include the 12 cm wide line beyond the end of the final bay.
            end = y + (len(slots) - 0.5) * BAY_PITCH
            row = box(x - 2.45, y - BAY_PITCH / 2, x + 2.45, end + 0.12)
            bays = rotate(row, site["angle"], origin=(0, 0))
            self.assertTrue(self.yard.covers(translate(bays, *site["origin"])), x)

        # Sweep the delivered poses, including between frames. The errand
        # starts away from the car park, so clip to the planted part of it.
        lot = box(721, -1643, 770, -1580)
        for folder in ("shopping-aldi", "venues/besorgung-aldi"):
            manifest = json.loads((ROOT / f"src/data/{folder}.json").read_text())
            poses = read_poses(
                ROOT / "public/map" / folder.split("/")[-1] / "actors.bin"
            )
            for route in manifest["routes"]:
                start = route["offset"]
                frames = poses[start : start + route["length"]]
                path = [world(uv / manifest["positionScale"]) for uv in frames[:, :2]]
                walking = route["id"].endswith(("-driver", "-shopper"))
                if walking:
                    # The final frame is transparent. The return to the
                    # home anchor while inside the car is not a walk.
                    # Include both ends of each interpolation that has a
                    # visible half, including the loop boundary.
                    visible = frames[:, 2] != frames[-1, 2]
                    moving = visible | np.roll(visible, -1)
                    edges = np.flatnonzero(np.diff(np.r_[False, moving, False]))
                    path.append(path[0])
                    swept = MultiLineString(
                        [path[a : b + 1] for a, b in edges.reshape(-1, 2)]
                    )
                else:
                    swept = Point(path[0]) if len(path) == 1 else LineString(path)
                inside = swept.intersection(lot)
                radius = 0.35 if walking else math.hypot(2.2, 0.92)
                self.assertFalse(inside.is_empty, route["id"])
                self.assertTrue(self.yard.covers(inside.buffer(radius)), route["id"])

    def test_unmarked_drives_and_planted_strips_remain_distinct(self):
        # From the haulage office down to the stand, the open skip yard,
        # and the western car stock. None of these has a painted grid.
        for rect in (
            (981, -2065, 987, -1980),
            (931, -2040, 966, -2009),
            (722, -1895, 740, -1874),
        ):
            lot = box(*rect)
            self.assertTrue(self.yard.covers(lot), rect)
            records, tree = site_surfaces.surfaces()
            for i in tree.query(lot):
                kind, rings = records[i]
                if kind in {"yard-joint", "bay-stripe", "loading-mark"}:
                    self.assertTrue(Polygon(rings[0], rings[1:]).disjoint(lot), rect)
        for xy in [(1042, -1915), (1125, -2036), (826, -1878), (979.5, -1983)]:
            self.assertTrue(self.yard.disjoint(Point(xy).buffer(0.7)), xy)

    def test_landing_mark_is_on_the_ground_and_does_not_hide_things(self):
        centre = pixel((843.2, -1998.6))
        self.assertLess(foreground(*centre, np.arange(-8, 9)).max(), -1000)
        # White paint on the two long arms, bare pad between them.
        for zoom in (2, 3):
            for x, y in ((841.2, -1998.4), (845.2, -1998.8)):
                gap = patch(zoom, *pixel((x, y)))
                for sign in (-1, 1):
                    arm = patch(zoom, *pixel((x + 0.14 * sign, y + 1.3 * sign)))
                    self.assertGreater(arm.mean() - gap.mean(), 10, (zoom, x, sign))

    def test_white_vans_clear_the_three_covered_parts_of_the_yard(self):
        def flat(x, _y):
            return np.zeros_like(x)

        model = zaisenhofen_yards.shelters(flat, SpatialIndex())
        # Use the actual panels here. A single convex hull would fill in
        # the notch where the three vans stand.
        covers = union_all(
            [
                MultiPoint(xyz[tri, :2]).convex_hull
                for xyz, indices, _ in model[1].faces
                for tri in indices
                if np.ptp(xyz[tri, 2]) < 2
            ]
        )
        for centre in [(891, -2033), (886, -2047), (892, -2057)]:
            self.assertTrue(covers.covers(Point(centre).buffer(1)))
        for vehicle in zaisenhofen_yards.models([(565, 5290)], flat, SpatialIndex()):
            hull = MultiPoint(model_points(vehicle)[:, :2]).convex_hull
            self.assertGreater(hull.distance(covers), 0.9)
        self.assertTrue(covers.disjoint(box(889, -2051, 900, -2044)))

    def test_published_yard_keeps_the_open_apron_and_steps_down_south(self):
        # The east end of this parking surface has a standard LoD2
        # extrusion. Only the hedge edge rises in nDOM1. DOP20 has no roof.
        for xy in ((916.8, -2057.8), (917, -2055)):
            self.assertLess(foreground(*pixel(xy), np.arange(-3, 4)).max(), -1000)
        # DGM1 + nDOM1 in metres above 640, at the centres of the covers.
        for xy, z in [
            ((891, -2033), 20.65),
            ((886, -2047), 18.9),
            ((892, -2057), 18.45),
        ]:
            depth = foreground(*project(*xy, z), np.arange(-1, 2))
            self.assertAlmostEqual(float(np.median(depth)), z, delta=0.25)
