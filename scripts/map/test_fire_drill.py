"""Look for the two sites and the three stories in the published map art."""

import unittest
from functools import lru_cache

import cv2
import numpy as np
from cosmic_scenes import SHELL
from fire_drill import HELMET, HOSE
from neighbourhood_art import Paint
from PIL import Image
from rainbow_games import carrot_kart, lane
from raster import AZIMUTH
from scipy.spatial import cKDTree
from sources import ROOT
from test_encounter_art import LOOPS, frames, painted
from test_realschule import pixels
from test_scene_dressing import CELLS, poses, solid
from traffic import car


@lru_cache(maxsize=4)
def tile(level, col, row):
    with Image.open(ROOT / f"public/map/{level}/{col}/{row}.webp") as picture:
        return np.asarray(picture.convert("RGB"))


def sample(level, x, y):
    """Mean colour around a fixed native coordinate, including compressed tiles."""
    density = {3: 2, 5: 8, "inspection": 16}[level]
    side = 1024 if level == "inspection" else 512
    col, u = divmod(int(x * density), side)
    row, v = divmod(int(y * density), side)
    rgb = tile(level, col, row)
    return rgb[max(v - 1, 0) : v + 2, max(u - 1, 0) : u + 2].mean(axis=(0, 1))


class Buildings(unittest.TestCase):
    def test_low_roof_south_of_the_tower_and_southeast_canopy(self):
        # Two small survey projections can disappear behind simplified walls.
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                r, g, b = sample(level, 2551, 660)
                self.assertGreater(r - max(g, b), 42)
                edge = sample(level, 2673, 329)
                timber = sample(level, 2673, 332)
                self.assertGreater(edge[2] - timber[2], 25)

    def test_seven_red_sills_on_the_west_side_of_the_fire_station(self):
        # Four folding doors south of the radio room, three taller ones north.
        # Sample beside the centre handles. The projecting radio room partly
        # hides the first sectional door.
        for level in (3, 5, "inspection"):
            for x, y in (
                (2510.55, 711.45),
                (2503.75, 700.85),
                (2496.95, 690.25),
                (2490.15, 679.55),
                (2479.5, 656.4),
                (2473.8, 647.4),
                (2466.7, 636.2),
            ):
                with self.subTest(level=level, bay=x):
                    r, g, b = sample(level, x, y)
                    self.assertGreater(r - max(g, b), 38)

    def test_four_group_skylights_four_hall_skylights_and_two_garden_portals(self):
        for level in (3, 5, "inspection"):
            with self.subTest(level=level):
                foliage = sample(level, 2566.94, 373.97)
                self.assertGreater(foliage[1] - foliage[2], 25)
                for x, y in (
                    (2494.8, 387.6),
                    (2577.15, 360.4),
                    (2437.4, 362.2),
                    (2511.6, 325.8),
                    (2627.8, 319),
                    (2620.4, 310.5),
                    (2612.9, 301.85),
                    (2605.5, 293.4),
                ):
                    self.assertGreater(sample(level, x, y)[2] - foliage[2], 80)
                for x, y in ((2604.84, 331.62), (2587.32, 287.74)):
                    r, _, b = sample(level, x, y)
                    self.assertGreater(b - r, 25)
                r, _, b = sample(level, 2517.18, 414.12)
                self.assertGreater(b - r, 30)
                r, _, b = sample(level, 2599.7, 386.9)
                self.assertGreater(r - b, 65)


