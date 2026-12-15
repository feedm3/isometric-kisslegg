"""Dressed scenes: the published ground layer, companion cells and their acts."""

import gzip
import json
import math
import unittest
from itertools import pairwise

import cosmic_dressing
import cosmic_scenes
import market_dressing
import market_scene
import numpy as np
import scene_dressing
from dressing_props import cow
from encounters import DRESSINGS, SCENES
from neighbourhood_art import AX, AY, INK, WOOD, Paint
from pasture_scene import CREAM, SNOUT
from PIL import Image
from pose_stream import read_poses
from shapely import LineString, Point, Polygon
from sources import OSM, ROOT
from sun import tones
from venue_survey import world

MAP = ROOT / "public/map"
VIEWS = {
    view["id"]: view
    for view in json.loads((ROOT / "src/data/encounters.json").read_text())
}
LOOPS = json.loads((ROOT / "src/data/encounter-loops.json").read_text())
CELLS = json.loads((ROOT / "src/data/scene-dressing.json").read_text())


def poses(loop, tier=-1):
    """Every pose of a published cell at one detail tier, as RGBA arrays."""
    detail = loop["details"][tier]
    group = detail["groups"][0]
    frame = group["frame"]
    w, h = frame["width"], frame["height"]
    with Image.open(MAP / group["art"]) as sheet:
        for i in range(loop["routes"][0]["length"]):
            row, col = divmod(i, detail["columns"])
            if "motion" in frame:
                x, y, dw, dh = frame["motion"]
                pose = sheet.crop((0, 0, w, h))
                a, b = col * dw, h + row * dh
                pose.paste(sheet.crop((a, b, a + dw, b + dh)), (x, y))
            else:
                pose = sheet.crop((col * w, row * h, (col + 1) * w, (row + 1) * h))
            yield np.asarray(pose.convert("RGBA"))


def centre(p, colour):
    """Mean native position of a painter's colour about the cell's anchor."""
    rgb = np.asarray(p.image)[..., :3]
    target = tuple(bytes.fromhex(colour.lstrip("#")))
    y, x = np.nonzero((rgb == target).all(axis=2))
    return x.mean() / p.d - AX, y.mean() / p.d - AY


class Geometry(unittest.TestCase):
    def test_pixel_offsets_and_metres_are_inverse(self):
        for east, north in ((3.5, 0), (0, 4), (-7.25, 2.5)):
            back = scene_dressing.metres(*scene_dressing.flat(east, north))
            self.assertAlmostEqual(back[0], east, 9)
            self.assertAlmostEqual(back[1], north, 9)
        # A metre across the screen spans 3.8 native pixels (docs/rendering.md).
        dx, dy = scene_dressing.flat(*scene_dressing.metres(3.8, 0))
        self.assertAlmostEqual(dx, 3.8, 9)
        self.assertAlmostEqual(dy, 0, 9)

    def test_ground_painter_keeps_the_anchor_at_its_published_offset(self):
        p = scene_dressing.Ground((-30, -20, 50, 30), 4)
        self.assertEqual(p.xy(0, 0), (120, 80))
        p.poly([(-1, -1), (1, -1), (1, 1), (-1, 1)], "#ff0000")
        self.assertEqual(p.image.getbbox(), (116, 76, 125, 85))
        # A translucent stain tints what lies beneath instead of replacing it.
        p.poly([(-1, -1), (1, -1), (1, 1), (-1, 1)], (0, 0, 255, 128))
        r, _, b, a = p.image.getpixel((120, 80))
        self.assertEqual(a, 255)
        self.assertTrue(100 < r < 160 and 100 < b < 160)


