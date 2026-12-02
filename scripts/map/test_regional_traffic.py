"""Cross-patch and cross-layer regressions on the assets actually shipped."""

import gzip
import itertools
import json
import struct
import unittest
from collections import defaultdict

import numpy as np
from PIL import Image
from pose_stream import read_poses
from raster import project
from regional_traffic import OUT
from roads import official_corridors
from scipy.spatial import cKDTree
from sources import ROOT


class RegionalTrafficTests(unittest.TestCase):
    def test_both_k8043_lanes_stay_on_the_bridge_across_the_stream(self):
        traffic = json.loads((ROOT / "src/data/atlas.json").read_text())["traffic"]
        poses = (
            read_poses(ROOT / "public/map/traffic.bin")[:, :2]
            / traffic["positionScale"]
        )
        # OSM 215456212 runs north along x=12.6. DGM1 gives the two banks
        # at 4.727 and 4.373 m above the local datum, over a 2 m deep channel.
        north = np.linspace(-15, -2, 24)
        grade = np.interp(north, [-16.5, -0.8], [4.727, 4.373])
        for route, east in zip(traffic["routes"][3:5], (14.35, 10.85), strict=True):
            lane = poses[route["offset"] : route["offset"] + route["length"]]
            expected = np.column_stack(project(east, north, grade))
            # The shipped poses sample the lane every 32 cm at 1/8 native pixel.
            self.assertLess(cKDTree(lane).query(expected)[0].max(), 0.7)

    def test_published_runs_link_poses_masks_and_phase_across_pack_boundaries(self):
        index = json.loads((OUT / "index.json").read_text())
        cell = index["cell"]
        alpha = np.asarray(Image.open(OUT / "vehicles.webp").convert("RGBA"))[:, :, 3]
        frames = (
            alpha.reshape(-1, cell, 16, cell)
            .transpose(0, 2, 1, 3)
            .reshape(-1, cell, cell)
        )
        mask_sizes = (np.count_nonzero(frames, axis=(1, 2)) + 7) // 8
        runs = defaultdict(list)
        references = set()
        legacy = read_poses(ROOT / "public/map/traffic.bin", "<i2")
        town = json.loads((ROOT / "src/data/atlas.json").read_text())["traffic"]
        tree = cKDTree(legacy[:, :2] / town["positionScale"])
        closest = defaultdict(lambda: float("inf"))
        for name, *_ in index["patches"]:
            raw = gzip.decompress((OUT / f"{name}.pack").read_bytes())
            header_size = struct.unpack_from("<I", raw)[0]
            header = json.loads(raw[4 : 4 + header_size])
            start = 4 + header_size
            poses = np.frombuffer(
                raw, dtype="<i2", count=header["poses"] * 3, offset=start
            ).reshape(-1, 3)
            xy = poses[:, :2].astype(float) / index["positionScale"] + header["origin"]
            clipped = [None, *((i, None) for i in range(len(frames)))]
            cursor = start + len(poses) * 6
            while cursor < len(raw):
                base = raw[cursor]
                size = int(mask_sizes[base])
                clipped.append((base, raw[cursor + 1 : cursor + 1 + size]))
                cursor += 1 + size
            self.assertEqual(cursor, len(raw))
            for lane in header["routes"]:
                if lane["ref"]:
                    references.add(lane["ref"])
                a = lane["offset"]
                b = a + lane["length"] - 1
                state = (
                    lane["total"],
                    lane["phase"],
                    lane["kind"],
                    lane["ref"],
                )
                runs[lane["run"]].append(
                    (
                        lane["first"],
                        lane["length"],
                        state,
                        tuple(xy[a]),
                        tuple(xy[b]),
                        clipped[poses[a, 2]],
                        clipped[poses[b, 2]],
                        name,
                        lane["name"],
                    )
                )
                span = xy[a : b + 1]
                # Other region poses are kilometres away; only near-core samples
                # can approach the old traffic or witness the old fade overlap.
                local = span[
                    (span[:, 0] > -40)
                    & (span[:, 0] < 4136)
                    & (span[:, 1] > -40)
                    & (span[:, 1] < 3112)
                ]
                if len(local):
                    k = lane["kind"]
                    closest[k] = min(closest[k], float(tree.query(local)[0].min()))
        renamed = set()
        cross_pack = 0
        for parts in runs.values():
            parts.sort()
            self.assertEqual(parts[0][0], 0)
            last = parts[-1]
            self.assertEqual(last[0] + last[1], last[2][0])
            for before, after in itertools.pairwise(parts):
                self.assertEqual(before[0] + before[1] - 1, after[0])
                self.assertEqual(before[2], after[2])
                self.assertEqual(before[4], after[3])
                self.assertEqual(before[6], after[5])
                cross_pack += before[7] != after[7]
                if before[8] != after[8]:
                    renamed.add((before[2][-1], before[8]))
                    renamed.add((after[2][-1], after[8]))
        self.assertGreater(cross_pack, 0)
        self.assertIn(("K 7902", "Emmelhofer Straße"), renamed)
        self.assertIn(("L 265", "Hauptstraße"), renamed)
        # K 7995 intersects only the expanded survey perimeter beyond visible terrain.
        self.assertEqual(references, set(official_corridors()[1]) - {"K 7995"})
        for i, k in enumerate(index["kinds"]):
            family = frames[i * index["headings"] : (i + 1) * index["headings"]]
            _, y, x = np.where(family)
            radius = max(
                np.hypot(x - cell / 2 + dx, y - cell / 2 + dy).max() / 2
                for dx in (0, 1)
                for dy in (0, 1)
            )
            self.assertGreater(closest[k], 10 + radius + 3.5, k)
