"""Close-up vehicle models. Each requested heading is a single centred, lossless image."""

import math
from functools import cache

import numpy as np
from PIL import Image
from sources import ROOT

DENSITY = 16
DIRECTORY = ROOT / "public/map/vehicle-art"


def save_heading(key, cell, x, y, colours, directory=DIRECTORY):
    # A symmetric crop preserves the ground anchor without a placement manifest.
    half = cell // 2
    rx = max(half - x.min(), x.max() + 1 - half)
    ry = max(half - y.min(), y.max() + 1 - half)
    frame = np.zeros((2 * ry, 2 * rx, 4), dtype=np.uint8)
    frame[y - half + ry, x - half + rx, :3] = colours
    frame[y - half + ry, x - half + rx, 3] = 255
    directory.mkdir(exist_ok=True)
    Image.fromarray(frame).save(directory / f"{key}.webp", lossless=True, method=4)


@cache
def train_art(kind, cab, heading):
    from train_models import CELL, render_carriage

    x, y, _, colours = render_carriage(kind, cab, heading, DENSITY)
    save_heading(f"{kind}-{int(cab)}-{heading}", CELL * DENSITY // 2, x, y, colours)


@cache
def road_art(key, kind, heading, headings, colour):
    from lorry import truck
    from traffic import car

    angle = heading * math.tau / headings
    rgb, z = (
        truck(angle, colour, density=DENSITY)
        if kind == "truck"
        else car(angle, colour, kind == "wagon", density=DENSITY)
    )
    y, x = np.where(z > -99)
    save_heading(key, len(z), x, y, rgb[y, x])
