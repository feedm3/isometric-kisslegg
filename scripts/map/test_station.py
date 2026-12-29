"""Station geometry assumptions behind the cross-track painter order."""

import gzip
import json
import struct
import unittest
from itertools import combinations
from math import ceil

import cv2
import numpy as np
from PIL import Image
from platform_models import platform_ground
from regional_traffic import OUT
from scipy.spatial import cKDTree
from sources import OSM, ROOT
from station import TRACKS, pack_formations, track_line
from test_regional_traffic import shipped_poses
from vehicle_art import DENSITY


def station_poses(assets):
    raw = gzip.decompress((assets / "trains.pack").read_bytes())
    length = struct.unpack_from("<I", raw)[0]
    deltas = np.frombuffer(raw, np.uint8, count=length, offset=4).reshape(-1, 6)
    return deltas.cumsum(axis=0, dtype=np.uint8).view("<i2")


def sprite_bounds(path, cell, width, height, density, left=0, top=0):
    with Image.open(path) as sheet:
        y, x = np.where(np.asarray(sheet.convert("RGBA"))[:, :, 3])
    points = np.column_stack((x % width + left, y % height + top))
    ink = np.stack((points.min(axis=0), points.max(axis=0) + 1))
    return (ink - cell / 2) / density


def all_sprite_bounds(sheet, cell, frame, density, models):
    bounds = [sprite_bounds(sheet, cell, density=density, **frame)]
    for model in models:
        with Image.open(model) as image:
            alpha = image.convert("RGBA").getchannel("A")
            ink = np.asarray(alpha.getbbox()).reshape(2, 2)
            # The close-up crop stays centred on the same ground anchor.
            bounds.append((ink - np.asarray(image.size) / 2) / DENSITY)
    bounds = np.asarray(bounds)
    # Allow for pixels introduced by final canvas resampling.
    return bounds[:, 0].min(axis=0) - 1, bounds[:, 1].max(axis=0) + 1


class StationMasks(unittest.TestCase):
    def test_platform_shadow_keeps_clear_ground_and_a_roof_opening(self):
        cx, cy = 905, 511
        depth = np.full((1000, 1820), -100, np.float32)
        depth[
            cy - 4 * DENSITY : cy + 6 * DENSITY, cx - 7 * DENSITY : cx + 3 * DENSITY
        ] = 12
        depth[cy - DENSITY : cy + DENSITY, cx - DENSITY : cx + DENSITY] = 7
        path = platform_ground(depth, ("ice", False, 254), cx, cy, 7)
        contours = [
            np.fromstring(ring[:-1], dtype=np.float32, sep=" ").reshape(-1, 2)
            for ring in path.split("M")[1:]
        ]

        def clear(x, y):
            return sum(cv2.pointPolygonTest(c, (x, y), False) > 0 for c in contours) % 2

        self.assertTrue(clear(0, 0))
        self.assertTrue(clear(5, 0))
        self.assertFalse(clear(-5, 0))
        self.assertFalse(clear(0, 5))
        self.assertTrue(clear(0, -5))

    def test_only_identical_columns_in_the_same_order_share_storage(self):
        # Two cuts per heading. The second heading faces the other way but
        # passes the same platform. The third reverses the order of the cuts.
        a, b = bytes([1, 2]), bytes([3, 4])
        variants = [
            (1, a),
            (0, b""),
            (0, a),
            (1, b),
            (0, b),
            (2, b),
            (2, a),
            # Same transposed bytes as heading 0, but only one long column.
            (3, bytes([1, 3, 2, 4])),
            (4, b""),
        ]
        poses = np.zeros((len(variants), 3), dtype="<u2")
        poses[:, 2] = np.arange(len(variants))
        raw = gzip.decompress(pack_formations(poses.tobytes(), variants, 5))
        length = struct.unpack_from("<I", raw)[0]
        deltas = np.frombuffer(raw, np.uint8, count=length, offset=4).reshape(-1, 6)
        frames = deltas.cumsum(axis=0, dtype=np.uint8).view("<u2")[:, 2]
        # Each heading retains its own clear variant followed by its cuts.
        self.assertEqual(frames.tolist(), [4, 0, 1, 5, 2, 7, 8, 10, 11])
        self.assertEqual(
            raw[4 + length :],
            struct.pack("<HH4B", 2, 0, 1, 3, 2, 4)
            + struct.pack("<HH", 2, 0)
            + struct.pack("<HH4B", 2, 2, 3, 1, 4, 2)
            + struct.pack("<HH4B", 1, 3, 1, 3, 2, 4)
            + struct.pack("<HH", 0, 4),
        )


