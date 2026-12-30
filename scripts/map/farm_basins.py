"""Low covers and open farm basins on selected circular LoD2 footprints."""

from itertools import pairwise

import numpy as np
from farm_bays import Yard, rgb, strip
from raster import project
from shapely import MultiPoint, Polygon
from sun import EAST, NORTH

# Survey seed, rise above the regional terrain at the centre, visible
# recess and surface tone. See docs/farm-basins.md for the DOP20 checks.
SITES = {
    2163610896: (0.12, 0, "cfc5b2"),  # Unterriedgarten
    2275135753: (0.12, 0, "d2c8b7"),
    1861776444: (0.12, 0, "b8b4a9"),
    960997232: (0.60, 0, "b6b2ab"),  # Ried
    2689529546: (0.12, 0, "c1bdb5"),
    637348664: (0.12, 0, "ccc6b8"),  # Waffenried
    3256042166: (1.05, 0.78, "827f6b"),  # Au
    1594144562: (1.30, 1.12, "ae9880"),  # Unterhorgen
    3244302993: (1.75, 0.80, "9e8874"),
    3060208135: (0.62, 0.46, "887668"),
    4239528588: (1.90, 1.72, "726b70"),  # Feld
}


def band(yard, first, second, colour, facing=None):
    """Keep adjacent sections with the same lighting in one triangle strip."""
    pairs = np.stack((first, second), axis=1)
    closed = np.concatenate((pairs, pairs[:1]))
    light = np.ones(len(pairs))
    if facing is not None:
        # Only the near outer wall and the far inner wall face the camera.
        light = 0.83 + np.rint(8 * (facing @ yard.light)) * 0.034
        light[facing @ yard.view <= 0] = 0
    breaks = np.flatnonzero(np.diff(light)) + 1
    for start, stop in pairwise([0, *breaks, len(pairs)]):
        if light[start]:
            points = closed[start : stop + 1].reshape(-1, 3)
            yard.faces.append((points, strip(stop - start + 1), colour * light[start]))


def model(source, elevation, shadows):
    """Retain the survey's actual ring and replace the tall extrusion."""
    seed, faces, *_ = source
    rise, recess, tone = SITES[seed]
    ((roof,),) = [rings for kind, rings in faces if kind == 2]
    xy = roof[:, :2]
    outline = Polygon(xy)
    centre = np.asarray(outline.centroid.coords[0])
    radius = np.linalg.norm(xy - centre, axis=1)
    if not outline.is_valid or len(xy) < 24 or np.ptp(radius) > 0.10:
        raise ValueError(f"Check circular farm outline {seed}")

    yard = Yard({"centre": centre, "angle": 0}, elevation)
    grade = elevation(*xy.T)
    level = elevation(*centre) + rise
    if not np.isfinite(grade).all() or not np.isfinite(level):
        raise ValueError(f"Missing terrain at farm basin {seed}")
    # Low flush covers meet a sloping apron. Keep the centre level and
    # ease the perimeter up to the grade where the coarse DGM rises.
    rim = np.maximum(grade + 0.11, level)
    outer = np.column_stack((xy, rim))
    normal = (xy - centre) / radius[:, None]
    facing = (normal + np.roll(normal, -1, axis=0)) / 2
    band(yard, np.column_stack((xy, grade - 0.08)), outer, rgb("b4ad9e"), facing)
    inner = xy - normal * (0.24 if recess else 0.14)
    lip = np.column_stack((inner, rim))
    band(yard, outer, lip, rgb("e0d9c5" if recess else "a39d90"))

    if recess:
        bed = np.maximum(elevation(*inner.T) + 0.11, level - recess)
        edge = np.column_stack((inner, bed))
        band(yard, edge, lip, rgb("8d8377"), -facing)
        # A narrow contact line widens on the side casting into the bowl.
        width = 0.06 + np.maximum(0, normal @ yard.light) * (rim - bed)
        floor = np.column_stack((inner - normal * width[:, None], bed))
        band(yard, edge, floor, rgb(tone) * 0.70)
    else:
        floor = lip
    points = np.vstack((floor, [*centre, level - recess]))
    fan = np.arange(len(floor))
    indices = np.column_stack((fan, np.roll(fan, -1), np.full_like(fan, len(fan))))
    yard.faces.append((points, indices, rgb(tone)))

    # Cast each vertex by its exposed height on the hillside.
    base = np.vstack((xy, xy + (rim - grade)[:, None] * [EAST, NORTH]))
    projected = project(*base.T, elevation(*base.T))
    shade = MultiPoint(np.column_stack(projected)).convex_hull
    yard.shadows.append((shade.bounds, np.asarray(shade.exterior.coords)[:-1]))
    shadows.add(*yard.shadows[0])
    z = np.concatenate([p[:, 2] for p, _, _ in yard.faces])
    return seed, yard, z.min(), z.max()
