"""Cartographic ground, survey meshes and height-derived tree crowns."""

import io
import itertools
import math
import xml.etree.ElementTree as ET
import zlib
from dataclasses import dataclass

import bridges
import ground_surfaces
import mapbox_earcut
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from raster import HEIGHT, SCALE, WIDTH, A, B, C, D, draw_face, project
from roads import COLORS, ORDER, ROAD, surfaces
from roof_arrays import array_meshes
from roof_materials import PALETTE as ROOF_TONES
from roof_materials import PATCH_COLOR, assignments
from scipy.ndimage import maximum_filter
from sources import ORIGIN, archive, cemetery_paths

PALETTE = {
    "water": "#70b5bf",
    "wood": "#8ca36c",
    "grass": "#b9ca89",
    "residential": "#ced0a4",
    "meadow": "#b2c883",
    "farmland": "#ccc48a",
    "commercial": "#d3cbb0",
    "cemetery": "#a4bb87",
    "pitch": "#99bb83",
    "parking": "#ccc7b7",
    **ground_surfaces.COLORS,
}


@dataclass(frozen=True)
class GroundWindow:
    west: int = -1000
    south: int = -1000
    east: int = 1000
    north: int = 1000
    resolution: int = 4  # ground artwork pixels per metre

    def point(self, x, y):
        return round((x - self.west) * self.resolution), round(
            (self.north - y) * self.resolution
        )


def material(t):
    if t.get("natural") == "water" or t.get("landuse") in ("reservoir", "basin"):
        return "water"
    if t.get("natural") in ("wood", "scrub") or t.get("landuse") == "forest":
        return "wood"
    if t.get("landuse") in (
        "grass",
        "allotments",
        "recreation_ground",
        "orchard",
    ) or t.get("leisure") in ("park", "garden"):
        return "grass"
    if t.get("amenity") == "grave_yard":
        return "cemetery"
    if t.get("amenity") == "parking":
        return "parking"
    if t.get("leisure") == "pitch":
        return "pitch"
    if t.get("landuse") in ("retail", "industrial", "railway"):
        return "commercial"
    return t.get("landuse") if t.get("landuse") in PALETTE else None


def ground_art(features, window=GroundWindow()):
    features = [
        *features,
        *(
            ({"highway": "footway"}, path.tolist(), "outer")
            for path in cemetery_paths()
        ),
    ]
    g = window.resolution
    im = Image.new(
        "RGB",
        ((window.east - window.west) * g, (window.north - window.south) * g),
        "#bdca94",
    )
    d = ImageDraw.Draw(im)
    order = [
        "residential",
        "commercial",
        "farmland",
        "meadow",
        "grass",
        "wood",
        "cemetery",
        "pitch",
        "parking",
        "water",
    ]
    for k in order:
        if k == "water":
            ground_surfaces.paint(im, window)
        for t, pts, role in features:
            if material(t) != k or pts[0] != pts[-1]:
                continue
            p = [window.point(*v) for v in pts]
            d.polygon(p, fill=PALETTE[k] if role == "outer" else "#bdca94")
            if k == "water":
                d.line(p, fill="#85bdb6", width=g)
    for t, pts, _ in features:
        if t.get("waterway") in ("river", "stream", "ditch", "canal"):
            d.line(
                [window.point(*p) for p in pts],
                fill=PALETTE["water"],
                width=(5 if t["waterway"] == "river" else 2) * g,
            )
    by_material = {k: [] for k in ORDER}
    for tags, points, _ in features:
        if tags.get("highway") in ROAD and not bridges.is_span(tags):
            for k, polygon in surfaces(tags, points):
                by_material[k].append(polygon)
    for k in ORDER:
        for polygon in by_material[k]:
            d.polygon([window.point(x, y) for x, y in polygon], fill=COLORS[k])
    for t, pts, _ in features:
        if t.get("railway") == "rail" and not bridges.is_span(t):
            d.line([window.point(*p) for p in pts], fill="#8d8c7c", width=g)
    return im


def buildings():
    with archive("buildings") as z:
        return list(survey_models(z, (0, 0, WIDTH, HEIGHT)))


