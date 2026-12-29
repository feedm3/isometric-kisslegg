"""Measured courts and parking rows, shared by town, region and close zooms."""

import gzip
import json
import math
import re
from functools import cache

import anna_grounds
import band_hall
import churchyard
import community_house
import farm_bays
import festival_hall
import ground_surfaces
import inn_details
import kinderhaus_garden
import numpy as np
import sports_club
import tennis_club
import town_hall
from countryside import rings
from shapely import LineString, Polygon, STRtree, box, unary_union
from shapely.affinity import affine_transform
from sources import ROOT

# Paint below roads and above generalised hardstanding. Thin marks have a
# separate colour from the wider material beneath them for overview legibility.
COLORS = {
    "slab-light": "#c0bbad",
    "slab-dark": "#ada79a",
    "yard-joint": "#a39e92",
    "bay-bed": "#c6c2b5",
    "bay-concrete": "#d3ccbb",
    "bay-divider": "#8fa46b",
    "bay-stripe": "#e6e1d3",
    "sand-track": "#c6b192",
    "sand-ring": "#b6a282",
    "sand": "#ddc8a9",
    "riding-mat": "#666473",
    "riding-edge": "#807780",
    "rehearsal-lawn": "#b3c09a",
    "rehearsal-pavers": "#cac4b6",
    "council-lawn": "#b4c39b",
    "council-path": "#d2ccbb",
    "pitch-side": "#94ac84",
    "club-path": "#cfc3ae",
    "quartz-runoff": "#b6b495",
    "quartz-court": "#c6aa8e",
    "clay-court": "#c97f60",
    "tennis": "#bd694d",
    "beach-sand": "#e1cda7",
    "court-line": "#f0e9d8",
    "court-tape": "#658091",
    "net-shade": "#796552",
    "net-edge": "#f7f3e7",
    "play-path": "#d3c8b3",
    "play-gravel": "#bbac96",
    "sand-edging": "#a57851",
    "play-sand": "#e7cda5",
    "hall-apron": "#c7c3b7",
    "apron-joint": "#a9a59b",
    "court-planting": "#a7b882",
    **anna_grounds.COLORS,
}


def frame(outline):
    """Metres along and across the long side of the minimum-area rectangle."""
    rect = outline.minimum_rotated_rectangle
    sides = np.diff(np.asarray(rect.exterior.coords)[:3], axis=0)
    lengths = np.linalg.norm(sides, axis=1)
    u, v = sides[np.argmax(lengths)] / lengths.max()
    return [u, -v, v, u, rect.centroid.x, rect.centroid.y], lengths.max(), lengths.min()


def stripe(line, width):
    return LineString(line).buffer(width / 2, cap_style="flat", join_style="mitre")


def tennis_lines(transform):
    """The singles alleys, service boxes and central service line."""
    for side in (-4.115, 4.115):
        yield (
            "court-line",
            affine_transform(
                box(-11.885, side - 0.055, 11.885, side + 0.055), transform
            ),
        )
    for end in (-6.4, 6.4):
        yield (
            "court-line",
            affine_transform(box(end - 0.055, -4.115, end + 0.055, 4.115), transform),
        )
    yield "court-line", affine_transform(box(-6.4, -0.055, 6.4, 0.055), transform)


def tennis_park():
    for kind, geometry in tennis_club.surfaces():
        yield kind, geometry
        if kind in ("tennis", "quartz-court"):
            yield from tennis_lines(frame(geometry)[0])
            yield (
                "court-line",
                geometry.difference(geometry.buffer(-0.14, join_style="mitre")),
            )


