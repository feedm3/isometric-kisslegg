"""Paint fields and open channels once, in local survey metres, for all zoom levels."""

import gzip
import json
from collections import Counter
from functools import cache

import ground_surfaces
import numpy as np
import wetlands
from shapely import LineString, Point, Polygon, STRtree, get_parts, union_all
from sources import ROOT

# The more yellow end of the ramp represents brighter summer fields. Mowing
# bands differ by only a few values to avoid visual noise in the overview.
FIELDS = {
    f"field-{i}": colour
    for i, colour in enumerate(
        ("#9fb97c", "#a7bf80", "#afc684", "#b8cb89", "#c1cf8e", "#cbd092", "#d4ce90")
    )
}
BANKS = {
    "stream-edge": "#8ca46e",
    "stream-bank": "#769874",
    "brook": "#72adb0",
    "swale": "#9eb779",
    "drain": "#86a276",
}
PONDS = {
    "sedge": "#aeb86f",
    "sedge-shade": "#919e5b",
    "pond-edge": "#8abbab",
    "pond": "#70b5bf",
    "pond-deep": "#68aebe",
    "floating": "#83af80",
    "floating-light": "#a5c473",
    "pad": "#c7ce79",
    "pad-shade": "#7aa46a",
}


@cache
def survey():
    return json.loads(gzip.decompress((ROOT / "data/countryside.json.gz").read_bytes()))


def rings(group, shape, minimum=0):
    for p in get_parts(shape):
        if p.geom_type == "Polygon" and p.area > minimum:
            yield group, [list(r.coords) for r in (p.exterior, *p.interiors)]


def fields():
    for green, warm, normal, outline in survey()["fields"]:
        level = int(np.clip(round(2.4 + (green - 115) / 8 + (warm - 8) / 9), 0, 5))
        yield f"field-{level}", outline
        if normal is None:
            continue
        shape = Polygon(outline[0], outline[1:]).buffer(-3, join_style="mitre")
        if shape.is_empty:
            continue
        # The dominant gradient is perpendicular to the actual swaths. Keep
        # their illustrated spacing broad even for closely planted crops.
        theta = np.radians(normal)
        across = np.array([np.cos(theta), np.sin(theta)])
        along = np.array([-across[1], across[0]])
        points = np.asarray(outline[0])
        lo, hi = np.min(points @ along) - 1, np.max(points @ along) + 1
        for d in np.arange(np.min(points @ across) + 6, np.max(points @ across), 14):
            strip = Polygon(
                [
                    across * i + along * j
                    for i, j in [(d, lo), (d + 6, lo), (d + 6, hi), (d, hi)]
                ]
            )
            yield from rings(
                f"field-{level + 1}", strip.intersection(shape).simplify(0.6), 30
            )


@cache
def field_surfaces():
    return ground_surfaces.indexed(list(fields()))


@cache
def bodies():
    # Retain small mapped pools as well as lakes. Floating or emergent plants
    # already painted over a lake count as part of its shore.
    data = json.loads(gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes()))
    lakes = []
    for tags, outline in data:
        if tags.get("natural") == "water" and len(outline[0]) >= 4:
            lakes.append(Polygon(outline[0], outline[1:]).buffer(0))
    return STRtree(lakes)


@cache
def lautersee():
    site = Point(-1046, -1555)
    water = bodies()
    (i,) = water.query(site, predicate="within")
    return water.geometries[i]


def is_pond_margin(outline):
    outer = Polygon(outline[0])
    return (
        len(outline) > 1
        and outer.contains(lautersee().centroid)
        and outer.area < 2 * lautersee().area
    )


def ponds():
    # DOP20 shows a ring of vegetation floating inside the Lautersee, with
    # a narrow open-water channel on the west and a larger central pool.
    water = lautersee()
    open_water = water.difference(wetlands.stands())
    rng = np.random.default_rng(319)
    # Low clumps at the irregular landward edge of the wetland.
    margin = water.buffer(40).intersection(wetlands.stands()).difference(water)
    lo, so, hi, no = margin.bounds
    for x, y in rng.uniform([lo, so], [hi, no], (410, 2)):
        if not margin.contains(Point(x, y)):
            continue
        width = rng.uniform(0.65, 1.9)
        yield from rings("sedge-shade", Point(x, y).buffer(width, quad_segs=2))
        yield from rings(
            "sedge", Point(x - 0.23, y + 0.15).buffer(width * 0.79, quad_segs=2)
        )
    yield from rings("pond-edge", water)
    for distance, group in [(2.1, "pond"), (9, "pond-deep")]:
        yield from rings(group, open_water.buffer(-distance).simplify(0.7), 15)
    plants = water.intersection(wetlands.stands())
    yield from rings("floating", plants.simplify(0.65), 7)
    yield from rings("floating-light", plants.buffer(-1.6).simplify(0.65), 8)
    # A few broken clusters evoke the floating leaves visible in the
    # orthophoto. Keep them inside the plant belt, clear of the two actors.
    w, s, e, n = plants.bounds
    for x, y in rng.uniform([w, s], [e, n], (550, 2)):
        if not plants.contains(Point(x, y)):
            continue
        r = rng.uniform(0.36, 1.1)
        group = "pad" if rng.random() < 0.54 else "pad-shade"
        yield from rings(group, Point(x, y).buffer(r, quad_segs=2))


