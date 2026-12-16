"""Measure painted silhouettes in native map units, independently of sheet padding."""

import json
import math
import unittest

import numpy as np
import walkers
from lorry import truck
from neighbourhood_art import AY, Paint, person
from PIL import Image
from raster import AZIMUTH, SCALE, D
from sources import ROOT
from test_encounter_art import LOOPS, frames, painted, sheet_frames
from traffic import car
from train_models import render_carriage


def silhouette(key, detail=None):
    """Painted position and spread, including antialiased edge coverage."""
    loop = LOOPS[key]
    crop = detail["groups"][0]["frame"] if detail else loop["frame"]
    density = loop["density"] * (detail["scale"] if detail else 1)
    for image in sheet_frames(key, detail):
        # Weigh by premultiplied colour. The black ground shadow is not part
        # of the subject, and resampling keeps that weight at every tier.
        alpha = image[:, :, 3] * image[:, :, :3].sum(axis=2, dtype=float)
        result = []
        for axis, offset in enumerate(("left", "top")):
            weights = alpha.sum(axis=axis)
            points = (np.arange(len(weights)) + crop[offset] + 0.5) / density
            centre = np.average(points, weights=weights)
            spread = np.sqrt(np.average((points - centre) ** 2, weights=weights))
            result.extend((centre, spread))
        yield result


class ModelScaleTests(unittest.TestCase):
    def test_long_cycles_keep_decoded_sheets_under_sixteen_megabytes(self):
        for folder in (
            "encounters/flunkyball",
            "encounters/der-biber-sitzt-am-laengeren-hebel",
            "neighbourhood/hofrennen",
        ):
            paths = list((ROOT / "public/map" / folder).glob("*.rgba.webp"))
            self.assertEqual(len(paths), 3)
            for path in paths:
                with Image.open(path) as sheet:
                    self.assertLess(
                        sheet.width * sheet.height * 4, 16_000_000, path.name
                    )

    def test_painted_vehicles_fit_their_routes_at_both_densities(self):
        station = json.loads((ROOT / "src/data/station.json").read_text())
        heading = round(-AZIMUTH * 256 / math.tau) % 256
        for density in (2, 16):
            metres = 1 / (density * SCALE)
            for route in station["services"]:
                # Compare the painted ends with the anchors in the published
                # timetable. Allow for one sample and heading quantisation.
                kind = route["id"]
                length = {"ice": 106.70, "arverio": 74.70, "bodo": 51.00}[kind]
                coaches = route["coaches"]
                right = -length / 2 - 0.15
                for i, coach in enumerate(coaches):
                    with self.subTest(train=kind, coach=i, density=density):
                        cab = i in (0, len(coaches) - 1)
                        x, *_ = render_carriage(kind, cab, heading, density)
                        half = (np.ptp(x) + 1) * metres / 2
                        gap = coach["shift"] - half - right
                        self.assertAlmostEqual(gap, 0.30, delta=metres + 0.03)
                        right = coach["shift"] + half
                self.assertAlmostEqual(right + 0.15, length / 2, delta=metres + 0.03)
            for model, options, length in (
                (car, {}, 4.4),
                (car, {"wagon": True}, 4.4),
                (car, {"punto": True}, 3.88),
                (truck, {}, 7.0),
            ):
                with self.subTest(length=length, options=options, density=density):
                    _, depth = model(
                        -AZIMUTH, [130, 55, 60], density=density, **options
                    )
                    x = np.where(depth > -99)[1]
                    self.assertAlmostEqual(
                        (np.ptp(x) + 1) * metres, length, delta=metres
                    )

    def test_every_encounter_keeps_position_and_size_between_tiers(self):
        for key, loop in LOOPS.items():
            with self.subTest(scene=key):
                middle, close = loop["details"]
                reference = list(silhouette(key, close))
                for tier in (None, middle):
                    # Allow half a texel on each sheet for resampling and palette reduction.
                    np.testing.assert_allclose(
                        list(silhouette(key, tier)), reference, atol=0.30
                    )

    def test_flat_figures_match_street_pedestrians(self):
        # Compare hair to foot anchor, excluding the ground shadow.
        density = 12
        pixels, _ = walkers.person(0, 0, -1, scale=4)
        walker = (walkers.ANCHOR_Y * 4 - np.where(pixels > 1)[0].min()) / density
        for size in (1, 0.75):
            p = Paint(density)
            person(p, 0, 0, 0, size=size)
            hair = np.where(np.asarray(p.image)[:, :, 3] == 255)[0].min()
            height = AY - hair / density
            self.assertAlmostEqual(height / walker, size, delta=0.09)
            self.assertTrue(1.7 < height / (SCALE * D * size) < 2.1)

    def test_circus_hen_is_knee_high_from_feet_to_comb(self):
        image = next(frames("huehnerzirkus"))
        loop = LOOPS["huehnerzirkus"]
        density = loop["density"] * loop["details"][-1]["scale"]
        feet = np.where(painted(image, (198, 119, 39)))[0]
        comb = np.where(painted(image, (160, 45, 52)))[0]
        height = (feet.max() - comb.min() + 1) / (density * SCALE * D)
        self.assertTrue(0.45 < height < 0.70, height)

    def test_story_props_and_animals_fit_their_surroundings(self):
        # Side-on spans in metres. The frog and toy duck stay deliberately
        # oversized to make their faces visible, but smaller than a real duck.
        for key, colour, minimum, maximum in (
            ("froschkoenig", "6bb142", 0.25, 0.45),  # frog
            ("maulwurfspost", "534456", 0.10, 0.25),  # mole's head
            ("entenlift", "ffda39", 0.15, 0.32),  # bath toy
            ("entenlift", "dce2db", 0.85, 1.15),  # rim of tub
            ("dackelflug", "b15732", 0.45, 0.65),  # coat without tail and muzzle
            ("zauberhase", "413e5b", 0.40, 0.70),  # brim of top hat
            ("flugschwein", "d66e76", 0.85, 1.25),  # torso
            ("zirkusschaf", "fff8dc", 0.85, 1.30),  # fleece
            ("sockenkarussell", "dc4264", 0.22, 0.40),  # sock
            ("schlossstoerche", "d09c61", 1.20, 1.85),  # nest
        ):
            with self.subTest(scene=key, colour=colour):
                loop = LOOPS[key]
                density = loop["density"] * loop["details"][-1]["scale"]
                image = next(frames(key))
                x = np.where(painted(image, colour))[1]
                width = (np.ptp(x) + 1) / (density * SCALE)
                self.assertGreater(width, minimum)
                self.assertLess(width, maximum)
