"""Check the published scene crops against the survey and contact poses."""

import json
import unittest

import numpy as np
from meadow_scene import SITE
from PIL import Image
from shapely import Point, Polygon
from sources import OSM, ROOT
from sun import tones
from venue_survey import SPAN, cell

LOOPS = json.loads((ROOT / "src/data/encounter-loops.json").read_text())


def painted(image, colour):
    """Samples of a painter's colour in a published sheet, lit or shaded."""
    rgb = image[:, :, :3]
    return np.any([(rgb == tone).all(axis=2) for tone in tones(colour)], axis=0)


def frames(key):
    for pose in sheet_frames(key, LOOPS[key]["details"][-1]):
        yield pose[:, :, :3]


def sheet_frames(key, detail=None):
    loop = LOOPS[key]
    group = detail["groups"][0] if detail else loop
    columns = (detail or loop)["columns"]
    path = group.get("art", f"encounters/{key}/actors.rgba.webp")
    frame = group["frame"]
    w, h = frame["width"], frame["height"]
    with Image.open(ROOT / "public/map" / path) as sheet:
        for i in range(LOOPS[key]["routes"][0]["length"]):
            sample = frame["order"][i] if "order" in frame else i
            row, col = divmod(sample, columns)
            if "motion" in frame:
                x, y, dw, dh = frame["motion"]
                a, b = col * dw, h + row * dh
                pose = sheet.crop((0, 0, w, h))
                pose.paste(sheet.crop((a, b, a + dw, b + dh)), (x, y))
            else:
                pose = sheet.crop((col * w, row * h, (col + 1) * w, (row + 1) * h))
            yield np.asarray(pose)


class IllustratedScenes(unittest.TestCase):
    def test_wave_preserves_all_48_poses_within_four_mib_at_close_zoom(self):
        # The unshared close sheet needed 5.46 MiB before decoding to a canvas.
        # The two throws and both rests still take six seconds in all.
        key = "la-ola"
        close = LOOPS[key]["details"][-1]
        with Image.open(ROOT / "public/map" / close["groups"][0]["art"]) as sheet:
            self.assertLess(sheet.width * sheet.height * 4, 4 * 1024**2)
        poses = list(sheet_frames(key, close))
        self.assertEqual(len(poses), 48)
        np.testing.assert_array_equal(poses[-1], poses[0])
        # The sausage reaches the same apex as the spectators wave different arms.
        np.testing.assert_array_equal(
            painted(poses[12], "#be4d2d"), painted(poses[36], "#be4d2d")
        )
        self.assertFalse(np.array_equal(poses[12], poses[36]))
        self.assertFalse(np.array_equal(poses[0], poses[24]))

    def test_painted_wrap_is_no_larger_than_an_ordinary_animation_step(self):
        for key in LOOPS:
            with self.subTest(scene=key):
                poses = np.stack(list(sheet_frames(key))).astype(np.float32)
                # Transparent pixels carry arbitrary RGB. Compare visible ink.
                poses[..., :3] *= poses[..., 3:] / 255
                steps = np.abs(np.diff(poses, axis=0)).sum(axis=(1, 2, 3))
                wrap = np.abs(poses[0] - poses[-1]).sum()
                self.assertLessEqual(wrap, steps.max() * 1.05)

    def test_nest_rests_on_the_high_junction_of_three_palace_roof_planes(self):
        point = np.array(LOOPS["schlossstoerche"]["routes"][0]["point"])
        tile = np.floor(point / SPAN).astype(int)
        roofs = cell(*tile)[0]
        # Distinguish the west ridge from the ground and the other wing.
        self.assertLess(np.linalg.norm(point - [1903, 1026]), 1)
        local = point - tile * SPAN
        shared = 0
        for coords, *_ in roofs:
            vertices = np.asarray(coords).reshape(-1, 4)
            match = np.linalg.norm(vertices[:, :2] - local, axis=1) < 0.1
            if np.any(match & (vertices[:, 2] > 30)):
                shared += 1
        self.assertGreaterEqual(shared, 3)
        bills = []
        for image in frames("schlossstoerche"):
            # The darker lower bill remains visible even when the bill closes.
            y, _ = np.where(painted(image, (156, 53, 39)))
            bills.append(y.mean())
        # Starts level, rises above the adult's head, then dips to the chicks.
        self.assertLess(min(bills[:24]), bills[0] - 12)
        self.assertGreater(max(bills[24:]), bills[0] + 12)
        self.assertLess(abs(bills[-1] - bills[0]), 2)

    def test_child_balances_on_two_planted_hands_inside_the_play_lawn(self):
        areas = [
            Polygon(p)
            for t, p, _ in json.loads(OSM.read_bytes())
            if t.get("leisure") == "playground"
        ]
        self.assertTrue(any(area.contains(Point(SITE).buffer(6)) for area in areas))
        contacts = []
        for image in frames("handstand"):
            child = image[:, : image.shape[1] // 2]
            shoes, _ = np.where(painted(child, (247, 233, 201)))
            if shoes.mean() < 30:
                y, x = np.where(painted(child, (184, 119, 80)))
                hands = x[y >= y.max() - 2]
                self.assertGreater(np.ptp(hands), 10)
                contacts.append([hands.min(), hands.max(), y.max()])
        self.assertGreaterEqual(len(contacts), 6)
        self.assertLessEqual(np.ptp(contacts, axis=0).max(), 1)

    def test_dog_crosses_the_camera_axis_at_the_flash(self):
        positions = []
        for image in frames("hochzeitsfoto"):
            y, x = np.where(painted(image, (170, 83, 43)))
            positions.append(
                [x.mean(), y.mean(), painted(image, (255, 246, 184)).sum()]
            )
        x, y, glint = np.array(positions).T
        shutter = np.argmax(glint)
        self.assertGreater(glint[shutter], 50)
        self.assertEqual(shutter, np.argmin(y))
        self.assertGreater(x[0] - x[shutter], 7 * 12)
        self.assertGreater(y[0] - y[shutter], 1.6 * 12)
        self.assertLess(abs(x[-1] - x[0]), 2)
        self.assertLess(np.abs(np.diff(x)).max(), 1.1 * 12)
