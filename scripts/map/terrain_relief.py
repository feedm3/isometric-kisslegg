"""Extract sub-metre relief for the baked town inspection lighting."""

import numpy as np
from PIL import ImageColor
from roads import COLORS as ROADS
from site_surfaces import COLORS as SITES


def terrain_relief(fine, base_at, east, north):
    """Return a bounded light adjustment on the existing projected surface."""

    west = fine.at(east - 0.75, north)
    eastward = fine.at(east + 0.75, north)
    south = fine.at(east, north - 0.75)
    northward = fine.at(east, north + 0.75)
    centre = fine.at(east, north)

    # Keep the existing broad hillshade and recover short changes of slope.
    # Both terms are height differences per metre, so a common grade cancels.
    broad_east = (base_at(east + 2, north) - base_at(east - 2, north)) / 4
    broad_north = (base_at(east, north + 2) - base_at(east, north - 2)) / 4
    short_east = (eastward - west) / 1.5 - broad_east
    short_north = (northward - south) / 1.5 - broad_north
    # Shadows in the atlas fall to the north-east. Local concavity also shades
    # the bottom of a narrow ditch running parallel to that light direction.
    slope = 0.81 * short_east + 0.58 * short_north
    curvature = centre - (west + eastward + south + northward) * 0.25
    detail = 0.30 * slope + 0.25 * curvature
    detail = np.sign(detail) * np.clip(np.abs(detail) - 0.024, 0, 0.12)
    margin = np.minimum(
        np.minimum(east - fine.west, fine.east - east),
        np.minimum(north - fine.south, fine.north - north),
    )
    return np.where(np.isfinite(detail), detail, 0) * np.clip((margin - 1) / 3, 0, 1)


def relief_material(rgb):
    """Fade relief across filtered land-cover edges and mask water and roads."""
    green_minus_blue = np.subtract(rgb[..., 1], rgb[..., 2], dtype=np.int16)
    # Even the warmer dirt and sand paths have at most 41 levels of contrast.
    # The grassy strips are intentionally green. Fade them separately so a
    # filtered edge can still meet the surrounding meadow without a step.
    weight = np.clip((green_minus_blue - 41) / 10, 0, 1)
    # Keep road islands as smooth as their kerbs. The greener island and
    # the planting between bays lie only three levels from the wood tone.
    for colour, margin in (
        (ROADS["track-grass"], 8),
        (ROADS["dry-grass"], 8),
        (ROADS["island-grass"], 3),
        # Keep small planted marks level with their adjoining paving.
        (SITES["court-planting"], 3),
        (SITES["anna-hedge"], 3),
        (SITES["anna-foliage"], 3),
        (SITES["anna-flower"], 3),
        (SITES["bay-divider"], 3),
    ):
        diff = np.subtract(rgb, ImageColor.getrgb(colour), dtype=np.int16)
        weight *= np.minimum(np.max(np.abs(diff), axis=-1) / margin, 1)
    return weight
