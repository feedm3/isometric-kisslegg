"""Orthographic rasterizer. At a fixed screen pixel the highest world Z wins."""

import math

import facades
import numpy as np
from numba import njit

WIDTH, HEIGHT, SCALE = 4096, 3072, 3.8
TOWN_MARGIN = 64  # native pixels for the transition into regional scenery
AZIMUTH, ELEVATION = map(math.radians, (25, 38))
A, B = math.cos(AZIMUTH), math.sin(AZIMUTH)
C, D = math.sin(ELEVATION), math.cos(ELEVATION)


def project(x, y, z):
    return WIDTH / 2 + SCALE * (A * x - B * y), HEIGHT / 2 - SCALE * (
        C * (B * x + A * y) + D * z
    )


def ground(height, x, y):
    east, north = x + 999.5, y + 999.5
    i, j = math.floor(east), math.floor(north)
    u, v = east - i, north - j
    return (1 - v) * ((1 - u) * height[j, i] + u * height[j, i + 1]) + v * (
        (1 - u) * height[j + 1, i] + u * height[j + 1, i + 1]
    )


@njit(cache=True)
def inlay_tone(kind, u, v, span):
    """Panel dividers fit one face without adding a mesh for each module."""
    if kind == 21:
        # A bright ring at the lip and a darker return on the inside.
        r = math.hypot(2 * u - 1, 2 * v - 1)
        if r > 1:
            return -1.0
        edge = (1 - r) * span
        if edge < 0.18:
            return 1.36
        if edge < 0.31:
            return 0.58
        if span < 3.2 and r < 0.22:
            return 0.62 if r < 0.16 else 1.26
        return 0.81 + 0.17 * u + 0.08 * v
    u *= span
    x, y = u % 1.0, v % 1.0
    edge = min(x, 1 - x, y, 1 - y)
    if kind == 19:
        if edge < 0.024:
            return 1.72
        return 1.13 if y < 0.17 else 1.0
    if edge < 0.065:
        return 0.63
    return 1.17 if y < 0.63 else 0.95


@njit(cache=True)
def triangle(rgb, depth, v, color, kind=0, base=0.0, phase=0.0, rows=(0.0, 0.0, 0.0)):
    """Paint vertices in screen x, screen y, world height and local metres.

    On fitted walls phase holds the width. The height origin is the eave for
    a separate gable triangle and the building base for the wall below it.
    Inlays 19–21 use normalised coordinates and leave roof depth intact.
    """
    x0, y0, z0, u0 = v[0]
    x1, y1, z1, u1 = v[1]
    x2, y2, z2, u2 = v[2]
    den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(den) < 0.001:
        return
    h, w = depth.shape
    for y in range(
        max(0, math.floor(min(y0, y1, y2))), min(h, math.ceil(max(y0, y1, y2)) + 1)
    ):
        for x in range(
            max(0, math.floor(min(x0, x1, x2))), min(w, math.ceil(max(x0, x1, x2)) + 1)
        ):
            a = ((y1 - y2) * (x + 0.5 - x2) + (x2 - x1) * (y + 0.5 - y2)) / den
            b = ((y2 - y0) * (x + 0.5 - x2) + (x0 - x2) * (y + 0.5 - y2)) / den
            c = 1 - a - b
            if min(a, b, c) < -1e-7:
                continue
            z = a * z0 + b * z1 + c * z2
            u = a * u0 + b * u1 + c * u2
            if 19 <= kind <= 21:
                # Only ink the matching roof. Retain its exact depth for moving
                # actors and for any geometry painted after this field.
                if abs(z - depth[y, x]) < 0.02:
                    row = a * rows[0] + b * rows[1] + c * rows[2]
                    tone = inlay_tone(kind, u, row, phase)
                    if tone < 0:
                        continue
                    for channel in range(3):
                        rgb[y, x, channel] = min(255, color[channel] * tone)
                continue
            if z < depth[y, x] - 0.005:
                continue
            if kind < 5:
                u += phase
            depth[y, x] = z
            if kind >= 5:
                tint = facades.paint(kind, u, z - base, phase)
                for channel in range(3):
                    rgb[y, x, channel] = min(255, color[channel] * tint[channel])
                continue
            tone = 1.0
            if kind == 1:
                floor = (z - base) % 3.0
                bay = u % 3.25
                if z > base + 1 and 0.9 < floor < 2.35 and 0.65 < bay < 1.95:
                    tone = 0.49 if bay < 1.72 and floor > 1.02 else 0.74
                elif z - base < 0.7:
                    tone = 0.84
            if kind == 3:  # Tall arched nave windows and pilasters.
                bay = abs(u % 6.2 - 3.1)
                relative = z - base
                if bay < 1.15 and 4.0 < relative < 12.5 + math.sqrt(
                    max(0.0, 1.15**2 - bay**2)
                ):
                    tone = 0.54 if bay > 0.15 else 0.72
                elif bay > 2.7:
                    tone = 0.93
            if kind == 4:  # Steeple cornices, belfry and clock dial.
                horizontal = u - phase
                relative = z - base
                radius = math.hypot(horizontal, relative - 26.6)
                if radius < 1.38:
                    tone = (
                        0.37
                        if radius > 1.12
                        or abs(horizontal) < 0.15
                        or (abs(horizontal - relative + 26.6) < 0.15 and horizontal < 0)
                        else 1.07
                    )
                elif abs(horizontal) < 0.9 and 29.4 < relative < 32 + math.sqrt(
                    max(0, 1 - horizontal**2)
                ):
                    tone = 0.38
                elif 23.8 < relative < 24.15 or 28.5 < relative < 28.9:
                    tone = 0.82
            if kind == 2:
                tone = 0.95 if (u + int(z * 2) * 0.4) % 1.3 < 0.19 else 1.0
            for channel in range(3):
                rgb[y, x, channel] = min(255, color[channel] * tone)