class FireDrill(unittest.TestCase):
    def test_vehicle_scale_and_alternating_roof_beacons(self):
        x, _ = solid("feuerwehr", "lf20")
        _, depth = car(-AZIMUTH, (180, 55, 47), density=12)
        _, car_x = np.where(depth > -99)
        # Compare with a 4.4 m road car side-on. The angled engine includes
        # visible end faces and the hose reels, without the cast shadow.
        ratio = np.ptp(x) / (np.ptp(car_x) / 12)
        self.assertTrue(1.63 < ratio < 1.83, ratio)
        beacons = []
        for img in poses(CELLS["feuerwehr"]["lf20"]):
            _, cols = np.where(painted(img, "#108eff"))
            if len(cols):
                beacons.append(cols.mean() / 12)
        self.assertGreaterEqual(len(beacons), 4)
        self.assertTrue(np.all(np.abs(np.diff(beacons)) > 2.6))

    def test_one_unbroken_hose_reaches_from_the_truck_to_the_nozzle(self):
        loop = LOOPS["feuerwehr"]
        with Image.open(
            ROOT / "public/map/scene-dressing/feuerwehr/ground-close.webp"
        ) as image:
            # Include the opaque metal coupling, exclude puddles and shadows.
            solid_ground = np.asarray(image.getchannel("A")) > 170
        count, labels, stats, _ = cv2.connectedComponentsWithStats(
            solid_ground.astype(np.uint8)
        )
        self.assertGreater(count, 1)
        y, x = np.where(labels == 1 + stats[1:, cv2.CC_STAT_AREA].argmax())
        decor = loop["decor"]
        path = np.c_[decor["left"] + x / 12, decor["top"] + y / 12]
        truck = np.column_stack(solid("feuerwehr", "lf20"))
        grip = np.column_stack(pixels("feuerwehr", next(frames("feuerwehr")), HOSE))
        for end in (truck, grip + loop["routes"][0]["point"]):
            self.assertLess(cKDTree(end).query(path)[0].min(), 0.21)

    def test_duck_leaves_the_pool_sits_on_the_helmet_and_comes_back(self):
        key = "feuerwehr"
        pictures = list(frames(key))
        for i in (0, -1):
            x, y = pixels(key, pictures[i], "#ffbe00")
            self.assertAlmostEqual(x.mean(), 3.4, delta=0.25)
            self.assertAlmostEqual(y.max(), -0.75, delta=0.15)
        _, high = pixels(key, pictures[18], "#ffbe00")
        self.assertLess(high.mean(), -9.7)
        for i in (24, 30, 33):
            x, y = pixels(key, pictures[i], "#ffbe00")
            hx, hy = pixels(key, pictures[i], HELMET)
            self.assertAlmostEqual(x.mean(), hx[hx > 6].mean(), delta=0.32)
            self.assertAlmostEqual(y.max(), hy[hx > 6].min(), delta=0.16)


class Garden(unittest.TestCase):
    def test_plush_fox_rises_clear_of_the_players_and_lands_in_the_middle(self):
        key = "regenbogen"
        positions = [pixels(key, image, "#ff751b") for image in frames(key)]
        for x, y in (positions[0], positions[37], positions[-1]):
            self.assertLess(abs(x.mean()), 0.2)
            self.assertGreater(y.mean(), -3.1)
        # 2.2 native pixels across the toy's cheeks, against an adult's 6.1 height.
        self.assertTrue(1.95 < np.ptp(positions[0][0]) < 2.5)
        self.assertLess(positions[24][1].max(), -10.5)

    def test_carrot_and_leaves_fit_a_childs_pedal_car(self):
        # Side view with the track tangent horizontal. The 1.27 m chassis
        # and the leaves span about 1.5 m, a third of a street car.
        theta = np.arctan2(lane(np.pi / 2)[1], lane(0)[1])
        for density in (2, 12):
            p = Paint(density)
            carrot_kart(p, 0, 0, theta)
            _, x = np.where(np.asarray(p.image)[..., 3] > 150)
            self.assertAlmostEqual((np.ptp(x) + 1) / density, 5.7, delta=0.4)

    def test_snail_passes_the_kart_and_the_bunny_ears_stay_above_the_seat(self):
        key = "karottenflitzer"
        gaps = []
        for image in frames(key):
            top, ears = np.where(painted(image, "#f27fa3"))
            self.assertGreater(len(ears), 40)
            _, shell = np.where(painted(image, SHELL))
            # The curved orange panels are shaded according to the heading.
            r, g, b = image.astype(int).transpose(2, 0, 1)
            rows, cols = np.where((r > 155) & (r > g + 57) & (g > b + 49) & (g < 160))
            self.assertGreater(len(cols), 400)
            # At 12 samples per pixel the headdress stays within one pixel
            # of the kart centre and at least 2.5 pixels above its panels.
            self.assertLess(abs(ears.mean() - cols.mean()) / 12, 1)
            self.assertGreater((rows.mean() - top.mean()) / 12, 2.5)
            gaps.append((shell.mean() - cols.mean()) / 12)
        self.assertLess(gaps[18], -1.6)
        self.assertGreater(gaps[25], 3.1)
