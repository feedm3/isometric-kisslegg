"""Fit the works to existing traffic, terrain and the published map."""

import gzip
import json
import unittest

import numpy as np
from industry_dairy import dairy
from industry_details import BUILDINGS
from industry_motor import dealership, forecourt
from industry_retail import electrical
from industry_timber import office
from PIL import Image
from raster import project
from roads import surfaces
from shapely import MultiPoint, Point, Polygon, union_all
from sources import ROOT
from test_fire_drill import sample, tile
from test_realschule import patch
from vehicle_yard import panels
from venue_survey import foreground


def regional_sample(zoom, x, y):
    """Railway and town-edge views take priority over both town art and geometry."""
    span = 128 if zoom == 4 else 64
    col, u = divmod(x, span)
    row, v = divmod(y, span)
    rgb = tile(f"inspection-region/{zoom}", col, row)
    density = len(rgb) // span
    i, j = u * density, v * density
    return rgb[j - 2 : j + 3, i - 2 : i + 3].mean((0, 1))


def floor_panels(model, plane=0, *, west=False, grade=0):
    """Centres of door-sized panels touching a given wall at ground level."""
    along, across = (1, 0) if west else (0, 1)
    centres = []
    for points, *_ in model.faces:
        local = (points - model.origin) @ model.axes.T
        low, high = local.min(axis=0), local.max(axis=0)
        size = high - low
        # Ignore the cladding itself, narrow trim, raised windows and
        # freestanding yard objects. Include both door leaves and frames.
        if (
            size[across] < 0.01
            and abs(low[across] - plane) < 0.6
            and low[2] < grade + 0.32
            and high[2] > grade + 2
            and 0.9 < size[along] < 7.5
            and size[2] < 6.7
        ):
            centres.append((high[along] + low[along]) / 2)
    return np.array(centres)


