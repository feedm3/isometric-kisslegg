"""Extrude recently mapped footprints in the same camera as the LoD2 models."""

import hashlib
import json
import zlib
from functools import lru_cache

import numpy as np
from raster import project
from sources import ROOT


def building_survey_digest():
    lock = json.loads((ROOT / "data/region-survey.json").read_text())
    buildings = {key: val for key, val in lock.items() if key.endswith("/buildings")}
    return hashlib.sha256(json.dumps(buildings, sort_keys=True).encode()).hexdigest()


@lru_cache(maxsize=1)
def by_tile():
    data = json.loads((ROOT / "data/building-supplement.json").read_text())
    if data["lod2Digest"] != building_survey_digest():
        raise ValueError(
            "LoD2 sources changed. Reconcile footprints with scripts/map/cadastre.py"
        )
    tiles = {}
    for item in data["footprints"]:
        tiles.setdefault(tuple(item["tile"]), []).append(item)
    return tiles


def models(tile, elevation, bounds):
    for item in by_tile().get(tile, []):
        x, y = item["anchor"]
        base = float(elevation(x, y))
        if not np.isfinite(base):
            raise ValueError(f"Missing ground elevation for {item['id']}")
        top = base + item["height"]
        faces, roof = [], []
        wall_kind = 0 if item["height"] <= 3 else 1
        for points in item["rings"]:
            xy = np.array(points)
            low = np.column_stack((xy, np.full(len(xy), base)))
            high = low.copy()
            high[:, 2] = top
            roof.append(high)
            for i in range(len(xy)):
                j = (i + 1) % len(xy)
                faces.append(
                    (wall_kind, [np.array([low[i], low[j], high[j], high[i]])])
                )
        px, py = project(*np.vstack([roof[0], roof[0] - [0, 0, item["height"]]]).T)
        if (
            px.max() < bounds[0]
            or py.max() < bounds[1]
            or px.min() > bounds[2]
            or py.min() > bounds[3]
        ):
            continue
        faces.append((2, roof))
        yield zlib.crc32(item["id"].encode()), faces, base, top
