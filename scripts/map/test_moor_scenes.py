"""Check the visual handoffs and walking clearances of the western miniatures."""

import gzip
import json
import unittest
from random import Random
from unittest.mock import Mock

import numpy as np
from moor_scenes import (
    CART,
    DUCK,
    GINGER,
    SCENES,
    SOCK,
    laundry,
    peat,
    tabby,
    wheel,
)
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, SIZE, Paint
from peat_workings import railway
from PIL import Image, ImageColor
from raster import SCALE, A, B, C, D, project
from region_sources import inverse
from roads import ROAD
from scipy.ndimage import minimum_filter
from shapely import LineString, MultiPoint
from sources import ROOT
from venue_survey import SPAN, cell, foreground, world


def poses(draw):
    for frame in range(48):
        p = Paint(CLOSE)
        draw(p, frame / 48)
        yield p


def motion(draw, *tones):
    """Measure painted centres in camera pixels. Missing colours stay missing."""
    rgb = [ImageColor.getrgb(c) for c in tones]
    tracks = np.full((len(tones), 48, 2), np.nan)
    for frame, p in enumerate(poses(draw)):
        left, top, right, bottom = p.image.getbbox()
        pixels = np.asarray(p.image.crop((left, top, right, bottom)))[:, :, :3]
        for i, colour in enumerate(rgb):
            y, x = np.where((pixels == colour).all(axis=2))
            if len(x):
                tracks[i, frame] = (
                    (x.mean() + left) / CLOSE - AX,
                    (y.mean() + top) / CLOSE - AY,
                )
    return tracks


