"""Find neighbouring runs of lighter or darker vegetation on a metre grid."""

import math

import cv2
import numpy as np
from garden_cover import TREE_HEIGHT, outlines
from shapely import Polygon, get_parts, union_all


def smooth(grid, sigma):
    return cv2.GaussianBlur(grid, (0, 0), sigma, borderType=cv2.BORDER_CONSTANT)


def contrast(samples, valid, near, far):
    """Keep shadows and holes out of both local means, including at the boundary."""
    weight = np.float32(valid)
    values = np.where(valid, samples, np.float32(0))

    def average(radius):
        support = smooth(weight, radius)
        return smooth(values, radius) / np.maximum(0.05, support), support

    fine, tight = average(near)
    broad, wide = average(far)
    support = np.clip((wide - 0.5) * 2, 0, 1) * np.clip((tight - 0.8) * 5, 0, 1)
    return fine - broad, weight * support


def along_rows(band, weight):
    """Follow local bends. A whole-field angle would miss turns at the headland."""
    peak = smooth(band, 1.08)
    dx = cv2.Sobel(peak, cv2.CV_32F, 1, 0)
    dy = cv2.Sobel(peak, cv2.CV_32F, 0, 1)
    energy = dx * dx + dy * dy
    # Bound the influence of a single hard edge on the structure tensor.
    limit = np.mean(energy[weight > 0.5]) * 1.75
    scale = weight / np.maximum(limit, energy + 0.0001)

    def moment(values):
        return smooth(values * scale, 14)

    a = moment(dx * dx - dy * dy)
    b = moment(2 * dx * dy)
    normal = np.arctan2(b, a) * 0.5
    coherence = np.hypot(a, b) / np.maximum(0.05, moment(energy))
    u, v = -np.sin(normal), np.cos(normal)
    y, x = np.indices(weight.shape, np.float32)
    source = band * weight
    total = source.copy()
    support = weight.copy()
    for step in range(-14, 15, 2):
        if not step:
            continue
        # Sample across a 28 m chord parallel to the local rows.
        gain = math.exp(-0.5 * (step / 6) ** 2)
        sx, sy = x + step * u, y + step * v
        total += gain * cv2.remap(source, sx, sy, cv2.INTER_LINEAR)
        support += gain * cv2.remap(weight, sx, sy, cv2.INTER_LINEAR)
    variance = smooth(source * band, 11) / np.maximum(0.1, smooth(weight, 11))
    score = total / np.maximum(0.1, support) / np.maximum(1.05, np.sqrt(variance))
    return score, (coherence > 0.155) & (support > 4) & (weight > 0.2)


def strips(band, weight, corner, interior):
    """Trace at half-metre intervals so a narrow gap doesn't join distinct rows."""
    if np.count_nonzero(weight > 0.5) < 300:
        return
    response, supported = along_rows(smooth(band, 0.6), weight)
    score = cv2.resize(response, None, fx=2, fy=2)
    keep = cv2.resize(np.float32(supported), None, fx=2, fy=2) > 0.5
    for sign in (-1, 1):
        mask = np.uint8((score * sign > 0.35) & keep)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        contours, hierarchy = cv2.findContours(
            mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
        )
        if hierarchy is None:
            continue
        # A long return pass can enclose a patch of the opposite colour.
        # Do not fill the whole loop with the outer strip's tone.
        loops = {
            parent
            for part, (_, _, _, parent) in zip(contours, hierarchy[0], strict=True)
            if parent >= 0 and cv2.contourArea(part) > 40
        }
        for i, contour in enumerate(contours):
            if i in loops or hierarchy[0, i, 3] >= 0:
                continue
            (x, y), (a, b), angle = cv2.minAreaRect(contour)
            length = max(a, b)
            if (
                length < 48
                or min(a, b) > length * 0.32
                or cv2.contourArea(contour) < 100
                or cv2.arcLength(contour, True) > length * 3
            ):
                continue
            path = cv2.approxPolyDP(contour, 1.8, True).reshape(-1, 2)
            if len(path) < 3:
                continue
            # Half-metre samples are centred a quarter metre in from the corner.
            ring = corner + path / 2 + 0.25
            shape = Polygon(ring)
            if not shape.is_valid or shape.area < 23 or not interior.covers(shape):
                continue
            axis = math.radians(angle + (90 if a < b else 0))
            yield x / 2, y / 2, length / 2, axis, sign, shape


