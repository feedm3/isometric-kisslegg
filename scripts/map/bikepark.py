"""Project the traced dirt circuits once for both the terrain and the riders."""

import json

import numpy as np
from raster import project
from sources import ORIGIN, ROOT


def park_geometry(terrain, ground):
    routes = []
    for loop in json.loads((ROOT / "data/bikepark.json").read_text())["loops"]:
        xy = np.array(loop["points"]) - ORIGIN[:2]
        # Round the traced bends inside the surveyed corridor.
        for _ in range(2):
            nxt = np.roll(xy, -1, axis=0)
            xy = np.stack(
                (0.75 * xy + 0.25 * nxt, 0.25 * xy + 0.75 * nxt), axis=1
            ).reshape(-1, 2)
        xy = np.vstack((xy, xy[0]))
        x, y = xy.T
        points = np.column_stack(project(x, y, terrain.at(x, y)))
        bounds = (*(points.min(axis=0) - 12), *(points.max(axis=0) + 12))
        ground.add(bounds, ("bike-track", loop["width"], [points]))
        distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
        routes.append(np.round(np.column_stack((points, distance)), 2).tolist())
    return routes
