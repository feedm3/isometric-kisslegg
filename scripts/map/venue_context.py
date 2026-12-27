"""Public venue grounds fitted to addressed LoD2 buildings and DOP20 (docs/place-context.md)."""

import json
from functools import cache

import numpy as np
from raster import HEIGHT, WIDTH, ground, project
from shapely import Point, Polygon
from sources import CACHE, ROOT
from venue_survey import foreground, pixel

# Local east/north metres. Rings separate each facility's outdoor areas from
# neighbouring gardens. They trace the illustrated grounds, not legal parcels.
SITES = (
    (
        "bahnsteig-wartezeit",
        "Bahnhof Kißlegg · Mittelbahnsteig",
        16,
        (24, 739.5),
        # Station forecourt by the addressed building DEBW_001000dhiq7.
        [(-12, 704), (100, 698), (103, 724), (-12, 732)],
    ),
    (
        "musikheim-probenpause",
        "Musikheim · Zaisenhofen",
        17,
        (1048.5, -1319),
        # DEBW_001000dhiXR, paved strip on the east side of the rehearsal room.
        [(1013, -1329), (1052, -1329), (1052, -1315), (1044, -1303), (1020, -1304)],
    ),
    (
        "seniorenzentrum-lesepause",
        "Seniorenzentrum Kißlegg · Garten",
        18,
        (126.6, -341),
        # DEBW_001000sZuFz, loop with seats in the eastern garden.
        [(86, -408), (116, -408), (139, -334), (139, -315), (84, -315), (84, -405)],
    ),
    (
        "ulrichspark-gartenrunde",
        "Haus der Pflege Ulrichspark · Vorplatz",
        19,
        (214.5, 153.8),
        # DEBW_001000dhitd, accessible paved space by the planted island.
        [
            (176, 142),
            (208, 127),
            (251, 157),
            (257, 204),
            (240, 240),
            (195, 234),
            (175, 187),
        ],
    ),
)


@cache
def platforms():
    return {
        tags["osm_id"]: Polygon(coords)
        for tags, coords, _ in json.loads((ROOT / "data/osm/centre.json").read_text())
        if tags.get("railway") == "platform"
        and tags.get("osm_id") in {120328707, 215656724}
    }


def venue_exclusions():
    return [Polygon(ring) for *_, ring in SITES] + list(platforms().values())


def venue_discoveries():
    height = np.load(CACHE / "town-height.npy", mmap_mode="r")
    depth = np.load(CACHE / "town-depth.npy", mmap_mode="r")
    density = depth.shape[1] // WIDTH
    sites = []
    for ident, location, style, (x, y), ring in SITES:
        support = platforms()[120328707] if style == 16 else Polygon(ring)
        if not support.buffer(-1.6).covers(Point(x, y)):
            raise ValueError(f"{ident} must stand within its venue, away from the edge")
        u, v = pixel((x, y))
        if 0 <= u < WIDTH and 0 <= v < HEIGHT and max(abs(x), abs(y)) < 999:
            z = ground(height, x, y)
            u, v = project(x, y, z)
            crop = depth[
                int(density * (v - 8)) : int(density * (v + 4)) + 1,
                int(density * (u - 5)) : int(density * (u + 7)) + 1,
            ]
            if crop.max() > z + 0.45:
                raise ValueError(f"{ident} is occluded in town scenery")
        u, v = round(float(u) * 4) / 4, round(float(v) * 4) / 4
        if (
            foreground(u, v, np.arange(-5, 7.51, 0.5), np.arange(-8, 4.51, 0.5)).max()
            > -9999
        ):
            raise ValueError(f"{ident} is occluded in regional scenery")
        sites.append(
            {
                "id": ident,
                "location": location,
                "styleIndex": style,
                "point": [u, v],
                "phaseByte": (style * 53) % 256,
            }
        )
    return sites