def ribbon(line, radius, ends, signal=None):
    # Taper isolated heads into the grass. Shared endpoints and mouths keep
    # round overlapping caps, even where an axis crosses a survey boundary.
    if not any(ends) and signal is None:
        return line.buffer(radius, quad_segs=2)
    xy = np.asarray(line.coords)
    delta = np.diff(xy, axis=0)
    lengths = np.linalg.norm(delta, axis=1)
    along = np.r_[0, np.cumsum(lengths)]
    taper = min(28 if signal else radius * 13, line.length * 0.42)
    extra = [(taper if i == 0 else line.length - taper) for i in range(2) if ends[i]]
    distances = np.unique(np.r_[along, extra])
    xy = np.column_stack([np.interp(distances, along, c) for c in xy.T])
    direction = np.diff(xy, axis=0)
    direction /= np.maximum(np.linalg.norm(direction, axis=1, keepdims=True), 1e-8)
    normals = direction[:, ::-1] * [-1, 1]
    normal = np.vstack([normals[0], normals[:-1] + normals[1:], normals[-1]])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-8)
    widths = np.full(len(xy), radius, dtype=float)
    if signal:
        widths *= 0.33 + np.interp(distances, along, signal) * 0.095
    if ends[0]:
        widths = np.minimum(widths, radius * distances / taper)
    if ends[1]:
        widths = np.minimum(widths, radius * (line.length - distances) / taper)
    offset = normal * widths[:, None]
    channel = Polygon(np.vstack([xy + offset, (xy - offset)[::-1]])).buffer(0)
    for i, free in enumerate(ends):
        if not free:
            channel = channel.union(Point(xy[-i]).buffer(radius, quad_segs=2))
    return channel


def channels():
    lines = survey()["water"]
    junctions = Counter(tuple(p) for _, _, xy, _ in lines for p in (xy[0], xy[-1]))
    junctions.update(map(tuple, survey()["portals"]))
    water = bodies()
    for _, width, xy, signal in lines:
        # ATKIS uses width classes. The smallest class includes narrow field
        # drains. Keep these muted and considerably thinner than the Ach.
        radius = {3: 0.87, 6: 1.9, 12: 3.3}[width]
        line = LineString(xy) if signal else LineString(xy).simplify(0.32)
        nearby = water.query(line, predicate="dwithin", distance=10)
        lakes = union_all(water.geometries[nearby])
        tips = []
        for p in (xy[0], xy[-1]):
            tips.append(
                junctions[tuple(p)] == 1
                and (lakes.is_empty or lakes.distance(Point(p)) > 1.5)
            )
        # Clip the centre and each bank separately. Surface water must
        # reach the shore, with no dark cap drawn into a pond.
        # At Lautersee the floating leaves hide the channel at the shoreline.
        if not lakes.is_empty and not lakes.contains(lautersee().centroid):
            lakes = lakes.difference(wetlands.stands())
        layers = (
            [("swale", 1.65), ("drain", 0.6)]
            if signal
            else [
                ("stream-edge", radius + 1.25),
                ("stream-bank", radius + 0.55),
                ("brook", radius),
            ]
        )
        for group, r in layers:
            surface = ribbon(line, r, tips, signal)
            if not lakes.is_empty:
                surface = surface.difference(lakes)
            yield from rings(group, surface.simplify(min(0.28, r * 0.34)), 0.1)


@cache
def waterways():
    order = list(BANKS)
    return ground_surfaces.indexed(
        sorted(channels(), key=lambda value: order.index(value[0]))
    )


@cache
def pond_surfaces():
    return ground_surfaces.indexed(list(ponds()))
