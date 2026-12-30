"""Pack the regional survey into independently cacheable projected geometry cells."""

import argparse
import gzip
import json
import zlib
from math import ceil, floor

import ground_marks
import numpy as np
import street_scene
from bikepark import park_geometry
from landscape import PALETTE, draw_buildings
from raster import HEIGHT, SCALE, WIDTH, A, B, C, D, face_coordinate, project
from region import LAND
from region_scene import SpatialIndex, Terrain, read_ground, visit_survey
from region_sources import BOUNDS, cells, inverse, prepare
from regional_pack import PATH_UNITS, STREET_MATERIAL, commands, encode_grid
from roads import COLORS, ORDER
from shapely import box, make_valid
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.prepared import prep
from sources import ROOT
from tree_mesh import SILVER, VARIANT_COUNT, draw_trees, screen_bounds, tree_faces

OUT = ROOT / "public/map/regional-geometry"
# A footprint-only republish must never join old absolute paths and new
# relative paths within a single cell.
STORE = ROOT / ".cache/regional-geometry/relative"
SPAN = 512


# World positions are quantized to 1/100 of a native map pixel. Even at zoom 6
# on a DPR-3 screen the maximum rounding error is 0.12 physical pixels.
def rounded(value):
    return round(float(value), 2)


def paths(shape, offset):
    if shape.is_empty:
        return ""
    if shape.geom_type == "Polygon":
        return "".join(
            commands(np.asarray(ring.coords) - offset, True)
            for ring in [shape.exterior, *shape.interiors]
        )
    if shape.geom_type == "LineString":
        return commands(np.asarray(shape.coords) - offset, False)
    if hasattr(shape, "geoms"):
        return "".join(paths(part, offset) for part in shape.geoms)
    return ""


def index_terrain(ground):
    shapes = SpatialIndex()
    for bounds, (group, width, rings) in ground.items:
        if (
            group in LAND
            or group == "span-shadow"
            or group.startswith(("road-", "bridge-"))
        ):
            if len(rings[0]) < 3:
                continue
            shape = Polygon(rings[0], [r for r in rings[1:] if len(r) >= 3])
            if not shape.is_valid:
                shape = make_valid(shape)
        else:
            # Render metric stroke widths before clipping paths at a cell edge.
            shape = LineString(rings[0])
        shapes.add(bounds, (group, width, shape))
    return shapes


def surface_paths(ground, shadows, x, y):
    # Gutter retains stroke caps beyond the viewport and antialias coverage.
    rect = (x - 16, y - 16, x + SPAN + 16, y + SPAN + 16)
    clip = box(*rect)
    layer = {}

    order = (
        LAND
        + ["road-" + k for k in ORDER]
        + ["bike-border", "bike-track", "rail", "span-shadow", "bridges", "shadows"]
    )
    for name, width, shape in ground.query(*rect):
        cut = shape.intersection(clip)
        d = paths(cut, [x, y])
        if not d:
            continue

        def add(rank, color, stroke=0, bounds=cut.bounds, path=d):
            tiles = ground_marks.path_tiles(bounds, x, y, stroke, SPAN)
            layer.setdefault(rank, []).append([color, rounded(stroke), path, tiles])

        if name in LAND:
            add(name, PALETTE[name])
        elif name.startswith("road-"):
            add(name, COLORS[name[5:]])
        elif name == "span-shadow":
            add(name, "#0000002b")
        elif name.startswith("bridge-"):
            add("bridges", name[7:])
        elif name == "bike-track":
            add("bike-border", "#9d805f", (width + 0.55) * SCALE * 0.83)
            add(name, "#d9c6a5", width * SCALE * 0.83)
        else:
            add(name, "#98947f", width * SCALE * 0.83)
    shadow_path = []
    for coords in shadows.query(*rect):
        p = Polygon(coords)
        if not p.is_valid:
            p = make_valid(p)
        # Nonzero fill unions overlapping projected shadows. Normalize winding.
        if p.geom_type == "Polygon":
            p = orient(p, sign=1)
        shape = p.intersection(clip)
        if shape.geom_type == "Polygon":
            shape = orient(shape, sign=1)
        shadow_path.append(paths(shape, [x, y]))
    return [s for kind in order for s in layer.get(kind, [])], "".join(shadow_path)


def index_building(index, model, draw=draw_buildings):
    """Keep only faces touching the cell, with coordinates from the whole face."""

    def capture(_im, _z, points, indices, color, kind=0, base=0, phase=0, **_):
        x, y, z = points.T
        sx, sy = project(x, y, z)
        # Solid details need no texture coordinate. On fitted walls the last
        # material slot holds the width instead of a repeating pattern offset.
        u = face_coordinate(points, kind) if kind else np.zeros_like(z)
        if 0 < kind < 5:
            u += phase
        index.add(
            (sx.min(), sy.min(), sx.max(), sy.max()),
            (
                np.column_stack([sx, sy, z, u]),
                np.asarray(indices).ravel().tolist(),
                np.clip(color, 0, 255).astype(int).tolist(),
                int(kind),
                rounded(base),
                rounded(phase),
            ),
        )

    draw(None, None, [model], emit=capture)


