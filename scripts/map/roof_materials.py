"""Illustrate surveyed roof faces with tones and contrast patches from LGL DOP20."""

import gzip
import hashlib
import json
import zipfile
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import chain

import numpy as np
from PIL import Image, ImageDraw
from roof_lighting import light_models, roof_groups, roof_ridges
from scipy.ndimage import binary_erosion, find_objects, label
from shapely import MultiPoint, Polygon
from sources import ORIGIN, ROOT

OUTPUT = ROOT / "data/roof-materials.json.gz"
# Painted material tones, lit by the same sun as every other survey face.
PALETTE = (
    (165, 92, 63),
    (188, 107, 71),
    (204, 129, 83),
    (145, 105, 85),
    (106, 106, 104),
    (137, 137, 129),
    (168, 165, 150),
    (202, 198, 180),
    (108, 121, 132),
    (131, 146, 123),
)
PATCH_COLOR = np.array([86, 102, 117])
# Charcoal, warm greys, pale metal and the cool slate-grey illustrated tone.
NEUTRAL_TONES = frozenset(range(4, 9))


def source_editions():
    from building_supplement import building_survey_digest

    return {
        "survey": building_survey_digest(),
        **{
            name: hashlib.sha256((ROOT / "data" / name).read_bytes()).hexdigest()
            for name in (
                "building-supplement.json",
                "orthophoto-sources.json",
                "roof-arrays.json",
            )
        },
    }


@lru_cache(maxsize=1)
def assignments():
    with gzip.open(OUTPUT, "rt") as source:
        roofs = json.load(source)
    if roofs.pop("sources") != source_editions():
        raise ValueError(
            "Roof sources changed. Regenerate scripts/map/roof_materials.py"
        )
    return roofs


@lru_cache(maxsize=6)
def tile(e, n):
    from orthophotos import filepath

    path = filepath(e, n)
    if path.exists():
        with Image.open(path) as image:
            return np.asarray(image)
    return None


