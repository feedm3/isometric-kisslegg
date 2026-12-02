"""Station geometry assumptions behind the cross-track painter order."""

import gzip
import json
import struct
import unittest
from itertools import combinations

import numpy as np
from PIL import Image
from pose_stream import read_poses
from scipy.spatial import cKDTree
from sources import OSM, ROOT
from station import TRACKS, track_line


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
        data = gzip.decompress((assets / "trains.pack").read_bytes())
        length = struct.unpack_from("<I", data)[0]
        poses = np.frombuffer(data, dtype="<i2", count=length // 2, offset=4).reshape(
            -1, 3
        )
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
        # The station can group cars by track because its drawn silhouettes are
        # disjoint from the town and regional vehicles, even on the nearest approach.
        root = ROOT / "public/map"
        station = root / "station"
        index = json.loads((station / "index.json").read_text())
        data = gzip.decompress((station / "trains.pack").read_bytes())
        count = struct.unpack_from("<I", data)[0] // 2
        xy = np.frombuffer(data, "<i2", count=count, offset=4).reshape(-1, 3)[:, :2] / 4
        anchors = cKDTree(xy)
        roads = root / "road-life"
        road_index = json.loads((roads / "index.json").read_text())

        def radius(path, cell, width, height, left=0, top=0, density=2):
            with Image.open(path) as sheet:
                y, x = np.where(np.asarray(sheet.convert("RGBA"))[:, :, 3])
            # Include the whole outermost pixel and a quarter-pixel pose rounding margin.
            return (
                np.hypot(
                    x % width + left + 0.5 - cell / 2, y % height + top + 0.5 - cell / 2
                ).max()
                / density
                + 1
            )

        rail_radius = radius(station / "trains.png", index["cell"], **index["frame"])
        traffic = json.loads((ROOT / "src/data/atlas.json").read_text())["traffic"]
        town_cars = (
            read_poses(root / "traffic.bin", "<i2")[:, :2] / traffic["positionScale"]
        )
        town_clearance = rail_radius + radius(
            root / "cars.webp",
            traffic["cell"],
            **traffic["frame"],
            density=traffic["density"],
        )
        self.assertGreater(float(anchors.query(town_cars)[0].min()), town_clearance)
        cell = road_index["cell"]
        clearance = rail_radius + radius(roads / "vehicles.webp", cell, cell, cell)
        low, high = xy.min(axis=0) - clearance, xy.max(axis=0) + clearance
        for name, left, top, right, bottom in road_index["patches"]:
            if right < low[0] or left > high[0] or bottom < low[1] or top > high[1]:
                continue
            raw = gzip.decompress((roads / f"{name}.pack").read_bytes())
            header_size = struct.unpack_from("<I", raw)[0]
            start = 4 + header_size
            header = json.loads(raw[4:start])
            poses = np.frombuffer(
                raw, "<i2", count=3 * header["poses"], offset=start
            ).reshape(-1, 3)
            road_xy = header["origin"] + poses[:, :2] / road_index["positionScale"]
            self.assertGreater(float(anchors.query(road_xy)[0].min()), clearance, name)