def index_street(terrain, buildings, shadows):
    def covered(u, v):
        # Only the town rectangle is permanently rasterised. Include the
        # tallest lamp and the longest shadow across its boundary.
        return 18 <= u < WIDTH - 18 and 18 <= v < HEIGHT - 18

    street = SpatialIndex()
    street_scene.regional(terrain, street, shadows, covered)
    for bounds, (points, indices, color) in street.items:
        x, y = project(*points.T)
        coords = np.column_stack([x, y, points[:, 2], np.zeros(len(x))])
        buildings.add(
            bounds,
            (
                coords,
                indices.ravel().tolist(),
                color.astype(int).tolist(),
                STREET_MATERIAL,
                0,
                0,
            ),
        )


def inspection_blocks():
    """Local raster blocks per pack, from the same manifest as the client."""
    data = json.loads((ROOT / "src/data/inspection-region.json").read_text())
    span = data["span"]
    if SPAN % span:
        raise ValueError("Regional inspection must align with geometry cells")
    side = SPAN // span
    result = {}
    for row, runs in data["rows"].items():
        y = int(row)
        for start, end in runs:
            for x in range(start, end):
                cell = f"{x // side}/{y // side}.pack"
                result.setdefault(cell, set()).add((x % side, y % side))
    return span, result


def omit_baked(data, span, blocks):
    """Keep the original cached faces if inspection coverage later shrinks."""
    pack = json.loads(gzip.decompress(data))

    def needed(face):
        if face[3] != STREET_MATERIAL:
            return True
        xs, ys = face[0][::4], face[0][1::4]
        # Leave one pixel at the edge for sample coverage in adjacent tiles.
        return any(
            (x, y) not in blocks
            for x in range(floor((min(xs) - 1) / span), floor((max(xs) + 1) / span) + 1)
            for y in range(floor((min(ys) - 1) / span), floor((max(ys) + 1) / span) + 1)
        )

    kept = [face for face in pack[3] if needed(face)]
    if len(kept) == len(pack[3]):
        return data
    pack[3] = kept
    return gzip.compress(
        json.dumps(pack, separators=(",", ":")).encode(), compresslevel=9, mtime=0
    )


def tree_templates():
    return [
        [
            [
                np.round(points, 5).ravel().tolist(),
                np.asarray(indices).ravel().tolist(),
                color.tolist(),
            ]
            for points, indices, color in tree_faces(variant)
        ]
        for variant in range(VARIANT_COUNT)
    ]


def tile_coords(bounds):
    return (
        (x, y)
        for x in range(floor(bounds[0] / SPAN), ceil(bounds[2] / SPAN))
        for y in range(floor(bounds[1] / SPAN), ceil(bounds[3] / SPAN))
    )


def published_cell(data):
    """Choose the smaller single gzip member and collect the tree flag in one pass."""
    raw = gzip.decompress(data)
    pack = json.loads(raw)
    fields = [json.dumps(field, separators=(",", ":")).encode() for field in pack]
    fields[0] = b"[" + fields[0]
    fields[-1] += b"]"
    # Keep even whitespace and numeric spelling intact in an older cache.
    if b",".join(fields) == raw:
        # Give paths, light, meshes and elevations separate Huffman tables
        # while retaining the DEFLATE history across their boundaries.
        stream = zlib.compressobj(9, zlib.DEFLATED, 31, 7, zlib.Z_FILTERED)
        candidate = bytearray()
        for i, field in enumerate(fields):
            if i in (2, 3, 5):
                candidate.extend(stream.flush(zlib.Z_BLOCK))
            candidate.extend(stream.compress(b"," + field if i else field))
        candidate.extend(stream.flush())
        if len(candidate) < len(data):
            data = bytes(candidate)
    # Both producers use a simple header with no optional fields. zlib
    # records the host OS, whereas gzip.compress uses 255 (unspecified).
    if data[9] != 255:
        data = data[:9] + b"\xff" + data[10:]
    return data, bool(pack[4])


def write_geometry_manifest(treeless):
    manifest = {
        "span": SPAN,
        "camera": [A, B, C, D, SCALE],
        "treeless": sorted(treeless),
    }
    (ROOT / "src/data/geometry.json").write_text(
        json.dumps(manifest, separators=(",", ":")) + "\n"
    )


