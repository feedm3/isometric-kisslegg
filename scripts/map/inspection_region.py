"""Regenerate close regional scenery along the railway and at outdoor activities."""

import json
from math import ceil, floor

import numpy as np
import street_scene
from bikepark import park_geometry
from detail_zoom import WEBP_QUALITY
from landscape import draw_buildings
from PIL import Image
from raster import HEIGHT, TOWN_MARGIN, WIDTH, draw_face, project
from region import Scene
from region import blocks as region_blocks
from region_scene import SpatialIndex, Terrain, read_ground, visit_survey
from region_sources import cells, inverse, prepare
from sources import CACHE, ROOT
from tree_mesh import draw_trees, screen_bounds

BLOCK = 128
DENSITY = 16
OUT = ROOT / "public/map/inspection-region"


def blocks(rect, size):
    l, t, r, b = rect
    return region_blocks((floor(l), floor(t), ceil(r), ceil(b)), size)


def scene_blocks():
    def data(name):
        return json.loads((ROOT / f"src/data/{name}.json").read_text())

    station = data("station")["bounds"]
    cycling = data("cycling-school")["bounds"]
    park = np.vstack(data("bikepark"))[:, :2]
    # Everywhere along the town boundary its finer survey gradually replaces
    # regional objects over TOWN_MARGIN native pixels. Include this whole ring.
    result = {
        (x, y)
        for x in range(WIDTH // BLOCK)
        for y in range(HEIGHT // BLOCK)
        if x in (0, WIDTH // BLOCK - 1) or y in (0, HEIGHT // BLOCK - 1)
    }
    for left, top, right, bottom in [
        *station,
        cycling,
        (*park.min(axis=0), *park.max(axis=0)),
    ]:
        # Include the scenery around the scene on a wide desktop as well as a phone.
        result.update(blocks((left - 96, top - 96, right + 96, bottom + 96), BLOCK))
    return {
        (x, y)
        for x, y in result
        if not (1 <= x < WIDTH // BLOCK - 1 and 1 <= y < HEIGHT // BLOCK - 1)
    }


def main():
    selected = scene_blocks()
    # Read the contributing survey tiles plus a border for tall structures and terrain interpolation.
    candidates = set()
    for bx, by in selected:
        corners = [
            inverse(x, y, z)
            for x in (bx * BLOCK - 192, (bx + 1) * BLOCK + 192)
            for y in (by * BLOCK - 192, (by + 1) * BLOCK + 192)
            for z in (-70, 150)
        ]
        minimum, maximum = np.min(corners, axis=0), np.max(corners, axis=0)
        for e, n in cells():
            west, south = (e - 566) * 1000, (n - 5293) * 1000
            if (
                west <= maximum[0]
                and south <= maximum[1]
                and west + 2000 >= minimum[0]
                and south + 2000 >= minimum[1]
            ):
                candidates.add((e, n))
    prepare()
    terrain = Terrain(sorted(candidates))
    for e, n in sorted(candidates):
        terrain.add(e, n)
    ground = read_ground(terrain)
    park_geometry(terrain, ground)
    shadows, faces = SpatialIndex(), SpatialIndex()

    def collect(_rgb, _depth, points, indices, color, *style, **_):
        x, y = project(*points.T)
        bounds = (x.min(), y.min(), x.max(), y.max())
        faces.add(bounds, (points, indices, color, *style))

    def building(model):
        points = np.vstack([rings[0] for _, rings in model[1]])
        x, y = project(*points.T)
        if any(
            cell in selected
            for cell in blocks(
                (x.min() - 1, y.min() - 1, x.max() + 1, y.max() + 1), BLOCK
            )
        ):
            draw_buildings(None, None, [model], emit=collect)

    def tree(crown):
        if any(cell in selected for cell in blocks(screen_bounds(crown), BLOCK)):
            draw_trees(None, None, [crown], emit=collect)

    visit_survey(terrain, shadows, sorted(candidates), building, tree)
    scene = Scene(terrain, ground, None, shadows)
    for i, (bx, by) in enumerate(sorted(selected)):
        left, top = bx * BLOCK, by * BLOCK
        # Gutter keeps antialiasing and line joins continuous at independent cell edges.
        l, t, side = left - 1, top - 1, BLOCK + 2
        rgb, depth = scene.ground_surface(l, t, side, side, DENSITY)
        for face in faces.query(l, t, l + side, t + side):
            draw_face(rgb, depth, *face, offset=(l, t), density=DENSITY)
        street_scene.draw_regional(rgb, depth, scene.street, l, t, side, side, DENSITY)
        scene_image = Image.fromarray(rgb)
        if 0 <= left < WIDTH and 0 <= top < HEIGHT:
            old = Image.new("RGB", (BLOCK * DENSITY,) * 2)
            for col in range(2):
                for row in range(2):
                    path = (
                        CACHE.parent
                        / "inspection-border"
                        / str(bx * 2 + col)
                        / f"{by * 2 + row}.png"
                    )
                    with Image.open(path) as child:
                        old.paste(
                            child,
                            (col * BLOCK * DENSITY // 2, row * BLOCK * DENSITY // 2),
                        )
            xx = np.arange(BLOCK * DENSITY) / DENSITY + left
            yy = np.arange(BLOCK * DENSITY) / DENSITY + top
            edge = np.minimum(
                np.minimum(xx, WIDTH - 1 - xx)[None, :],
                np.minimum(yy, HEIGHT - 1 - yy)[:, None],
            )
            scene_image.paste(
                old,
                (DENSITY, DENSITY),
                Image.fromarray(np.uint8(np.clip(edge / TOWN_MARGIN, 0, 1) * 255)),
            )
        for z, span, px in [
            (4, BLOCK, 512),
            (5, BLOCK // 2, 512),
            (6, BLOCK // 2, 1024),
        ]:
            for x in range(left, left + BLOCK, span):
                folder = OUT / str(z) / str(x // span)
                folder.mkdir(parents=True, exist_ok=True)
                for y in range(top, top + BLOCK, span):
                    u, v = (x - l) * DENSITY, (y - t) * DENSITY
                    img = scene_image.resize(
                        (px, px),
                        Image.Resampling.LANCZOS,
                        box=(u, v, u + span * DENSITY, v + span * DENSITY),
                    )
                    img.save(folder / f"{y // span}.webp", quality=WEBP_QUALITY, method=6)
        if i % 20 == 0:
            print(f"Regional inspection {i + 1}/{len(selected)}", flush=True)
    return selected


if __name__ == "__main__":
    from inspection_tiles import write_manifest

    write_manifest(main(), ROOT / "src/data/inspection-region.json", BLOCK)
