"""Pin public MLR field outlines and LGL watercourses around the atlas (EPSG:25832)."""

import argparse
import gzip
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter

import cv2
import field_patterns
import numpy as np
import requests
from footprint import OUTLINE
from garden_cover import height_samples
from orthophotos import coverage, filepath, prepare
from PIL import Image
from region_sources import inverse
from shapely import LineString, Polygon, get_parts
from sources import CACHE, ORIGIN, ROOT
from tree_vegetation import vegetation

OUTPUT = ROOT / "data/countryside.json.gz"
BBOX = "562300,5287900,569000,5296300,EPSG:25832"
LAYERS = {
    "gewaesserlinie": ("LGL-BW_ATKIS_Basis-DLM", "nora:v_gewaesserlinie"),
    "fiona": ("LW-BW_FIONA_Flaecheninformation", "lw:v_fiona_flaecheninformation"),
}


def records(layer, root):
    features = root.findall("{*}member")
    if not features or str(len(features)) != root.get("numberMatched"):
        raise ValueError(f"Incomplete WFS layer {layer}")
    entries = {}
    for member in features:
        obj = member[0]
        key = obj.findtext("{*}id" if layer == "gewaesserlinie" else "{*}geo_id")
        geom = obj.find("{*}geom")[0]
        if (
            not key
            or key in entries
            or not geom.get("srsName", "").endswith("#25832")
            or geom.get("srsDimension") != "2"
        ):
            raise ValueError(f"Unexpected {layer} object {key}")
        rings = [
            np.fromstring(r.text, sep=" ").reshape(-1, 2) - ORIGIN[:2]
            for r in geom.iterfind(".//{*}posList")
        ]
        if layer == "gewaesserlinie" and geom.tag.endswith("}LineString"):
            attrs = [
                obj.findtext("{*}" + name)
                for name in ("objektart", "ebene", "breite", "name")
            ]
            shape = LineString(rings[0])
        elif layer == "fiona" and geom.tag.endswith("}Polygon"):
            attrs = [obj.findtext("{*}Antragsjahr"), obj.findtext("{*}NC")]
            shape = Polygon(rings[0], rings[1:])
        else:
            raise ValueError(f"Unexpected geometry {geom.tag}")
        if not shape.is_valid:
            raise ValueError(f"Invalid geometry {key}")
        entries[key] = (attrs, shape)
    return entries


def survey(layer, previous, refresh):
    dataset, kind = LAYERS[layer]
    url = (
        f"https://owsproxy.lgl-bw.de/owsproxy/wfs/WFS_{dataset}"
        f"?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES={kind}"
        f"&SRSNAME=EPSG:25832&BBOX={BBOX}"
    )
    path = CACHE / (layer + ".xml")
    if refresh or not path.exists():
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        raw = response.content
    else:
        raw = path.read_bytes()
    root = ET.fromstring(raw)
    entries = records(layer, root)
    digest = hashlib.sha256()
    for key, (attrs, shape) in sorted(entries.items()):
        digest.update(json.dumps([key, attrs]).encode())
        digest.update(shape.wkb)
    stamp = {
        "url": url,
        "sha256": digest.hexdigest(),
        "accessed": root.get("timeStamp")[:10],
    }
    if previous:
        if previous["sha256"] != stamp["sha256"] or previous["url"] != url:
            raise ValueError(f"Review changes to {layer} before using --record")
        stamp = previous
    if not path.exists() or refresh:
        path.write_bytes(raw)
    return stamp, entries


def imagery():
    """Stitch 1 m cells once, south up. Keep only the bands needed by the painter."""
    prepare()
    cells = coverage()
    origin = np.min(cells, axis=0)
    size = ((np.max(cells, axis=0) + 1 - origin) * 1000)[::-1]
    rgb = np.zeros((*size, 3), np.uint8)
    green = np.zeros(size, bool)
    for e, n in cells:
        i, j = (np.array([e, n]) - origin) * 1000
        with Image.open(filepath(e, n)) as photo:
            rgb[j : j + 1000, i : i + 1000] = np.asarray(
                photo.resize((1000, 1000), Image.Resampling.BOX)
            )[::-1]
        green[j : j + 1000, i : i + 1000] = vegetation(e, n)[0][:1000, :1000]
    return rgb, green, origin * 1000 - ORIGIN[:2]


def field_samples(p, rgb, green, origin):
    lo = np.floor(p.bounds[:2]).astype(int) - origin
    hi = np.ceil(p.bounds[2:]).astype(int) - origin
    x, y = lo
    w, h = hi - lo
    mask = np.zeros((h, w), np.uint8)
    for i, ring in enumerate([p.exterior, *p.interiors]):
        cv2.fillPoly(
            mask, [np.int32(np.asarray(ring.coords) - origin - lo)], int(i == 0)
        )
    interior = cv2.erode(mask, np.ones((7, 7), np.uint8), borderValue=0) > 0
    plants = green[y : y + h, x : x + w] & interior
    return rgb[y : y + h, x : x + w], plants, interior, origin + lo


