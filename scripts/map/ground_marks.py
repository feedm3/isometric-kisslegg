"""Authored marks on the regional ground: pitch lines, goals, hay rows, tracks.

They join a story scene to the next real edge of its site. Coordinates are
metres in the survey's plane, clipped to the mapped outline they belong to,
and are projected onto the surveyed terrain. `vector_region.py --publish`
adds them to the geometry packs of the cells they touch, above the land
cover and below the terrain light, every building, tree and actor. The survey
cache stays free of them. See school_grounds.py for the DOP20-based additions.
"""

import gzip
import json
import math
from functools import cache
from itertools import pairwise

import albert_schweitzer
import numpy as np
import school_grounds
import sun
from raster import project
from scene_dressing import metres
from shapely import LineString, Point, Polygon, box, unary_union
from shapely.affinity import affine_transform
from shapely.geometry.polygon import orient
from sources import OSM, ROOT

CHALK = "#f3f4e8e0"
EARTH = "#a08d62"
# Pitches by a point inside their OSM outline, with the size of the markings
# in metres: the Rötenbacher Straße ground takes a regulation field, the
# Bolzplatz Am Sonnenbühl a kick-about with youth goals.
PITCHES = {
    "beinschuss": {"size": (105.0, 66.0), "goal": (7.32, 2.44, 2.0)},
    "glanzparade": {"size": (105.0, 68.0), "goal": (7.32, 2.44, 2.0)},
    "doppelpass": {"size": (44.6, 23.4), "goal": (3.0, 2.0, 1.2)},
}
LINE = 0.12  # the widest chalk line the laws of the game allow
HAY_BEARING = math.radians(17)
HAY_ROWS = 6.0  # metres between two swaths
HAY = (-30, 47, -33.0)  # ends of the rows and the far edge of the mown strip


@cache
def region():
    with gzip.open(ROOT / "data/osm/region.json.gz") as source:
        return json.load(source)


@cache
def site(key):
    from encounters import SCENES

    return next(scene[3] for scene in SCENES if scene[0] == key)


@cache
def meadow(key):
    (area,) = [
        Polygon(rings[0], rings[1:])
        for tags, rings in region()
        if tags.get("landuse") == "meadow"
        and len(rings[0]) > 3
        and Polygon(rings[0], rings[1:]).contains(Point(site(key)))
    ]
    return area


@cache
def outline(key):
    """The four corners of a surveyed pitch, long side first."""
    if key == "beinschuss":
        return np.array(school_grounds.FIELD)
    (points,) = [
        points[:4]
        for tags, points, _ in json.loads(OSM.read_text())
        if tags.get("leisure") == "pitch"
        and Polygon(points).contains(Point(site(key)))
    ]
    points = np.array(points)
    if np.hypot(*(points[1] - points[0])) < np.hypot(*(points[2] - points[1])):
        points = np.roll(points, -1, axis=0)
    return points


@cache
def frame(key):
    """Centre and unit vectors along and across a surveyed pitch."""
    a, b, c, _ = outline(key)
    along = (b - a) / np.hypot(*(b - a))
    across = (c - b) / np.hypot(*(c - b))
    return (a + c) / 2, along, across


def placed(shape, key):
    """A shape in metres about a pitch's centre, in the survey's plane."""
    (x, y), (ax, ay), (bx, by) = frame(key)
    return affine_transform(shape, [ax, bx, ay, by, x, y])


def goal_line(key, end):
    """Midpoint of a goal line, and the directions out of the pitch and along it."""
    centre, along, across = frame(key)
    half = PITCHES[key]["size"][0] / 2
    return centre + end * half * along, end * along, across