class Published(unittest.TestCase):
    def test_every_registered_dressing_is_published_and_only_those(self):
        self.assertEqual(sorted(CELLS), sorted(DRESSINGS))
        for key, dressing in DRESSINGS.items():
            self.assertEqual(
                list(CELLS[key]), [part.name for part in dressing.parts], key
            )
            self.assertIs(VIEWS[key].get("dressed"), True)
        for key, view in VIEWS.items():
            self.assertEqual("dressed" in view, key in DRESSINGS, key)

    def test_ground_layer_is_registered_about_the_scene_anchor(self):
        for key, dressing in DRESSINGS.items():
            if not dressing.ground:
                continue
            with self.subTest(scene=key):
                left, top, width, rows = dressing.area
                x, y = VIEWS[key]["point"]
                box = LOOPS[key]["decor"]
                self.assertEqual(
                    box,
                    {"left": x + left, "top": y + top, "width": width, "height": rows},
                )
                (tile,) = LOOPS[key]["decorTiles"]
                self.assertEqual({k: tile[k] for k in box}, box)
                for name, density in (
                    ("ground.webp", scene_dressing.GROUND_BASE),
                    ("ground-close.webp", scene_dressing.GROUND_CLOSE),
                ):
                    path = MAP / scene_dressing.FOLDER / key / name
                    with Image.open(path) as image:
                        self.assertEqual(image.size, (width * density, rows * density))
                    self.assertLessEqual(
                        path.stat().st_size, scene_dressing.GROUND_BYTES, path
                    )

    def test_loading_bounds_cover_the_story_the_ground_and_every_cell(self):
        for key in DRESSINGS:
            left, top, right, bottom = VIEWS[key]["sceneryBounds"]
            boxes = [VIEWS[key]["bounds"]]
            if box := LOOPS[key].get("decor"):
                boxes.append(
                    [
                        box["left"],
                        box["top"],
                        box["left"] + box["width"],
                        box["top"] + box["height"],
                    ]
                )
            boxes += [
                loop["details"][-1]["groups"][0]["bounds"]
                for loop in CELLS[key].values()
            ]
            for a, b, c, d in boxes:
                self.assertTrue(left <= a and top <= b and c <= right and d <= bottom)

    def test_cells_share_the_clock_of_their_story(self):
        seconds = {scene[0]: scene[4] for scene in SCENES}
        for key, cells in CELLS.items():
            for name, loop in cells.items():
                (route,) = loop["routes"]
                self.assertEqual(route["period"], seconds[key], name)
                self.assertEqual(route["phase"], 0, name)
                self.assertEqual(route["id"], f"{key}-{name}")

    def test_looping_cells_wrap_with_an_ordinary_animation_step(self):
        for key, cells in CELLS.items():
            for name, loop in cells.items():
                if loop["routes"][0]["length"] == 1:
                    continue
                with self.subTest(cell=f"{key}/{name}"):
                    frames = np.stack(list(poses(loop))).astype(np.float32)
                    frames[..., :3] *= frames[..., 3:] / 255
                    steps = np.abs(np.diff(frames, axis=0)).sum(axis=(1, 2, 3))
                    wrap = np.abs(frames[0] - frames[-1]).sum()
                    self.assertGreater(steps.max(), 0)
                    self.assertLessEqual(wrap, steps.max() * 1.05)

    def test_each_cell_stays_within_an_encounter_budget(self):
        for key in CELLS:
            for cell in (MAP / scene_dressing.FOLDER / key).iterdir():
                if cell.is_dir():
                    size = sum(path.stat().st_size for path in cell.iterdir())
                    self.assertLess(size, 60_000, cell)


class Cattle(unittest.TestCase):
    def test_a_standing_cow_matches_the_pasture_scene_and_a_real_animal(self):
        p = Paint(12)
        cow(p, 0, 0)
        left, top, right, bottom = p.image.getbbox()
        # Tail to muzzle and hooves to ear tips, without the sun shadow.
        length = (right - left) / 12 / 3.8
        height = (bottom - top) / 12 / 2.99
        self.assertTrue(2.2 < length < 2.7, length)
        self.assertTrue(1.5 < height < 1.9, height)
        # The back behind the neck, not the poll or the ears, gives the
        # withers: about 1.5 m for a grown Fleckvieh cow.
        cream = (np.asarray(p.image)[..., :3] == tuple(bytes.fromhex(CREAM[1:]))).all(2)
        y, _ = np.nonzero(cream[:, : (AX + 1) * 12])
        withers = (AY - y.min() / 12) / 2.99
        self.assertTrue(1.4 < withers < 1.65, withers)


