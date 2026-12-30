"""Measured road ends, boarding loops and verges from the Kißlegg DOP20."""

import gzip
import json

import numpy as np
from roads import ORDER, surfaces
from shapely import LineString, Polygon, get_parts, union_all
from sources import ROOT


def road_beds(sites):
    """Use the same joined ribbons as the base map, including footpaths."""
    ids = {key for site in sites for key in site["ways"]}
    beds = {}
    through = []
    with gzip.open(ROOT / "data/osm/region.json.gz") as source:
        for tags, parts in json.load(source):
            key = tags.get("osm_id")
            if key not in ids:
                continue
            strips = []
            for kind, xy in surfaces(tags, parts[0]):
                if kind == "mark":
                    continue
                strip = Polygon(xy).buffer(0)
                strips.append(strip)
                if kind == "arterial":
                    through.append(strip)
            beds[key] = union_all(strips)
    return beds, union_all(through)


def paint():
    """Flat road polygons for both the town and regional ground passes."""
    sites = json.loads((ROOT / "data/side-streets.json").read_text())
    beds, through = road_beds(sites)
    layers = {kind: [] for kind in ORDER}

    def add(kind, area):
        # The regional rasterizer consumes one simple ring per road.
        if area.interiors or not area.is_valid:
            raise ValueError(f"Expected a simple road ring at {area.bounds}")
        layers[kind].append(np.asarray(area.exterior.coords)[:-1])

    for site in sites:
        openings = union_all([beds[k] for k in site["ways"]])
        for kind, points in site["areas"]:
            if kind == "mark":
                stripe = LineString(points).buffer(
                    0.08, cap_style="flat", join_style="mitre"
                )
                add(kind, stripe)
                continue
            area = Polygon(points)
            if kind in {"local", "shared"}:
                # The town paints these after all roads. Cut back the kerb
                # at each mouth to avoid a bar across the old carriageway.
                rim = area.buffer(0.20, join_style="mitre", mitre_limit=2)
                for piece in get_parts(rim - openings):
                    if (piece - area).area > 0.02:
                        add("curb", piece)
            if kind == "island-grass":
                add("kerb-light", area.buffer(0.20, join_style="mitre"))
            # Keep the original arterial surface and dashes visible over
            # the two stop approaches, just as in the regional layer order.
            for part in get_parts(area - through):
                add(kind, part)

    for kind, rings in layers.items():
        for points in rings:
            yield kind, points
