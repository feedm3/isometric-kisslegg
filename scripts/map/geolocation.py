"""Small, local-only WGS84 lookup for the atlas camera and surveyed ground."""

import json

import numpy as np
from lossless_webp import save_lossless_webp
from PIL import Image
from raster import SCALE, D, project
from region_sources import BOUNDS, cells, inverse
from sources import ORIGIN, ROOT, TRANSFORM


def export_location(terrain):
    # Cover the geographic envelope at both extremes of local elevation.
    xy = (
        np.array(
            [
                inverse(x, y, z)
                for x in BOUNDS[::2]
                for y in BOUNDS[1::2]
                for z in (-100, 200)
            ]
        )
        + ORIGIN[:2]
    )
    west, south, east, north = TRANSFORM.transform_bounds(
        *xy.min(axis=0), *xy.max(axis=0), direction="INVERSE"
    )

    def grid(width, height):
        return np.meshgrid(
            np.linspace(west, east, width), np.linspace(north, south, height)
        )

    lon, lat = grid(5, 5)
    x, y = TRANSFORM.transform(lon, lat)
    base = np.stack(project(x - ORIGIN[0], y - ORIGIN[1], 0), axis=-1).round(2)
    # Roughly one elevation sample per 20 metres. The image is fetched only after a location request.
    width, height = np.ceil((xy.max(axis=0) - xy.min(axis=0)) / 20).astype(int) + 1
    lon, lat = grid(width, height)
    x, y = TRANSFORM.transform(lon, lat)
    elevation = terrain.at(x - ORIGIN[0], y - ORIGIN[1])
    offset = int(np.floor(np.nanmin(elevation)))
    step = max(1, int(np.ceil((np.nanmax(elevation) - offset) / 254)))
    values = np.where(
        np.isfinite(elevation), np.rint((elevation - offset) / step), 255
    ).astype(np.uint8)
    save_lossless_webp(
        Image.fromarray(values), ROOT / "public/map/location-terrain.webp"
    )
    metadata = {
        "west": west,
        "east": east,
        "south": south,
        "north": north,
        "camera": base.tolist(),
        "heightOffset": offset,
        "heightStep": step,
        "verticalScale": SCALE * D,
    }
    (ROOT / "src/data/location.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    from region_scene import Terrain
    from region_sources import prepare

    prepare()
    tiles = cells()
    terrain = Terrain(tiles)
    for e, n in tiles:
        terrain.add(e, n)
    export_location(terrain)
