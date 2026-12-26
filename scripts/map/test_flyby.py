"""Measure the gestures and their joins on the published, anchored sheets."""

import json
import unittest

import numpy as np
from PIL import Image
from pose_stream import read_poses
from sources import ROOT
from test_encounter_art import LOOPS, painted, sheet_frames
from world_time import WORLD_LOOP_SECONDS


def anchored(image, frame, size):
    cell = np.zeros((size, size, 4), dtype=np.uint8)
    x, y = frame["left"], frame["top"]
    cell[y : y + image.shape[0], x : x + image.shape[1]] = image
    return cell


def poses(strip, indices, detail, size):
    frame = strip["frame"]
    w, h = frame["width"], frame["height"]
    with Image.open(ROOT / "public/map" / strip["art"]) as sheet:
        for index in indices:
            row, col = divmod(int(index), detail["columns"])
            box = (col * w, row * h, (col + 1) * w, (row + 1) * h)
            yield anchored(np.asarray(sheet.crop(box)), frame, size)


class OverflightTests(unittest.TestCase):
    def test_a_reaction_never_replaces_a_neighbour_in_the_same_detail_group(self):
        yard = json.loads((ROOT / "src/data/schoolyard.json").read_text())
        for name, scene in {"schoolyard": yard, **LOOPS}.items():
            for index, route in enumerate(scene["routes"]):
                if "flyby" not in route:
                    continue
                with self.subTest(scene=name, actor=index):
                    self.assertTrue(scene["details"])
                    for detail in scene["details"]:
                        owners = [
                            group["count"]
                            for group in detail["groups"]
                            if group["first"] <= index < group["first"] + group["count"]
                        ]
                        self.assertEqual(owners, [1])

    def test_waving_hands_reach_past_the_body_and_only_the_jumper_lifts_off(self):
        yard = json.loads((ROOT / "src/data/schoolyard.json").read_text())
        data = read_poses(ROOT / "public/map/schoolyard.bin", "<i2")
        detail = yard["details"][-1]
        size = yard["cell"] * detail["scale"]
        density = yard["density"] * detail["scale"]
        for route, group in zip(yard["routes"], detail["groups"], strict=True):
            cue = route.get("flyby")
            if not cue:
                continue
            with self.subTest(actor=route["id"]):
                # The ordinary cycle must be at rest at both cut points.
                beats = round(WORLD_LOOP_SECONDS / route["period"])
                for time in (cue["start"], cue["start"] + cue["duration"]):
                    phase = time * beats / WORLD_LOOP_SECONDS + route["phase"]
                    self.assertAlmostEqual(phase, round(phase))
                first = data[route["offset"], 2] - group["firstFrame"]
                rest = next(poses(group, [first], detail, size))
                motion = list(poses(cue, cue["poses"], detail, size))
                for frame in (motion[0], motion[-1]):
                    np.testing.assert_array_equal(frame, rest)
                # Opaque paint excludes the foot shadows under the jumper.
                body = [np.where(frame[:, :, 3] == 255) for frame in motion]
                widths = [(np.ptp(x) + 1) / density for _, x in body]
                self.assertGreater(max(widths) - widths[0], 0.9)
                feet = [y.max() for y, _ in body]
                if route["id"] == "hop-6":
                    # The 0.196 m hop clears the paving by 0.59 native pixels.
                    self.assertAlmostEqual(
                        (feet[0] - min(feet)) / density, 0.59, delta=0.05
                    )
                    apex = cue["start"] + cue["duration"] * np.argmin(feet) / (
                        len(feet) - 1
                    )
                    self.assertAlmostEqual(apex, 681.53, delta=0.12)
                else:
                    self.assertEqual(np.ptp(feet), 0)

    def test_nest_retains_the_same_twig_and_leg_positions_through_the_wingbeats(self):
        scene = LOOPS["schlossstoerche"]
        route = scene["routes"][0]
        cue = route["flyby"]
        detail = scene["details"][-1]
        size = scene["cell"] * detail["scale"]
        density = scene["density"] * detail["scale"]
        normal = list(sheet_frames("schlossstoerche", detail))
        crop = detail["groups"][0]["frame"]
        flight = list(poses(cue, cue["poses"], detail, size))
        for t, image in [(0, flight[0]), (cue["duration"], flight[-1])]:
            sample = (cue["start"] + t) % route["period"] / route["period"]
            original = normal[round(sample * len(normal))]
            np.testing.assert_array_equal(image, anchored(original, crop, size))
        legs = painted(flight[0], (189, 71, 48))
        y = np.where(legs)[0]
        # Chicks can cover the back rim. The twigs in front of their
        # feet must stay fixed, and the wings open above the adult legs.
        twig = (208, 156, 97)
        front = painted(flight[0][y.max() :], twig)
        self.assertTrue(front.any())
        spans = []
        for image in flight:
            np.testing.assert_array_equal(painted(image, (189, 71, 48)), legs)
            np.testing.assert_array_equal(painted(image[y.max() :], twig), front)
            _, x = np.where(painted(image[: y.min()], (41, 49, 58)))
            spans.append((np.ptp(x) + 1) / density)
        # About two metres of black flight feathers when both wings unfold.
        self.assertAlmostEqual(max(spans) / 3.8, 2.0, delta=0.14)
        self.assertLess(spans[0], max(spans) / 2)