def courts():
    # OSM pitch outlines checked against DOP20. Exclude school_grounds.py,
    # existing football grounds, a storage area and former or unclear arenas.
    sand = {
        103912986,
        454012489,
        1221590844,
        1221816388,
        1222551157,
        1422428301,
        1504248444,
        1504248461,
    }
    loop, mat = 16678185, 1584451262
    tennis_court = 453537746
    net_courts = {tennis_court, 235379131, 1504248436}
    missing = sand | net_courts | {loop, mat}
    with gzip.open(ROOT / "data/osm/region.json.gz") as source:
        for tags, parts in json.load(source):
            if tags.get("leisure") != "pitch":
                continue
            key = tags["osm_id"]
            missing.discard(key)
            site = Polygon(parts[0], parts[1:])
            if key == loop:  # Outdoor loop with a grass infield
                yield "sand-track", site
            elif key in sand:
                yield "sand-ring", site
                yield "sand", site.buffer(-1.25)
                if key == 103912986:
                    # Pale rails and the separate cross rail at the south end.
                    line = [(799.8, -800), (783.8, -814), (811.8, -844.2)]
                    yield "court-line", stripe(line, 0.26).intersection(site)
                    yield (
                        "court-line",
                        stripe([(808.4, -854), (835.2, -830.4)], 0.3).intersection(
                            site
                        ),
                    )
            elif key == mat:
                yield "riding-edge", site
                yield "riding-mat", site.buffer(-0.9)
                # Training poles on the dark surface at the northeast end.
                for a, b in [
                    ((965.2, 964.1), (967.8, 965.9)),
                    ((966.8, 962.5), (969.7, 964.1)),
                    ((969.1, 962.1), (971.7, 964.6)),
                    ((970.1, 969.2), (972.2, 966.5)),
                    ((972.5, 969.4), (973.8, 966.9)),
                ]:
                    yield "court-line", stripe([a, b], 0.22).intersection(site)
            elif key in net_courts:
                transform, _, _ = frame(site)
                tennis = key == tennis_court
                length, width = (11.885, 5.485) if tennis else (8, 4)
                boundary = box(-length, -width, length, width)
                yield "clay-court" if tennis else "beach-sand", site
                if tennis:
                    yield "tennis", affine_transform(boundary, transform)
                    yield from tennis_lines(transform)
                line = boundary.difference(boundary.buffer(-0.14, join_style="mitre"))
                yield (
                    "court-line" if tennis else "court-tape",
                    affine_transform(line, transform),
                )
                yield (
                    "net-shade",
                    affine_transform(
                        box(-0.18, -width - 0.4, 0.28, width + 0.4), transform
                    ),
                )
                yield (
                    "net-edge",
                    affine_transform(
                        box(-0.16, -width - 0.4, -0.01, width + 0.4), transform
                    ),
                )
    if missing:
        raise ValueError(f"Recheck missing OSM pitch outlines {sorted(missing)}")


def bays(centre, step, count, depth=4.9, bed="bay-bed"):
    """Align the stripes to the actual row, one half bay either side of a car."""
    step = np.asarray(step, dtype=float)
    normal = np.array([-step[1], step[0]]) / np.linalg.norm(step)
    side = normal * (depth / 2)
    a = centre - step / 2
    b = a + count * step
    yield bed, Polygon([a - side, b - side, b + side, a + side])
    for i in range(count + 1):
        p = a + i * step
        yield "bay-stripe", stripe([p - side * 0.93, p + side * 0.93], 0.13)


# First bay and step in survey metres. DOP20 shows the occupied rows, with
# gaps for doors, an intervening outbuilding, through routes and ambiguous
# positions. Each dot is still a bay. Digits use the vehicle yard palette.
PARKING_ROWS = (
    # Station
    (211.4, 699, -0.2, -2.46, "63412"),
    (224.2, 702.8, -0.2, -2.46, "4334143"),
    (230.2, 702.8, -0.2, -2.46, "...1444"),
    (243.6, 702.8, -0.2, -2.46, ".442223"),
    (249.5, 702.8, -0.2, -2.46, ".221246"),
    (262, 702.8, 2.57, -0.09, "21233443214."),
    (265.3, 685.3, 2.57, -0.09, "4.4331"),
    (290.7, 684.4, 2.57, -0.09, ".442."),
    (264, 678.4, 2.57, -0.09, "3245123.4."),
    # Town
    (246.8, 320.6, -0.25, -2.48, ".1634"),
    (257.2, 319.9, -0.25, -2.48, "4...."),
    (264.1, 319.4, -0.25, -2.48, "4.333"),
    (280.5, 321.1, -0.25, -2.48, ".2..."),
    # Sports hall and nearby yard
    (707, -114.8, 2.6, -0.08, "....124"),
    (706, -126.3, 2.6, -0.08, ".....34."),
    (707.8, -143, 2.6, -0.08, ".33.323"),
    (694.9, -234.5, 2.27, 1.38, "....."),
    (699.8, -248.8, 1.71, -2.01, "....."),
    (659.8, -261.5, 1.71, -2.01, "..4."),
)


