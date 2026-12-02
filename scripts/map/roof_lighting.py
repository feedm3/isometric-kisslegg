"""Estimate DOP illumination across surveyed ridges before assigning roof colours."""

from collections import defaultdict
from itertools import combinations

import numpy as np


def roof_ridges(roofs):
    edges = defaultdict(list)
    normals = []
    for i, rings in enumerate(roofs):
        p = rings[0]
        following = np.roll(p, -1, axis=0)
        n = np.cross(p, following).sum(axis=0)
        n /= max(np.linalg.norm(n), 1e-8)
        normals.append(n)
        if n[2] < 0.1:
            continue
        for a, b in zip(p, following):
            v = b - a
            length = np.linalg.norm(v[:2])
            if length < 0.6:
                continue
            inward = np.array([-v[1], v[0]]) / length
            # Both faces must descend away from a shared 3D ridge or hip.
            # This excludes valleys, eaves, overlapping and disconnected roofs.
            if np.dot(inward, n[:2]) / n[2] > 0.075:
                key = tuple(sorted((tuple(np.round(a, 2)), tuple(np.round(b, 2)))))
                edges[key].append(i)
    normals = np.array(normals).reshape(-1, 3)
    pitch = np.degrees(np.arccos(np.clip(normals[:, 2], -1, 1)))
    pairs = sorted(
        {
            (i, j)
            for parts in edges.values()
            for i, j in combinations(parts, 2)
            if abs(pitch[i] - pitch[j]) < 22
        }
    )
    return pairs, normals[:, :2]


def fit_light(pairs, prior=None):
    # Across many opposing slopes, their common material cancels in the ratio
    # of RGB measurements. Fit each channel separately to capture blue skylight
    # as well as a change in brightness. Limit outliers from solar arrays,
    # different roof coverings and independent shadows falling across a roof.
    observations = np.asarray(pairs)
    directions, rgb = observations[:, :2], observations[:, 2:]
    if prior is not None:
        directions = np.vstack([directions, *([np.eye(2)] * 12)])
        rgb = np.vstack([rgb, *([prior] * 12)])
    weights = np.ones(len(directions))
    for _ in range(6):
        model = np.linalg.lstsq(
            directions * weights[:, None], rgb * weights[:, None], rcond=None
        )[0]
        error = np.max(np.abs(rgb - directions @ model), axis=1)
        weights = np.sqrt(np.minimum(1, 0.12 / np.maximum(error, 0.001)))
    return model


def light_models(roofs):
    cells = defaultdict(list)
    for cell, pairs, normals, rgb, _ in roofs.values():
        for i, j in pairs:
            if np.isfinite(rgb[[i, j]]).all():
                cells[cell].append(
                    [*(normals[i] - normals[j]), *np.log(rgb[i] / rgb[j])]
                )
    regional = fit_light([sample for samples in cells.values() for sample in samples])
    return regional, {cell: fit_light(rows, regional) for cell, rows in cells.items()}


def roof_groups(pairs, normals, rgb, model):
    # Compare predicted reflectances in logarithmic RGB. Sides with a residual
    # colour or brightness difference retain independent material observations.
    corrected = np.log(rgb) - normals @ model
    groups = [{i} for i in range(len(rgb))]
    for i, j in pairs:
        if not np.isfinite(corrected[[i, j]]).all():
            continue
        difference = corrected[i] - corrected[j]
        if (
            abs(difference.mean()) > 0.45
            or np.max(np.abs(difference - difference.mean())) > 0.16
        ):
            continue
        left, right = groups[i], groups[j]
        if left is not right:
            merged = left | right
            for k in merged:
                groups[k] = merged
    return {tuple(sorted(group)) for group in groups if len(group) > 1}
