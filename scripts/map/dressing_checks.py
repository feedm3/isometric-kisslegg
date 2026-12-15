"""Measures shared by the tests of dressed scenes: sites, sizes and timing."""

import json

import numpy as np
import scene_dressing
from encounters import DRESSINGS, SCENES
from neighbourhood_art import Paint
from PIL import Image
from shapely import Point
from sources import OSM
from test_scene_dressing import CELLS, MAP, VIEWS, painted, solid, tint
from venue_survey import world

SITES = {scene[0]: scene[3] for scene in SCENES}
CENTRE = json.loads(OSM.read_text())


def feet(key):
    """World positions where the published cells and ground props stand."""
    points = []
    for name in CELLS[key]:
        x, y = solid(key, name)
        for column in np.unique(np.round(x)):
            points.append((name, column, y[np.round(x) == column].max()))
    if DRESSINGS[key].ground:
        px, py = VIEWS[key]["point"]
        left, top, _, _ = DRESSINGS[key].area
        path = MAP / scene_dressing.FOLDER / key / "ground-close.webp"
        with Image.open(path) as image:
            y, x = np.nonzero(np.asarray(image.convert("RGBA"))[..., 3] > 200)
        x = px + left + x / scene_dressing.GROUND_CLOSE
        y = py + top + y / scene_dressing.GROUND_CLOSE
        for column in np.unique(np.round(x)):
            points.append(("ground", column, y[np.round(x) == column].max()))
    return [(name, Point(world((x, y))[:2])) for name, x, y in points]


def size(artist, *args):
    """Width and height of a painted prop in native pixels, without shadow."""
    p = Paint(12)
    artist(p, *args)
    left, top, right, bottom = p.image.getbbox()
    return (right - left) / 12, (bottom - top) / 12


def track(act, colour, box, pick=np.min):
    """One coordinate summary of a colour for each of the 48 poses."""
    values = []
    for frame in range(48):
        _, y = tint(painted(act, frame / 48), colour, box)
        values.append(pick(y))
    return np.array(values)