def survey_models(z, bounds):
    for name in sorted(z.namelist()):
        if not name.endswith(".gml"):
            continue
        for _, el in ET.iterparse(io.BytesIO(z.read(name)), events=("end",)):
            if not el.tag.endswith("}Building"):
                continue
            faces = []
            for kind, tag in [(1, "WallSurface"), (2, "RoofSurface")]:
                for surface in el.iterfind(".//{*}" + tag):
                    for poly in surface.iterfind(".//{*}Polygon"):
                        rings = [
                            np.fromstring(r.text, sep=" ").reshape(-1, 3)[:-1] - ORIGIN
                            for r in poly.iterfind(".//{*}posList")
                        ]
                        if rings and len(rings[0]) >= 3:
                            faces.append((kind, rings))
            if faces:
                allpts = np.vstack([ring[0] for _, ring in faces])
                x, y, z0 = allpts.min(axis=0)
                X, Y, Z = allpts.max(axis=0)
                sx, sy = project((X + x) / 2, (y + Y) / 2, (z0 + Z) / 2)
                if (
                    bounds[0] - 180 < sx < bounds[2] + 180
                    and bounds[1] - 180 < sy < bounds[3] + 180
                ):
                    ident = next(iter(el.attrib.values()))
                    if el.findtext(
                        "{*}function"
                    ) == "53001_1800" and bridges.replaces_slab(faces):
                        faces = bridges.SurveyDeck(faces)
                    yield (zlib.crc32(ident.encode()), faces, z0, Z)
            el.clear()


def triangulate(rings):
    p = np.vstack(rings)
    # Project onto the face's most stable plane, including interior rings.
    r = rings[0]
    normal = np.cross(r, np.roll(r, -1, axis=0)).sum(axis=0)
    axis = np.argmax(np.abs(normal))
    indices = mapbox_earcut.triangulate_float64(
        np.ascontiguousarray(np.delete(p, axis, axis=1)),
        np.cumsum([len(r) for r in rings], dtype=np.uint32),
    ).reshape(-1, 3)
    return p, indices, normal / max(1e-8, np.linalg.norm(normal))


def find_trees(canopy, height, models):
    mask = Image.new("1", (2000, 2000))
    d = ImageDraw.Draw(mask)
    for _, faces, _, _ in models:
        for kind, rings in faces:
            if kind == 2:
                d.polygon(
                    [(round(x + 1000), round(y + 1000)) for x, y, z in rings[0]], fill=1
                )
    near = maximum_filter(np.asarray(mask), size=7)
    h = np.where(near, 0, canopy)
    peaks = (h >= maximum_filter(h, size=9)) & (h > 3.5) & (h < 41)
    candidates = np.argwhere(peaks)
    placed = set()
    trees = []
    for j, i in sorted(candidates, key=lambda p: -float(h[tuple(p)])):
        x, y = i - 1000, j - 1000
        if any(
            (i + dx, j + dy) in placed for dx in range(-4, 5) for dy in range(-4, 5)
        ):
            continue
        sx, sy = project(x, y, height[j, i])
        ht = float(h[j, i])
        if -120 < sx < WIDTH + 120 and -30 < sy < HEIGHT + 140:
            placed.add((i, j))
            trees.append(
                (
                    float(x),
                    float(y),
                    float(height[j, i]),
                    ht,
                    min(7.5, max(1.7, ht * 0.31)),
                )
            )
    return trees


def ground_shadows(size, models, trees, window):
    g = window.resolution
    shadow = Image.new("L", size)
    d = ImageDraw.Draw(shadow)
    for _, faces, z0, _ in models:
        if isinstance(faces, bridges.SurveyDeck):
            continue
        for kind, rings in faces:
            if kind != 2:
                continue
            p = rings[0]
            # Project both the eaves and their displaced shadows onto the ground.
            a = [window.point(x, y) for x, y, z in p]
            b = [
                window.point(x + (z - z0) * 0.55, y + (z - z0) * 0.35) for x, y, z in p
            ]
            d.polygon(b, fill=67)
            for i in range(len(p)):
                d.polygon([a[i - 1], a[i], b[i], b[i - 1]], fill=67)
    for x, y, z, h, r in trees:
        cx, cy = window.point(x + h * 0.45, y + h * 0.32)
        s = r * g
        d.ellipse((cx - s, cy - s * 0.72, cx + s, cy + s * 0.72), fill=56)
    return shadow.filter(ImageFilter.GaussianBlur(0.4 * g))