def lines(key):
    """The chalk of one pitch as a single area in the survey's plane."""
    length, width = PITCHES[key]["size"]
    x, y = length / 2, width / 2
    half = LINE / 2
    # Lines belong to the areas they bound: the outer edge is the measure.
    parts = [
        box(-x, -y, x, y) - box(-x + LINE, -y + LINE, x - LINE, y - LINE),
        box(-half, -y, half, y),
    ]

    def ring(point, radius, quad=24):
        disc = Point(point)
        return disc.buffer(radius, quad) - disc.buffer(radius - LINE, quad)

    regulation = length > 90
    parts.append(ring((0, 0), 9.15 if regulation else 3.0))
    parts.append(Point(0, 0).buffer(0.16, 3))
    if regulation:
        for end in (-1, 1):
            for depth, wide in ((16.5, 40.32), (5.5, 18.32)):
                inner = end * (x - depth)
                a, b = sorted((end * x, inner))
                area = box(a, -wide / 2, b, wide / 2)
                parts.append(
                    area - area.buffer(-LINE, join_style="mitre")
                )
            spot = end * (x - 11)
            parts.append(Point(spot, 0).buffer(0.16, 3))
            a, b = sorted((end * (x - 16.5), 0))
            parts.append(ring((spot, 0), 9.15) & box(a, -20, b, 20))
            for side in (-1, 1):
                parts.append(ring((end * x, side * y), 1.0, 6) & box(-x, -y, x, y))
    return placed(unary_union(parts), key)


def blot(x, y, rx, ry, seed, steps=40):
    """An uneven worn patch."""
    ring = []
    for i in range(steps):
        a = math.tau * i / steps
        r = 1 + 0.13 * math.sin(3 * a + seed) + 0.08 * math.sin(5 * a + 2 * seed)
        ring.append((x + rx * r * math.cos(a), y + ry * r * math.sin(a)))
    return Polygon(ring)


def pitch(key):
    """Mowing stripes, worn goal mouths and chalk, from the ground up."""
    length, width = PITCHES[key]["size"]
    wide = PITCHES[key]["goal"][0]
    field = box(-length / 2, -width / 2, length / 2, width / 2)
    marks = []
    if length > 90:
        step = length / 20
        stripes = [
            box(-length / 2 + i * step, -width / 2, -length / 2 + (i + 1) * step, width / 2)
            for i in range(0, 20, 2)
        ]
        marks.append(("#dcebb41f", placed(unary_union(stripes), key)))
    for size, tone in ((1.0, "33"), (0.74, "33"), (0.46, "40")):
        mouths = [
            blot(end * (length / 2 - 1.0 * size), 0, 2.0 * size, 0.58 * wide * size, end)
            for end in (-1, 1)
        ]
        kick = blot(0, 0, 1.5 * size, 1.2 * size, 2.0)
        marks.append((EARTH + tone, placed(unary_union([*mouths, kick]) & field, key)))
    marks.append((CHALK, lines(key)))
    return marks


def rod(a, b, radius):
    """The four sides of a square bar, as local quads with their outward normal."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    axis = (b - a) / np.linalg.norm(b - a)
    u = np.cross(axis, (0, 0, 1) if abs(axis[2]) < 0.9 else (1, 0, 0))
    u *= radius / np.linalg.norm(u)
    v = np.cross(axis, u)
    corners = [u + v, u - v, -u - v, v - u]
    return [
        (np.array([a + c, a + d, b + d, b + c]), c + d)
        for c, d in pairwise([*corners, corners[0]])
    ]


def goal(key, end):
    """Quads of a goal with its net: metres out of the pitch, along the line, up."""
    wide, high, deep = PITCHES[key]["goal"]
    post = 0.06
    half, top = wide / 2 + post, high + post
    shelf = deep * 0.4  # the net hangs back from the bar before it falls
    frames, net = [], []
    for a, b in (
        ((0, -half, 0), (0, -half, top)),
        ((0, half, 0), (0, half, top)),
        ((0, -half - post, top), (0, half + post, top)),
    ):
        frames += rod(a, b, post)
    for side in (-half, half):
        frames += rod((0, side, top), (shelf, side, top), 0.03)
        frames += rod((shelf, side, top), (deep, side, 0.03), 0.03)
        frames += rod((0, side, 0.03), (deep, side, 0.03), 0.03)
    frames += rod((deep, -half, 0.03), (deep, half, 0.03), 0.03)
    back = [(0, top), (shelf, top), (deep, 0.03)]
    strand = 0.016

    def band(a, b, across):
        """A flat strand from a to b, `across` its width."""
        offset = np.asarray(across, float) * strand
        a, b = np.asarray(a, float), np.asarray(b, float)
        net.append((np.array([a - offset, a + offset, b + offset, b - offset]), None))

    for side in np.linspace(-half, half, round(wide / 0.5) + 1)[1:-1]:
        for (x0, z0), (x1, z1) in pairwise(back):
            band((x0, side, z0), (x1, side, z1), (0, 1, 0))
    fall = np.array([deep - shelf, 0.03 - top])
    reach = np.hypot(*fall)
    for share in np.arange(0.5, reach, 0.5) / reach:
        x, z = shelf + share * fall[0], top + share * fall[1]
        band((x, -half, z), (x, half, z), (fall[0] / reach, 0, fall[1] / reach))
        for side in (-half, half):
            band((0, side, z), (x, side, z), (0, 0, 1))
    for side in (-half, half):
        for x in np.arange(0.5, deep, 0.5):
            ceiling = top if x < shelf else top + (x - shelf) * fall[1] / fall[0]
            band((x, side, 0.03), (x, side, ceiling), (1, 0, 0))
    return frames, net


def rows():
    """Distances of the swaths across the hay field, the rig's row first."""
    return [-HAY_ROWS * i for i in range(1, 6)]


