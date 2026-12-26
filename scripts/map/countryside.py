"""Paint fields and open channels once, in local survey metres, for all zoom levels."""

import gzip
import json
from collections import Counter, defaultdict
from functools import cache

import ground_surfaces
import numpy as np
import wetlands
from raster import A, B, C, D
from shapely import LineString, Point, Polygon, STRtree, get_parts, union_all
from shapely.affinity import translate
from sources import ROOT

# Green pasture through sunlit hay. The neighbouring tones stay close enough
# that a change within one plot is gentler than a change of crop.
TONES = (
    "#90ae73",
    "#9ab676",
    "#a5be7a",
    "#b1c67f",
    "#becb86",
    "#cacf88",
    "#d7cb87",
    "#e0d38f",
)
FIELDS = {
    f"{layer}-{i}": colour
    for layer in ("field", "patch", "swath", "rut")
    for i, colour in enumerate(TONES)
}
FIELDS.update(
    {
        "stand-edge": "#738f4d",
        "stand-face": "#85a557",
        "stand": "#96b362",
        "stand-shadow": "#89a95a",
        "stand-light": "#a5be73",
    }
)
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
POOLS = {
    "water-fringe": "#92b8a1",
    "water-glass": "#79b6ba",
    "water-blue": "#6fa9b0",
    "water-glint": "#9ccbc5",
    "pond-leaf": "#94ab72",
    "pond-leaf-light": "#aaba70",
    "basin-lip": "#e0d9c6",
    "basin-wall": "#777b73",
    "basin": "#67888a",
    "basin-walk": "#c5c6b7",
}


@cache
def survey():
    return json.loads(gzip.decompress((ROOT / "data/countryside.json.gz").read_bytes()))


def rings(group, shape, minimum=0):
    for p in get_parts(shape):
        if p.geom_type == "Polygon" and p.area > minimum:
            yield group, [list(r.coords) for r in (p.exterior, *p.interiors)]


def swaths(shape, normal, level):
    """Illustrated swaths in the measured direction, stopping at the headland."""
    theta = np.radians(normal)
    across = np.array([np.cos(theta), np.sin(theta)])
    along = np.array([-across[1], across[0]])
    points = np.asarray(shape.exterior.coords)
    lo, hi = np.min(points @ along) - 1, np.max(points @ along) + 1
    interior = shape.buffer(-5, join_style="mitre")

    def band(start, width):
        return Polygon(
            [
                across * i + along * j
                for i, j in [
                    (start, lo),
                    (start + width, lo),
                    (start + width, hi),
                    (start, hi),
                ]
            ]
        ).intersection(interior)

    for i, d in enumerate(
        np.arange(np.min(points @ across) + 6, np.max(points @ across), 14)
    ):
        yield from rings(f"swath-{level + 1}", band(d, 6).simplify(0.6), 30)
        if i % 2:
            for offset in (9, 10.8):
                yield from rings(f"rut-{level - 1}", band(d + offset, 0.43), 6)


