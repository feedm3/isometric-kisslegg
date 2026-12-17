"""Physical continuity of the shipped close-up garden gestures."""

import json
import unittest
from unittest.mock import Mock

import courtyard
import numpy as np
from neighbourhood import CLOSE, COLS, DATA, DIRECTORY, FRAMES
from neighbourhood_art import CORAL, INK, rally, tabletop
from PIL import Image
from region_sources import inverse
from shapely import Point, Polygon
from test_encounter_art import painted


def frames(key):
    with Image.open(DIRECTORY / key / "garden-0.rgba.webp") as sheet:
        rows = np.split(
            np.array(sheet),
            (courtyard.FRAMES if key == "hofrennen" else FRAMES) // COLS,
        )
    for row in rows:
        yield from np.split(row, COLS, axis=1)


def pixels(frame, colour):
    return np.where(painted(frame, colour))


class NeighbourhoodTests(unittest.TestCase):
    def test_household_scenes_leave_the_sheep_pasture_clear(self):
        # Follow the four corners of the painted hedge in map pixels.
        paddock = Polygon([(813, 762), (906, 710), (968, 733), (882, 789)])
        garden = json.loads((DATA / "neighbourhood-houses.json").read_text())
        residents = DIRECTORY.parent / "atlas-residents/cells.json"
        points = [h["point"] for h in garden["houses"] if "point" in h]
        for rows in json.loads(residents.read_text()).values():
            points.extend(actor[:2] for actor in rows)
        for xy in points:
            self.assertGreater(paddock.distance(Point(xy)), 2, xy)

    def test_asphalt_reaches_both_garage_approaches_at_both_resolutions(self):
        for tier, span, density in (("3", 256, 2), ("inspection", 64, 16)):
            for x, y in ((681, 833), (696, 845), (696, 859), (712, 852), (719, 849)):
                path = DIRECTORY.parent / tier / str(x // span) / f"{y // span}.webp"
                with Image.open(path) as tile:
                    rgb = tile.getpixel((x % span * density, y % span * density))
                np.testing.assert_allclose(rgb, [173, 170, 163], atol=10)

    def test_bicycle_shoes_drive_forward_and_balance_bike_pushes_back(self):
        for small in (False, True):
            shoes = {-1: [], 1: []}
            for frame in range(courtyard.FRAMES):
                mesh = Mock()
                courtyard.bicycle(mesh, frame / courtyard.FRAMES, small)
                for call in mesh.box.call_args_list:
                    rear, front, left, right, bottom, _, colour = call.args
                    if colour == courtyard.SHOES:
                        shoes[np.sign(left + right)].append(
                            ((rear + front) / 2, bottom)
                        )
            for track in shoes.values():
                self.assertEqual(len(track), courtyard.FRAMES)
                x, z = np.array(track).T
                # Both feet travel forward when raised and back when low.
                # Check the step across the loop boundary too.
                dx = np.roll(x, -1) - np.roll(x, 1)
                self.assertGreater(np.ptp(z), 0.1)
                self.assertTrue(np.all(dx[z > z.max() - 0.04] > 0))
                self.assertTrue(np.all(dx[z < z.min() + 0.001] < 1e-10))

    def test_the_kart_jumps_twice_and_passes_both_riders_without_contact(self):
        path = np.array(
            [[courtyard.route(i, t) for i in range(3)] for t in np.arange(960) / 960]
        )
        for i, j in [(0, 1), (1, 2), (0, 2)]:
            distance = np.linalg.norm((path[:, i] - path[:, j]) / (3.8, 2.34), axis=1)
            self.assertGreater(distance.min(), 1.1)
        # Compare actual tyre bottoms at take-off and on the level, looking
        # only at the front straight below the other two vehicles.
        loop = json.loads((DATA / "neighbourhood-loops.json").read_text())["hofrennen"]
        density = loop["density"] * loop["details"][-1]["scale"]
        tyres = []
        for i, frame in enumerate(frames("hofrennen")):
            if i % 48 not in (0, 5):
                continue
            y, x = np.where(
                (frame[:, :, 3] == 255)
                & (frame[:, :, 0] < 110)
                & (frame[:, :, 1] < 110)
            )
            tyres.append(y[x > frame.shape[1] / 2].max() / density)
        self.assertEqual(len(tyres), 4)
        for peak, landed in zip(tyres[::2], tyres[1::2], strict=True):
            self.assertGreater(landed - peak, 0.65)

    def test_skipping_rope_clears_the_shoes_while_the_shadow_stays_on_the_ground(self):
        shoes, rope, shadows = [], [], []
        for frame in frames("seilspringen"):
            shoes.append(pixels(frame, INK)[0].max())
            rope.append(pixels(frame, CORAL)[0].max())
            # The close sheet has opaque clothing and translucent shadows.
            alpha = frame[:, :, 3]
            shadows.append(np.where((alpha >= 30) & (alpha < 255))[0].max())
        self.assertGreater(np.ptp(shoes), CLOSE / 2)
        peak = np.argmin(shoes)
        self.assertLess(shoes[peak], rope[peak])
        self.assertLess(rope[peak], max(shoes))
        # The projected shadow starts at the same ground row all the time:
        # under the soles on landing, clear below them at the top of a jump.
        self.assertLessEqual(np.ptp(shadows), CLOSE / 4)
        landed = np.argmax(shoes)
        self.assertLessEqual(shadows[landed], shoes[landed])
        self.assertGreater(shadows[peak], shoes[peak] + CLOSE / 2)

    def test_table_is_full_size_and_each_return_clears_the_net_before_bouncing(self):
        def metres(a, b):
            return np.linalg.norm(np.subtract(inverse(*a, 0), inverse(*b, 0)))

        self.assertAlmostEqual(metres(tabletop(-1, 0), tabletop(1, 0)), 2.74, delta=0.1)
        self.assertAlmostEqual(
            metres(tabletop(0, -1), tabletop(0, 1)), 1.525, delta=0.1
        )
        for start in (0, 0.5):
            shots = [rally(start + i / FRAMES) for i in range(FRAMES // 2)]
            self.assertTrue(all(height >= 0 for _, height in shots))
            self.assertGreater(min(h for end, h in shots if abs(end) < 0.1), 0.55)
            bounces = [end for end, h in shots if h == 0]
            self.assertEqual(len(bounces), 1)
            self.assertLess(bounces[0] * shots[0][0], 0)