def samples(rings, cells, *, inset=2):
    # Integer coordinates index half-metre DOP cells. A pixel's sample is at
    # its centre, including on the northern and eastern edges of a WMS tile.
    outer = rings[0][:, :2] + ORIGIN[:2]
    left, bottom = np.floor(outer.min(axis=0) * 2).astype(int)
    right, top = np.ceil(outer.max(axis=0) * 2).astype(int)
    w, h = right - left, top - bottom
    if w < 1 + inset or h < 1 + inset:
        return
    mask = Image.new("1", (w, h))
    draw = ImageDraw.Draw(mask)
    for i, ring in enumerate(rings):
        pts = (ring[:, :2] + ORIGIN[:2]) * 2
        draw.polygon(
            list(zip(pts[:, 0] - left - 0.5, top - pts[:, 1] - 0.5)), fill=i == 0
        )
    # Discard the eaves, where relief displacement can include adjacent ground.
    interior = np.asarray(mask)
    if inset:
        interior = binary_erosion(interior, iterations=inset)
    image = np.zeros((h, w, 3), np.uint8)
    for e in range(left // 2000, (right - 1) // 2000 + 1):
        for n in range(bottom // 2000, (top - 1) // 2000 + 1):
            if (e, n) not in cells:
                continue
            source = tile(e, n)
            if source is None:
                raise FileNotFoundError(f"Missing DOP cell {e}-{n}")
            x, y = 2000 * e, 2000 * (n + 1)
            l, r = max(x, left), min(x + 2000, right)
            t, b = min(y, top), max(y - 2000, bottom)
            image[top - t : top - b, l - left : r - left] = source[
                y - t : y - b, l - x : r - x
            ]
    valid = interior & (np.max(image, axis=2) > 40)
    if valid.sum() < max(8, interior.sum() * 0.5):
        return
    return image, valid, left / 2 - ORIGIN[0], top / 2 - ORIGIN[1]


def tone(rgb):
    red, green, blue = rgb
    if red > green * 1.17 and red > blue * 1.27:
        return 0 if red < 132 else 1 if red < 177 else 2
    if red > blue * 1.20 and red > green * 1.07:
        return 3
    if green > red * 1.12 and green > blue * 1.12:
        return 9
    if blue > red * 1.13:
        return 8
    return int(np.searchsorted([87, 136, 179], np.mean(rgb))) + 4


def assign_tones(pairs, normals, rgb, roofs, model):
    lighting = normals @ model
    for group in roof_groups(pairs, normals, rgb, model):
        indices = list(group)
        brightest = max(indices, key=lambda i: lighting[i].mean())
        # Express all slopes in the illumination of the most sunward slope,
        # then take their median to resist specular roofs and partial shade.
        projected = np.median(
            rgb[indices] * np.exp(lighting[brightest] - lighting[indices]), axis=0
        )
        # A sunward measurement retains chroma that skylight washes out on a
        # dark hip. Prefer that measurement to extrapolated shade colours.
        material = 0.75 * rgb[brightest] + 0.25 * projected
        red, green, blue = material
        if red > green * 1.13 and red > blue * 1.18:
            colour = 0 if red < 132 else 1 if red < 177 else 2
        else:
            colour = tone(material)
        for i in indices:
            roofs[i][0] = colour
    # A narrow, unsampled hip can inherit a material only from measured slopes
    # that meet it at a ridge and agree. Never propagate between annexes.
    missing = defaultdict(set)
    for i, j in pairs:
        for face, neighbour in ((i, j), (j, i)):
            if roofs[face] is None and roofs[neighbour] is not None:
                missing[face].add(roofs[neighbour][0])
    for i, colours in missing.items():
        if len(colours) == 1:
            roofs[i] = [colours.pop()]


def fill_missing_faces(planes, roofs, covered):
    """Resolve missing edge and neutral roof tones without recolouring measured planes."""
    measured = [i for i, observation in enumerate(roofs) if observation is not None]
    if not measured or len(measured) == len(roofs):
        return
    outlines = [Polygon(r[0][:, :2], [h[:, :2] for h in r[1:]]) for r in planes]
    building_colours = {roofs[i][0] for i in measured}
    neutral_building = building_colours <= NEUTRAL_TONES
    heights = [np.median(r[0][:, 2]) for r in planes]
    measured_area = sum(outlines[i].area for i in measured)
    for i, shape in enumerate(outlines):
        if roofs[i] is not None:
            continue
        if not shape.is_valid or shape.area <= 0:
            if neutral_building:
                roofs[i] = [roofs[max(measured, key=lambda j: outlines[j].area)][0]]
            continue
        corners = np.asarray(shape.minimum_rotated_rectangle.exterior.coords)
        narrow = np.min(np.linalg.norm(np.diff(corners, axis=0), axis=1)) <= 3.5
        if not narrow and not neutral_building:
            continue
        # Treat coplanar joins and short vertical offsets at an eave as
        # neighbours too. Real annexes on another level keep their own tone.
        distances = {j: shape.distance(outlines[j]) for j in measured}
        adjacent = [
            j
            for j in measured
            if distances[j] <= 0.35 and abs(heights[i] - heights[j]) <= 1.0
        ]
        neighbours = {roofs[j][0] for j in adjacent}
        if (
            not neighbours
            and len(building_colours) == 1
            and measured_area >= 4 * shape.area
        ):
            neighbours = building_colours
        if len(neighbours) == 1:
            colour = next(iter(neighbours))
        elif neutral_building or (neighbours and neighbours <= NEUTRAL_TONES):
            # Use an observed shade. Prefer a nearby face at the same height,
            # then the larger covering where two equal-height planes meet.
            nearest = min(
                adjacent or measured,
                key=lambda j: (
                    np.hypot(distances[j], heights[i] - heights[j]),
                    -outlines[j].area,
                    j,
                ),
            )
            colour = roofs[nearest][0]
        else:
            continue
        # Edge pixels are easily contaminated by the ground. Use them only
        # to veto an incompatible covering with a strong, consistent hue.
        raw = samples(planes[i], covered, inset=0)
        if raw is not None:
            pixels = raw[0][raw[1]].astype(int)
            red, green, blue = pixels.T
            if (
                colour >= 4
                and np.mean((red > 1.30 * green) & (red > 1.45 * blue)) > 0.75
            ):
                if not neutral_building:
                    continue
                # On an otherwise neutral roof, distinguish an actual warm
                # insert from red ground picked up at the eaves. Use the
                # warmer tone only if it persists half a metre inside.
                inside = samples(planes[i], covered, inset=1)
                if inside is not None:
                    inset_rgb = np.median(inside[0][inside[1]], axis=0)
                    if tone(inset_rgb) < 4:
                        colour = tone(inset_rgb)
            if (
                colour < 4
                and np.mean((blue > 1.25 * red) & (blue > 1.09 * green)) > 0.75
            ):
                continue
        roofs[i] = [colour]


def contrasts(image, valid, rgb, left, top, rings):
    # Retain only broad, rectangular, distinctly cool/dark areas within a
    # single roof plane. They describe visible contrasts, not panel inventory.
    red, green, blue = image.astype(np.int16).transpose(2, 0, 1)
    cool = (blue >= red + 5) & (blue >= green - 6)
    dark = (red + green + blue) / 3 < rgb.mean() * 0.77
    groups, _ = label(valid & cool & dark)
    result = []
    face = Polygon(rings[0][:, :2], [r[:, :2] for r in rings[1:]])
    if not face.is_valid:
        return result
    points = rings[0]
    normal = np.cross(points, np.roll(points, -1, axis=0)).sum(axis=0)
    if abs(normal[2]) < 0.01:
        return result
    for group, rect in enumerate(find_objects(groups), 1):
        if rect is None or min(s.stop - s.start for s in rect) < 4:
            continue
        rows, cols = np.where(groups[rect] == group)
        if not 28 <= len(rows) <= valid.sum() * 0.65:
            continue
        x = left + (cols + rect[1].start + 0.5) / 2
        y = top - (rows + rect[0].start + 0.5) / 2
        rectangle = MultiPoint(np.column_stack([x, y])).minimum_rotated_rectangle
        if rectangle.area < 6 or not face.covers(rectangle):
            continue
        # Account for the half-metre pixel edges when checking rectangularity.
        if len(rows) * 0.25 < 0.85 * rectangle.buffer(0.25).area:
            continue
        xy = np.asarray(rectangle.exterior.coords)[:4]
        if np.min(np.linalg.norm(xy - np.roll(xy, 1, axis=0), axis=1)) < 1.5:
            continue
        # Supplementary buildings acquire their terrain height at render time.
        # Only the XY corners are shared with the painter.
        result.append(np.round(xy, 2).tolist())
    return result


def extract():
    from building_supplement import models as supplementary_models
    from landscape import survey_models
    from orthophotos import coverage, prepare
    from region_sources import BOUNDS, cells, filepath
    from region_sources import prepare as prepare_survey

    prepare()
    prepare_survey()
    covered = set(coverage())
    observations = {}
    incomplete = {}
    for e, n in cells():
        if not any(
            (e + i, n + j) in covered for i in (-1, 0, 1, 2) for j in (-1, 0, 1, 2)
        ):
            continue
        with zipfile.ZipFile(filepath("buildings", e, n)) as source:
            for seed, faces, _, _ in chain(
                survey_models(source, BOUNDS),
                supplementary_models((e, n), lambda *_: 0.0, BOUNDS),
            ):
                roofs = []
                planes = [rings for kind, rings in faces if kind == 2]
                rgb_values = []
                for rings in planes:
                    sample = samples(rings, covered)
                    if sample is None:
                        roofs.append(None)
                        rgb_values.append([np.nan] * 3)
                        continue
                    image, valid, left, top = sample
                    rgb = np.median(image[valid], axis=0)
                    rgb_values.append(rgb)
                    colour = tone(rgb)
                    details = contrasts(image, valid, rgb, left, top, rings)
                    roofs.append([colour, *details])
                if any(value is not None for value in roofs):
                    if any(value is None for value in roofs):
                        incomplete[str(seed)] = planes
                    pairs, normals = roof_ridges(planes)
                    cell = tuple(
                        np.floor((planes[0][0][0, :2] + ORIGIN[:2]) / 1000).astype(int)
                    )
                    observations[str(seed)] = (
                        cell,
                        pairs,
                        normals,
                        np.array(rgb_values),
                        roofs,
                    )
    regional, illumination = light_models(observations)
    result = {}
    for seed, (cell, pairs, normals, rgb, roofs) in observations.items():
        assign_tones(pairs, normals, rgb, roofs, illumination.get(cell, regional))
        result[seed] = roofs
    # Site-scale DOP20 can resolve a thin strip of covering between an array
    # and the eaves that disappears at 0.5 m. Keep these reviewed exceptions
    # with their georeferenced high-resolution evidence.
    for seed, site in json.loads((ROOT / "data/roof-arrays.json").read_text()).items():
        for face, colour in site.get("roofTones", {}).items():
            result[seed][int(face)][0] = colour
    for seed, planes in incomplete.items():
        fill_missing_faces(planes, result[seed], covered)
    tally = Counter(r[0] for roofs in result.values() for r in roofs if r is not None)
    encoded = json.dumps(
        {"sources": source_editions(), **result}, sort_keys=True, separators=(",", ":")
    ).encode()
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(encoded, mtime=0))
    temporary.replace(OUTPUT)
    print(
        f"{len(result)} buildings, {sum(tally.values())} roof planes, {sum(len(r) - 1 for v in result.values() for r in v if r)} rectangular patches; palette {tally}"
    )


if __name__ == "__main__":
    extract()
