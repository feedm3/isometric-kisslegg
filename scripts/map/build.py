"""Build the town from the pinned survey. All output is local and static."""

import argparse
import json

import numpy as np
import street_scene
from bridges import paint_decks, town_decks
from building_supplement import models as supplementary_models
from ducks import bake_ducks
from landscape import (
    buildings,
    draw_buildings,
    ground_art,
    shade_ground,
)
from party import bake_party
from PIL import Image
from previews import guide_previews, preview_box, town_preview
from raster import HEIGHT, WIDTH, project
from schoolyard import bake_schoolyard
from sources import CACHE, ORIGIN, OSM, ROOT, TRANSFORM, rasters
from traffic import JUNCTION, WITNESS_AREA, bake
from tree_mesh import draw_trees
from tree_scene import town_trees
from walkers import bake_walks


def export_tiles(scene, out):
    town_preview(scene, out)
    for zoom in range(4):
        scale = 2 ** (3 - zoom)
        level = scene.resize(
            (WIDTH * 2 // scale, HEIGHT * 2 // scale), Image.Resampling.LANCZOS
        )
        for x in range(0, level.width, 512):
            folder = out / str(zoom) / str(x // 512)
            folder.mkdir(parents=True, exist_ok=True)
            for y in range(0, level.height, 512):
                level.crop((x, y, x + 512, y + 512)).save(
                    folder / f"{y // 512}.webp", quality=88, method=6
                )


def main(*, scenery_only=False):
    out = ROOT / "public/map"
    out.mkdir(parents=True, exist_ok=True)
    features = json.loads(OSM.read_text())
    height, canopy = rasters()
    models = buildings()
    models.extend(
        supplementary_models(
            (565, 5292),
            lambda x, y: height[int(y + 1000), int(x + 1000)],
            (0, 0, WIDTH, HEIGHT),
        )
    )
    trees = town_trees(canopy, height, models)
    print(f"Drawing {len(models)} buildings and {len(trees)} crowns", flush=True)
    density = 3
    rgb, depth = shade_ground(ground_art(features), height, models, trees, density)
    paint_decks(rgb, depth, town_decks(features, height), (0, 0), density)
    draw_buildings(rgb, depth, models, density=density)
    x0, y0, x1, y1 = WITNESS_AREA
    buildings_depth = depth[
        y0 * density : y1 * density, x0 * density : x1 * density
    ].copy()
    draw_trees(rgb, depth, trees, density=density)
    np.save(CACHE / "town-depth.npy", depth)
    # Keep the original survey depth for moving actors. Copy-on-write
    # faults only the pages that contain furniture into a separate buffer.
    street_scene.town(
        rgb, np.load(CACHE / "town-depth.npy", mmap_mode="c"), height, density
    )
    scene = Image.fromarray(rgb).resize(
        (WIDTH * 2, HEIGHT * 2), Image.Resampling.LANCZOS
    )
    del rgb
    np.save(CACHE / "town-height.npy", height)
    scene.save(CACHE / "town-detail.png")
    export_tiles(scene, out)
    if scenery_only:
        meta = json.loads((ROOT / "src/data/atlas.json").read_text())["traffic"]
    else:
        bake_ducks(features, height, depth, density, out)
        bake_schoolyard(height, depth, models, out)
        bake_party(features, height, depth, density, models, out)
        bake_walks(features, height, depth, density, models, out)
        meta = bake(features, height, depth, density, buildings_depth, out)
    points = {}
    for place in json.loads((ROOT / "data/places.json").read_text()):
        if "position" not in place:
            continue
        key = place["id"]
        lon, lat = place["position"]
        x, y = TRANSFORM.transform(lon, lat) - ORIGIN[:2]
        if not (-1000 <= x < 1000 and -1000 <= y < 1000):
            continue
        h = height[int(y + 1000), int(x + 1000)]
        cx, cy = [round(v) for v in project(x, y, h)]
        if not (0 <= cx < WIDTH and 0 <= cy < HEIGHT):
            continue
        points[key] = [cx, cy]
        scene.crop(preview_box(key, cx, cy)).resize(
            (340, 240), Image.Resampling.LANCZOS
        ).save(out / f"{key}.webp", quality=89)
    guide_previews(out)
    x, y = JUNCTION
    points["junction"] = [
        round(v) for v in project(x, y, height[int(y + 1000), int(x + 1000)])
    ]
    data = {
        "width": WIDTH,
        "height": HEIGHT,
        "nativeZoom": 3,
        "points": points,
        "buildings": len(models),
        "trees": len(trees),
        "traffic": meta,
    }
    (ROOT / "src/data/atlas.json").write_text(json.dumps(data, indent=2) + "\n")
    print(json.dumps(data), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scenery-only",
        action="store_true",
        help="Repaint static scenery while retaining existing animation assets",
    )
    main(scenery_only=parser.parse_args().scenery_only)
