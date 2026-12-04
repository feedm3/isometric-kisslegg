"""Survey evidence for a lawn or a paved court, in local east/north metres."""

import base64
from functools import cache, lru_cache

import cv2
import numpy as np
from ground_surfaces import surfaces
from hardstanding import low_ground
from shapely import Polygon, STRtree
from sources import ORIGIN
from tree_vegetation import vegetation_tiles


@cache
def hardstanding():
    records, _ = surfaces()
    return STRtree([Polygon(rings[0], rings[1:]) for _, rings in records])


@lru_cache(maxsize=12)
def planted_tile(e, n):
    bits = vegetation_tiles().get(f"{e}-{n}")
    if bits is None:
        return np.zeros((1000, 1000), dtype=bool)
    observed = np.unpackbits(np.frombuffer(base64.b64decode(bits), np.uint8)).reshape(
        1000, 1000
    )
    low = low_ground(e, n)
    lawn = observed & low
    # The foot and most of its immediate surroundings must show vegetation;
    # a tree crown or one green pixel on a paved drive is insufficient.
    support = cv2.boxFilter(lawn, cv2.CV_16S, (3, 3), normalize=False)
    return lawn.astype(bool) & (support >= 5)


def planted_ground(xy):
    xy = np.asarray(xy).reshape(-1, 2)
    metres = np.floor(xy + ORIGIN[:2]).astype(int)
    tiles, inverse = np.unique(metres // 1000, axis=0, return_inverse=True)
    result = np.zeros(len(xy), bool)
    for i, (e, n) in enumerate(tiles):
        use = inverse == i
        x, y = (metres[use] % 1000).T
        result[use] = planted_tile(int(e), int(n))[999 - y, x]
    return result