class Saucer(unittest.TestCase):
    def test_every_cow_turns_her_head_to_the_landing_site(self):
        for name, act in cosmic_dressing.ACTS.items():
            for phase in (0, 0.25, 0.5, 0.75):
                p = Paint(12)
                act(p, phase)
                muzzle, body = centre(p, SNOUT), centre(p, CREAM)
                towards = cosmic_dressing.LANDING[0] - cosmic_dressing.HERD[name][0]
                self.assertGreater((muzzle[0] - body[0]) * towards, 0, (name, phase))

    def test_standing_cows_follow_the_saucer_up_and_down(self):
        for name in ("kuh-links", "kuh-rechts", "kuh-vorn"):
            heights = []
            for phase in (0.0, 0.45):
                p = Paint(12)
                cosmic_dressing.ACTS[name](p, phase)
                heights.append(centre(p, SNOUT)[1])
            airborne, landed = heights
            # The muzzle points at least 0.3 m higher while the saucer hovers.
            self.assertLess(airborne, landed - 0.9, name)

    def test_the_shy_cow_backs_away_and_returns_to_her_place(self):
        xs = []
        for i in range(48):
            p = Paint(12)
            cosmic_dressing.shy(p, i / 48)
            xs.append(centre(p, CREAM)[0])
        self.assertAlmostEqual(xs[0], min(xs), delta=0.15)
        self.assertGreater(max(xs) - min(xs), 2.5)
        # No pose jumps, also across the wrap: under 0.25 m in an eighth of a second.
        steps = np.abs(np.diff(xs + xs[:1]))
        self.assertLess(steps.max(), 0.95)

    def test_circle_and_herd_stay_in_the_mapped_meadow_clear_of_lanes(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            ways = json.load(source)
        meadows = [
            Polygon(rings[0], rings[1:])
            for tags, rings in ways
            if tags.get("landuse") == "meadow"
        ]
        lines = [
            LineString(rings[0])
            for tags, rings in ways
            if tags.keys() & {"highway", "railway", "waterway"}
        ]
        site = next(scene[3] for scene in SCENES if scene[0] == "ufo-landung")
        left, top, width, rows = DRESSINGS["ufo-landung"].area
        corners = [
            scene_dressing.metres(x, y)
            for x in (left, left + width)
            for y in (top, top + rows)
        ]
        dressing = Polygon(
            [(site[0] + e, site[1] + n) for e, n in (corners[i] for i in (0, 1, 3, 2))]
        )
        self.assertTrue(any(area.contains(dressing) for area in meadows))
        self.assertGreater(min(line.distance(dressing) for line in lines), 20)

    def test_published_flattened_disc_lies_under_the_landed_hull(self):
        box = LOOPS["ufo-landung"]["decor"]
        x, y = VIEWS["ufo-landung"]["point"]
        d = scene_dressing.GROUND_CLOSE
        with Image.open(MAP / "scene-dressing/ufo-landung/ground-close.webp") as image:
            art = np.asarray(image.convert("RGBA")).astype(int)
        lx, ly = cosmic_dressing.LANDING

        def sample(dx, dy):
            return art[
                round((y + ly + dy - box["top"]) * d),
                round((x + lx + dx - box["left"]) * d),
            ]

        pale = np.array(tones(cosmic_dressing.FLATTENED)[0])
        # Inside the disc beside the scorch, 2.9 m east of the centre.
        inside = sample(11, 1)
        self.assertEqual(inside[3], 255)
        self.assertLess(np.abs(inside[:3] - pale).max(), 12)
        # Untouched meadow between the disc and the ring stays transparent.
        self.assertEqual(sample(16.3, 0)[3], 0)
        # The scorched centre is darker than the flattened stalks.
        self.assertLess(sample(0, -0.2)[:3].sum(), inside[:3].sum() - 120)


def tint(p, colour, box=None):
    """Native positions of a painter's colour about the anchor, as x and y."""
    rgb = np.asarray(p.image)[..., :3]
    y, x = np.nonzero((rgb == tuple(bytes.fromhex(colour.lstrip("#")))).all(axis=2))
    x, y = x / p.d - AX, y / p.d - AY
    if box:
        keep = (x >= box[0]) & (x <= box[2]) & (y >= box[1]) & (y <= box[3])
        x, y = x[keep], y[keep]
    return x, y


def painted(act, phase, density=12):
    p = Paint(density)
    act(p, phase)
    return p


def solid(key, name):
    """Map positions of every opaque pixel a published cell ever shows."""
    loop = CELLS[key][name]
    frame = loop["details"][-1]["groups"][0]["frame"]
    per = loop["density"] * loop["details"][-1]["scale"]
    seen = None
    for pose in poses(loop):
        mask = pose[..., 3] > 200
        seen = mask if seen is None else seen | mask
    y, x = np.nonzero(seen)
    px, py = loop["routes"][0]["point"]
    return (
        px + (frame["left"] + x) / per - loop["anchorX"] / loop["density"],
        py + (frame["top"] + y) / per - loop["anchorY"] / loop["density"],
    )


class Market(unittest.TestCase):
    KEY = "apfel-im-hut"

    @classmethod
    def setUpClass(cls):
        (cls.square,) = [
            Polygon(points)
            for tags, points, _ in json.loads(OSM.read_text())
            if tags.get("amenity") == "marketplace"
        ]
        walks = json.loads((ROOT / "src/data/walks.json").read_text())
        steps = read_poses(ROOT / "public/map/walkers.bin")[:, :2]
        cls.walkers = steps / walks["positionScale"]

    def test_every_stall_and_shopper_stands_on_the_mapped_marketplace(self):
        # A hat hanging from the stand overhangs its foot by a brim's width.
        square = self.square.buffer(0.3)
        for name in CELLS[self.KEY]:
            x, y = solid(self.KEY, name)
            # The lowest opaque pixel of each column touches the paving.
            for column in np.unique(np.round(x)):
                foot = y[np.round(x) == column].max()
                self.assertTrue(
                    square.contains(Point(world((column, foot)))),
                    (name, column, foot),
                )

    def test_gear_on_the_paving_stays_inside_the_marketplace(self):
        px, py = VIEWS[self.KEY]["point"]
        left, top, _, _ = DRESSINGS[self.KEY].area
        path = MAP / scene_dressing.FOLDER / self.KEY / "ground-close.webp"
        with Image.open(path) as image:
            y, x = np.nonzero(np.asarray(image.convert("RGBA"))[..., 3] > 200)
        x = px + left + x / scene_dressing.GROUND_CLOSE
        y = py + top + y / scene_dressing.GROUND_CLOSE
        for column in np.unique(np.round(x)):
            foot = y[np.round(x) == column].max()
            self.assertTrue(
                self.square.contains(Point(world((column, foot)))), (column, foot)
            )

    def test_no_walker_passes_through_a_stall_or_its_customers(self):
        px, py = VIEWS[self.KEY]["point"]
        near = self.walkers[
            (np.abs(self.walkers[:, 0] - px - 20) < 80)
            & (np.abs(self.walkers[:, 1] - py + 15) < 50)
        ]
        # The footpath and the pavement do pass the square.
        self.assertGreater(len(near), 100)
        closest = np.inf
        for name in CELLS[self.KEY]:
            x, y = solid(self.KEY, name)
            for wx, wy in near:
                column = np.abs(x - wx) < 1.5
                # A walker is 3 native pixels wide and 6.2 tall above the feet.
                body = column & (y < wy) & (y > wy - 6.2)
                self.assertFalse(body.any(), (name, wx - px, wy - py))
                ahead = y[column & (y >= wy)]
                if len(ahead):
                    closest = min(closest, ahead.min() - wy)
        # The nearest head in the market is 0.85 m in front of a walker's feet.
        self.assertGreater(closest, 2.0)

    def test_stalls_match_the_apple_stall_and_a_real_market(self):
        apple = Paint(12)
        market_scene.awning(apple)
        left, _, right, _ = apple.image.getbbox()
        reference = (right - left) / 12
        roof = Paint(12)
        market_dressing.awning(
            roof, -0.4, 9.4, -market_dressing.EAVE, ("#d99a3a", "#ffffff")
        )
        left, _, right, _ = roof.image.getbbox()
        # The same awning as the apple stall's, give or take a stripe.
        self.assertAlmostEqual((right - left) / 12, reference, delta=0.95)
        stall = Paint(12)
        market_dressing.bakery(stall, -4.5, 0)
        market_dressing.bakery_front(stall, -4.5, 0)
        # Posts 2.4 m apart, which is a common 2.5 m market stall.
        posts, _ = tint(stall, WOOD, (-5, -4, 5, -3.5))
        self.assertAlmostEqual(np.ptp(posts) / 3.8, 2.4, delta=0.1)
        # The valance hangs 2.4 m above the paving and the eave is at 2.5 m.
        _, stripes = tint(stall, "#d99a3a")
        self.assertAlmostEqual(-stripes.max() / 2.99, 2.4, delta=0.08)
        # The cloth apron ends at the board, 0.87 m up.
        _, apron = tint(stall, "#b7773f")
        self.assertAlmostEqual(-apron.min() / 2.99, 0.87, delta=0.05)
        van = Paint(12)
        market_dressing.trailer(van, -6, 0)
        x, y = tint(van, "#f1ead8")
        self.assertAlmostEqual(np.ptp(x) / 3.8, 3.0, delta=0.1)
        self.assertAlmostEqual(-y.min() / 2.99, 2.9, delta=0.1)

    def test_parked_bicycles_are_life_size(self):
        p = Paint(12)
        market_dressing.bike(p, 0, 0, "#3f6fa8")
        left, top, right, bottom = p.image.getbbox()
        self.assertAlmostEqual((right - left) / 12 / 3.8, 1.7, delta=0.1)
        # The handlebar is 1.05 m above the paving.
        self.assertAlmostEqual((bottom - top) / 12 / 2.99, 1.05, delta=0.08)
        # The front tyre is 0.66 m across and as tall.
        x, y = tint(p, INK, (0.6, -2.0, AX, 0.2))
        self.assertAlmostEqual(np.ptp(x) / 3.8, 0.66, delta=0.03)
        self.assertAlmostEqual(np.ptp(y) / 2.99, 0.66, delta=0.03)

    def test_the_cheese_trailer_sells_the_wedge_the_saucer_takes(self):
        self.assertIs(market_dressing.emmental, cosmic_scenes.emmental)
        with_wedge = painted(market_dressing.bakery_row, 0)
        x, y = tint(with_wedge, cosmic_scenes.CHEESE)
        # It lies at the right end of the display shelf, 1.4 m up.
        self.assertGreater(len(x), 40)
        self.assertTrue(5.5 < x.mean() < 7.5, x.mean())
        self.assertAlmostEqual(-y.mean() / 2.99, 1.5, delta=0.2)

    def test_a_shopper_tries_on_the_helpers_straw_hat(self):
        # The brim that the shopper holds, right of the table's stacks.
        def brim(phase):
            hat = painted(market_dressing.hat_stand, phase)
            _, y = tint(hat, market_dressing.BRIM, (5.5, -12, 11, 3))
            return y.mean()

        on_the_head, in_the_hand = brim(0.5), brim(0.0)
        # Raised 0.8 m from the hand to the crown of the head, 1.9 m up.
        self.assertLess(on_the_head, in_the_hand - 2.2)
        self.assertAlmostEqual(on_the_head, 2.2 - 5.7, delta=0.25)
        # It is the hat of the apple stall's helper: same brim and ribbon.
        helper = painted(market_scene.market, 0)
        _, brims = tint(helper, market_dressing.BRIM)
        self.assertGreater(len(brims), 0)
        self.assertIs(market_dressing.RIBBON, market_scene.RIBBON)
        _, ribbon = tint(
            painted(market_dressing.hat_stand, 0.5),
            market_scene.RIBBON,
            (5.5, -12, 11, 3),
        )
        self.assertGreater(len(ribbon), 0)

    def test_the_bag_of_rolls_passes_from_the_baker_to_the_basket(self):
        track = []
        for frame in range(48):
            bag = painted(market_dressing.bakery_row, frame / 48)
            x, y = tint(bag, market_dressing.BAG)
            track.append((x.mean(), y.mean()) if len(x) else None)
        seen = [spot for spot in track if spot]
        # In sight from the shelf to the basket, gone while the baker waits.
        self.assertTrue(20 <= len(seen) <= 34, len(seen))
        self.assertIsNone(track[0])
        self.assertIsNone(track[-1])
        # It starts in the baker's hand behind the counter.
        self.assertLess(seen[0][0], -8.0)
        # It ends over the basket on the shopper's far arm, below the counter.
        self.assertTrue(-6.0 < seen[-1][0] < -2.5, seen[-1])
        self.assertGreater(seen[-1][1], -market_dressing.COUNTER)
        self.assertLess(max(math.dist(a, b) for a, b in pairwise(seen)), 1.0)

    def test_the_terrier_jumps_for_the_sausages_and_never_reaches_them(self):
        nose = []
        for frame in range(48):
            dog = painted(market_dressing.sausage_row, frame / 48)
            _, y = tint(dog, "#e6dccb")
            nose.append(y.min())
        _, rail = tint(painted(market_dressing.sausage_row, 0), "#8a3a2c")
        # Two jumps of half a metre in the loop, both a metre short.
        self.assertAlmostEqual((max(nose) - min(nose)) / 2.99, 0.5, delta=0.1)
        self.assertGreater(min(nose) - rail.max(), 2.99)
        self.assertLess(abs(nose[0] - nose[-1]), 0.1)


if __name__ == "__main__":
    unittest.main()
