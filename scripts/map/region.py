"""Bake the continuous regional atlas and detailed village tiles in one camera."""

import argparse
import json
import math
from collections import defaultdict
from itertools import chain

import countryside
import garden_borders
import garden_cover
import ground_surfaces
import numpy as np
import nurseries
import site_surfaces
import street_scene
import wetlands
from bikepark import park_geometry
from build import export_tiles
from build import main as build_town
from footprint import export_footprint, terrain_outline
from geolocation import export_location
from landscape import ADDITIONS, CIVIC, PALETTE
from PIL import Image, ImageColor, ImageDraw, ImageFilter
from previews import guide_previews, preview_box
from raster import HEIGHT, SCALE, TOWN_MARGIN, WIDTH, project, stamp_surface, triangle
from region_scene import SpatialIndex, Terrain, add_survey, read_ground, survey_sprites
from region_sources import BOUNDS, cells, inverse, prepare
from roads import COLORS, ORDER
from shapely import Polygon, box
from sources import CACHE, ORIGIN, ROOT, TRANSFORM
from tile_manifest import tile_manifest
from tree_mesh import Tree

OUT = ROOT / "public/map/region"
BACKGROUND = "#bdca94"
LAND = [
    "residential",
    "commercial",
    *garden_cover.COLORS,
    "farmland",
    "meadow",
    *countryside.FIELDS,
    "grass",
    "wood",
    *garden_cover.MARGINS,
    "cemetery",
    "pitch",
    "parking",
    *nurseries.COLORS,
    *ground_surfaces.COLORS,
    *site_surfaces.COLORS,
    "yard-asphalt",
    "pasture",
    "apron-line",
    *garden_borders.COLORS,
    "water",
    *countryside.POOLS,
    *wetlands.COLORS,
    *countryside.PONDS,
    *countryside.BANKS,
]


def tilepath(z, x, y):
    return OUT / str(z) / str(x) / f"{y}.webp"


def save_tile(im, z, x, y):
    path = tilepath(z, x, y)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, quality=87, method=6)


def lossless_tile(z, x, y):
    return CACHE / "pyramid" / str(z) / str(x) / f"{y}.png"


def write_overview_tile(image, z, x, y):
    path = lossless_tile(z, x, y)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, compress_level=1)
    save_tile(
        image.filter(ImageFilter.UnsharpMask(radius=0.8, percent=65, threshold=3)),
        z,
        x,
        y,
    )


