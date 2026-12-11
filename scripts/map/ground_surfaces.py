"""Read the committed, generalised DOP20 hardstanding in local survey metres."""

import gzip
import json
from functools import lru_cache

from PIL import Image, ImageDraw
from shapely import STRtree, box
from sources import ROOT

COLORS = {
    "hardstanding": "#b2ada0",
    "light-paving": "#c8c3b4",
    "square-paving": "#b1ab9f",
    "apron-concrete": "#c7c3b7",
    "paving-seam": "#a7a598",
}


@lru_cache(maxsize=1)
def surfaces():
    records = json.loads(
        gzip.decompress((ROOT / "data/hardstanding.json.gz").read_bytes())
    )
    for place in json.loads((ROOT / "data/forecourts.json").read_text()):
        records.append([place["material"], place["rings"]])
    return indexed(records)


def indexed(records):
    boxes = []
    for _, rings in records:
        xs, ys = zip(*rings[0])
        boxes.append(box(min(xs), min(ys), max(xs), max(ys)))
    return records, STRtree(boxes)


def paint(image, window, collection=surfaces, colors=COLORS):
    records, index = collection()
    indices = sorted(
        index.query(box(window.west, window.south, window.east, window.north))
    )
    draw = ImageDraw.Draw(image)
    for i in indices:
        kind, rings = records[i]
        outer = [window.point(*xy) for xy in rings[0]]
        if len(rings) == 1:
            draw.polygon(outer, fill=colors[kind])
            continue
        xs, ys = zip(*outer)
        l, t = max(0, min(xs)), max(0, min(ys))
        r, b = min(image.width, max(xs) + 1), min(image.height, max(ys) + 1)
        if l >= r or t >= b:
            continue
        mask = Image.new("1", (r - l, b - t))
        shape = ImageDraw.Draw(mask)
        shape.polygon([(x - l, y - t) for x, y in outer], fill=1)
        for hole in rings[1:]:
            points = [window.point(*xy) for xy in hole]
            shape.polygon([(x - l, y - t) for x, y in points], fill=0)
        image.paste(colors[kind], (l, t, r, b), mask)