def neighbours(candidates):
    """Require a group of parallel passes, never just one line or edge."""
    if len(candidates) < 3:
        return
    xs, ys, lengths, angles, signs = np.asarray([c[:5] for c in candidates]).T
    for x, y, length, angle, sign, shape in candidates:
        dx, dy = xs - x, ys - y
        c, s = math.cos(angle), math.sin(angle)
        lateral = abs(dx * s - dy * c)
        overlap = (length + lengths) / 2 - abs(dx * c + dy * s)
        same = signs == sign
        beside = (
            (abs(np.cos(angles - angle)) > math.cos(math.radians(11)))
            & (lateral > 1.8)
            & (lateral < np.where(same, 22, 14))
            & (overlap > 16)
        )
        if np.any(beside & same) and np.count_nonzero(beside) >= 2:
            yield sign, shape


def tall_cover(field, corner, raised, height):
    """Resolve continuous stands separately from hedges and isolated shrubs."""
    if np.count_nonzero(raised) < field.area * 0.65:
        return
    cover = cv2.blur(np.float32(raised), (9, 9), borderType=cv2.BORDER_CONSTANT)
    mask = cv2.morphologyEx(
        np.uint8(cover > 0.68), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)
    )
    interior = field.buffer(-0.85)
    rise = round(float(np.median(height[raised])), 1)
    for shape in outlines(mask, corner, 650, 1.4):
        for part in get_parts(shape.intersection(interior)):
            if part.geom_type == "Polygon" and part.area > 650:
                yield rise, part


def measure(field, green, image, heights, corner, median, previous):
    """Return continuous high cover and traces within one clipped survey piece."""
    mask = np.zeros(green.shape, np.uint8)
    for i, ring in enumerate([field.exterior, *field.interiors]):
        cv2.fillPoly(mask, [np.int32(np.asarray(ring.coords) - corner)], int(i == 0))
    plants = green & (mask > 0) & (heights > -0.4) & (heights < TREE_HEIGHT)
    raised = plants & (heights > 1.55)
    stands = list(tall_cover(field, corner, raised, heights))
    # Retain earlier artwork where direction was already clear on low vegetation.
    if previous is not None and not stands:
        return [], []
    core = cv2.erode(mask, np.ones((9, 9), np.uint8), borderValue=0) > 0
    luma = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype(np.float32)
    # The field survey supplies a green-channel median, not a luma level.
    delta = image[:, :, 1].astype(np.int16) - median
    lit = plants & core & (delta > -44) & (delta < 33)
    lit = cv2.erode(np.uint8(lit), np.ones((3, 3), np.uint8), borderValue=0)
    band, weight = contrast(luma, lit > 0, 0.68, 4)
    band = np.clip(band, -8, 8)
    interior = field.buffer(-2.2)
    if stands:
        # Changes in canopy height reveal curved rows even on dark, dense cover.
        relief, support = contrast(heights, raised, 0.65, 3.2)
        band = band * 0.28 + np.clip(relief * 27, -6, 6)
        weight = support * core
        interior = interior.intersection(union_all([p for _, p in stands]).buffer(-0.2))
    candidates = list(strips(band, weight, corner, interior))
    rows = list(neighbours(candidates))
    if len(rows) < 4 or sum(p.area for _, p in rows) < max(340, field.area * 0.032):
        rows = []
    return stands, rows
