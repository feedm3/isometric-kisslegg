"""Generate identical survey triangles for the browser rendering comparison.
Run with PYTHONPATH=scripts/map .venv/bin/python scripts/benchmark/scene.py.
"""

import gzip
import json
import struct

import numpy as np
from landscape import buildings, draw_buildings
from PIL import Image
from raster import project, triangle
from sources import ROOT, rasters
from tree_mesh import draw_trees
from tree_scene import town_trees

OUT = ROOT / ".cache/renderer-benchmark"
LEFT, TOP, W, H = 950, 560, 2048, 1536


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ground, canopy = rasters()
    models = buildings()
    trees = town_trees(canopy, ground, models)
    positions = []
    colors = []

    def capture(_rgb, _depth, points, indices, color, *_args, **_kwargs):
        x, y, z = points.T
        sx, sy = project(x, y, z)
        sx -= LEFT
        sy -= TOP
        if sx.max() < 0 or sy.max() < 0 or sx.min() > W or sy.min() > H:
            return
        coords = np.column_stack([sx, sy, z])[indices].reshape(-1, 3)
        positions.append(coords)
        colors.append(
            np.tile(np.clip(color, 0, 255).astype(np.uint8), (len(coords), 1))
        )

    draw_buildings(None, None, models, emit=capture)
    draw_trees(None, None, trees, emit=capture)
    positions = np.concatenate(positions).astype("<f4")
    colors = np.concatenate(colors)
    # Position and flat material colour share one GPU upload. Index matching vertices.
    vertex = np.zeros((len(colors), 16), np.uint8)
    vertex[:, :12] = positions.view(np.uint8).reshape(-1, 12)
    vertex[:, 12:15] = colors
    vertex[:, 15] = 255
    unique, indices = np.unique(vertex, axis=0, return_inverse=True)
    mesh = (
        struct.pack("<II", len(unique), len(indices))
        + unique.tobytes()
        + indices.astype("<u4").tobytes()
    )
    (OUT / "mesh.gz").write_bytes(gzip.compress(mesh, mtime=0))

    def bake(scale):
        rgb = np.full((H * scale, W * scale, 3), [189, 202, 148], np.uint8)
        depth = np.full((H * scale, W * scale), -1000.0, np.float32)
        coords = np.column_stack(
            (positions[:, :2] * scale, positions[:, 2], np.zeros(len(colors)))
        ).reshape(-1, 3, 4)
        for tri, color in zip(coords, colors[::3]):
            triangle(rgb, depth, tri, color)
        return Image.fromarray(rgb)

    bake(1).save(OUT / "raster-1.webp", quality=89)
    bake(3).resize((2 * W, 2 * H), Image.Resampling.LANCZOS).save(
        OUT / "raster-2.webp", quality=89
    )
    # A central 480 x 320 native pixel crop viewed at 2x; use a 4x reference.
    ref = bake(4).crop(
        ((W // 2 - 240) * 4, (H // 2 - 160) * 4, (W // 2 + 240) * 4, (H // 2 + 160) * 4)
    )
    ref.resize((960, 640), Image.Resampling.LANCZOS).save(OUT / "reference.png")
    print(
        json.dumps(
            {
                "triangles": len(indices) // 3,
                "vertices": len(unique),
                "width": W,
                "height": H,
            }
        )
    )


if __name__ == "__main__":
    main()