def field_tone(p, rgb, green, origin):
    # The 2022 declaration only supplies boundaries. Require more recent
    # vegetation, and sample the actual summer brightness away from edges.
    image, plants, interior, _ = field_samples(p, rgb, green, origin)
    if plants.sum() < max(100, interior.sum() * 0.65):
        return
    red, g, blue = np.median(image[plants], axis=0)
    if g < max(red, blue) or g < 50:
        return
    # Faint wheel and cutting patterns are illustrated only where a dominant
    # orientation survives masking and a high-pass filter in this very field.
    direction = None
    if plants.sum() > 3000:
        luma = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype(np.float32)
        band = cv2.GaussianBlur(luma, (0, 0), 0.7) - cv2.GaussianBlur(luma, (0, 0), 3.0)
        gx = cv2.Sobel(band, cv2.CV_32F, 1, 0)[plants]
        gy = cv2.Sobel(band, cv2.CV_32F, 0, 1)[plants]
        # Bound gradient energy so a single tree shadow cannot pick the angle.
        weight = 1 / np.maximum(gx * gx + gy * gy, 120)
        a, b = np.mean((gx * gx - gy * gy) * weight), np.mean(2 * gx * gy * weight)
        if np.hypot(a, b) > 0.18:
            direction = round(float(np.degrees(np.arctan2(b, a))) / 2)
    return int(g), int(red - blue), direction


def field_patches(field, median, rgb, green, origin):
    """Keep broad differences in plant colour, ignoring shadows and bare soil."""
    if field.area < 2200:
        return
    image, plants, _, corner = field_samples(field, rgb, green, origin)
    delta = image[:, :, 1].astype(np.float32) - median
    plants &= (delta > -37) & (delta < 44)

    def average(data):
        return cv2.blur(np.float32(data), (13, 13), borderType=cv2.BORDER_CONSTANT)

    weight = average(plants)
    light = average(np.where(plants, delta, 0))
    for sign in (-1, 1):
        areas = (weight > 0.73) & (sign * light > weight * 9)
        areas = cv2.morphologyEx(
            np.uint8(areas), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)
        )
        contours, _ = cv2.findContours(
            areas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        for contour in contours:
            if cv2.contourArea(contour) < 280:
                continue
            ring = cv2.approxPolyDP(contour, 2.4, True).reshape(-1, 2)
            if len(ring) < 3:
                continue
            patch = Polygon(ring + corner + 0.5)
            if (
                patch.is_valid
                and field.contains(patch)
                and patch.area < field.area * 0.6
            ):
                yield [sign, list(patch.exterior.coords)[:-1]]


def points(line):
    return np.asarray(line.coords).round(2).tolist()


def profile(xy):
    """Align the narrowest field drains to local DGM1 troughs within 2 m."""
    from region_scene import detailed_terrain

    line = LineString(xy)
    steps = np.linspace(0, line.length, max(3, round(line.length / 7) + 1))
    centres = np.array([line.interpolate(s).coords[0] for s in steps])
    slope = np.gradient(centres, axis=0)
    normals = (
        slope[:, ::-1]
        * [1, -1]
        / np.maximum(0.001, np.linalg.norm(slope, axis=1)[:, None])
    )
    samples = (
        centres[:, None, :] + normals[:, None, :] * np.arange(-5, 6)[None, :, None]
    )
    heights = np.full(samples.shape[:2], np.nan)
    absolute = np.floor(samples + ORIGIN[:2]).astype(int)
    tiles = (absolute - [1000, 0]) // 2000 * 2 + [1, 0]
    for e, n in np.unique(tiles.reshape(-1, 2), axis=0):
        mask = (tiles == [e, n]).all(axis=-1)
        i, j = (absolute[mask] - [e * 1000, n * 1000]).T
        heights[mask] = detailed_terrain(e, n)[j, i]
    # Subtract the broad hillside grade. A lone low outlier should not
    # produce a bend, so smooth displacement and strength along the line.
    floor = heights[:, 3:8]
    trend = heights[:, :2].mean(axis=1)[:, None] * np.linspace(0.72, 0.28, 5) + heights[
        :, -2:
    ].mean(axis=1)[:, None] * np.linspace(0.28, 0.72, 5)
    relief = np.nan_to_num(trend - floor)
    weights = np.maximum(0, relief - 0.04) ** 2
    shift = weights @ np.arange(-2, 3) / (0.02 + weights.sum(axis=1))
    depth = np.clip((relief.max(axis=1) - 0.04) * 2.8, 0, 1)

    def smooth(a):
        return np.convolve(a, [0.25, 0.5, 0.25], mode="same")

    # Keep every corner and all measured endpoints, including those at culverts.
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    along = np.unique(np.r_[steps, distance])
    path = np.column_stack([np.interp(along, distance, c) for c in np.array(xy).T])
    offset = smooth(shift)[:, None] * normals
    offset[[0, -1]] = 0
    path += np.column_stack([np.interp(along, steps, c) for c in offset.T])
    strength = np.interp(along, steps, smooth(depth))
    keep = np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > 0.25]
    keep[-1] = True
    return path[keep].round(2).tolist(), np.rint(strength[keep] * 10).astype(
        int
    ).tolist()