def publish():
    footprint = json.loads((ROOT / "src/data/footprint.json").read_text())
    shape = prep(Polygon(footprint["terrain"]))
    wanted = {
        f"{x}/{y}.pack"
        for x, y in tile_coords(footprint["bounds"])
        if shape.intersects(box(x * SPAN, y * SPAN, (x + 1) * SPAN, (y + 1) * SPAN))
    }
    wanted.add("trees.pack")
    missing = next((path for path in wanted if not (STORE / path).is_file()), None)
    if missing:
        raise ValueError(
            f"Missing cached survey cell {missing}. Run vector_region.py to rebuild the regional geometry."
        )

    treeless = []

    def write(path, data):
        # Only the final cell includes inspection pruning and authored marks.
        # Reuse its original gzip as the baseline even on a cache-only publish.
        if path != "trees.pack":
            data, has_trees = published_cell(data)
            if not has_trees:
                treeless.append(path.removesuffix(".pack"))
        target = OUT / path
        if not target.exists() or target.read_bytes() != data:
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_suffix(".tmp")
            temporary.write_bytes(data)
            temporary.replace(target)

    # The authored marks stand on the published terrain. They are added to
    # the survey's cells here, so the cache keeps the survey alone.
    touched = {f"{x}/{y}.pack": (x, y) for x, y in ground_marks.cells(SPAN)}
    span, baked = inspection_blocks()

    def surveyed(path):
        data = (STORE / path).read_bytes()
        return omit_baked(data, span, baked[path]) if path in baked else data

    for path in sorted(wanted):
        if path not in touched:
            write(path, surveyed(path))
    for path in sorted(wanted & touched.keys()):
        write(path, ground_marks.marked(surveyed(path), *touched[path], SPAN, paths))
    for public in OUT.glob("*/*.pack"):
        relative = public.relative_to(OUT)
        if relative.as_posix() not in wanted:
            # Keep even a previously published version if coverage contracts.
            archived = ROOT / ".cache/retired-regional-geometry" / relative
            archived.parent.mkdir(parents=True, exist_ok=True)
            public.replace(archived)
    write_geometry_manifest(treeless)
    print(f"Published {len(wanted) - 1} regional geometry cells", flush=True)


def main():
    selected = list(tile_coords(BOUNDS))
    prepare()
    tiles = cells()
    terrain = Terrain(tiles)
    for e, n in tiles:
        terrain.add(e, n)
    ground = read_ground(terrain)
    park_geometry(terrain, ground)
    ground = index_terrain(ground)
    buildings, trees, shadows = SpatialIndex(), SpatialIndex(), SpatialIndex()

    def building(model):
        index_building(buildings, model)

    def tree(crown):
        if crown.root_offset:
            # Three leaning trunks use local faces. Keep the shared tree
            # templates and the instance format identical for all other cells.
            index_building(buildings, crown, draw_trees)
            return
        px, py = project(crown.x, crown.y, crown.z)
        trees.add(
            screen_bounds(crown),
            (
                px,
                py,
                rounded(crown.z),
                crown.height,
                crown.radius_x,
                crown.radius_y,
                crown.variant,
            ),
        )

    visit_survey(terrain, shadows, tiles, building, tree)
    index_street(terrain, buildings, shadows)
    STORE.mkdir(parents=True, exist_ok=True)
    (STORE / "trees.pack").write_bytes(
        gzip.compress(
            json.dumps(tree_templates(), separators=(",", ":")).encode(), mtime=0
        )
    )
    for number, (bx, by) in enumerate(selected):
        x, y = bx * SPAN, by * SPAN
        rect = (x - 1, y - 1, x + SPAN + 1, y + SPAN + 1)
        surface, shade = surface_paths(ground, shadows, x, y)
        faces = [
            [
                np.round(coords - [x, y, 0, 0], 2).ravel().tolist(),
                indices,
                color,
                kind,
                base,
                phase,
            ]
            for coords, indices, color, kind, base, phase in buildings.query(*rect)
        ]
        crowns = [
            [rounded(px - x), rounded(py - y), *rest]
            for px, py, *rest in trees.query(*rect)
        ]
        if any(crown[-1] >= SILVER for crown in crowns):
            # A tile draws one contiguous range of the shared vertex buffer.
            # Interleave young and mature trees by screen row in dense beds.
            crowns.sort(key=lambda crown: (crown[1], crown[0]))
        u, v = np.meshgrid(np.linspace(x, x + SPAN, 33), np.linspace(y, y + SPAN, 33))
        z = 0.0
        for _ in range(4):
            e, n = inverse(u, v, z)
            z = np.nan_to_num(terrain.at(e, n))
        illumination = np.uint8(
            np.clip(128 + 5 * np.nan_to_num(terrain.at(e + 16, n + 10) - z), 96, 156)
        )
        pack = [
            surface,
            shade,
            encode_grid(illumination),
            faces,
            crowns,
            [
                rounded(z.min()),
                rounded(z.max() - z.min()),
                encode_grid(
                    np.round((z - z.min()) / max(0.0001, z.max() - z.min()) * 255)
                ),
            ],
            PATH_UNITS,
        ]
        folder = STORE / str(bx)
        folder.mkdir(exist_ok=True)
        (folder / f"{by}.pack").write_bytes(
            gzip.compress(
                json.dumps(pack, separators=(",", ":")).encode(),
                compresslevel=9,
                mtime=0,
            )
        )
        if number % 200 == 0:
            print(f"Regional geometry {number + 1}/{len(selected)}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--publish",
        action="store_true",
        help="Use the cached survey cells after a change of footprint or ground marks",
    )
    if not parser.parse_args().publish:
        main()
    publish()