def shade_ground(
    im,
    height,
    models,
    trees,
    density=1,
    *,
    bounds=(0, 0, WIDTH, HEIGHT),
    window=GroundWindow(),
):
    g = window.resolution
    left, top, right, bottom = bounds
    width, rows = (right - left) * density, (bottom - top) * density
    shadow = np.asarray(ground_shadows(im.size, models, trees, window))
    tex = np.asarray(im)
    rgb = np.empty((rows, width, 3), np.uint8)
    depth = np.empty((rows, width), np.float32)
    sx = (left + (np.arange(width) + 0.5) / density - WIDTH / 2) / SCALE
    rng = np.random.default_rng(42)
    for row in range(rows):
        sy = (HEIGHT / 2 - top - (row + 0.5) / density) / SCALE
        z = 8.0
        for _ in range(4):
            far = (sy - D * z) / C
            e = A * sx + B * far
            n = -B * sx + A * far
            fi = np.clip(e + 999.5, 0, 1998.999)
            fj = np.clip(n + 999.5, 0, 1998.999)
            i, j = fi.astype(int), fj.astype(int)
            dx, dy = fi - i, fj - j
            z = (height[j, i] * (1 - dx) + height[j, i + 1] * dx) * (1 - dy) + (
                height[j + 1, i] * (1 - dx) + height[j + 1, i + 1] * dx
            ) * dy
        fu = np.clip((e - window.west) * g, 0, tex.shape[1] - 1.001)
        fv = np.clip((window.north - n) * g, 0, tex.shape[0] - 1.001)
        u, v = fu.astype(int), fv.astype(int)
        du, dv = (fu - u)[:, None], (fv - v)[:, None]
        base = (tex[v, u] * (1 - du) + tex[v, u + 1] * du) * (1 - dv) + (
            tex[v + 1, u] * (1 - du) + tex[v + 1, u + 1] * du
        ) * dv
        light = (1 - shadow[v, u] / 255.0) * (
            1 + np.clip((height[j, np.minimum(i + 3, 1999)] - z) * 0.04, -0.055, 0.055)
        )
        grain = rng.normal(0, 1.1, width)
        water = base[:, 2] > base[:, 0] + 20
        grain += water * (
            np.sin(n * 1.6 + np.sin(e * 0.19)) * 2.2 + np.sin(e * 0.09 + n * 0.64) * 2.5
        )
        rgb[row] = np.clip(base * light[:, None] + grain[:, None], 0, 255)
        depth[row] = z
    return rgb, depth


