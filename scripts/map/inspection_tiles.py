"""Bake device-density inspection cells from surveyed town and regional geometry."""

import hashlib
import json
from io import BytesIO

import numpy as np
from building_supplement import models as supplementary_models
from detail_zoom import BOUNDS as TOWN_DETAIL
from detail_zoom import WEBP_QUALITY, geometry
from dgm025 import load as fine_terrain
from inspection_ground import TownGround
from landscape import buildings
from PIL import Image, ImageChops
from raster import HEIGHT, WIDTH, draw_face
from sources import CACHE, OSM, ROOT, rasters
from terrain_relief import relief_material
from tree_scene import town_trees

SPAN = 64  # one physical file spans four Leaflet cells at zoom 6
OUTPUT = 1024  # 2 samples per CSS pixel at zoom 6
DENSITY = 20  # filter the original triangles to the final sixteen samples
OUT = ROOT / "public/map/inspection"
MANIFEST = ROOT / "src/data/inspection.json"


def meadow_matches(image, size, parent, neighbour):
    """Keep local relief and never increase the cost of a cold zoom-six view."""
    # map-bundle.ts pairs vertical neighbours behind four 32-bit offsets.
    if not parent.is_file() or not neighbour.is_file():
        return False
    if 16 + parent.stat().st_size + neighbour.stat().st_size > size:
        return False
    with Image.open(parent) as tile:
        enlarged = tile.resize(image.size, Image.Resampling.BILINEAR)
    error = np.asarray(ImageChops.difference(image, enlarged)).max(axis=2)
    if error.max() > 18 or np.count_nonzero(error > 8) > error.size / 2000:
        return False
    # Relief changes brightness. Ignore WebP chroma noise here, but use
    # absolute differences so adjacent light and shade cannot cancel out.
    luma = ImageChops.difference(image.convert("L"), enlarged.convert("L"))
    step = OUTPUT // SPAN
    blocks = np.asarray(luma).reshape(SPAN, step, SPAN, step)
    return blocks.mean(axis=(1, 3)).max() <= 3.5


def town_image(source, face_free, col, row, parents=ROOT / "public/map/5"):
    """Return a WebP stream, or None when zoom five already covers this ground."""
    meadow = False
    if face_free:
        sample = source.resize((SPAN, SPAN), Image.Resampling.BOX)
        contrast = max(hi - lo for lo, hi in sample.getextrema())
        if contrast < 12:
            return None
        meadow = contrast <= 34 and relief_material(np.asarray(sample)).min() == 1
    image = source.resize((OUTPUT, OUTPUT), Image.Resampling.LANCZOS)
    stream = BytesIO()
    image.save(stream, format="WEBP", quality=WEBP_QUALITY, method=6)
    if meadow:
        folder = parents / str(col)
        if meadow_matches(
            image, stream.tell(), folder / f"{row}.webp", folder / f"{row ^ 1}.webp"
        ):
            return None
    return stream.getvalue()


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
                    col, row = left // SPAN, top // SPAN
                    if inside:
                        stream = town_image(
                            source,
                            not faces.query(left, top, left + SPAN, top + SPAN),
                            col,
                            row,
                        )
                        if stream is None:
                            continue
                        folder = OUT / str(col)
                        folder.mkdir(parents=True, exist_ok=True)
                        (folder / f"{row}.webp").write_bytes(stream)
                        cells.add((col, row))
                    else:
                        folder = CACHE.parent / "inspection-border" / str(col)
                        folder.mkdir(parents=True, exist_ok=True)
                        img = source.resize((OUTPUT, OUTPUT), Image.Resampling.LANCZOS)
                        img.save(folder / f"{row}.png", compress_level=1)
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