def parking():
    # Keep Zaisenhofen in sync with the existing cars. Two or more empty
    # positions indicate an entrance or loading bay, so leave a gap there.
    from vehicle_yard import PITCH, ROWS

    for x, y, angle, occupation in ROWS:
        a = math.radians(angle)
        step = PITCH * np.array([math.sin(a), -math.cos(a)])
        for group in re.finditer(r"\d+(?:\.\d+)*", occupation):
            yield from bays([x, y] + group.start() * step, step, len(group[0]))

    for x, y, dx, dy, mask in PARKING_ROWS:
        yield from bays([x, y], [dx, dy], len(mask))
    yield "bay-divider", stripe([(263.2, 681.4), (306, 679.7)], 1.4)
    # Feneberg's shopping scene supplies the lines and cars for six rows.
    # Keep the concrete below those rows, including reserved visitor bays.
    from shopping import BAY_PITCH, SITES

    shop = SITES["feneberg"]
    ox, oy = shop["origin"]
    for dx, dy, mask in shop["rows"]:
        x, y = ox + dx, oy + dy - BAY_PITCH / 2
        yield "bay-concrete", box(x - 2.45, y, x + 2.45, y + len(mask) * BAY_PITCH)
    # Only the three unoccupied rows north of the aisle need painted stripes.
    for x in (-20.8, 0.8, 19.2):
        yield from bays([x, -306.6], [0, BAY_PITCH], 6, bed="bay-concrete")
    for x in (-0.8, 4.7):
        yield from bays([x, -282.2], [2.75, -0.01], 2)
    yield "bay-divider", stripe([(3.55, -291), (3.55, -308)], 0.5)
    # Long paired rows with planted strips in the open lot south of town.
    for x, y, count in [(-924.2, -1264, 21), (-912.9, -1259, 21), (-899.1, -1253, 24)]:
        step = np.array([0.24, -2.94])
        for side in (-2.72, 2.72):
            yield from bays([x + side, y], step, count, depth=4.4)
        yield "bay-divider", stripe([(x, y), [x, y] + (count - 1) * step], 1.0)
    yield from bays([-888.7, -1252.7], [0.26, -2.94], 25, depth=4.8)


def yards():
    # Broad, low-contrast repair bands and expansion joints. Their orientation
    # follows the DOP20 paved outline. Individual slabs are illustrative.
    storage = STRtree([Polygon(p) for p in farm_bays.clearings(farm_bays.register())])
    for kind, parts in ground_surfaces.surfaces()[0]:
        if kind not in {"hardstanding", "light-paving"}:
            continue
        yard = Polygon(parts[0], parts[1:])
        if yard.area < 800:
            continue
        transform, length, width = frame(yard)
        if width < 10:
            continue
        # Preserve the frame of the original yard outside the surveyed lanes.
        covered = storage.query(yard, predicate="intersects")
        if len(covered):
            yard = yard.difference(unary_union(storage.geometries[covered]))
        tone = "slab-light" if kind == "light-paving" else "slab-dark"
        for i, d in enumerate(np.arange(-width / 2 + 5, width / 2, 7.5)):
            segment = affine_transform(box(-length, d, length, d + 0.15), transform)
            yield "yard-joint", segment.intersection(yard)
            if i % 3 == 1:
                slab = affine_transform(box(-length, d, length, d + 7.5), transform)
                yield tone, slab.intersection(yard)


def engine_bays():
    # Carry the concrete from the existing forecourt to all seven thresholds.
    yield (
        "hall-apron",
        Polygon(
            [
                (239.8, 262.1),
                (251.8, 251.3),
                (254.2, 251.3),
                (257.2, 292.8),
                (250.2, 292.8),
                (247.4, 288.1),
                (238.1, 287.8),
            ]
        ),
    )
    for i, y in enumerate((259.0, 263.9, 268.8, 273.7, 277.35, 282.47, 287.61)):
        x = 253.49 + 0.061 * (y - 251) + (0.95 if i >= 4 else 0)
        yield "apron-joint", stripe([(x - 7.9, y + 0.48), (x, y)], 0.08)


@cache
def surfaces():
    marks = []
    for layers in (
        yards(),
        parking(),
        courts(),
        tennis_park(),
        band_hall.surfaces(),
        anna_grounds.surfaces(),
        churchyard.surfaces(),
        community_house.surfaces(),
        festival_hall.surfaces(),
        inn_details.surfaces(),
        sports_club.surfaces(),
        town_hall.surfaces(),
        kinderhaus_garden.surfaces(),
        engine_bays(),
    ):
        for kind, shape in layers:
            marks.extend(rings(kind, shape, 0.08))
    order = {k: i for i, k in enumerate(COLORS)}
    marks.sort(key=lambda r: order[r[0]])
    return ground_surfaces.indexed(marks)