def along_rows(u, v):
    """East and north of a point `u` metres along and `v` across the hay rows."""
    co, si = math.cos(HAY_BEARING), math.sin(HAY_BEARING)
    return u * co - v * si, u * si + v * co


def hay(u, v):
    """A point of the hay rows about the story, in the survey's plane."""
    return tuple(np.add(site("heuballett"), along_rows(u, v)))


def swath(u0, u1, v, width, shift=(0, 0), seed=0.0):
    """A ragged strip of hay between two points of a row."""
    count = max(3, round((u1 - u0) / 1.1))
    edge = []
    for side in (-1, 1):
        line = []
        for i in range(count + 1):
            u = u0 + (u1 - u0) * i / count
            wave = 0.07 * math.sin(2.4 * i + seed + side) + 0.05 * math.sin(5.1 * i)
            taper = 0.5 if i in (0, count) else 1
            x, y = hay(u, v + side * taper * (width / 2 + wave))
            line.append((x + shift[0], y + shift[1]))
        edge.append(line[::side])
    return Polygon(edge[0] + edge[1]).buffer(0)


def track(points, gauge=1.7, tyre=0.36):
    """Two wheel tracks along a line in the survey's plane."""
    line = LineString(points)
    return unary_union(
        [
            line.offset_curve(side * gauge / 2).buffer(tyre / 2, cap_style="flat")
            for side in (-1, 1)
        ]
    )


def curve(key, offsets, steps=8):
    """A smooth line through native-pixel offsets about a story's anchor."""
    x, y = site(key)
    p = np.array([metres(*offset) for offset in offsets]) + (x, y)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:], strict=False):
        for t in np.arange(steps) / steps:
            out.append(
                0.5
                * (
                    2 * b
                    + (c - a) * t
                    + (2 * a - 5 * b + 4 * c - d) * t**2
                    + (3 * b - a - 3 * c + d) * t**3
                )
            )
    return [tuple(q) for q in [*out, p[-2]]]


