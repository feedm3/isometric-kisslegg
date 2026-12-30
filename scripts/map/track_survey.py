"""Find stretches of OSM farm tracks with low vegetation between the wheels."""

import gzip
import hashlib
import json
import math
from functools import cache, lru_cache
from itertools import pairwise

import numpy as np
from shapely import (
    LineString,
    Polygon,
    STRtree,
    contains_xy,
    get_coordinates,
    line_interpolate_point,
    make_valid,
    points,
)
from sources import ORIGIN, ROOT

OUTPUT = ROOT / "data/field-tracks.json"
MINIMUM = 36  # metres, with room for two gradual transitions
# The visibly worn lane is offset from the line in the archived imagery
# at Schornreute, Waffenried, Kaibach and beside the railway at Pfaffenweiler.
# Its grassy neighbour is not evidence that the lane itself is grassed.
OFFSET_WAYS = {34254211, 103909034, 141609189, 112716857}


def sources():
    return {
        name: hashlib.sha256((ROOT / "data" / name).read_bytes()).hexdigest()
        for name in (
            "region-survey.json",
            "orthophoto-sources.json",
            "orthophoto-cir-sources.json",
            "osm/region.json.gz",
            "osm/centre.json",
            "countryside.json.gz",
            "hardstanding.json.gz",
            "forecourts.json",
        )
    }


def signature(axis):
    # Town ways can lack OSM IDs. Match every point of the same axis.
    return hashlib.sha256(np.asarray(axis, dtype="<f8").tobytes()).hexdigest()


@cache
def register():
    data = json.loads(OUTPUT.read_text())
    if data["sources"] != sources():
        raise ValueError("Field survey changed. Run scripts/map/track_survey.py")
    return {key: (way, spans, bends) for way, key, spans, bends in data["tracks"]}


def sections(tags, axis, length):
    """Return chainages in the caller's direction, measured from its first point."""
    for reverse in (False, True):
        record = register().get(signature(axis[::-1] if reverse else axis))
        if record:
            way, spans, bends = record
            if tags.get("osm_id", way) != way:
                return None
            clipped = np.minimum(np.asarray(spans), length)
            if reverse:
                return length - clipped[::-1, ::-1], length - np.asarray(bends[::-1])
            return clipped, bends
    return None


@lru_cache(maxsize=12)
def observations(e, n):
    """One-metre RGB and colour-infrared cells, aligned with nDOM1."""
    from hardstanding import low_ground
    from orthophotos import filepath
    from PIL import Image

    with Image.open(filepath(e, n)) as image:
        rgb = image.resize((1000, 1000), Image.Resampling.BOX)
        red, green, blue = np.asarray(rgb, dtype=np.int16).transpose(2, 0, 1)
    with Image.open(filepath(e, n, infrared=True)) as image:
        ir, vr, vg = np.asarray(image, dtype=np.int16).transpose(2, 0, 1)
    # Require both of the vegetation signals used in hardstanding.py.
    leaf = (ir - vr > 24) & (ir > 1.32 * vr) & (ir > 1.24 * vg)
    grass = ((green - red >= 3) & (green - blue >= 12)) | (2 * green - red - blue >= 17)
    neutral = (
        (red > 50)
        & (red < 230)
        & (green - red < 5)
        & (green - blue < 17)
        & (red - blue < 28)
        & (2 * green - red - blue < 12)
        & ~leaf
    )
    low = low_ground(e, n)
    return np.stack((low, low & leaf & grass, low & neutral))


def profile(line, cells):
    # Sample the centre and three metres on either side. Use the same
    # normal on both shoulders even where an OSM vertex falls on a bend.
    distance = np.arange(0.5, line.length, 1)
    before, mid, after = [
        get_coordinates(line_interpolate_point(line, np.maximum(0, distance + d)))
        for d in (-1, 0, 1)
    ]
    normal = (after - before)[:, ::-1] * [-1, 1]
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    xy = mid[:, None, :] + np.arange(-3, 4)[:, None] * normal[:, None, :]
    # Align to the absolute survey grid before assigning a kilometre cell.
    coords = np.floor(xy + ORIGIN[:2]).astype(int)
    east, north = (coords // 1000).transpose(2, 0, 1)
    rows = np.zeros((3, *east.shape), bool)
    for e, n in cells:
        selected = (east == e) & (north == n)
        if selected.any():
            x, y = (coords[selected] % 1000).T
            rows[:, selected] = observations(e, n)[:, 999 - y, x]
    return mid, rows


def runs(mask):
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)


