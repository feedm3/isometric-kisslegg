"""Project the same DGM1 surface for town tiles, inspection and actor depth."""

import numpy as np
from numba import njit
from raster import HEIGHT, SCALE, WIDTH, A, B, C, D, ground, project
from region_sources import inverse


def sample_ground(height, east, north):
    fi = np.clip(east + 999.5, 0, 1998.999)
    fj = np.clip(north + 999.5, 0, 1998.999)
    i, j = fi.astype(int), fj.astype(int)
    dx, dy = fi - i, fj - j
    z = ((1 - dx) * height[j, i] + dx * height[j, i + 1]) * (1 - dy) + (
        (1 - dx) * height[j + 1, i] + dx * height[j + 1, i + 1]
    ) * dy
    return z, i, j


def folded_cells(height):
    # A bank descending faster than the camera ray can put a second piece of
    # terrain in front of a perfectly converged solution. Bound its projected
    # footprint using the four corners of each bilinear metre of DGM1.
    dx, dy = np.diff(height, axis=1), np.diff(height, axis=0)
    grade = B * np.minimum(dx[:-1], dx[1:]) + A * np.minimum(dy[:, :-1], dy[:, 1:])
    j, i = np.nonzero(grade < -C / D)
    mask = np.zeros((HEIGHT + 1, WIDTH + 1), dtype=bool)
    if i.size:
        rows = j[:, None] + [0, 0, 1, 1]
        cols = i[:, None] + [0, 1, 0, 1]
        u, v = project(cols - 999.5, rows - 999.5, height[rows, cols])
        for x, y, r, b in zip(
            np.maximum(0, u.min(axis=1)).astype(int),
            np.maximum(0, v.min(axis=1)).astype(int),
            u.max(axis=1).astype(int),
            v.max(axis=1).astype(int),
            strict=True,
        ):
            if r >= 0 and b >= 0:
                mask[y : b + 1, x : r + 1] = True
    return mask


_at = njit(cache=True)(ground)
_unproject = njit(cache=True)(inverse)


@njit(cache=True)
def ground_on_ray(height, x, y, z):
    east, north = _unproject(x, y, z)
    # Match the edge extension in sample_ground.
    return _at(
        height, min(999.499, max(-999.5, east)), min(999.499, max(-999.5, north))
    )


@njit(cache=True)
def first_crossing(height, x, y, low, high):
    # Visit DGM1 cells from the viewer towards the horizon. A ray crosses a
    # metre grid line each time either survey coordinate reaches a half metre.
    east, north = _unproject(x, y, high)
    de, dn = C / (B * D), C / (A * D)
    next_e = high - (1 - (east + 999.5) % 1) * de
    next_n = high - (1 - (north + 999.5) % 1) * dn
    above = ground_on_ray(height, x, y, high) - high
    if above >= 0:
        return high, high
    while high > low:
        z = max(low, next_e, next_n)
        below = ground_on_ray(height, x, y, z) - z
        if below >= 0:
            return z, high

        # A bilinear patch along the ray is quadratic. Both edges can be
        # clear while a narrow ridge between them is in front of the ray.
        mid = (high + z) / 2
        half = ground_on_ray(height, x, y, mid) - mid
        a = 2 * (above + below - 2 * half)
        b = below - above - a
        if a < 0 and 0 < b < -2 * a and above - b * b / (4 * a) >= 0:
            return high + (high - z) * b / (2 * a), high
        if z == next_e:
            next_e -= de
        if z == next_n:
            next_n -= dn
        high, above = z, below
    return low, low


@njit(cache=True)
def front_height(height, x, y, folded, low, high):
    result = np.empty(x.size)
    for k in range(x.size):
        lo, hi = low, high
        if folded[k]:
            lo, hi = first_crossing(height, x[k], y[k], lo, hi)
        for _ in range(18):
            mid = (lo + hi) / 2
            if ground_on_ray(height, x[k], y[k], mid) >= mid:
                lo = mid
            else:
                hi = mid
        result[k] = (lo + hi) / 2
    return result


class TownProjection:
    def __init__(self, height):
        self.height = height
        self.low = float(height.min())
        self.high = float(height.max())
        self.folded = folded_cells(height)

    def project(self, x, y):
        height = self.height
        z = 8.0
        for _ in range(4):
            guess = z
            east, north = inverse(x, y, guess)
            z, i, j = sample_ground(height, east, north)

        # The fast iteration can oscillate at an uphill bank or creep down
        # a receding slope. Measure its residual in native screen pixels.
        error = (SCALE * D) * abs(z - guess)
        folded = self.folded[np.asarray(y, int), np.asarray(x, int)]
        bank = (error > 0.125) | folded
        if bank.any():
            u, v = (a[bank] for a in np.broadcast_arrays(x, y))
            level = front_height(height, u, v, folded[bank], self.low, self.high)
            # Ease in where four passes already approach subpixel accuracy.
            blend = np.where(folded[bank], 1, np.minimum(1, 8 * error[bank] - 1))
            level = guess[bank] + (level - guess[bank]) * blend
            east[bank], north[bank] = inverse(u, v, level)
            z[bank], i[bank], j[bank] = sample_ground(height, east[bank], north[bank])

        light = 1 + np.clip(
            (height[j, np.minimum(i + 3, 1999)] - z) * 0.04, -0.055, 0.055
        )
        return east, north, z, light
