"""Bake device-density inspection cells from surveyed town and regional geometry."""

import hashlib
import json

from building_supplement import models as supplementary_models
from detail_zoom import BOUNDS as TOWN_DETAIL
from detail_zoom import WEBP_QUALITY, geometry
from dgm025 import load as fine_terrain
from inspection_ground import TownGround
from landscape import buildings
from PIL import Image
from raster import HEIGHT, WIDTH, draw_face
from sources import CACHE, OSM, ROOT, rasters
from tree_scene import town_trees

SPAN = 64  # one physical file spans four Leaflet cells at zoom 6
OUTPUT = 1024  # 2 samples per CSS pixel at zoom 6
DENSITY = 20  # filter the original triangles to the final sixteen samples
OUT = ROOT / "public/map/inspection"
MANIFEST = ROOT / "src/data/inspection.json"


def town():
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
    faces = geometry(models, trees, height, (0, 0, WIDTH, HEIGHT))
    ground = TownGround(
        height, json.loads(OSM.read_text()), models, trees, fine_terrain()
    )
    cells = set()
    # Render four adjacent children together. Region blending consumes a separate
    # cache of unblended town-border samples in the following generation step.
    west, north, east, south = TOWN_DETAIL
    for y in range(0, HEIGHT, SPAN * 2):
        for x in range(0, WIDTH, SPAN * 2):
            relief = TOWN_DETAIL if west <= x < east and north <= y < south else None
            rgb, depth = ground.render(x, y, SPAN * 2, DENSITY, relief)
            for face in faces.query(x, y, x + SPAN * 2, y + SPAN * 2):
                draw_face(rgb, depth, *face, offset=(x, y), density=DENSITY)
            picture = Image.fromarray(rgb)
            for tx in range(2):
                for ty in range(2):
                    left = x + tx * SPAN
                    top = y + ty * SPAN
                    inside = west <= left < east and north <= top < south
                    source = picture.crop(
                        (
                            tx * SPAN * DENSITY,
                            ty * SPAN * DENSITY,
                            (tx + 1) * SPAN * DENSITY,
                            (ty + 1) * SPAN * DENSITY,
                        )
                    )
                    if (
                        inside
                        and not faces.query(left, top, left + SPAN, top + SPAN)
                        and all(
                            hi - lo < 12
                            for lo, hi in source.resize(
                                (64, 64), Image.Resampling.BOX
                            ).getextrema()
                        )
                    ):
                        continue
                    folder = (
                        OUT if inside else CACHE.parent / "inspection-border"
                    ) / str(left // SPAN)
                    folder.mkdir(parents=True, exist_ok=True)
                    img = source.resize((OUTPUT, OUTPUT), Image.Resampling.LANCZOS)
                    if inside:
                        img.save(
                            folder / f"{top // SPAN}.webp",
                            quality=WEBP_QUALITY,
                            method=6,
                        )
                        cells.add((left // SPAN, top // SPAN))
                    else:
                        img.save(folder / f"{top // SPAN}.png", compress_level=1)
        print(f"Inspection through town row {y // SPAN + 1}", flush=True)
    return cells


def write_manifest(cells, manifest=MANIFEST, span=SPAN):
    # Contiguous column runs per row keep the source lookup compact.
    rows = {}
    for x, y in sorted(cells, key=lambda cell: (cell[1], cell[0])):
        runs = rows.setdefault(y, [])
        if runs and runs[-1][1] == x:
            runs[-1][1] += 1
        else:
            runs.append([x, x + 1])
    temporary = manifest.with_suffix(".tmp")
    temporary.write_text(
        json.dumps({"span": span, "rows": rows}, separators=(",", ":")) + "\n"
    )
    temporary.replace(manifest)


def publish_town(cells):
    write_manifest(cells)
    # A formerly detailed cell can now use its zoom-five parent. Retire
    # these generated files only after the replacement lookup is published.
    for path in OUT.glob("*/*.webp"):
        if (int(path.parent.name), int(path.stem)) in cells:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        archive = CACHE.parent / "retired-inspection" / digest / path.relative_to(OUT)
        archive.parent.mkdir(parents=True, exist_ok=True)
        path.replace(archive)


if __name__ == "__main__":
    publish_town(town())
