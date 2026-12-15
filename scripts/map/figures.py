"""Original miniature figure artwork with per-sample height for scene clipping."""

import math

import numpy as np
from PIL import Image

from lossless_webp import save_lossless_webp
from raster import SCALE, A, B, C, D
from sun import EAST, NORTH, TONE

SHADES = np.linspace(0.63, 1.05, 7)


def figure(heading, cell, density, anchor_x, anchor_y, materials, *, shadow=True):
    """Return indexed colour, world height and an oriented ellipsoid brush.

    Each ellipsoid also darkens the ground it hides from the sun, so a raised
    foot or a jumping child leaves its shadow on the ground.
    """
    co, si = math.cos(heading), math.sin(heading)
    y, x = np.indices((cell, cell), dtype=float)
    u = (x + 0.5 - anchor_x) / (density * SCALE)
    v = -(y + 0.5 - anchor_y) / (density * SCALE * C)
    east, north = A * u + B * v, -B * u + A * v
    along, across = co * east + si * north, -si * east + co * north
    # A screen ray starts at z=0. Its local horizontal coordinates vary with z.
    da = -D / C * (B * co + A * si)
    db = -D / C * (-B * si + A * co)
    pixels = np.zeros((cell, cell), dtype=np.uint8)
    depth = np.full((cell, cell), -100.0)
    # From a ground sample towards the sun, in the same local coordinates.
    sa = -(co * EAST + si * NORTH)
    sb = si * EAST - co * NORTH
    # Half a sample of margin keeps thin limbs connected at base density.
    margin = 0.5 / (density * SCALE)

    def oval(center, radius, colour, lean=0.0, sideways=0.0):
        # Shear in the forward direction so knees/elbows can swing.
        a, b, z = center
        ra, rb, rz = radius
        if shadow:
            qa, qb, qz = ra + margin, rb + margin, rz + margin
            sx, sy, sz = (sa - lean) / qa, (sb - sideways) / qb, 1 / qz
            ox, oy, oz = (
                (along - a + lean * z) / qa,
                (across - b + sideways * z) / qb,
                -z / qz,
            )
            aa = sx * sx + sy * sy + sz * sz
            half_b = ox * sx + oy * sy + oz * sz
            disc = half_b * half_b - aa * (ox * ox + oy * oy + oz * oz - 1)
            # The ray must meet the far side above the ground.
            shaded = (disc >= 0) & (np.sqrt(np.maximum(disc, 0)) > half_b)
            shaded &= depth < 0.03
            pixels[shaded] = 1
            depth[shaded] = 0.03
        dx, dy, dz = (da - lean) / ra, (db - sideways) / rb, 1 / rz
        px, py, pz = (
            (along - a + lean * z) / ra,
            (across - b + sideways * z) / rb,
            -z / rz,
        )
        aa = dx * dx + dy * dy + dz * dz
        half_b = px * dx + py * dy + pz * dz
        cc = px * px + py * py + pz * pz - 1
        disc = half_b * half_b - aa * cc
        near = (np.sqrt(np.maximum(disc, 0)) - half_b) / aa
        mask = (disc >= 0) & (near > depth)
        t = near[mask]
        nx = (px[mask] + dx * t) / ra
        ny = (py[mask] + dy * t) / rb
        nz = (pz + dz * t) / rz - lean * nx - sideways * ny
        dot = -0.6 * (co * nx - si * ny) - 0.45 * (si * nx + co * ny) + 0.65 * nz
        cosine = dot / np.sqrt(nx * nx + ny * ny + nz * nz)
        shade = np.rint((np.clip(cosine, -1, 1) + 1) * (len(SHADES) - 1) / 2)
        pixels[mask] = 2 + materials.index(colour) * len(SHADES) + shade
        depth[mask] = t

    return pixels, depth, oval


def save_figure_sheet(frames, path, cell, columns, materials, underlay=TONE):
    # All frames share one rectangle. The transparent padding needed by the
    # foot anchor costs no decoded texture memory.
    used = np.zeros((cell, cell), dtype=bool)
    for raw in frames:
        used |= np.frombuffer(raw, np.uint8).reshape(cell, cell) != 0
    y, x = np.where(used)
    crop = (int(x.min()), int(y.min()), int(x.max() + 1), int(y.max() + 1))
    if min(crop[:2]) < 1 or max(crop[2:]) > cell - 1:
        raise ValueError("Artwork reaches beyond its sprite cell")
    width, tall = crop[2] - crop[0], crop[3] - crop[1]
    sheet = Image.new("P", (columns * width, math.ceil(len(frames) / columns) * tall))
    for frame, raw in enumerate(frames):
        sheet.paste(
            Image.frombytes("P", (cell, cell), raw).crop(crop),
            ((frame % columns) * width, (frame // columns) * tall),
        )
    save_palette(sheet, path, materials, underlay)
    return {"left": crop[0], "top": crop[1], "width": width, "height": tall}


def save_palette(sheet, path, materials, underlay=TONE):
    palette = [0, 0, 0, *underlay[:3]]
    for colour in materials:
        for shade in SHADES:
            palette.extend(
                (np.array(tuple(bytes.fromhex(colour))) * shade)
                .clip(0, 255)
                .astype(int)
            )
    sheet.putpalette(palette)
    sheet.info["transparency"] = bytes([0, underlay[3]])
    save_lossless_webp(sheet, path)


def save_model_strip(frames, columns, path, materials, underlay=TONE):
    # Symmetric padding around the base cell centre preserves every ground anchor.
    cell = len(frames[0])
    y, x = np.where(np.any(frames, axis=0))
    left = min(x.min(), cell - 1 - x.max())
    top = min(y.min(), cell - 1 - y.max())
    width, height = cell - 2 * left, cell - 2 * top
    sheet = Image.new("P", (columns * width, height))
    for i, pose in enumerate(frames):
        sheet.paste(
            Image.fromarray(pose[top : top + height, left : left + width]),
            (i * width, 0),
        )
    save_palette(sheet, path, materials, underlay)
