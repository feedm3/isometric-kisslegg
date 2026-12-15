"""One sun for the baked ground and every painted actor.

A point one metre above the ground darkens the ground 0.55 m east and 0.35 m
north of its foot. The terrain baker, the flat painters and the ellipsoid
figures all read that vector here.
"""

import numpy as np
from PIL import Image, ImageFilter

from raster import SCALE, A, B, C, D

EAST, NORTH = 0.55, 0.35  # metres of shadow per metre of height
BUILDING, TREE = 67, 56  # darkening of the baked ground, out of 255
# Actor shadows sit between the blurred crown and roof shadows. Their edge
# is a tenth as soft because the caster stands so much closer to the ground.
TONE = (0, 0, 0, 60)
FEATHER = 1 / 4  # native pixels
STEPS = 4  # alpha levels: a smooth ramp would triple the lossless sheets

# Native pixels on screen per metre of height: across, up the ground, and the
# rise of the casting point itself.
RIGHT = SCALE * (A * EAST - B * NORTH)
BACK = SCALE * C * (B * EAST + A * NORTH)
RISE = SCALE * D


def ground_shadow(alpha, stand, density, *, margin=1, clip=False):
    """Project opaque samples along the sun onto the ground beneath them.

    `stand` holds, per sample, one more than the canvas row where an upright
    part meets the ground, or the negative height in samples of a level part.
    Zero casts nothing. Returns the hard coverage as an 8-bit image,
    including the samples that the artwork itself will cover. A shadow that
    comes within `margin` samples of the edge, the room that feathering
    needs, is an error unless `clip` accepts the loss.
    """
    stand = np.asarray(stand, dtype=np.int32)
    rows, cols = np.nonzero((stand != 0) & (np.asarray(alpha) >= 128))
    value = stand[rows, cols]
    rise = np.where(value > 0, value - 1 - rows, -value)
    rows, cols, rise = rows[rise >= 0], cols[rise >= 0], rise[rise >= 0]
    y = np.rint(rows + rise * (1 - BACK / RISE)).astype(int)
    x = np.rint(cols + rise * (RIGHT / RISE)).astype(int)
    height, width = stand.shape
    if clip:
        inside = (x >= 0) & (y >= 0) & (x < width) & (y < height)
        x, y = x[inside], y[inside]
    elif len(x) and (
        min(x.min(), y.min()) < margin
        or x.max() > width - 1 - margin
        or y.max() > height - 1 - margin
    ):
        raise ValueError("A shadow leaves the work area")
    mask = np.zeros(stand.shape, dtype=bool)
    mask[y, x] = True
    if density > 2:
        # Rounding a sheared silhouette leaves single-sample pinholes.
        mask[1:-1, 1:-1] |= (mask[1:-1, :-2] & mask[1:-1, 2:]) | (
            mask[:-2, 1:-1] & mask[2:, 1:-1]
        )
    return Image.fromarray(mask.astype(np.uint8) * 255)


def feather(cover, density):
    """Soften a hard shadow outline into a few alpha levels."""
    cover = cover.filter(ImageFilter.GaussianBlur(density * FEATHER))
    return cover.point(lambda v: round(v * STEPS / 255) * 255 // STEPS)


def shaded(image, cover, flat, visible=None):
    """Lay artwork over the ground it shades.

    Painted ground cover (`flat`: a rug, a path, a flower bed) darkens like
    the bare ground around it. Upright parts stay lit, as the baked houses
    and trees do. `visible` clips the shadow where the site is hidden.
    """
    alpha = np.asarray(cover).astype(np.float32) * (TONE[3] / 255)
    if visible is not None:
        alpha = alpha * visible
    rgba = np.array(image)
    covered = np.asarray(flat) & (rgba[..., 3] > 0)
    rgba[covered, :3] = np.rint(rgba[covered, :3] * (1 - alpha[covered, None] / 255))
    ground = np.zeros_like(rgba)
    ground[..., :3] = TONE[:3]
    ground[..., 3] = np.rint(alpha)
    return Image.alpha_composite(Image.fromarray(ground), Image.fromarray(rgba))