def fields():
    levels = []
    for green, warm, _, outline in survey()["fields"]:
        level = int(np.clip(round(2.4 + (green - 115) / 8 + (warm - 8) / 9), 0, 5)) + 1
        levels.append(level)
        field = Polygon(outline[0], outline[1:])
        if field.is_valid:
            yield f"field-{level}", outline
        else:
            # Centimetre rounding can close a very narrow gap in a survey ring.
            yield from rings(f"field-{level}", field.buffer(0))
    for i, shift, contour in survey()["patches"]:
        yield f"patch-{levels[i] + shift}", [contour]
    tall = {i for i, _, _ in survey()["stands"]}
    for i, (_, _, normal, outline) in enumerate(survey()["fields"]):
        if normal is not None and i not in tall:
            level = levels[i]
            yield from swaths(Polygon(outline[0], outline[1:]), normal, level)
    tops = defaultdict(list)
    for i, height, outline in survey()["stands"]:
        # A low illustrated face on the near side, clipped to the survey ring.
        # Move away from the camera by the ground equivalent of the rise.
        stand = Polygon(outline[0], outline[1:])
        # Both painters sample elevation at the vertices. Long chords can
        # bridge a dip where a shorter row follows the slope onto the face.
        yield from rings("stand-edge", stand.segmentize(12))
        for kind, fraction in (("stand-face", 0.38), ("stand", 0.85)):
            shift = fraction * height * D / C
            crown = stand.intersection(translate(stand, shift * B, shift * A))
            yield from rings(kind, crown.segmentize(12))
            if kind == "stand":
                tops[i].append(crown)
    # Keep a narrow uncut lip around the top, including at the short ends.
    crowns = {
        i: union_all(parts).buffer(-0.25, quad_segs=2) for i, parts in tops.items()
    }
    for i, sign, run in survey()["rows"]:
        if i in tall:
            kind = "stand-light" if sign > 0 else "stand-shadow"
            row = crowns[i].intersection(Polygon(run))
            yield from rings(kind, row.segmentize(12), 1)
        else:
            group = "swath" if sign > 0 else "rut"
            yield f"{group}-{levels[i] + sign}", [run]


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


def pool_at(x, y):
    water = bodies()
    (i,) = water.query(Point(x, y), predicate="within")
    return water.geometries[i]


@cache
def lautersee():
    return pool_at(-1046, -1555)


def small_waters():
    # Interior witnesses in OSM water rings checked in DOP20. Exclude the
    # three existing lake treatments and ambiguous or completely grassed sites.
    for x, y in (
        (-627, -866),
        (91, 329),
        (-1624, 1159),
        (1174, -3453),
        (941, -3238),
        (976, -3096),
        (-977, -3086),
        (-989, -3210),
        (-1634, 61),
        (152, -4074),
        (462, -4430),
        (-1439, -4336),
        (-2920, -2034),
        (1691, 1177),
        (101, 203),
    ):
        pond = pool_at(x, y)
        # Tree crowns can overhang the shore. Keep the infrared colour
        # within the fringe and leave the middle open for the water scenes.
        leaves = wetlands.observed(pond).difference(pond.buffer(-3.2))
        water = pond.difference(leaves)
        yield from rings("water-fringe", pond)
        yield from rings("water-glass", water.buffer(-1.5).simplify(0.55), 12)
        yield from rings("water-blue", water.buffer(-5).simplify(0.65), 25)
        yield from rings("pond-leaf", leaves.simplify(0.4), 6)
        yield from rings("pond-leaf-light", leaves.buffer(-0.75).simplify(0.25), 6)
        # Break up open water with a few short horizontal brush strokes.
        from raster import A, B

        rng = np.random.default_rng(abs(x * 13 + y))
        clear = water.buffer(-4)
        for centre in rng.uniform(
            pond.bounds[:2], pond.bounds[2:], (round(pond.area / 150), 2)
        ):
            if not clear.contains(Point(centre)):
                continue
            half = np.array([A, -B]) * rng.uniform(0.6, 1.65)
            glint = LineString([centre - half, centre + half]).buffer(
                0.095, cap_style="flat"
            )
            yield from rings("water-glint", glint)

    # The five OSM water polygons southeast of the village are treatment
    # basins. Their concrete rims and service walks stand out in DOP20.
    for x, y, angle, across in (
        (460, -991, 77, True),
        (474, -1006, -88, False),
        (442, -1010, 30, False),
        (464, -970, -12, True),
        (482, -975, -12, True),
    ):
        basin = pool_at(x, y)
        yield from rings("basin-lip", basin.buffer(0.55))
        yield from rings("basin-wall", basin)
        yield from rings("basin", basin.buffer(-0.45))
        centre = np.asarray(basin.centroid.coords[0])
        a = np.radians(angle)
        vector = np.array([np.cos(a), np.sin(a)]) * 16
        walk = LineString([centre - vector * across, centre + vector]).buffer(1.0)
        yield from rings("basin-walk", basin.intersection(walk))


@cache
def pools():
    return ground_surfaces.indexed(list(small_waters()))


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
