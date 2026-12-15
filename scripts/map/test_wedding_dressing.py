"""The dressed wedding at Bärenweiler: one site for two stories."""

import gzip
import json
import unittest

import numpy as np
import wedding_dressing
import wedding_scene
from dressing_checks import SITES, feet, size, track
from neighbourhood_art import COATS, SKINS, Paint, person
from shapely import LineString, Point, Polygon
from sources import ROOT
from test_scene_dressing import CELLS, LOOPS, VIEWS, painted, tint


class Wedding(unittest.TestCase):
    def test_the_two_stories_share_one_lawn_without_doubling_up(self):
        def boxes(key):
            found = [VIEWS[key]["bounds"]]
            if box := LOOPS[key].get("decor"):
                right, bottom = box["left"] + box["width"], box["top"] + box["height"]
                found.append([box["left"], box["top"], right, bottom])
            return found, [
                loop["details"][-1]["groups"][0]["bounds"]
                for loop in CELLS[key].values()
            ]

        (photo, *photo_ground), photo_cells = boxes("hochzeitsfoto")
        (shower, *shower_ground), shower_cells = boxes("bluetenregen")
        # The site is dressed once: only the photograph has a ground layer.
        self.assertEqual(len(photo_ground), 1)
        self.assertEqual(shower_ground, [])
        self.assertEqual(list(CELLS["bluetenregen"]), ["petalkind"])

        def apart(a, b, pad=1):
            # Published bounds carry a pixel of padding on every side.
            return (
                a[2] - pad <= b[0] + pad
                or b[2] - pad <= a[0] + pad
                or a[3] - pad <= b[1] + pad
                or b[3] - pad <= a[1] + pad
            )

        for box in shower_cells:
            for other in (photo, *photo_ground, *photo_cells):
                self.assertTrue(apart(box, other), (box, other))
        for box in (*photo_ground, *photo_cells):
            self.assertTrue(apart(box, shower), (box, shower))
        # The car and the guests leave the photograph itself free.
        for box in photo_cells:
            self.assertTrue(apart(box, photo), box)

    def test_the_party_stays_on_the_green_clear_of_the_lane(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            ways = json.load(source)
        (green,) = [
            Polygon(rings[0])
            for tags, rings in ways
            if tags.get("landuse") == "meadow"
            and len(rings[0]) > 3
            and Polygon(rings[0]).contains(Point(SITES["hochzeitsfoto"]))
        ]
        lanes = [LineString(rings[0]) for tags, rings in ways if "highway" in tags]
        for key in ("hochzeitsfoto", "bluetenregen"):
            for name, point in feet(key):
                if name == "auto":
                    continue
                self.assertTrue(green.contains(point), (key, name))
                # Three metres to the centre line of the nearest lane.
                near = min(lane.distance(point) for lane in lanes)
                self.assertGreater(near, 3.0, (key, name))

    def test_guests_cheer_when_the_dog_is_in_the_air(self):
        # The spaniel's ginger coat is highest at the shutter release.
        dog = track(wedding_scene.photo, "#aa532b", None, np.mean)
        apex = int(dog.argmin())
        self.assertEqual(apex / 48, wedding_dressing.JUMP)
        boy = track(wedding_dressing.guests, SKINS[2][0], (7.5, -9, 12, 2), np.mean)
        self.assertTrue(np.allclose(boy[: apex - 3], boy[0], atol=0.05))
        # Arms up from the jump on, and two hops of 0.35 m.
        self.assertLess(boy[apex : apex + 8].max(), boy[0] - 0.4)
        self.assertAlmostEqual((boy[0] - boy.min()) / 2.99, 0.57, delta=0.12)
        self.assertAlmostEqual(boy[-1], boy[0], delta=0.05)

    def test_the_wedding_car_is_parked_on_the_verge_of_the_lane(self):
        (lane,) = [
            LineString(rings[0])
            for tags, rings in region()
            if tags.get("highway") == "service" and tags.get("name") == "Bärenweiler"
        ]
        wheel = scene_dressing.metres(*wedding_dressing.CELLS["auto"])
        middle = Point(np.add(SITES["hochzeitsfoto"], wheel))
        co, si = (f(wedding_dressing.ALONG_LANE) for f in (np.cos, np.sin))
        body = Polygon(
            [
                (middle.x + a * co - b * si, middle.y + a * si + b * co)
                for a, b in ((-2.2, -0.9), (2.2, -0.9), (2.2, 0.9), (-2.2, 0.9))
            ]
        )
        # Parallel to the lane, beside its paving and no further than a step.
        gap = [lane.distance(Point(p)) for p in body.exterior.coords[1:3]]
        self.assertLess(
            abs(lane.distance(Point(body.exterior.coords[0])) - gap[0]), 0.15
        )
        edge = roads.WIDTHS["service"] / 2
        self.assertGreater(lane.distance(body), edge)
        self.assertLess(lane.distance(body), edge + 0.6)
        # Nobody drives or walks along a route through the parked car.
        point = np.array(VIEWS["hochzeitsfoto"]["point"]) + wedding_dressing.CELLS[
            "auto"
        ]
        self.assertGreater(nearest_route(point), 12)

    def test_the_wedding_car_is_the_atlas_road_car(self):
        p = Paint(12)
        # Side-on, where the heading runs along the screen.
        with unittest.mock.patch.object(
            wedding_dressing, "ALONG_LANE", heading(-1, 0)
        ):
            wedding_dressing.wedding_car(p, 0)
        own = Paint(12)
        road_car(own, 0, 0, heading(-1, 0), (248, 240, 219)).paint()
        box = own.image.getbbox()
        self.assertAlmostEqual((box[2] - box[0]) / 12 / 3.8, 4.41, delta=0.06)
        body = np.asarray(own.image)[..., 3] > 0
        self.assertTrue((np.asarray(p.image)[..., 3][body] > 0).all())
        # Tins trail 1.7 m behind the bumper on their strings.
        self.assertAlmostEqual(
            (p.image.getbbox()[2] - box[2]) / 12 / 3.8, 1.75, delta=0.15
        )
        # The bar table reaches an adult's elbow.
        table = Paint(12)
        wedding_dressing.bar_table(table, 0, 0)
        _, cloth = tint(table, wedding_scene.IVORY)
        self.assertAlmostEqual((-cloth.min() - 0.6) / 2.99, 1.1, delta=0.08)

    def test_the_toddler_sets_off_after_the_petals_are_thrown(self):
        # The flower child lets go at 0.237 of the loop: see flower_child.
        shirt = COATS[0][0]
        xs = []
        for frame in range(48):
            x, _ = tint(painted(wedding_dressing.toddler, frame / 48), shirt)
            xs.append(x.mean())
        xs = np.array(xs)
        thrown = round(0.237 * 48)
        self.assertTrue(np.allclose(xs[: thrown + 1], xs[0], atol=0.05))
        # 1.6 m towards the shower and back at no more than 2 m/s, also
        # across the wrap: a pose lasts an eighth of a second.
        self.assertAlmostEqual((xs[0] - xs.min()) / 3.8, 1.6, delta=0.15)
        self.assertLess(np.abs(np.diff(np.append(xs, xs[0]))).max() / 3.8 * 8, 2.0)
        # A toddler is smaller than the story's flower child at 0.73.
        _, hat = tint(painted(wedding_dressing.toddler, 0), wedding_scene.IVORY)
        _, adult = size(lambda p: person(p, 0, 0, 3))
        self.assertTrue(0.55 < -hat.min() / adult < 0.68, -hat.min() / adult)


if __name__ == "__main__":
    unittest.main()