def hayfield():
    """A mown strip from the farm's plot outwards, half of it baled."""
    from haymaking_dressing import RIG_ALONG, TO_YARD

    key = "heuballett"
    west, east, south = HAY
    # North-west the meadow itself ends at the farm's own plot.
    strip = Polygon(
        [hay(west, 9), hay(east, 9), hay(east, south), hay(west, south)]
    )
    marks = [("#d9d08c70", strip & meadow(key))]
    lanes = [
        Polygon([hay(west, v), hay(east, v), hay(east, v - 3), hay(west, v - 3)])
        for v in np.arange(9, south, -HAY_ROWS)
    ]
    marks.append(("#e9dfa03d", unary_union(lanes) & strip & meadow(key)))
    # Cleared rows keep the rig's tracks. From the first one the rig came
    # over the headland, and the bales leave for the yard the same way.
    wheels = [
        track([hay(west + 5, 0), hay(east, 0)]),
        track([hay(RIG_ALONG + 4, -HAY_ROWS), hay(east, -HAY_ROWS)]),
        track(curve(key, TO_YARD)),
    ]
    marks.append(("#8a8f5a70", unary_union(wheels)))
    shade = (sun.EAST * 0.35, sun.NORTH * 0.35)
    for tone, width, shift in (
        ("#00000033", 1.35, shade),
        ("#c4a552", 1.3, (0, 0)),
        ("#e2c877", 0.72, (-0.1, 0.12)),
    ):
        hay_rows = []
        for i, v in enumerate(rows()):
            # The tractor straddles its swath: the hay ends at the pick-up.
            end = RIG_ALONG + 1.1 if i == 0 else east - 2 - (i * 37 % 5)
            hay_rows.append(swath(west + 1 + (i * 23 % 4), end, v, width, shift, 2.0 * i))
        marks.append((tone, unary_union(hay_rows)))
    # Single stalks catch the light across the top of each swath.
    stalks = []
    for i, v in enumerate(rows()):
        end = RIG_ALONG - 4.5 if i == 0 else east - 9
        for n, u in enumerate(np.arange(west + 6, end, 0.9)):
            tilt = 0.35 * math.sin(3.1 * n + i)
            lean = 0.18 * math.sin(1.7 * n + 2 * i)
            stalks.append(
                LineString([hay(u, v + lean - tilt), hay(u + 0.5, v + lean + tilt)])
            )
    marks.append(("#f2de9a", unary_union([s.buffer(0.035, 1) for s in stalks])))
    return marks


def worn(line, width, tone):
    """A trodden path: a faint edge and a bare middle."""
    path = LineString(line)
    return [
        (tone + "2e", path.buffer(width / 2, 3)),
        (tone + "4d", path.buffer(width / 4, 3)),
    ]


def schools_and_pitches():
    """Keep the raster fields and the close-up geometry in the same order."""
    fields = {key: pitch(key) for key in PITCHES}
    fields["beinschuss"] = school_grounds.surfaces() + fields["beinschuss"]
    fields["albert-schweitzer-schule"] = albert_schweitzer.grounds()
    return fields


def sites():
    """Every mark by scene, painted in order."""
    from paddock_dressing import TO_LANE
    from pasture_dressing import TO_FARM

    return {
        **schools_and_pitches(),
        "heuballett": hayfield(),
        "strohhutdieb": worn(curve("strohhutdieb", TO_LANE), 1.1, EARTH),
        "hatschi": [("#8a8f5a8c", track(curve("hatschi", TO_FARM), 1.8, 0.3))],
    }


def onto_map(points):
    """Native map positions of points on the surveyed terrain."""
    from venue_survey import pixel

    return np.array([pixel(point) for point in points])


def projected(shape):
    """An area on the terrain, with vertices at least every four metres."""
    dense = shape.segmentize(4)
    parts = dense.geoms if hasattr(dense, "geoms") else [dense]
    return [
        Polygon(onto_map(part.exterior.coords), [onto_map(r.coords) for r in part.interiors])
        for part in parts
        if part.geom_type == "Polygon"
    ]