def face_coordinate(points, kind):
    """Horizontal face coordinate for the atlas raster and regional geometry."""
    if 19 <= kind <= 21:
        return np.array([0.0, 1.0, 1.0, 0.0])
    edge = np.roll(points, -1, axis=0) - points
    t = edge[np.argmax(np.hypot(edge[:, 0], edge[:, 1])), :2]
    if kind >= 16 and kind % 16 in (0, 1):
        # On a pitched roof U follows the eave, even on hips where the
        # longest edge is diagonal. All points here lie in the same plane.
        normal = np.cross(points - points[0], edge)
        nx, ny, _ = normal[np.argmax(np.abs(normal[:, 2]))]
        t = np.array([ny, -nx])
    t = t / max(0.001, np.linalg.norm(t))
    u = points[:, 0] * t[0] + points[:, 1] * t[1]
    if kind == 4:
        u -= (u.min() + u.max()) / 2
    elif kind >= 5:
        if A * t[0] - B * t[1] < 0:
            u = -u
        u -= u.min()
    return u


def draw_face(
    rgb,
    depth,
    points,
    indices,
    color,
    kind=0,
    base=0,
    phase=0,
    *,
    offset=(0, 0),
    density=1,
):
    x, y, z = points.T
    sx, sy = project(x, y, z)
    sx = (sx - offset[0]) * density
    sy = (sy - offset[1]) * density
    u = face_coordinate(points, kind)
    v = np.column_stack([sx, sy, z, u])
    if 19 <= kind <= 21:
        rows = np.array([0.0, 0.0, base, base])
        for ind in indices:
            triangle(rgb, depth, v[ind], color, kind, base, phase, rows[ind])
        return
    for ind in indices:
        triangle(rgb, depth, v[ind], color, kind, base, phase)


@njit(cache=True)
def stamp_surface(rgb, depth, left, top, colors, heights, elevation):
    """Composite a cropped building or crown by absolute height at each pixel."""
    for y in range(max(0, -top), min(heights.shape[0], depth.shape[0] - top)):
        for x in range(max(0, -left), min(heights.shape[1], depth.shape[1] - left)):
            z = heights[y, x] + elevation
            if z > depth[top + y, left + x]:
                depth[top + y, left + x] = z
                rgb[top + y, left + x] = colors[y, x]
