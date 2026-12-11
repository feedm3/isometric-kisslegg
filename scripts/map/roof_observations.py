"""Fit high-contrast DOP20 rectangles in the local axes of LoD2 roof planes."""

import gzip
import hashlib
import json
import zipfile
from functools import cache

import cv2
import numpy as np
from roof_arrays import TRIANGLES
from roof_materials import assignments, samples, source_editions
from shapely import Polygon
from sources import ROOT

OUTPUT = ROOT / "data/roof-observations.json.gz"
REVIEW = ROOT / "data/roof-observations-review.json"
SCALE = 4  # interpolate the half-metre DOP20 cells to fit subpixel edges


def editions():
    return {
        **source_editions(),
        REVIEW.name: hashlib.sha256(REVIEW.read_bytes()).hexdigest(),
    }


@cache
def observed_meshes():
    """Match the reviewed array mesh format. All Z values come from the roof."""
    data = json.loads(gzip.decompress(OUTPUT.read_bytes()))
    if data["sources"] != editions():
        raise ValueError("Roof sources changed. Regenerate roof_observations.py")
    meshes = {}
    for seed, face, fields in data["roofs"]:
        meshes.setdefault(seed, {})[face] = list(field_meshes(fields))
    return meshes


def field_meshes(fields):
    """Batch each material on a face and keep the module seams in one mesh."""
    layers = {}
    for kind, *coords in fields:
        a, b, c = np.reshape(coords, (3, 2))
        u, v = b - a, c - b
        width, height = np.linalg.norm(u), np.linalg.norm(v)
        edge_u, edge_v = u * (0.09 / width), v * (0.09 / height)
        backing = layers.setdefault(((72, 81, 85), 0.06), [])
        backing.extend([a, b, c, a + v])
        tint = (62, 80, 104) if kind == "dark" else (196, 209, 211)
        light = (122, 141, 156) if kind == "dark" else (229, 228, 213)
        glass = layers.setdefault((tint, 0.10), [])
        glass.extend(
            [
                a + edge_u + edge_v,
                b - edge_u + edge_v,
                c - edge_u - edge_v,
                a + v + edge_u - edge_v,
            ]
        )
        trim = layers.setdefault((light, 0.13), [])
        trim.extend([a, b, b + edge_v, a + edge_v])
        if kind == "dark" and min(width, height) >= 1.65 and width * height >= 8:
            for axis, span, length in ((u, v, width), (v, u, height)):
                half = axis * (0.032 / length)
                count = min(16, round(length / 1.55))
                for i in range(1, count):
                    start = a + axis * (i / count)
                    trim.extend(
                        [
                            start - half,
                            start + half,
                            start + span + half,
                            start + span - half,
                        ]
                    )
    for (tone, lift), vertices in layers.items():
        triangles = (TRIANGLES + np.arange(0, len(vertices), 4)[:, None, None]).reshape(
            -1, 3
        )
        yield np.array(vertices), triangles, np.array(tone), lift


def aligned_image(rings, sample):
    """Measure along and down the slope. Flat roofs follow their longest edge."""
    image, _, left, top = sample
    points = rings[0]
    normal = np.cross(points, np.roll(points, -1, axis=0)).sum(axis=0)
    if normal[2] < np.linalg.norm(normal) * 0.55:
        return
    down = normal[:2]
    if np.linalg.norm(down) < normal[2] * 0.04:
        edges = np.diff(points[:, :2], axis=0, append=points[:1, :2])
        down = edges[np.argmax(np.linalg.norm(edges, axis=1))]
    x, y = down / np.linalg.norm(down)
    axes = np.array([[-y, x], [x, y]])
    uv = points[:, :2] @ axes.T
    origin = uv.min(axis=0) @ axes
    width, height = np.ceil(np.ptp(uv, axis=0) * SCALE).astype(int)
    if min(width, height) < 9:
        return
    v, u = (np.indices((height, width), dtype=np.float32) + 0.5) / SCALE
    sx = (origin[0] - left + u * axes[0, 0] + v * axes[1, 0]) * 2 - 0.5
    sy = (top - origin[1] - u * axes[0, 1] - v * axes[1, 1]) * 2 - 0.5
    rgb = cv2.remap(image, sx.astype("f"), sy.astype("f"), cv2.INTER_LINEAR)
    mask = np.zeros((height, width), np.uint8)
    for i, ring in enumerate(rings):
        vertices = np.round((ring[:, :2] - origin) @ axes.T * SCALE - 0.5)
        cv2.fillPoly(mask, [vertices.astype(np.int32)], int(i == 0))
    inner = cv2.erode(mask, np.ones((5, 5), np.uint8), borderValue=0)
    return rgb.astype(np.int16), inner.astype(bool), origin, axes


