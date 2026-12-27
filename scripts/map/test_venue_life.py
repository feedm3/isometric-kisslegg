"""Physical continuity of props and actors in the exported atlas."""

import json
import unittest

import numpy as np
from PIL import Image
from pose_stream import read_poses
from sources import ROOT
from venue_models import artwork
from venue_survey import elevation, foreground


class VenueLifeTests(unittest.TestCase):
    def test_netto_car_passes_behind_the_loewen_mansard_in_both_directions(self):
        book = json.loads((ROOT / "src/data/venues/besorgung-netto.json").read_text())
        route = next(r for r in book["routes"] if r["id"] == "besorgung-netto-car")
        poses = read_poses(ROOT / "public/map/besorgung-netto/actors.bin")
        start = route["offset"]
        car = poses[start : start + route["length"]]
        x, y = car[:, :2].T / book["positionScale"]
        # Include both roof edges, from first contact until the car clears
        # the eastern eave. Identify each pass independently of its timetable.
        nearby = np.flatnonzero((2020 < x) & (x < 2115) & (1205 < y) & (y < 1275))
        passes = np.split(nearby, np.flatnonzero(np.diff(nearby) > 1) + 1)
        self.assertEqual(len(passes), 2)

        with Image.open(ROOT / "public/map" / book["sheetPath"]) as im:
            alpha = np.asarray(im.getchannel("A"))
        crop = book["frame"]
        w, h = crop["width"], crop["height"]
        dx = (np.arange(w) + crop["left"] + 0.5 - book["anchorX"]) / book["density"]
        dy = (np.arange(h) + crop["top"] + 0.5 - book["anchorY"]) / book["density"]
        for crossing in passes:
            partial = 0
            for i in crossing:
                row, col = divmod(int(car[i, 2]), book["columns"])
                u, v = col * w, row * h
                body = alpha[v : v + h, u : u + w] == 255
                # Even the top of a car clears the road by less than 3 m.
                roof = foreground(x[i], y[i], dx, dy) > elevation(x[i], y[i]) + 3
                self.assertFalse((body & roof).any(), f"Car on the roof at pose {i}")
                if body.any() and roof.any():
                    partial += 1
            self.assertGreater(partial, 0)

    def test_pizza_stack_stays_between_the_two_people_when_changing_hands(self):
        data = ROOT / "src/data"
        folder = ROOT / "public/map/pizza-express"
        manifest = json.loads((data / "venues/pizza-express.json").read_text())
        visits = json.loads((data / "driver-journeys.json").read_text())[
            "pizza-express"
        ]["visits"]
        tracks = {r["id"]: r for r in manifest["routes"]}
        poses = read_poses(folder / "actors.bin")
        codes = np.fromfile(folder / "models/frames.bin", "<i2")
        columns = manifest["models"]["columns"]

        def locate_stack(actor, second):
            route = tracks[actor]
            i = round(second * route["length"] / route["samplePeriod"])
            x, y, frame = poses[route["offset"] + i]
            anchor = np.array([x, y]) / manifest["positionScale"]
            # A negative code masks the model. The wall may cut the far end
            # of the shadow but none of the opaque body.
            row, col = divmod(abs(int(codes[frame])) - 1, columns)
            with Image.open(folder / f"models/{row}.rgba.webp") as sheet:
                pixels = np.split(np.asarray(sheet), columns, axis=1)[col]
            crop = manifest["frame"]
            u = frame % manifest["columns"] * crop["width"]
            v = frame // manifest["columns"] * crop["height"]
            with Image.open(ROOT / "public/map" / manifest["sheetPath"]) as sheet:
                base = np.asarray(
                    sheet.convert("RGBA").crop(
                        (u, v, u + crop["width"], v + crop["height"])
                    )
                )
            scale = manifest["models"]["density"] // manifest["density"]
            whole = np.count_nonzero(pixels[:, :, 3] == 255) / scale**2
            self.assertAlmostEqual(
                np.count_nonzero(base[:, :, 3] == 255),
                whole,
                delta=0.12 * whole,
                msg="Doorstep actor hidden or occluded",
            )
            # The small red seal on the lid marks the centre of the stack.
            ys, xs = np.where((pixels[:, :, :3] == [161, 77, 55]).all(axis=2))
            if not len(xs):
                return anchor, None
            offset = (
                np.array([xs.mean(), ys.mean()]) - np.array(pixels.shape[1::-1]) / 2
            )
            return anchor, anchor + offset / manifest["models"]["density"]

        self.assertEqual(len(visits), 2)
        for visit in visits:
            before, after = visit["enter"] + 1, visit["back"] - 1
            driver, carried = locate_stack("pizza-express-driver", before)
            recipient, waiting = locate_stack("pizza-recipient", before)
            _, empty = locate_stack("pizza-express-driver", after)
            _, delivered = locate_stack("pizza-recipient", after)
            self.assertIsNone(waiting)
            self.assertIsNone(empty)
            self.assertIsNotNone(carried)
            self.assertIsNotNone(delivered)
            self.assertLess(recipient[0], carried[0])
            self.assertLess(carried[0], driver[0])
            self.assertLess(np.linalg.norm(delivered - carried), 0.25)

    def test_swimmers_do_not_project_a_ground_shadow_onto_the_water(self):
        for stroke in ("swim", "breaststroke"):
            for phase in range(12):
                pixels, _ = artwork(stroke, 0, 29, phase, 6)
                alpha = pixels[:, :, 3]
                self.assertGreater(np.count_nonzero(alpha), 100)
                self.assertFalse(np.any((alpha > 0) & (alpha < 255)))