def draw_buildings(rgb, depth, models, offset=(0, 0), density=1, emit=draw_face):
    walls = ["#f1dfbf", "#e9d8b5", "#eadcc5", "#d9c9ae", "#eee4ca", "#e5cda9"]
    roofs = [
        "#b86443",
        "#ae5b3e",
        "#be7651",
        "#ca7951",
        "#996650",
        "#8e8073",
        "#bd7049",
    ]

    def color(s):
        return np.array(list(bytes.fromhex(s[1:])), float)

    for seed, faces, base, top in models:
        if isinstance(faces, bridges.SurveyDeck):
            continue
        wall = color(walls[seed % len(walls)])
        roof = color(roofs[(seed // 7) % len(roofs)])
        observations = iter(assignments().get(str(seed), ()))
        panels = array_meshes().get(seed)
        roof_index = -1
        for kind, rings in faces:
            if kind == 2:
                roof_index += 1
            observed = next(observations, None) if kind == 2 else None
            p, indices, normal = triangulate(rings)
            # Replace only the four modelled pyramid faces of the parish steeple.
            if seed == 3516320319 and kind == 2 and p[:, 2].max() > 46:
                continue
            if not len(indices):
                continue
            light = 0.78 + 0.30 * np.dot(normal, [-0.6, -0.45, 0.65])
            col = roof if kind == 2 else wall
            if kind == 2 and top - base < 3.6:
                col = np.array([158, 153, 131])
            if observed:
                col = np.array(ROOF_TONES[observed[0]])
            if seed == 3516320319 and kind == 1:
                kind = 4 if p[:, 2].max() > 35 else 3
                col = np.array([246, 232, 203])
            emit(
                rgb,
                depth,
                p,
                indices,
                np.clip(col * light, 0, 255),
                kind,
                base,
                seed % 17,
                offset=offset,
                density=density,
            )
            if observed:
                for corners in observed[1:]:
                    xy = np.array(corners)
                    z = p[0, 2] - ((xy - p[0, :2]) @ normal[:2]) / normal[2]
                    emit(
                        rgb,
                        depth,
                        np.column_stack([xy, z + 0.08]),
                        [[0, 1, 2], [0, 2, 3]],
                        PATCH_COLOR * light,
                        offset=offset,
                        density=density,
                    )

            if kind == 2 and panels:
                for xy, triangles, material, lift in panels.get(roof_index, ()):
                    heights = p[0, 2] - ((xy - p[0, :2]) @ normal[:2]) / normal[2]
                    emit(
                        rgb, depth, np.column_stack([xy, heights + lift]), triangles,
                        material * light, offset=offset, density=density,
                    )

    if not any(model[0] == 3516320319 for model in models):
        return

    # The survey gives the eaves and ridge of the steeple. Shape the baroque cap
    # inside that envelope, using the measured centre of the four roof faces.
    x, y = -66.66, 42.1
    rings = []
    for z, r in [
        (43.1, 3.8),
        (43.6, 3.1),
        (44.5, 3.3),
        (45.55, 3.85),
        (46.55, 3.0),
        (47.55, 1.35),
        (48.15, 0.42),
        (49.25, 0.18),
    ]:
        a = np.arange(12) * math.pi / 6
        rings.append(
            np.column_stack([x + r * np.cos(a), y + r * np.sin(a), np.full(12, z)])
        )
    for lo, hi in itertools.pairwise(rings):
        for i in range(12):
            j = (i + 1) % 12
            emit(
                rgb,
                depth,
                np.array([lo[i], lo[j], hi[j], hi[i]]),
                [[0, 1, 2], [0, 2, 3]],
                np.array([93, 103, 90])
                * (0.9 + 0.2 * math.cos(i * math.pi / 6 + 2.35)),
                offset=offset,
                density=density,
            )


def draw_trees(
    rgb, depth, trees, *, offset=(0, 0), seed=512, density=1, emit=draw_face
):
    rng = np.random.default_rng(seed)
    foliage = np.array(
        [
            [101, 143, 80],
            [111, 150, 76],
            [94, 135, 81],
            [125, 156, 79],
            [88, 132, 88],
            [137, 157, 83],
        ]
    )
    for x, y, z, h, r in trees:
        pine = rng.random() < 0.14
        col = foliage[rng.integers(len(foliage))].copy()
        if pine:
            col = np.array([78, 122, 93])
        trunk = np.array(
            [
                [x - 0.35, y, z],
                [x + 0.35, y, z],
                [x + 0.35, y, z + h * 0.5],
                [x - 0.35, y, z + h * 0.5],
            ]
        )
        emit(
            rgb,
            depth,
            trunk,
            [[0, 1, 2], [0, 2, 3]],
            np.array([105, 94, 68]),
            offset=offset,
            density=density,
        )
        phase = rng.random() * 6.28
        rings = []
        for k, (fraction, rad) in enumerate(
            [(0.25, 0.25), (0.40, 1), (0.67, 0.89), (0.86, 0.67), (0.99, 0.16)]
        ):
            if pine:
                rad = [0.1, 0.9, 0.66, 0.42, 0.04][k]
            ang = np.arange(8) * math.pi / 4 + phase + (k % 2) * 0.24
            variation = rng.uniform(0.85, 1.12, 8) * r * rad
            rings.append(
                np.column_stack(
                    [
                        x + np.cos(ang) * variation,
                        y + np.sin(ang) * variation,
                        z + h * (fraction + rng.uniform(-0.027, 0.027, 8)),
                    ]
                )
            )
        for k in range(4):
            for i in range(8):
                j = (i + 1) % 8
                pts = np.array(
                    [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
                )
                light = (
                    0.79
                    + k * 0.055
                    + 0.16 * math.cos(phase + i * math.pi / 4 + 2.35)
                    + rng.uniform(-0.045, 0.045)
                )
                emit(
                    rgb,
                    depth,
                    pts,
                    [[0, 1, 2], [0, 2, 3]],
                    np.clip(col * light, 0, 255),
                    offset=offset,
                    density=density,
                )
        emit(
            rgb,
            depth,
            rings[-1],
            [[0, i, i + 1] for i in range(1, 7)],
            col * 1.09,
            offset=offset,
            density=density,
        )
