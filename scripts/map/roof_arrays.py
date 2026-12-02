"""Illustrate the registered DOP20 array fields on their LoD2 roof planes."""

import json
from functools import lru_cache

import numpy as np
from sources import ROOT

GLASS = np.array([65, 80, 97])
DIVIDERS = np.array([125, 139, 148])
TRIANGLES = np.array([[0, 1, 2], [0, 2, 3]])


@lru_cache(maxsize=1)
def array_meshes():
    sites = json.loads((ROOT / "data/roof-arrays.json").read_text())
    meshes = {}
    for seed, site in sites.items():
        faces = meshes[int(seed)] = {}
        for field in site["fields"]:
            a, b, c = np.array(field["corners"])
            across, down = b - a, c - b
            cols, rows = field["grid"]
            target = faces.setdefault(field["face"], [])
            target.append((np.array([a, b, c, a + down]), TRIANGLES, GLASS, 0.16))
            # Each grid line is 7 cm wide on the plan. Combine their quads into one
            # mesh so rural geometry packs keep a small number of draw records.
            strips = []
            for axis, span, count in [(across, down, cols), (down, across, rows)]:
                half = axis * (0.035 / np.linalg.norm(axis))
                for i in range(1, count):
                    start = a + axis * (i / count)
                    strips.extend(
                        (
                            start - half,
                            start + half,
                            start + span + half,
                            start + span - half,
                        )
                    )
            if strips:
                indices = (
                    TRIANGLES + np.arange(0, len(strips), 4)[:, None, None]
                ).reshape(-1, 3)
                target.append((np.array(strips), indices, DIVIDERS, 0.21))
    return meshes