class Works(unittest.TestCase):
    def test_delivery_bays_align_with_all_six_service_nodes(self):
        # OSM 13718286471–473 in survey metres. The eastern opening is
        # recessed on a separate line of the south wall.
        m = dairy()
        for x, y in ((962.234, -920.061), (907.834, -937.729), (900.948, -939.576)):
            u, v = (np.array([x, y]) - m.origin[:2]) @ m.axes[:2, :2].T
            self.assertLess(np.min(abs(floor_panels(m, v) - u)), 0.25)
        # OSM 13718286468–470 are on the *opposite* elevation. Measure
        # where each dock roof meets the rear wall, not its outer edge.
        edges = []
        for _, rings in m.roofs:
            p = rings[0]
            if 17.8 < p[:, 2].mean() < 18.6 and len(p) == 4:
                edges.extend((p[:, :2] + np.roll(p[:, :2], 1, axis=0)) / 2)
        for xy in ((883.085, -891.441), (888.276, -890.047), (894.699, -888.328)):
            self.assertLess(np.min(np.linalg.norm(np.array(edges) - xy, axis=1)), 0.55)

    def test_access_matches_concrete_office_and_western_shopfront(self):
        # The 2018 Stengele photo and the centre of its 34.48 m wall.
        centre = floor_panels(office())
        self.assertGreaterEqual(len(centre), 2)
        self.assertLess(abs(centre.mean() - 34.48 / 2), 0.4)
        # Schneider's drive runs past the west wall. Only the northern
        # section beyond the service door has floor-height shop glazing.
        west = floor_panels(electrical(), -2, west=True)
        self.assertLess(np.min(abs(west - 37)), 1.0)
        self.assertLess(np.min(abs(west - 48)), 1.0)
        self.assertGreater(west.max(), 53)
        self.assertGreater(west.min(), 35)

    def test_southern_elevations_without_evidence_of_a_door_stay_closed(self):
        for build in BUILDINGS.values():
            if build not in (dairy, office):
                with self.subTest(building=build.__name__):
                    self.assertEqual(len(floor_panels(build())), 0)
        self.assertEqual(len(floor_panels(dealership(), west=True)), 0)

    def test_pumps_and_columns_clear_both_mapped_drives(self):
        features = json.loads(
            gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
        )
        drives = [
            Polygon(p)
            for tags, parts in features
            if str(tags.get("osm_id")) in ("365550083", "365550084")
            for colour, p in surfaces(tags, parts[0])
            if colour == "curb"
        ]
        self.assertEqual(len(drives), 2)
        # Inspect the geometry up to 3.8 m above the forecourt. Cars can
        # pass under the fascia. A solid survey box would close both lanes.
        obstacles = union_all(
            [
                MultiPoint(p[:, :2]).convex_hull
                for p, *_ in forecourt().faces
                if p[:, 2].min() < 16.08 + 3.8
            ]
        )
        for drive in drives:
            gap = drive.distance(obstacles)
            self.assertTrue(0.35 < gap < 1.1, gap)

    def test_new_roof_strips_do_not_paint_over_the_car_park_overlay(self):
        # vehicle_yard supplies eight of the fields as a separate layer.
        fields = [p for p, _ in panels()]
        installed = union_all([Polygon(p[:, :2]) for p in fields])
        extra = union_all(
            [
                Polygon(p[:, :2])
                for p, _, _, kind, *_ in dealership().faces
                if kind == 19
            ]
        )
        self.assertGreater(extra.distance(installed), 0.08)
        # The raised skylight can obscure panels in projection even
        # when the footprints don't overlap in the orthophoto.
        bank = union_all([Polygon(np.column_stack(project(*p.T))) for p in fields])
        light = union_all(
            [
                Polygon(np.column_stack(project(*p.T)))
                for p, *_ in dealership().faces
                if p[:, 2].max() > 24.3
            ]
        )
        self.assertGreater(light.distance(bank), 5)
        self.assertTrue(light.contains(Point(7238, 4635)))

    def test_four_missing_tank_tops_reach_the_measured_height(self):
        # nDOM1 gives about 34 m above datum, versus 19–22 m for the
        # neighbouring short vessels in the original LoD2 tile.
        for x, y in ((6685, 2402), (6675, 2394), (6665, 2387), (6654, 2379)):
            with self.subTest(x=x):
                lid = foreground(x, y, np.array([-0.5, 0, 0.5]))
                self.assertTrue(np.all((lid > 33.7) & (lid < 34.8)), lid)

    def test_fitted_arrays_and_lights_keep_their_roof_depth(self):
        # The NL annex is missing in LoD2. Its level is higher than the
        # original 19.07 m roof. Stengele has two banks of pale lights.
        for x, y, z in ((7670, 3591, 19.72), (7292, 3342, 23.844), (8581, 4525, 28.39)):
            with self.subTest(x=x):
                roof = foreground(x, y, np.array([-0.5, 0, 0.5]))
                np.testing.assert_allclose(roof, z, atol=0.02)
                for level in (2, 3):
                    red, _, blue = patch(level, x, y).mean((0, 1))
                    self.assertGreater(blue - red, 25)
        for level in (2, 3):
            glass = patch(level, 7292, 3342).mean()
            light = patch(level, 7293, 3354).mean()
            self.assertGreater(light - glass, 85)

    def test_town_and_regional_art_have_the_fitted_materials(self):
        # The gable facing the Wenzler courtyard is undecorated plaster.
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                for x, y in ((2331, 1251), (2324, 1253)):
                    self.assertGreater(sample(level, x, y).min(), 170)
        # Schneider's anthracite gable crosses the town inspection strip.
        self.assertLess(sample(3, 3121, 3019).max(), 95)
        for zoom in (4, 5, 6):
            self.assertLess(regional_sample(zoom, 3121, 3019).max(), 95)
        # A flat dormer at 10.6 m above the driveway in nDOM1. The
        # underlying sloping roof would give about 21.4 m above datum.
        roof = foreground(3088, 2959, np.array([-0.5, 0, 0.5]))
        np.testing.assert_allclose(roof, 22.65, atol=0.25)
        # Check the sloping strip below the dormer. Its dark finish
        # must continue along the eaves on either side of the recess.
        for x, y in ((3085.38, 2977.63), (3080.14, 2966.38), (3074.9, 2955.14)):
            self.assertLess(sample(3, x, y).mean(), 120)
        for level in (2, 3):
            # Former signs, a showroom mural, and invented shutters.
            for x, y in (
                (4847, 1401),  # Speidel
                (6616, 2605),  # dairy
                (7227, 4667),  # Stützenberger
                (7267, 4651),
                (8573, 4589),  # hall beside Friedrich-List-Straße 19
                (8605, 4588),
                (9024, 4505),  # office at 28
                (9024, 4524),
                (9047, 4516),  # adjoining eastern hall
                (8424, 4877),  # Cafésito
                (-8443, 3137),  # Krumbach
            ):
                with self.subTest(level=level, x=x):
                    self.assertGreater(patch(level, x, y).mean(), 192)
            red, _, blue = patch(level, 8371, 4862).mean((0, 1))
            self.assertGreater(red - blue, 75)  # red south slope at Cafésito

    def test_krumbach_loading_area_is_reachable_and_clear_of_fog(self):
        data = json.loads((ROOT / "src/data/footprint.json").read_text())
        camera = Polygon(data["camera"])
        west, north, east, south = data["cloudBounds"]
        with Image.open(ROOT / "public/map/clouds.webp") as clouds:
            alpha = clouds.getchannel("A")
        for x, y in ((-8511, 3101), (-8545, 3181), (-8215, 2831)):
            self.assertTrue(camera.contains(Point(x, y)))
            u = int((x - west) * alpha.width / (east - west))
            v = int((y - north) * alpha.height / (south - north))
            self.assertEqual(alpha.getpixel((u, v)), 0)
        # The six tank lids approach the L 330 traffic cut. Even the two
        # closest to the cut must still show through the margin of the fog.
        for x, y in (
            (-8151, 2781),
            (-8115, 2789),
            (-8079, 2796),
            (-8043, 2804),
            (-8007, 2812),
            (-7972, 2820),
        ):
            u = int((x - west) * alpha.width / (east - west))
            v = int((y - north) * alpha.height / (south - north))
            self.assertLessEqual(alpha.getpixel((u, v)), 144, (x, y))
        # Across the road above the tanks the fully opaque handoff used to
        # form a white rectangle with both sides fading in just two texels.
        x0 = int((-8320 - west) * alpha.width / (east - west))
        x1 = int((-7680 - west) * alpha.width / (east - west))
        y0 = int((2560 - north) * alpha.height / (south - north))
        y1 = int((2784 - north) * alpha.height / (south - north))
        road = np.asarray(alpha.crop((x0, y0, x1, y1)), dtype=int)
        self.assertLessEqual(np.abs(np.diff(road, axis=1)).max(), 80)
        tower = foreground(-8215, 2831, np.array([-1, 0, 1]))
        self.assertTrue(np.all((tower > 21.7) & (tower < 22.5)), tower)
        # Two groups east of x=-8192 used to fall back to the soft overview.
        # Check a dark panel strip on each side of the y=3072 boundary.
        for level in (2, 3):
            for x, y in ((-8175, 2940), (-8095, 3150)):
                with self.subTest(level=level, x=x):
                    pixels = patch(level, x, y)
                    self.assertGreater(
                        np.count_nonzero(pixels[..., 2] - pixels[..., 0] > 14), 5
                    )