def field_detail(fields, rgb, green, origin):
    heights = height_samples(green.shape, origin)
    stands, rows = [], []
    for i, (median, _, previous, outline) in enumerate(fields):
        field = Polygon(outline[0], outline[1:])
        if field.area < 2500:
            continue
        corner = np.floor(field.bounds[:2]).astype(int)
        x, y = corner - origin
        w, h = np.ceil(field.bounds[2:]).astype(int) - corner
        crop = np.s_[y : y + h, x : x + w]
        raised, strips = field_patterns.measure(
            field, green[crop], rgb[crop], heights[crop], corner, median, previous
        )
        for rise, plot in raised:
            rings = [points(r)[:-1] for r in [plot.exterior, *plot.interiors]]
            stands.append([i, rise, rings])
        for sign, shape in strips:
            rows.append([i, sign, points(shape.exterior)[:-1]])
    return stands, rows


def extract(record=False, refresh=False):
    from region_sources import prepare as prepare_region

    prepare_region()
    previous = (
        {} if record else json.loads(gzip.decompress(OUTPUT.read_bytes()))["sources"]
    )
    sources = {}
    outline = Polygon([inverse(x, y, 0) for x, y in OUTLINE]).buffer(160)
    sources["gewaesserlinie"], lines = survey(
        "gewaesserlinie", previous.get("gewaesserlinie"), refresh
    )
    water, counts = [], Counter()
    portals = set()
    for key, ((kind, level, width, name), line) in sorted(lines.items()):
        if not outline.intersects(line):
            continue
        if kind != "Gewaesserachse":
            counts["virtual"] += 1
            continue
        if level == "-1":
            counts["underground"] += 1
            ends = points(line)
            portals.update((tuple(ends[0]), tuple(ends[-1])))
            continue
        if level != "0" or width not in ("3", "6", "12"):
            raise ValueError(f"Review watercourse {key}")
        counts["surface"] += 1
        xy = points(line)
        if not name and width == "3":
            xy, signal = profile(xy)
        else:
            signal = None
        water.append([key, int(width), xy, signal])
    sources["fiona"], plots = survey("fiona", previous.get("fiona"), refresh)
    images = imagery()
    fields, patches = [], []
    for (year, _), shape in (plots[k] for k in sorted(plots)):
        if year != "2022":
            raise ValueError("Check FIONA edition")
        for p in get_parts(shape.intersection(outline)):
            if p.area < 450:
                continue
            tone = field_tone(p, *images)
            if tone is not None:
                field = p.simplify(1.25)
                patches.extend(
                    [len(fields), sign, ring]
                    for sign, ring in field_patches(field, tone[0], *images)
                )
                fields.append(
                    [*tone, [points(r) for r in [field.exterior, *field.interiors]]]
                )
    sources["terrain"] = hashlib.sha256(
        (ROOT / "data/region-survey.json").read_bytes()
    ).hexdigest()
    sources["imagery"] = [
        hashlib.sha256((ROOT / "data" / name).read_bytes()).hexdigest()
        for name in ("orthophoto-sources.json", "tree-vegetation.json.gz")
    ]
    if previous and sources != previous:
        raise ValueError("Check source editions")
    stands, rows = field_detail(fields, *images)
    data = {
        "sources": sources,
        "water": water,
        "portals": sorted(portals),
        "fields": fields,
        "patches": patches,
        "stands": stands,
        "rows": rows,
    }
    OUTPUT.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )
    print(
        counts,
        len(fields),
        "fields",
        sum(f[2] is not None for f in fields),
        "directional",
        len(patches),
        "colour patches",
        len(stands),
        "stands",
        len(rows),
        "runs in",
        len({i for i, _, _ in rows}),
        "fields",
    )
    print(
        "Brightness and warmth",
        np.percentile([f[:2] for f in fields], [5, 25, 50, 75, 95], axis=0),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--record", action="store_true", help="Pin reviewed source editions"
    )
    parser.add_argument("--refresh", action="store_true", help="Recheck the live WFS")
    extract(**vars(parser.parse_args()))
