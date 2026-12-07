"""Ground-plane reservations for the authored vehicles on the world clock."""

import math
from functools import cache

import numpy as np
from raster import SCALE, C
from shapely import MultiPoint
from sources import ROOT
from world_time import WORLD_LOOP_SECONDS

FPS = 8
CAR_LENGTH, CAR_WIDTH = 4.7, 2.1  # padded footprint of the 4.4 × 1.8 m models
# Undo the projection to bound the ground-plane error of both rounded anchors.
RELATIVE_ANCHOR_ERROR = 2 * 0.125 / SCALE * math.hypot(1, 1 / C)


def reserve(poses, phase, period=WORLD_LOOP_SECONDS):
    if WORLD_LOOP_SECONDS % period:
        raise ValueError("A local reservation period must divide the world loop")
    end = period * FPS
    if len(poses) > end:
        raise ValueError("Road trajectory exceeds its allotted period")
    closed = np.pad(poses, ((0, end - len(poses)), (0, 0)), mode="edge")
    return np.tile(
        np.roll(closed, -phase * FPS, axis=0), (WORLD_LOOP_SECONDS // period, 1)
    )


def schedule_phase(poses, preferred, reservations, name, period=WORLD_LOOP_SECONDS):
    for offset in range(period):
        phase = (preferred + offset) % period
        stream = reserve(poses, phase, period)
        if all(not overlaps(other, stream) for other in reservations):
            return phase, stream
    raise ValueError(f"No collision-free slot for {name}")


def write_reservations(name, poses, radius=2.7):
    folder = ROOT / "data/road-reservations"
    folder.mkdir(exist_ok=True)
    angles = np.asarray(poses, dtype=np.float32)
    np.savez_compressed(
        folder / f"{name}.npz",
        xy=angles[:, :, :2],
        angles=angles[:, :, 2],
        radius=np.full(len(poses), radius),
    )


@cache
def contact_region(heading_a, heading_b):
    """Relative centre positions at which two oriented car footprints touch."""

    def corners(heading):
        angle = heading * math.tau / 32
        front = np.array([math.cos(angle), math.sin(angle)]) * CAR_LENGTH / 2
        side = np.array([-math.sin(angle), math.cos(angle)]) * CAR_WIDTH / 2
        return np.array([front + side, front - side, -front + side, -front - side])

    # The Minkowski difference of two convex rectangles is the convex hull of
    # all differences between their corners.
    points = corners(heading_a)[:, None, :] - corners(heading_b)[None, :, :]
    return MultiPoint(points.reshape(-1, 2)).convex_hull


def overlaps(first, second):
    a, b = first, second
    period = WORLD_LOOP_SECONDS * FPS
    if len(a) != period or len(b) != period:
        raise ValueError("Road reservations must cover one world loop")
    start = a[:, :2] - b[:, :2]
    end = np.roll(start, -1, axis=0)
    step = end - start
    speed2 = np.sum(step**2, axis=1)
    closest = np.clip(-np.sum(start * step, axis=1) / np.where(speed2, speed2, 1), 0, 1)
    distance = np.linalg.norm(start + closest[:, None] * step, axis=1)
    radius_sum = math.hypot(CAR_LENGTH, CAR_WIDTH) + RELATIVE_ANCHOR_ERROR
    for i in np.flatnonzero(distance <= radius_sum):
        # streetSprite switches between the two baked headings at the midpoint.
        # Conservatively allow either heading anywhere along the whole segment,
        # including a rounding tie where only one sprite switches frames.
        j = (i + 1) % period
        headings_a = {round(a[k, 2] * 32 / math.tau) % 32 for k in (i, j)}
        headings_b = {round(b[k, 2] * 32 / math.tau) % 32 for k in (i, j)}
        swept = MultiPoint((start[i], end[i])).convex_hull
        for heading_a in headings_a:
            for heading_b in headings_b:
                region = contact_region(heading_a, heading_b)
                if swept.distance(region) <= RELATIVE_ANCHOR_ERROR:
                    return True
    return False
