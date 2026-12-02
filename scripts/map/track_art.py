"""Station track materials and metre-based geometry shared by the atlas railways."""

import math

import numpy as np
from shapely import get_coordinates, line_interpolate_point

BALLAST = "#a6a18e"
BED_HALF_WIDTH = 1.54
SLEEPER = "#726f62"
STEEL = "#5f625e"
RAIL_HEAD = "#d1d1bc"


def track_shapes(line, project_xy, chunk_size=None):
    distances = np.linspace(0, line.length, max(2, math.ceil(line.length / 0.72) + 1))
    xy = get_coordinates(line_interpolate_point(line, distances))
    tangent = np.gradient(xy, axis=0)
    normal = tangent[:, ::-1] * [-1, 1] / np.linalg.norm(tangent, axis=1)[:, None]

    def edge(offset):
        return project_xy(xy + offset * normal, distances)

    bed_left, bed_right = edge(BED_HALF_WIDTH), edge(-BED_HALF_WIDTH)
    ties = np.stack((edge(-1.23), edge(1.23)), axis=1)
    rails = [edge(-0.7175), edge(0.7175)]
    stride = chunk_size or len(xy)
    for start in range(0, len(xy) - 1, stride):
        section = slice(start, start + stride + 1)
        yield np.vstack((bed_left[section], bed_right[section][::-1])), BALLAST, True, 1
        # Adjacent strips share their end vertex. Draw each sleeper only once.
        stop = start + stride if start + stride < len(xy) - 1 else len(xy)
        for tie in ties[start:stop]:
            yield tie, SLEEPER, False, 2
        for rail in rails:
            yield rail[section], STEEL, False, 3
            yield rail[section], RAIL_HEAD, False, 1
