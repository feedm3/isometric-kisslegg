"""Cartographic ground and survey meshes."""

import io
import itertools
import math
import xml.etree.ElementTree as ET
import zlib
from dataclasses import dataclass

import band_hall
import bridges
import community_house
import countryside
import facades
import farm_bays
import festival_hall
import fire_station
import garden_borders
import garden_cover
import gartenstrasse
import ground_surfaces
import kinderhaus
import mapbox_earcut
import numpy as np
import nurseries
import old_castle
import palace
import road_details
import roof_fixtures
import site_surfaces
import sports_club
import tennis_club
import town_hall
import wetlands
from PIL import Image, ImageDraw, ImageFilter
from raster import HEIGHT, SCALE, WIDTH, A, B, C, D, draw_face, project
from roads import COLORS, ORDER, ROAD, surfaces
from roof_arrays import array_meshes
from roof_inlays import quads as roof_inlays
from roof_inlays import round_lid
from roof_materials import PALETTE as ROOF_TONES
from roof_materials import PATCH_COLOR, assignments
from roof_observations import observed_meshes
from sources import ORIGIN, archive, cemetery_paths
from sun import BUILDING, EAST, NORTH, TREE

CIVIC = {
    band_hall.SEED: band_hall.hall,
    community_house.SEED: community_house.community_house,
    festival_hall.SEED: festival_hall.hall,
    festival_hall.SHELTER: festival_hall.shelter,
    fire_station.SEED: fire_station.station,
    kinderhaus.SEED: kinderhaus.kinderhaus,
    sports_club.SEED: sports_club.sports_club,
    tennis_club.SEED: tennis_club.tennis_club,
    town_hall.SEED: town_hall.town_hall,
}

