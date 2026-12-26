"""Compact ground paths and 33 × 33 survey grids shared by map bakers."""

import base64
import re

import numpy as np

PATH_UNITS = 100
# Untextured like material zero, but excluded from the survey used by
# offline actor clearance and the roof mask for the moor mist.
STREET_MATERIAL = -1


def commands(points, close):
    """Keep the original hundredth-pixel rounding before taking differences.

    Each subpath starts at an absolute position. Integer deltas keep even
    long rings exact in the browser's SVG parser. A minus sign separates
    two numbers in SVG, so no additional separator is needed there.
    """
    coords = [
        (round(round(float(x), 2) * PATH_UNITS), round(round(float(y), 2) * PATH_UNITS))
        for x, y in points
    ]
    if close:
        coords.pop()
    x, y = coords[0]
    move = f"M{x} {y}"
    steps = []
    for u, v in coords[1:]:
        steps.extend((str(u - x), str(v - y)))
        x, y = u, v
    line = "l" + " ".join(steps).replace(" -", "-") if steps else ""
    return move + line + ("Z" if close else "")


def shadow_rings(path, units):
    """Restore the packer's closed subpaths for the Burgermoos overlay."""
    for ring in path.split("Z"):
        if not ring:
            continue
        if units == 1:
            yield np.array([pair.split(",") for pair in ring[1:].split()], float)
        else:
            steps = np.array(re.findall(r"-?\d+", ring), int).reshape(-1, 2)
            yield np.cumsum(steps, axis=0) / units


def encode_grid(values):
    """Adjacent survey samples change slowly. Subtract modulo 256."""
    flat = np.asarray(values, np.uint8).ravel()
    delta = np.diff(flat, prepend=np.uint8(0))
    return base64.b64encode(delta).decode()


def height_grid(pack):
    """The first rebake can still read terrain from the previous release."""
    grid = np.frombuffer(base64.b64decode(pack[5][2]), np.uint8)
    if len(pack) > 6:
        grid = np.cumsum(grid, dtype=np.uint8)
    return grid.reshape(33, 33)
