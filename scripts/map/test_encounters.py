"""Ground and contact checks against the exported encounter art."""

import json
import unittest

import numpy as np
from PIL import Image
from shapely import Point, Polygon
from sources import OSM, ROOT
from test_encounter_art import painted
from venue_survey import world


class EncounterTests(unittest.TestCase):
    def assert_site_inside(self, name, grounds):
        sites = json.loads((ROOT / "src/data/encounters.json").read_text())
        site = next(scene for scene in sites if scene["id"] == name)
        x1, y1, x2, y2 = site["bounds"]
        for x in (x1, x2):
            for y in (y1, y2):
                self.assertTrue(grounds.contains(Point(world((x, y)))))

    def test_disc_stays_inside_the_training_ground(self):
        # Interior of the fenced exercise lawn east of Burg 2, read from
        # DOP20 at 564590,5293930,564800,5294120 (local metre coordinates).
        lawn = Polygon(
            [(-1240, 1011), (-1234, 1013), (-1201, 988), (-1202, 979), (-1237, 987)]
        )
        self.assert_site_inside("fliegende-scheibe", lawn)

    def test_pass_is_inside_the_grass_pitch_by_am_sonnenbuehl(self):
        # The town extract also contains a tennis court tagged leisure=pitch.
        # Pick OSM way 376216305 by a witness inside its mapped grass polygon.
        (pitch,) = [
            Polygon(points)
            for tags, points, _ in json.loads(OSM.read_text())
            if tags.get("leisure") == "pitch"
            and tags.get("surface") == "grass"
            and Polygon(points).contains(Point(-130, -849))
        ]
        self.assert_site_inside("doppelpass", pitch)

    def test_disc_flies_out_and_comes_back_without_jumping_between_frames(self):
        loops = json.loads((ROOT / "src/data/encounter-loops.json").read_text())
        scene = loops["fliegende-scheibe"]
        detail = scene["details"][-1]
        density = scene["density"] * detail["scale"]
        page = detail["groups"][0]
        with Image.open(ROOT / "public/map" / page["art"]) as sheet:
            rows = np.split(np.array(sheet), sheet.height // page["frame"]["height"])
        centres = []
        for row in rows:
            for frame in np.split(row, detail["columns"], axis=1):
                y, x = np.where(painted(frame, (252, 113, 66)))
                self.assertTrue(len(x))
                centres.append([x.mean(), y.mean()])
        xy = np.array(centres) / density
        self.assertGreater(np.ptp(xy[:, 0]), 13)
        self.assertGreater(np.ptp(xy[:, 1]), 4)
        travel = np.linalg.norm(xy - np.roll(xy, 1, axis=0), axis=1)
        self.assertLess(travel.max(), 1.65)
        self.assertLess(travel[0], 0.4)