PALETTE = {
    "water": "#70b5bf",
    "yard-asphalt": "#adaaa3",
    "pasture": "#a8bf79",
    "apron-line": "#d9d4c2",
    "wood": "#8ca36c",
    "grass": "#b9ca89",
    "residential": "#c2cf97",
    "meadow": "#b2c883",
    "farmland": "#ccc48a",
    "commercial": "#d3cbb0",
    "cemetery": "#a4bb87",
    "pitch": "#99bb83",
    "parking": "#ccc7b7",
    **ground_surfaces.COLORS,
    **site_surfaces.COLORS,
    **nurseries.COLORS,
    **garden_borders.COLORS,
    **garden_cover.COLORS,
    **garden_cover.MARGINS,
    **wetlands.COLORS,
    **countryside.FIELDS,
    **countryside.PONDS,
    **countryside.POOLS,
    **countryside.BANKS,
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
        if k == "farmland":
            ground_surfaces.paint(im, window, garden_cover.surfaces, garden_cover.COLORS)
        if k == "grass":
            ground_surfaces.paint(im, window, countryside.field_surfaces, countryside.FIELDS)
        if k == "cemetery":
            ground_surfaces.paint(im, window, garden_cover.margins, garden_cover.MARGINS)
        if k == "water":
            ground_surfaces.paint(im, window)
            ground_surfaces.paint(im, window, site_surfaces.surfaces, site_surfaces.COLORS)
            ground_surfaces.paint(im, window, gartenstrasse.surfaces, PALETTE)
            ground_surfaces.paint(im, window, garden_borders.surfaces, garden_borders.COLORS)
        for t, pts, role in features:
            if material(t) != k or pts[0] != pts[-1]:
                continue
            p = [window.point(*v) for v in pts]
            d.polygon(p, fill=PALETTE[k] if role == "outer" else "#bdca94")
            if k == "water":
                d.line(p, fill="#85bdb6", width=g)
    ground_surfaces.paint(im, window, countryside.pools, countryside.POOLS)
    ground_surfaces.paint(im, window, wetlands.surfaces, wetlands.COLORS)
    wetlands.paint_accents(d, window)
    ground_surfaces.paint(im, window, countryside.waterways, countryside.BANKS)
    by_material = {k: [] for k in ORDER}
    for tags, points, _ in features:
        if tags.get("highway") in ROAD and not bridges.is_span(tags):
            for k, polygon in surfaces(tags, points):
                by_material[k].append(polygon)
    for k in ORDER:
        for polygon in by_material[k]:
            d.polygon([window.point(x, y) for x, y in polygon], fill=COLORS[k])
    ground_surfaces.paint(im, window, road_details.paint, road_details.PALETTE)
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
                    faces = facades.SurveyFaces(faces, el.findtext("{*}function", ""))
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


def shadow_faces(model):
    if model[0] in CIVIC:
        return CIVIC[model[0]]().roofs
    if model[0] in gartenstrasse.BUILDINGS:
        return [
            (2, [p])
            for p, _, kind, *_ in gartenstrasse.faces(model[0], model[2])
            if kind == 2 or np.ptp(p[:, 2]) == 0
        ]
    if model[0] == old_castle.SEED:
        return old_castle.shadow_roofs()
    if model[0] in roof_fixtures.register():
        return [*model[1], *roof_fixtures.shadow_faces(model)]
    return model[1]


def model_points(model):
    """Include roof ornaments in bounds while preserving the original ground footprint."""
    if model[0] in CIVIC:
        return np.vstack([face[0] for face in CIVIC[model[0]]().faces])
    if model[0] in gartenstrasse.BUILDINGS:
        return np.vstack([p for p, *_ in gartenstrasse.faces(model[0], model[2])])
    if model[0] == old_castle.SEED:
        return np.vstack([face[0] for face in old_castle.castle_faces()])
    points = [rings[0] for _, rings in model[1]]
    points.extend(fixture.top for fixture in roof_fixtures.structures(model))
    if model[0] == palace.SEED:
        palace.fittings(lambda _color, vertices: points.append(vertices))
    return np.vstack(points)


def ground_shadows(size, models, trees, window):
    from street_scene import town_shadows

    g = window.resolution
    shadow = Image.new("L", size)
    d = ImageDraw.Draw(shadow)
    town_shadows(d, window)
    for model in models:
        faces, z0 = shadow_faces(model), model[2]
        if isinstance(faces, bridges.SurveyDeck):
            continue
        for kind, rings in faces:
            if kind != 2:
                continue
            p = rings[0]
            # Project both the eaves and their displaced shadows onto the ground.
            a = [window.point(x, y) for x, y, z in p]
            b = [
                window.point(x + (z - z0) * EAST, y + (z - z0) * NORTH) for x, y, z in p
            ]
            d.polygon(b, fill=BUILDING)
            for i in range(len(p)):
                d.polygon([a[i - 1], a[i], b[i], b[i - 1]], fill=BUILDING)
    for tree in trees:
        cx, cy = window.point(tree.x + tree.height * 0.45, tree.y + tree.height * 0.32)
        sx, sy = tree.radius_x * g, tree.radius_y * g * 0.72
        d.ellipse((cx - sx, cy - sy, cx + sx, cy + sy), fill=TREE)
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
        if isinstance(faces, farm_bays.Yard):
            for points, indices, tone in faces.faces:
                emit(rgb, depth, points, indices, tone, offset=offset, density=density)
            continue
        if seed == old_castle.SEED:
            old_castle.draw_castle(emit, rgb, depth, offset, density)
            continue
        if seed in CIVIC:
            for face in CIVIC[seed]().faces:
                emit(rgb, depth, *face, offset=offset, density=density)
            continue
        if seed in gartenstrasse.BUILDINGS:
            for p, colour, kind, origin, width in gartenstrasse.faces(seed, base):
                indices = [[0, 1, 2]] if len(p) == 3 else [[0, 1, 2], [0, 2, 3]]
                emit(rgb, depth, p, indices, colour, kind, origin, width, offset=offset, density=density)
            continue
        wall = color(walls[seed % len(walls)])
        roof = color(roofs[(seed // 7) % len(roofs)])
        observations = iter(assignments().get(str(seed), ()))
        panels = array_meshes().get(seed) or observed_meshes().get(seed)
        layout = facades.layout(seed, faces, base, top)
        fittings = roof_fixtures.register().get(seed, {})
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
            phase = seed % 17
            if kind == 1 and layout is not None:
                kind, phase, col = layout.style(p)
            if seed == palace.SEED and kind == 1:
                kind = 0
                col = np.array(palace.PLASTER)
                light = light * 0.60 + 0.40
            if seed == 3516320319 and kind == 1:
                kind = 4 if p[:, 2].max() > 35 else 3
                col = np.array([246, 232, 203])
            paint, origin = kind, base
            if kind > 21 and kind % 16 in (3, 4):
                origin = float(p[:, 2].min())
            lid = None
            if kind == 2 and seed not in (palace.SEED, 3516320319):
                use = getattr(faces, "function", "")
                if use in facades.STORAGE and len(rings) == 1:
                    lid = round_lid(p)
                if lid is None:
                    paint, origin, phase = facades.roof(p, normal, use in facades.HALLS)
                else:
                    paint = 0
            emit(
                rgb,
                depth,
                p,
                indices,
                np.clip(col * light, 0, 255),
                paint,
                origin,
                phase,
                offset=offset,
                density=density,
            )
            if lid is not None:
                points, radius = lid
                emit(
                    rgb, depth, points, [[0, 1, 2], [0, 2, 3]], col * light, 21, 1, radius,
                    offset=offset, density=density,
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
            if kind == 2:
                for points, triangles, tint, code, rows, cols in roof_inlays(
                    seed, roof_index, p[0], normal
                ):
                    emit(
                        rgb, depth, points, triangles, tint * light, code,
                        rows, cols, offset=offset, density=density,
                    )

                for points, triangles, tint in roof_fixtures.fitted(
                    fittings.get(roof_index, ()), p[0], normal, rings
                ):
                    emit(
                        rgb, depth, points, triangles,
                        col * light * 0.71 if tint is None else np.asarray(tint, dtype=float),
                        offset=offset, density=density,
                    )

        if seed == palace.SEED:
            palace_walls = [rings[0] for kind, rings in faces if kind == 1]
            palace.draw_details(emit, rgb, depth, offset, density, palace_walls)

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