def grass_sections(available, low, green, neutral):
    """Select coherent open stretches, leaving uncertainty in the mapped finish."""
    centre = green[:, 3]
    sides = green[:, :3].any(axis=1) & green[:, 4:].any(axis=1)
    clear = (low[:, 1:6].sum(axis=1) >= 4) & (neutral.sum(axis=1) <= 1)
    visible = centre & sides & clear
    votes = np.convolve(np.pad(visible, 5, mode="edge"), np.ones(11), "valid")
    active = available & (votes >= 6)
    # Join short interruptions only across open ground. A painted yard,
    # branch, bridge approach or drain must still interrupt the two ruts.
    for a, b in runs(~active):
        if (
            a > 0
            and b < len(active)
            and b - a <= 14
            and available[a:b].all()
            and (clear[a:b] & sides[a:b]).mean() > 0.55
        ):
            active[a:b] = True
    return [
        [int(a), int(b)]
        for a, b in runs(active)
        if b - a >= MINIMUM and visible[a:b].mean() >= 0.55
    ]


def height_bends(line, spans, elevation):
    """Keep long OSM straights on the same ground as the regional renderer."""
    xy = np.asarray(line.coords)
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    bends = []
    for a, b in spans:
        # Original vertices already follow the terrain. The intervening
        # profile needs extra points only where the gradient changes.
        stops = np.r_[a, arc[(arc > a) & (arc < b)], min(b, arc[-1])]
        for start, end in pairwise(stops):
            if end - start < 4:
                continue
            samples = np.r_[start, np.arange(math.ceil(start + 1), end - 1, 2), end]
            x, y = [np.interp(samples, arc, col) for col in xy.T]
            heights = elevation(x, y)
            if not np.isfinite(heights).all():
                raise ValueError(f"Missing terrain on field track near {(x[0], y[0])}")
            profile = LineString(np.column_stack((samples, heights)))
            # 7.5 cm of height projects to 0.225 native pixels.
            sparse = profile.simplify(0.075, preserve_topology=False)
            bends.extend(int(s) for s, _ in sparse.coords[1:-1])
    return bends


def survey():
    from countryside import survey as countryside
    from footprint import OUTLINE
    from ground_surfaces import surfaces
    from landscape import material
    from orthophotos import coverage
    from region_scene import Terrain
    from region_sources import inverse
    from roads import ROAD, field_candidate, trail_material

    cells = coverage()
    tiles = {(e - (e - 1) % 2, n - n % 2) for e, n in cells}
    terrain = Terrain(sorted(tiles))
    for e, n in sorted(tiles):
        terrain.add(e, n)
    extent = Polygon([inverse(x, y, 0) for x, y in OUTLINE])
    with gzip.open(ROOT / "data/osm/region.json.gz") as source:
        records = json.load(source)
    roads = [(t, LineString(r[0])) for t, r in records if t.get("highway") in ROAD]
    ways = np.array([t["osm_id"] for t, _ in roads])
    junctions = STRtree([line.buffer(ROAD[t["highway"]] / 2 + 2) for t, line in roads])
    excluded = {
        "commercial",
        "parking",
        "water",
        "residential",
        "pitch",
        "cemetery",
        "wood",
    }
    protected = STRtree(
        [
            make_valid(Polygon(r[0], r[1:])).buffer(2)
            for t, r in records
            if material(t) in excluded and len(r[0]) >= 3
        ]
        + [LineString(r[0]).buffer(4) for t, r in records if t.get("railway") == "rail"]
        + [Polygon(r[0], r[1:]).buffer(2) for _, r in surfaces()[0]]
        + [
            LineString(xy).buffer(width / 2 + 2)
            for _, width, xy, _ in countryside()["water"]
        ]
    )
    for tags, line in roads:
        if (
            not field_candidate(tags, trail_material(tags))
            or tags["osm_id"] in OFFSET_WAYS
            or line.length < MINIMUM
            or not line.is_simple
            or line.is_ring
            or not extent.intersects(line)
        ):
            continue
        mid, rows = profile(line, cells)
        samples = points(mid)
        available = contains_xy(extent, *mid.T)
        hit, _ = protected.query(samples, predicate="intersects")
        available[hit] = False
        hit, other = junctions.query(samples, predicate="intersects")
        available[hit[ways[other] != tags["osm_id"]]] = False
        spans = grass_sections(available, *rows)
        if spans:
            if spans[-1][1] == len(samples):
                spans[-1][1] = math.ceil(line.length)
            bends = height_bends(line, spans, terrain.at)
            yield [tags["osm_id"], signature(line.coords), spans, bends]


if __name__ == "__main__":
    from orthophotos import prepare
    from region_sources import prepare as prepare_survey

    prepare()
    prepare(infrared=True)
    prepare_survey()
    data = {"sources": sources(), "tracks": sorted(survey())}
    OUTPUT.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(f"{len(data['tracks'])} field tracks in {OUTPUT.stat().st_size:,} bytes")