class MoorScenes(unittest.TestCase):
    def test_artwork_stays_inside_sheet_and_feet_clear_every_path(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            roads = [
                (LineString(rings[0]), ROAD[tags["highway"]] / 2)
                for tags, rings in json.load(source)
                if tags.get("highway") in ROAD
            ]
        for key, _, _, site, _, draw in SCENES:
            with self.subTest(scene=key):
                contact = np.zeros((SIZE * CLOSE,) * 2, bool)
                for p in poses(draw):
                    left, top, right, bottom = p.image.getbbox()
                    self.assertGreater(
                        min(left, top, SIZE * CLOSE - right, SIZE * CLOSE - bottom),
                        CLOSE,
                    )
                    # Ground cover, and upright parts within 12 cm of the
                    # row where they meet the ground.
                    stand = np.asarray(p.stand)
                    rise = stand - 1 - np.arange(SIZE * CLOSE)[:, None]
                    low = (np.asarray(p.height) <= 4) | (
                        (stand > 0) & (rise <= 0.125 * SCALE * D * CLOSE)
                    )
                    contact |= (np.asarray(p.image)[:, :, 3] > 0) & low
                pixels = np.argwhere(contact)[:, ::-1] / CLOSE - (AX, AY)
                offsets = np.array([inverse(x, y, 0) for x, y in pixels]) - inverse(
                    0, 0, 0
                )
                patch = MultiPoint(offsets + site).convex_hull
                self.assertGreater(
                    min(path.distance(patch) - r for path, r in roads), 0.8
                )

    def test_peat_workings_follow_the_clearing_and_leave_tree_crowns_clear(self):
        manifest = json.loads((ROOT / "src/data/encounter-loops.json").read_text())
        cart = manifest["torflore"]
        near_trail = world((-3205.81, 3246.54))
        self.assertLess(
            np.linalg.norm(world(cart["routes"][0]["point"]) - near_trail), 40
        )
        tile = cart["decor"]
        layers = []
        for piece in sorted(cart["decorTiles"], key=lambda entry: entry["left"]):
            with Image.open(ROOT / "public/map" / piece["path"]) as image:
                layers.append(np.asarray(image.getchannel("A")))
        alpha = np.hstack(layers)
        h, w = alpha.shape
        self.assertFalse(alpha[[0, -1], :].any() or alpha[:, [0, -1]].any())
        # Measure actual artwork, excluding padding and faint colour washes.
        y, x = np.where(alpha > 200)
        self.assertGreater(np.ptp(x) * tile["width"] / w, 160)
        self.assertGreater(np.ptp(y) * tile["height"] / h, 110)
        # Exclude the fading ground and measure the actual workings. The
        # former single yard covered about 2,740 square native pixels.
        area = len(x) * tile["width"] * tile["height"] / (w * h)
        self.assertGreater(area, 7500)
        z = foreground(
            tile["left"],
            tile["top"],
            (np.arange(w) + 0.5) * tile["width"] / w,
            (np.arange(h) + 0.5) * tile["height"] / h,
        )
        # The independent survey samples only twice per pixel and includes
        # buried trunk ends. Compare the interiors of the visible crowns.
        crown = minimum_filter(z, size=17) > 23
        self.assertGreater(crown.sum(), 10000)
        self.assertFalse(alpha[crown].any())

    def test_peat_chassis_matches_a_three_metre_wagon_at_both_stops(self):
        # Compare the painted steel beam with the museum wagon's overall
        # length at the loading straight's 12% projected slope.
        heading = np.arctan(0.12 / C)
        along, across = 2.98 * np.cos(heading), 2.98 * np.sin(heading)
        end = project(A * along + B * across, A * across - B * along, 0)
        reference = end[0] - project(0, 0, 0)[0]
        for phase in (0, 33 / 48):
            p = Paint(2 * CLOSE)
            peat(p, phase)
            steel = ImageColor.getrgb("#363539")
            _, x = np.where((np.asarray(p.image)[:, :, :3] == steel).all(axis=2))
            self.assertAlmostEqual((np.ptp(x) + 1) / p.d, reference, delta=0.15)

    def test_track_gauge_and_alignment_through_the_bend(self):
        # Inspect the actual polygons. Each railhead follows its lower edge
        # on the way out and its upper edge on the way back.
        painter = Mock(rng=Random(0))
        railway(painter)
        left, right = [
            np.array(points) / (SCALE, SCALE * C)
            for (points, colour), _ in painter.poly.call_args_list
            if colour == "#d4cdb0"
        ]
        n = len(left) // 2
        inner_left, inner_right = left[n:][::-1], right[:n]
        span = inner_right - inner_left
        np.testing.assert_allclose(np.linalg.norm(span, axis=1), 0.60, atol=0.001)
        centres = (inner_left + inner_right) / 2
        stride = np.linalg.norm(np.diff(centres, axis=0), axis=1)
        np.testing.assert_allclose(stride, 0.125, atol=0.001)
        tangent = centres[2:] - centres[:-2]
        # A chord across a straight-to-arc join differs slightly from the
        # exact tangent. Keep the angular error below a quarter degree.
        along = (span[1:-1] * tangent).sum(axis=1)
        cosine = along / (0.60 * np.linalg.norm(tangent, axis=1))
        self.assertLess(np.max(np.abs(cosine)), np.sin(np.deg2rad(0.25)))

        manifest = json.loads((ROOT / "src/data/encounter-loops.json").read_text())
        anchor = np.array(manifest["torflore"]["routes"][0]["point"])
        col, row = (int(value // SPAN) for value in anchor)
        _, trees, _ = cell(col, row)
        origin = np.array([col, row]) * SPAN - anchor
        scale = np.array([SCALE, SCALE * C])
        trunks = MultiPoint([(origin + (u, v)) / scale for u, v, *_ in trees])
        self.assertGreater(LineString(centres).distance(trunks), 2)

    def test_peat_leaves_cut_is_caught_and_rides_above_the_passenger(self):
        cart, turf, nose = motion(peat, CART, "#bac955", "#fb9181")
        lift = np.flatnonzero(np.isfinite(turf[:, 0]))
        passenger = np.flatnonzero(np.isfinite(nose[:, 0]))
        self.assertLess(turf[lift[0], 0], -2)
        self.assertGreater(turf[lift[0], 1], -1)
        self.assertLess(np.nanmin(turf[: passenger[0], 1]), -6)
        self.assertGreater(len(passenger), 10)
        self.assertGreater(np.ptp(cart[passenger, 0]), 10)
        self.assertLess(np.max(np.abs(nose[passenger, 0] - cart[passenger, 0])), 0.8)
        self.assertTrue(np.all(turf[passenger, 1] < nose[passenger, 1] - 0.7))
        self.assertLess(np.linalg.norm(cart[0] - cart[-1]), 0.1)

    def test_cat_jumps_only_as_the_bale_reverses(self):
        cat, straw = motion(tabby, GINGER, "#efbb50")
        self.assertGreater(np.ptp(straw[:, 0]), 5)
        height = straw[:, 1] - cat[:, 1]
        jump = np.flatnonzero(height > 5)
        self.assertGreater(len(jump), 5)
        self.assertLess(len(jump), 12)
        self.assertTrue(np.all(np.diff(jump) == 1))
        self.assertLessEqual(abs(int(height.argmax()) - int(straw[:, 0].argmax())), 1)
        self.assertLess(np.linalg.norm(cat[-1] - cat[0]), 0.3)

    def test_duck_rises_to_the_left_splashes_to_the_right_then_returns(self):
        duck, drops = motion(wheel, DUCK, "#cefff6")
        x, y = duck.T
        splash = np.flatnonzero(np.isfinite(drops[:, 0]))
        self.assertLess(x.argmin(), y.argmin())
        self.assertGreater(np.ptp(y), 1.4)
        self.assertGreater(np.ptp(x), 2.1)
        self.assertLess(y.argmin(), splash[0])
        self.assertGreater(x[splash[0]], 0.7)
        self.assertLess(np.max(np.linalg.norm(np.diff(duck, axis=0), axis=1)), 0.48)
        self.assertLess(np.linalg.norm(duck[-1] - duck[0]), 0.12)

    def test_mouse_stays_with_its_sock_on_both_sides_of_the_pole(self):
        sock, ears = motion(laundry, SOCK, "#f99e99")
        self.assertLess(ears[:, 0].min(), -2.5)
        self.assertGreater(ears[:, 0].max(), 2.5)
        self.assertLess(np.abs(sock[:, 0] - ears[:, 0]).max(), 1.6)
        self.assertTrue(np.all(ears[:, 1] < sock[:, 1]))
        self.assertLess(np.linalg.norm(ears[-1] - ears[0]), 0.5)
