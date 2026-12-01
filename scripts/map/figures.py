"""Original miniature figure artwork with per-sample height for scene clipping."""

import math

import numpy as np
from raster import SCALE, A, B, C, D

SHADES = np.linspace(0.63, 1.05, 7)


def figure(heading, cell, density, anchor_x, anchor_y, materials):
    """Return indexed colour, world height and an oriented ellipsoid brush."""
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
    shadow = ((east - 0.28) / 0.66) ** 2 + ((north - 0.19) / 0.46) ** 2
    footprint = shadow < 1
    pixels[footprint] = 1
    depth[footprint] = 0.03

    def oval(center, radius, colour, lean=0.0, sideways=0.0):
        # Shear in the forward direction so knees/elbows can swing.
        a, b, z = center
        ra, rb, rz = radius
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