def furniture():
    """Goal faces, their ground shadows and the school architecture."""
    from venue_survey import elevation

    faces, shadows, school_shadows = [], [], []
    for key in PITCHES:
        for end in (-1, 1):
            foot, out, across = goal_line(key, end)
            base = elevation(*onto_map([foot])[0])

            def place(points, out=out, across=across, foot=foot, base=base):
                a, b, z = np.asarray(points).T
                x = foot[0] + a * out[0] + b * across[0]
                y = foot[1] + a * out[1] + b * across[1]
                return x, y, z + base

            frames, net = goal(key, end)
            for quad, normal in frames + net:
                x, y, z = place(quad)
                u, v = project(x, y, z)
                if normal is None:
                    tone = (213, 219, 203)
                else:
                    n = normal / np.linalg.norm(normal)
                    east = n[0] * out[0] + n[1] * across[0]
                    north = n[0] * out[1] + n[1] * across[1]
                    side = 0.84 - 0.08 * np.clip(2 * (east * 0.84 + north * 0.54), -1, 1)
                    rise = max(0.0, n[2])
                    tone = np.array((250, 248, 238)) * (rise + (1 - rise) * side)
                faces.append((np.column_stack((u, v, z, 0 * u)), [int(c) for c in tone]))
                if normal is not None:
                    h = z - base
                    cast = Polygon(
                        list(zip(x + sun.EAST * h, y + sun.NORTH * h, strict=True))
                    ).convex_hull
                    if cast.area > 1e-4:
                        target = school_shadows if key == "beinschuss" else shadows
                        target.append(cast)
    faces.extend(school_grounds.details())
    # Separate unions keep the published shadow paths of distant sites stable.
    return faces, [
        orient(p, sign=1)
        for group in (shadows, school_shadows)
        for p in projected(unary_union(group))
    ]


@cache
def catalogue(*, overview=False):
    """Marks, faces and shadows in native map pixels."""
    groups = schools_and_pitches() if overview else sites()
    surfaces = [
        (tone, part)
        for marks in groups.values()
        for tone, shape in marks
        for part in projected(shape)
    ]
    return surfaces, *furniture()


def cells(span):
    """The geometry cells that carry a mark."""
    surfaces, faces, shadows = catalogue()
    boxes = [part.bounds for _, part in surfaces] + [p.bounds for p in shadows]
    boxes += [(*q[:, :2].min(0), *q[:, :2].max(0)) for q, _ in faces]
    return {
        (col, row)
        for left, top, right, bottom in boxes
        for col in range(math.floor((left - 16) / span), math.floor((right + 16) / span) + 1)
        for row in range(math.floor((top - 16) / span), math.floor((bottom + 16) / span) + 1)
    }


def winding(shape):
    """One winding for every shadow: the painter fills them nonzero."""
    parts = getattr(shape, "geoms", [shape])
    return [orient(p, sign=1) for p in parts if p.geom_type == "Polygon" and p.area]


def path_tiles(bounds, x, y, width, span):
    """Inclusive tile bounds in the 16 × 16 grid. Round joins need half a
    stroke plus one native pixel of clearance at seams and rounding edges."""
    pad = width / 2 + 1
    left, top, right, bottom = bounds

    def tile(position):
        return min(15, max(0, math.floor(position * 16 / span)))

    return (
        tile(left - x - pad)
        | tile(top - y - pad) << 4
        | tile(right - x + pad) << 8
        | tile(bottom - y + pad) << 12
    )


def additions(col, row, span, paths):
    """The land-cover paths, the shadow path and the faces of one cell."""
    x, y = col * span, row * span
    surfaces, faces, shadows = catalogue()
    clip = box(x - 16, y - 16, x + span + 16, y + span + 16)
    cover = [
        [tone, 0.0, d, path_tiles(part.bounds, x, y, 0, span)]
        for tone, part in surfaces
        if (d := paths(part.intersection(clip), [x, y]))
    ]
    shade = "".join(
        paths(part, [x, y])
        for shadow in shadows
        for part in winding(shadow.intersection(clip))
    )
    solids = []
    for quad, tone in faces:
        left, top = quad[:, :2].min(0)
        right, bottom = quad[:, :2].max(0)
        if left <= x + span + 1 and right >= x - 1 and top <= y + span + 1 and bottom >= y - 1:
            points = np.round(quad - [x, y, 0, 0], 2).ravel().tolist()
            solids.append([points, [0, 1, 2, 0, 2, 3], tone, 0, 0.0, 0.0])
    return cover, shade, solids


def marked(data, col, row, span, paths):
    """A packed survey cell with the authored marks on top of its land cover."""
    pack = json.loads(gzip.decompress(data))
    for i, more in enumerate(additions(col, row, span, paths)):
        pack[3 if i == 2 else i] += more
    return gzip.compress(
        json.dumps(pack, separators=(",", ":")).encode(), compresslevel=9, mtime=0
    )