class TrackArtwork(unittest.TestCase):
    def test_middle_strips_share_the_cropped_detail_extent_and_transparency(self):
        assets = ROOT / "public/map/station"
        manifest = json.loads((assets / "index.json").read_text())
        for tile in manifest["decor"]:
            if tile["density"] != 16:
                continue
            with (
                self.subTest(file=tile["file"]),
                Image.open(assets / tile["file"]) as detail,
                Image.open(assets / tile["middle"]) as middle,
            ):
                self.assertEqual(detail.size, (16 * tile["width"], 16 * tile["height"]))
                self.assertEqual(middle.size, tuple(ceil(n / 4) for n in detail.size))
                reference = detail.getchannel("A").resize(
                    middle.size, Image.Resampling.BOX
                )
                alpha = middle.getchannel("A")
                self.assertEqual(alpha.getbbox(), reference.getbbox())
                np.testing.assert_array_equal(
                    np.asarray(alpha) > 127, np.asarray(reference) > 127
                )


class PlatformSeparation(unittest.TestCase):
    def test_formations_stay_on_separate_non_crossing_lines(self):
        ways = {
            tags["osm_id"]: points
            for tags, points, _ in json.loads(OSM.read_text())
            if tags.get("railway") == "rail"
        }
        paths = [track_line(ways, ids, kind) for kind, ids, _ in TRACKS]
        for a, b in combinations(paths, 2):
            # Two carriages each occupy up to 1.5 m either side of the centre.
            self.assertGreater(a.distance(b), 3.0)

    def test_platform_order_holds_along_the_baked_approaches(self):
        assets = ROOT / "public/map/station"
        manifest = json.loads((assets / "index.json").read_text())
        poses = station_poses(assets)
        paths = []
        for i, service in enumerate(
            json.loads((ROOT / "src/data/station.json").read_text())["services"]
        ):
            route = manifest["routes"][i * 3]
            start = route["offset"]
            xy = poses[start : start + route["length"], :2].astype(float) / 4
            if xy[0, 0] > xy[-1, 0]:
                xy = xy[::-1]
            self.assertTrue(np.all(np.diff(xy[:, 0]) >= 0))
            paths.append((service["platformY"], xy))
        for (_, back), (_, front) in combinations(sorted(paths, key=lambda p: p[0]), 2):
            x = np.arange(
                max(back[0, 0], front[0, 0]), min(back[-1, 0], front[-1, 0]), 0.5
            )
            self.assertGreater(len(x), 0)
            separation = np.interp(x, front[:, 0], front[:, 1]) - np.interp(
                x, back[:, 0], back[:, 1]
            )
            self.assertGreater(float(separation.min()), 0)

    def test_road_vehicles_do_not_enter_the_train_stacking_contexts(self):
        # A long train's circumscribed circle reaches adjacent roads beside the
        # station. Bound the actual sprite ink on every axis and prove that the
        # station stacking contexts stay disjoint even between sampled poses.
        # The regional level crossings separately share the timed rail reservations.
        root = ROOT / "public/map"
        station = root / "station"
        index = json.loads((station / "index.json").read_text())
        road_index = json.loads((OUT / "index.json").read_text())
        xy = station_poses(station)[:, :2] / 4
        rail_padding = (
            np.max(
                [
                    np.abs(np.diff(xy[offset : offset + length], axis=0)).max(axis=0)
                    for offset, length in (
                        (route["offset"], route["length"]) for route in index["routes"]
                    )
                ],
                axis=0,
            )
            / 2
        )
        art = root / "vehicle-art"
        rail_min, rail_max = all_sprite_bounds(
            station / "trains.webp",
            index["cell"],
            index["frame"],
            index["density"],
            [
                *(art / f"{name}.webp" for name in set(index["models"])),
                *(station / name for name in set(index["platformModels"].values())),
            ],
        )
        cell = road_index["cell"]
        frames = len(road_index["kinds"]) * road_index["headings"]
        road_min, road_max = all_sprite_bounds(
            OUT / "vehicles.webp",
            cell,
            {"width": cell, "height": cell},
            2,
            (art / f"road-{frame}.webp" for frame in range(frames)),
        )
        low = rail_min - road_max - rail_padding
        high = rail_max - road_min + rail_padding
        centre = (low + high) / 2
        rail_poses = np.unique(xy, axis=0)
        rail_left, rail_right = xy.min(axis=0), xy.max(axis=0)
        checked = 0
        for pack, lane, road_poses, *_ in shipped_poses():
            road_padding = np.abs(np.diff(road_poses, axis=0)).max(axis=0) / 2
            if np.any(
                road_poses.max(axis=0) < rail_left + low - road_padding
            ) or np.any(road_poses.min(axis=0) > rail_right + high + road_padding):
                continue
            half_box = (high - low) / 2 + road_padding
            anchors = cKDTree(rail_poses / half_box)
            distance = anchors.query((road_poses - centre) / half_box, p=np.inf)[0]
            self.assertGreater(float(distance.min()), 1, (pack, lane["name"]))
            checked += 1
        self.assertGreater(checked, 0)