def rectangles(image, valid):
    """Propose contrasting fields. A native-image review decides what to keep."""
    red, green, blue = image.transpose(2, 0, 1)
    level = image.mean(axis=2)
    baseline = np.median(level[valid])
    warm = np.quantile((red - blue)[valid], 0.85) >= 26
    bright = np.quantile(level[valid], 0.85)
    # Allow for chroma bleed from terracotta tiles into blue-grey glass.
    # A neutral roof needs additional luminance contrast.
    if warm:
        cool = (
            (blue >= red - 13) & ((level < bright - 16) | (blue >= red)) & (level < 177)
        )
    else:
        cool = (blue >= red - 3) & (blue >= green) & (level < min(166, bright - 24))
    pale = (level > max(179, baseline + 34)) & (red - blue < 28)
    for kind, selection in (("dark", cool), ("light", pale)):
        mask = cv2.morphologyEx(
            (selection & valid).astype(np.uint8),
            cv2.MORPH_CLOSE,
            np.ones((3, 3), np.uint8),
            borderValue=0,
        )
        _, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        for i, (x, y, w, h, count) in enumerate(stats[1:], 1):
            if count < 48 or min(w, h) < 4:  # 3 m² and at least 1 m wide
                continue
            ys, xs = np.where(labels[y : y + h, x : x + w] == i)
            l, r = np.quantile(xs, [0.03, 0.97]).round().astype(int) + x
            t, b = np.quantile(ys, [0.03, 0.97]).round().astype(int) + y
            r, b = r + 1, b + 1
            area = (r - l) * (b - t)
            if area < 48 or min(r - l, b - t) < 4:
                continue
            target = np.s_[t:b, l:r]
            if (labels[target] == i).mean() < 0.83 or selection[target].mean() < 0.71:
                continue
            # Dark shadows and broad, white annex roofs can also be rectangular.
            rgb = np.median(image[target], axis=(0, 1))
            if kind == "dark" and (
                rgb.mean() < 96
                or np.quantile(level[target], 0.1) < 80
                or min(r - l, b - t) < 6
                or rgb[2] < rgb[1] + 1
                or np.quantile((blue - red)[target], 0.80) < 3
            ):
                continue
            if kind == "light" and max(r - l, b - t) > 16 and min(r - l, b - t) > 13:
                continue
            edges = (
                np.s_[max(0, t - 4) : t, l:r],
                np.s_[b : b + 4, l:r],
                np.s_[t:b, max(0, l - 4) : l],
                np.s_[t:b, r : r + 4],
            )
            supported = 0
            for edge in edges:
                outside = image[edge][valid[edge]]
                if len(outside) < 4:
                    continue
                surrounding = np.median(outside, axis=0)
                difference = surrounding - rgb
                if kind == "dark":
                    supported += (
                        difference.mean() > 25 or difference[0] - difference[2] > 28
                    )
                else:
                    supported += difference.mean() < -30
            if kind == "light" and supported < 3:
                continue
            if kind == "dark" and supported < (1 if warm and area > 99 else 2):
                continue
            yield kind, np.array([[l, t], [r, t], [r, b], [l, b]]) / SCALE


def observations(rings, covered):
    face = Polygon(rings[0][:, :2], [r[:, :2] for r in rings[1:]])
    if not face.is_valid or face.area < 15:
        return
    sample = samples(rings, covered, inset=0)
    if sample is None:
        return
    aligned = aligned_image(rings, sample)
    if aligned is None:
        return
    rgb, valid, origin, axes = aligned
    if np.count_nonzero(valid) < 80:
        return
    inside = face.buffer(-0.15)
    for kind, rectangle in rectangles(rgb, valid):
        xy = (origin + rectangle @ axes).round(2)
        if inside.covers(Polygon(xy)):
            yield [kind, *xy[:3].ravel().tolist()]


def survey():
    import old_castle
    import palace
    from footprint import OUTLINE
    from landscape import survey_models
    from orthophotos import coverage
    from raster import project
    from region_sources import BOUNDS, cells, filepath
    from shapely import contains_xy

    covered = set(coverage())
    footprint = Polygon(OUTLINE).buffer(80)
    skip = {old_castle.SEED, palace.SEED, 3516320319}
    skip.update(map(int, json.loads((ROOT / "data/roof-arrays.json").read_text())))
    materials = assignments()
    sources = json.loads((ROOT / "data/region-survey.json").read_text())
    for e, n in cells():
        if not any(
            (e + i, n + j) in covered for i in (-1, 0, 1, 2) for j in (-1, 0, 1, 2)
        ):
            continue
        path = filepath("buildings", e, n)
        if (
            hashlib.sha256(path.read_bytes()).hexdigest()
            != sources[f"{e}-{n}/buildings"]
        ):
            raise ValueError(f"Unexpected LoD2 archive {path.name}")
        with zipfile.ZipFile(path) as source:
            for seed, faces, _, _ in survey_models(source, BOUNDS):
                if seed in skip or str(seed) not in materials:
                    continue
                planes = (rings for k, rings in faces if k == 2)
                for face, rings in enumerate(planes):
                    material = materials[str(seed)][face]
                    if (
                        not material
                        or len(material) > 1
                        or not contains_xy(
                            footprint, *project(*np.mean(rings[0], axis=0))
                        )
                    ):
                        continue
                    fields = list(observations(rings, covered))
                    if fields:
                        yield seed, face, fields


def reviewed(candidates, review):
    """Fail closed if a new image or face order invalidates the visual checks."""
    digest = hashlib.sha256(json.dumps(candidates, separators=(",", ":")).encode())
    if digest.hexdigest() != review["candidateSHA256"]:
        raise ValueError(
            f"Roof candidates changed ({digest.hexdigest()}). Review DOP20."
        )
    accepted = {
        (seed, kind, face, x, y)
        for seed, kind, _, _, fields in review["checks"]
        for face, x, y in fields
    }
    roofs = []
    for seed, face, fields in candidates:
        retained = []
        for field in fields:
            key = (seed, field[0], face, *field[1:3])
            if key in accepted:
                retained.append(field)
                accepted.remove(key)
        if retained:
            roofs.append([seed, face, retained])
    if accepted:
        raise ValueError(f"Missing reviewed roof fields: {accepted}")
    return roofs


def extract():
    from orthophotos import prepare

    prepare()
    roofs = reviewed(list(survey()), json.loads(REVIEW.read_text()))
    result = {"sources": editions(), "roofs": roofs}
    OUTPUT.write_bytes(
        gzip.compress(json.dumps(result, separators=(",", ":")).encode(), mtime=0)
    )
    print(len(roofs), "roof faces", sum(len(r) for _, _, r in roofs), "fields")


if __name__ == "__main__":
    extract()