def blocks(rect, size):
    l, t, r, b = rect
    return (
        (x, y)
        for x in range(l // size, math.ceil(r / size))
        for y in range(t // size, math.ceil(b / size))
    )


def complete_buildings(detail, bounds):
    """Keep connected buildings at one sample density across survey cuts."""
    terrain = Polygon(terrain_outline())
    neighbours = defaultdict(set)
    for rect in bounds:
        cells = set(blocks(rect, 512))
        if len(cells) > 1 and terrain.intersects(box(*rect)):
            for cell in cells:
                neighbours[cell].update(cells)
    # A new block can reveal another half-covered building further along a row.
    pending = list(detail.intersection(neighbours))
    while pending:
        for cell in neighbours[pending.pop()] - detail:
            detail.add(cell)
            pending.append(cell)


class Scene:
    def __init__(self, terrain, ground, objects, shadows):
        self.terrain, self.ground, self.objects, self.shadows = (
            terrain,
            ground,
            objects,
            shadows,
        )
        self.marks, self.faces = SpatialIndex(), SpatialIndex()
        self.street = SpatialIndex()
        street_scene.regional(terrain, self.street, shadows)

    def add_schools_and_pitches(self):
        from ground_marks import catalogue

        surfaces, faces, shadows = catalogue(overview=True)
        for tone, part in surfaces:
            self.marks.add(part.bounds, (tone, part))
        for part in shadows:
            self.shadows.add(part.bounds, np.asarray(part.exterior.coords))
        for quad, colour in faces:
            xy = quad[:, :2]
            self.faces.add((*xy.min(0), *xy.max(0)), (quad, np.asarray(colour)))

    def detail_blocks(self):
        """Keep complete works and pitches sharp across the village grid edge."""
        for build in chain(CIVIC.values(), ADDITIONS.values()):
            points = np.vstack([face[0] for face in build().faces])
            x, y = project(*points.T)
            bounds = (math.floor(x.min()), math.floor(y.min()), x.max(), y.max())
            yield from blocks(bounds, 512)
        for index in (self.marks, self.faces):
            for (l, t, r, b), _ in index.items:
                yield from blocks((math.floor(l), math.floor(t), r, b), 512)

    def paint_marks(self, image, rect, density):
        # A chalk line is narrower than one sample. Supersample its coverage,
        # including the pitch and penalty-area cutouts, before terrain lighting.
        for tone, part in self.marks.query(*rect):
            x, y, right, bottom = part.bounds
            left, top = math.floor(x), math.floor(y)
            w, h = math.ceil(right) - left, math.ceil(bottom) - top
            r, g, b, alpha = ImageColor.getcolor(tone, "RGBA")
            scale = density * 4
            mask = Image.new("L", (w * scale, h * scale))
            draw = ImageDraw.Draw(mask)
            for i, ring in enumerate([part.exterior, *part.interiors]):
                xy = (np.asarray(ring.coords) - [left, top]) * scale
                draw.polygon(xy.ravel().tolist(), fill=alpha if i == 0 else 0)
            mask = mask.resize((w * density, h * density), Image.Resampling.BOX)
            offset = ((left - rect[0]) * density, (top - rect[1]) * density)
            image.paste((r, g, b), offset, mask)

    def ground_surface(self, l, t, w, h, density):
        rect = (l, t, l + w, t + h)
        im = Image.new("RGB", (w * density, h * density), BACKGROUND)
        d = ImageDraw.Draw(im)

        def local(p):
            return list(
                map(tuple, np.rint((p - [l, t]) * density).astype(int).tolist())
            )

        layers = defaultdict(list)
        decks = []
        for group, width, rings in self.ground.query(*rect):
            if group.startswith("bridge-"):
                decks.append((group[7:], local(rings[0])))
            else:
                layers[group].append((width, [local(p) for p in rings]))
        for group in LAND:
            for _, rings in layers[group]:
                if len(rings) == 1:
                    d.polygon(rings[0], fill=PALETTE[group])
                else:
                    mask = Image.new("1", im.size)
                    shape = ImageDraw.Draw(mask)
                    shape.polygon(rings[0], fill=1)
                    for hole in rings[1:]:
                        shape.polygon(hole, fill=0)
                    im.paste(PALETTE[group], (0, 0, im.width, im.height), mask)

        def line(group, color, extra=0):
            for width, rings in layers[group]:
                for ring in rings:
                    d.line(
                        ring,
                        fill=color,
                        width=max(1, round((width + extra) * SCALE * 0.83 * density)),
                        joint="curve",
                    )

        for surface in ORDER:
            for _, rings in layers["road-" + surface]:
                d.polygon(rings[0], fill=COLORS[surface])
        line("bike-track", "#9d805f", 0.55)
        line("bike-track", "#d9c6a5")
        line("rail", "#98947f")
        if layers["span-shadow"]:
            shade = ImageDraw.Draw(im, "RGBA")
            for _, rings in layers["span-shadow"]:
                shade.polygon(rings[0], fill=(0, 0, 0, 43))
        for color, polygon in decks:
            d.polygon(polygon, fill=color)
        self.paint_marks(im, rect, density)
        # Sample the terrain on a coarse grid and interpolate just the illumination.
        u, v = np.meshgrid(
            np.linspace(l, rect[2], max(2, w // 8)),
            np.linspace(t, rect[3], max(2, h // 8)),
        )
        z = 0
        for _ in range(3):
            x, y = inverse(u, v, z)
            z = np.nan_to_num(self.terrain.at(x, y))
        grad = np.nan_to_num(self.terrain.at(x + 16, y + 10) - z)
        shade = Image.fromarray(np.uint8(np.clip(128 + 5 * grad, 96, 156))).resize(
            im.size, Image.Resampling.BILINEAR
        )
        im = Image.fromarray(
            np.clip(
                np.asarray(im, dtype=np.int16)
                + np.asarray(shade, dtype=np.int16)[:, :, None]
                - 128,
                0,
                255,
            ).astype(np.uint8)
        )
        mask = Image.new("1", im.size)
        shadow = ImageDraw.Draw(mask)
        for p in self.shadows.query(*rect):
            shadow.polygon(local(p), fill=1)
        im.paste(im.point(lambda value: int(value * 0.76)), (0, 0), mask)
        rgb = np.array(im)
        depth = np.array(
            Image.fromarray(z.astype(np.float32)).resize(
                im.size, Image.Resampling.BILINEAR
            )
        )
        return rgb, depth

    def paint(self, l, t, w, h, density=1):
        rgb, depth = self.ground_surface(l, t, w, h, density)
        for left, top, elevation, colors, heights in survey_sprites(
            self.objects.query(l, t, l + w, t + h)
        ):
            if density == 1:
                colors, heights = colors[1::2, 1::2], heights[1::2, 1::2]
            stamp_surface(
                rgb,
                depth,
                (left - l) * density,
                (top - t) * density,
                colors,
                heights,
                elevation,
            )
        for quad, colour in self.faces.query(l, t, l + w, t + h):
            points = quad.copy()
            points[:, :2] = (points[:, :2] - [l, t]) * density
            for indices in ([0, 1, 2], [0, 2, 3]):
                triangle(rgb, depth, points[indices], colour)
        street_scene.draw_regional(rgb, depth, self.street, l, t, w, h, density)
        return Image.fromarray(rgb)


def village_geometry(terrain):
    points = {}
    groups = defaultdict(list)
    for p in json.loads((ROOT / "data/places.json").read_text()):
        x, y = TRANSFORM.transform(*p["position"]) - ORIGIN[:2]
        point = [round(v) for v in project(x, y, terrain.at(x, y))]
        points[p["id"]] = point
        if p["group"] == "food":
            groups[p["village"]].append(point)
    villages = []
    for name, p in groups.items():
        low = np.min(p, axis=0)
        high = np.max(p, axis=0)
        pad = (
            np.array([2050, 1540])
            if name in ("Kißlegg", "Immenried", "Waltershofen")
            else np.array([1300, 1000])
        )
        bounds = [
            int(v)
            for v in np.r_[
                np.floor((low - pad) / 512) * 512, np.ceil((high + pad) / 512) * 512
            ]
        ]
        bounds = [
            max(bounds[0], BOUNDS[0]),
            max(bounds[1], BOUNDS[1]),
            min(bounds[2], BOUNDS[2]),
            min(bounds[3], BOUNDS[3]),
        ]
        villages.append(
            {"name": name, "point": ((low + high) // 2).tolist(), "bounds": bounds}
        )
    return points, villages


def main(*, scenery_only=False):
    from cycling_school import bake_school
    from network_tracks import bake as bake_network_tracks
    from rail_masks import bake as bake_rail_masks
    from railway import bake as bake_railway
    from regional_traffic import bake as bake_regional_traffic
    from station import bake as bake_station

    prepare()
    tiles = cells()
    terrain = Terrain(tiles)
    for i, (e, n) in enumerate(tiles):
        terrain.add(e, n)
        if i % 10 == 0:
            print("Terrain", i + 1, "/", len(tiles), flush=True)
    export_location(terrain)
    points, villages = village_geometry(terrain)
    labels = []
    for node in json.loads((ROOT / "data/osm/settlements.json").read_text()):
        x, y = TRANSFORM.transform(*node["position"]) - ORIGIN[:2]
        sx, sy = project(x, y, terrain.at(x, y))
        if BOUNDS[0] <= sx < BOUNDS[2] and BOUNDS[1] <= sy < BOUNDS[3]:
            labels.append(
                {
                    "name": node["name"],
                    "kind": node["kind"],
                    "point": [round(sx), round(sy)],
                }
            )
    (ROOT / "src/data/settlements.json").write_text(
        json.dumps(labels, indent=2, ensure_ascii=False) + "\n"
    )
    objects, shadows = SpatialIndex(), SpatialIndex()
    ground = read_ground(terrain)
    riding_loops = park_geometry(terrain, ground)
    (ROOT / "src/data/bikepark.json").write_text(
        json.dumps(riding_loops, separators=(",", ":")) + "\n"
    )
    buildings, crowns = add_survey(terrain, objects, shadows, tiles)
    bake_network_tracks(terrain, objects)
    if not scenery_only:
        bake_station(terrain, objects)
        bake_railway(terrain)
        bake_regional_traffic(terrain, objects)
        bake_rail_masks(terrain, objects)
        bake_school(terrain, objects, shadows)
    scene = Scene(terrain, ground, objects, shadows)
    scene.add_schools_and_pitches()
    if not (CACHE / "town-detail.png").exists():
        build_town(scenery_only=scenery_only)
    with Image.open(CACHE / "town-detail.png") as original:
        town = original.convert("RGB")
    detail_bounds = [v["bounds"] for v in villages]
    bx, by = points["bikepark"]
    detail_bounds.append(
        [
            (bx - 256) // 512 * 512,
            (by - 256) // 512 * 512,
            math.ceil((bx + 256) / 512) * 512,
            math.ceil((by + 256) / 512) * 512,
        ]
    )
    venue_villages = {v["name"] for v in villages}
    for settlement in labels:
        if settlement["name"] in venue_villages:
            continue
        x, y = settlement["point"]
        # Keep the settlement itself sharp at street zoom, including small farmsteads.
        radius = 256 if settlement["kind"] == "isolated_dwelling" else 600
        detail_bounds.append(
            [
                max(BOUNDS[0], (x - radius) // 512 * 512),
                max(BOUNDS[1], (y - radius) // 512 * 512),
                min(BOUNDS[2], math.ceil((x + radius) / 512) * 512),
                min(BOUNDS[3], math.ceil((y + radius) / 512) * 512),
            ]
        )
    detail = {block for rect in detail_bounds for block in blocks(rect, 512)}
    detail.update(scene.detail_blocks())
    complete_buildings(
        detail, (rect for rect, item in objects.items if not isinstance(item, Tree))
    )
    for i, (x, y) in enumerate(blocks(BOUNDS, 1024)):
        l, t = x * 1024, y * 1024
        core = 0 <= l < WIDTH and 0 <= t < HEIGHT
        patches = [
            (a, b)
            for a, b in blocks((0, 0, 1024, 1024), 512)
            if (x * 2 + a, y * 2 + b) in detail
        ]
        density = 2 if core or patches else 1
        image = scene.paint(l, t, 1024, 1024, density)
        if core:
            xx, yy = np.meshgrid(
                np.arange(l * 2, (l + 1024) * 2) / 2,
                np.arange(t * 2, (t + 1024) * 2) / 2,
            )
            distance = np.minimum.reduce([xx, yy, WIDTH - 1 - xx, HEIGHT - 1 - yy])
            mask = Image.fromarray(
                np.uint8(np.clip(distance / TOWN_MARGIN, 0, 1) * 255)
            )
            image.paste(
                town.crop((l * 2, t * 2, (l + 1024) * 2, (t + 1024) * 2)), (0, 0), mask
            )
            town.paste(image, (l * 2, t * 2))
        else:
            for a, b in patches:
                tx, ty = x * 2 + a, y * 2 + b
                patch = image.crop((a * 1024, b * 1024, (a + 1) * 1024, (b + 1) * 1024))
                save_tile(patch.resize((512, 512), Image.Resampling.LANCZOS), 2, tx, ty)
                for u, v in blocks((0, 0, 1024, 1024), 512):
                    save_tile(
                        patch.crop((u * 512, v * 512, (u + 1) * 512, (v + 1) * 512)),
                        3,
                        tx * 2 + u,
                        ty * 2 + v,
                    )
        write_overview_tile(image.resize((512, 512), Image.Resampling.LANCZOS), 1, x, y)
        if i % 100 == 0:
            print("Region block", i + 1, flush=True)
    export_tiles(town, OUT.parent)
    for z in range(0, -6, -1):
        for x, y in blocks(BOUNDS, 256 * 2 ** (3 - z)):
            im = Image.new("RGB", (1024, 1024), BACKGROUND)
            for a in range(2):
                for b in range(2):
                    child = lossless_tile(z + 1, 2 * x + a, 2 * y + b)
                    if child.exists():
                        with Image.open(child) as tile:
                            im.paste(tile, (512 * a, 512 * b))
            write_overview_tile(
                im.resize((512, 512), Image.Resampling.LANCZOS), z, x, y
            )
    export_footprint()
    central = json.loads((ROOT / "src/data/atlas.json").read_text())["points"]
    for key, (x, y) in points.items():
        if key in central:
            x, y = central[key]
            image = town.crop(preview_box(key, x, y)).resize(
                (340, 240), Image.Resampling.LANCZOS
            )
        else:
            image = scene.paint(x - 170, y - 140, 340, 240, 2).resize(
                (340, 240), Image.Resampling.LANCZOS
            )
        image.save(OUT.parent / f"{key}.webp", quality=89)
    guide_previews(OUT.parent)
    data = {
        "bounds": BOUNDS,
        "points": points,
        "villages": villages,
        "detail": tile_manifest(detail, 512),
        "buildings": buildings,
        "trees": crowns,
    }
    (ROOT / "src/data/region.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        "Baked",
        len(villages),
        "settlements",
        len(points),
        "places",
        buildings,
        "buildings",
        crowns,
        "crowns",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenery-only",
        action="store_true",
        help="Repaint static scenery while retaining existing animation assets",
    )
    main(scenery_only=parser.parse_args().scenery_only)
