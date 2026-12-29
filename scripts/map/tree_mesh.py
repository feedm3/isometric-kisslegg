"""Reusable crowns with metre-scaled extents in the atlas camera."""

import math
from functools import cache
from itertools import pairwise
from typing import NamedTuple

import numpy as np
from raster import SCALE, A, B, C, D, draw_face, project


class Tree(NamedTuple):
    x: float
    y: float
    z: float
    height: float
    radius_x: float
    radius_y: float
    variant: int
    root_offset: tuple[float, float, float] | None = None

    @property
    def woodland(self):
        return self.variant < len(_WOODLAND_VARIANTS)


class Crown(NamedTuple):
    color: tuple[int, int, int]
    profile: tuple[tuple[float, float], ...]
    sides: int = 8


# Each profile describes foliage rings as (height fraction, relative radius).
# Genus choices are illustrated silhouettes and colours based on estimated type.
_ROUND = ((0.35, 0.42), (0.50, 1.0), (0.75, 0.90), (0.92, 0.54))
_OVAL = ((0.30, 0.34), (0.47, 0.88), (0.68, 1.0), (0.89, 0.62))
_SPREAD = ((0.43, 0.48), (0.57, 1.0), (0.77, 0.92), (0.92, 0.56))
_CONE = ((0.20, 0.32), (0.34, 1.0), (0.54, 0.73), (0.79, 0.40), (0.91, 0.22))
_WOODLAND_BROAD = Crown((108, 142, 79), ((0.30, 0.50), (0.49, 1.0), (0.77, 0.79)), 6)
_WOODLAND_CONE = Crown((82, 122, 91), ((0.20, 0.42), (0.36, 1.0), (0.63, 0.61)), 6)
_WOODLAND_VARIANTS = (_WOODLAND_BROAD, _WOODLAND_BROAD, _WOODLAND_BROAD, _WOODLAND_CONE)
_TYPES = {
    "otherdeciduous": Crown((111, 150, 83), _ROUND),
    "coniferous": Crown((79, 121, 92), _CONE),
    "acer": Crown((117, 153, 77), _ROUND),
    "aesculus": Crown((112, 145, 75), _OVAL),
    "carpinus": Crown((115, 145, 81), _OVAL),
    "fagus": Crown((103, 143, 84), _OVAL),
    "platanus": Crown((128, 155, 80), _SPREAD),
    "prunus": Crown((119, 149, 89), _ROUND),
    "quercus": Crown((108, 143, 75), _SPREAD),
    "tilia": Crown((120, 151, 77), _OVAL),
}
_TYPE_ORDER = tuple(_TYPES)
_VARIANTS_PER_TYPE = 2
SILVER = len(_WOODLAND_VARIANTS) + len(_TYPES) * _VARIANTS_PER_TYPE
VARIANT_COUNT = SILVER + 2
_CONIFERS = {
    "abies",
    "conifer",
    "juniperus",
    "larix",
    "nadelbaum",
    "needleleaved",
    "picea",
    "pinus",
    "pseudotsuga",
    "taxus",
    "thuja",
}
_QUAD = [[0, 1, 2], [0, 2, 3]]
_TRIANGLE = [[0, 1, 2]]


def model_variant(kind: str, seed: int) -> int:
    """Choose one of a small number of deterministic templates for a tree."""
    normalized = kind.casefold().replace("_", " ").replace("-", " ").strip()
    if normalized in ("forest", "wood", "woodland"):
        return seed % len(_WOODLAND_VARIANTS)
    genus = normalized.split(" ", 1)[0]
    if genus in _CONIFERS:
        normalized = "coniferous"
    elif genus in _TYPES:
        normalized = genus
    else:
        normalized = normalized.replace(" ", "")
        if normalized not in _TYPES:
            normalized = "otherdeciduous"
    return (
        len(_WOODLAND_VARIANTS)
        + _TYPE_ORDER.index(normalized) * _VARIANTS_PER_TYPE
        + seed % _VARIANTS_PER_TYPE
    )


def _nursery_faces(variant):
    """Three tiers of needles and a short trunk shared across the nursery rows."""
    cool = variant == SILVER
    tone = np.array((111, 151, 148) if cool else (129, 165, 146))
    origin = np.arange(6) * math.tau / 6 + (0.03 if cool else 0.45)
    faces = []
    for layer, (radius, bottom, top) in enumerate(
        ((0.09, 0, 0.28), (1, 0.10, 0.65), (0.81, 0.30, 0.81), (0.57, 0.52, 1))
    ):
        angles = origin + layer * 0.28
        base = np.column_stack((np.cos(angles), np.sin(angles)))
        base *= radius / np.abs(base).max(axis=0)
        # Stagger the lower branch tips without widening the measured
        # footprint. Keep the top and the base on their observed levels.
        rim = bottom + np.sin(angles * 3 + layer) * (0.032 if layer else 0)
        ring = np.column_stack((base, rim))
        tip = [0.07 if cool else -0.035, -0.06, top] if layer else [0, 0, top]
        for i, angle in enumerate(angles):
            j = (i + 1) % 6
            value = 0.57 + layer * 0.17 + 0.21 * math.cos(angle + 2.45)
            colour = np.rint(tone * value) if layer else [101, 82, 60]
            faces.append((np.array([ring[i], ring[j], tip]), _TRIANGLE, np.uint8(colour)))
    return tuple(faces)


@cache
def tree_faces(variant: int):
    """Return faces in crown-radius and tree-height units."""
    if not 0 <= variant < VARIANT_COUNT:
        raise ValueError(f"Unknown crown variant {variant}")
    if variant >= SILVER:
        return _nursery_faces(variant)
    if variant < len(_WOODLAND_VARIANTS):
        crown = _WOODLAND_VARIANTS[variant]
    else:
        index = (variant - len(_WOODLAND_VARIANTS)) // _VARIANTS_PER_TYPE
        crown = _TYPES[_TYPE_ORDER[index]]

    rng = np.random.default_rng(7201 + variant)
    phase = rng.uniform(0, 2 * math.pi)
    angles = np.arange(crown.sides) * (2 * math.pi / crown.sides) + phase
    rings = []
    for level, (fraction, width) in enumerate(crown.profile):
        azimuth = angles + (level % 2) * 0.16
        radius = width * rng.uniform(0.82, 1.12, crown.sides)
        rings.append(
            np.column_stack(
                [
                    radius * np.cos(azimuth) + rng.uniform(-0.09, 0.09),
                    radius * np.sin(azimuth) + rng.uniform(-0.09, 0.09),
                    fraction + rng.uniform(-0.031, 0.031, crown.sides),
                ]
            )
        )
    extent = np.max(np.abs(np.vstack(rings)[:, :2]), axis=0)
    for ring in rings:
        ring[:, :2] /= extent

    faces = []
    # A tapered trunk meets the bottom of the foliage. Its bounding radius is
    # proportional to the crown, so both raster and vector paths scale it alike.
    trunk_angles = np.arange(4) * math.pi / 2 + phase
    trunk = np.column_stack([np.cos(trunk_angles), np.sin(trunk_angles), np.zeros(4)])
    base = trunk * 0.086
    upper = trunk * 0.059
    upper[:, 2] = crown.profile[0][0] + 0.11
    for i in range(len(base)):
        j = (i + 1) % len(base)
        tone = 0.93 + 0.12 * math.cos(trunk_angles[i] + 2.35)
        faces.append(
            (
                np.array([base[i], base[j], upper[j], upper[i]]),
                _QUAD,
                np.rint(np.array([105, 94, 68]) * tone).astype(np.uint8),
            )
        )

    # Warmer and cooler crowns share the same silhouettes and depth samples.
    # Keep these variations in the templates, once per atlas, not per tree.
    tints = ((-14, -9, 0), (12, 6, -6), (-4, 0, 4), (-11, -7, 0))
    tint = (
        tints[variant] if variant < 4 else ((10, 5, -4) if variant % 2 else (-8, -5, 2))
    )
    foliage = (np.array(crown.color) + tint) * rng.uniform(0.96, 1.05)
    for level, (lower, higher) in enumerate(pairwise(rings)):
        for i in range(crown.sides):
            j = (i + 1) % crown.sides
            tone = 0.78 + level * 0.075 + 0.19 * math.cos(angles[i] + 2.35)
            tone += rng.uniform(-0.043, 0.043)
            points = np.array([lower[i], lower[j], higher[j], higher[i]])
            if (i + level + variant) % 3 == 0:
                faces.append((points, _QUAD, np.rint(foliage * tone).astype(np.uint8)))
                continue
            # Shade the two existing triangles separately to break up the
            # flat sides without increasing the mobile vertex buffer.
            for triangle, light in zip(_QUAD, (-0.045, 0.065), strict=True):
                colour = np.rint(foliage * (tone + light)).astype(np.uint8)
                faces.append((points[triangle], _TRIANGLE, colour))

    peak = np.array([rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 1.0])
    for i in range(crown.sides):
        j = (i + 1) % crown.sides
        tone = 1.11 + 0.14 * math.cos(angles[i] + 2.35)
        faces.append(
            (
                np.array([rings[-1][i], rings[-1][j], peak]),
                _TRIANGLE,
                np.rint(foliage * tone + [6, 3, -3]).astype(np.uint8),
            )
        )
    return tuple(faces)


def draw_trees(rgb, depth, trees, *, offset=(0, 0), density=1, emit=draw_face):
    for tree in trees:
        origin = np.array((tree.x, tree.y, tree.z))
        scale = np.array((tree.radius_x, tree.radius_y, tree.height))
        for points, indices, color in tree_faces(tree.variant):
            vertices = points * scale + origin
            if tree.root_offset:
                # The four trunk faces alone reach ground level. Preserve
                # every crown vertex and the trunk's upper attachment.
                vertices[points[:, 2] == 0] += tree.root_offset
            emit(
                rgb,
                depth,
                vertices,
                indices,
                color,
                offset=offset,
                density=density,
            )


def screen_bounds(tree: Tree):
    """Conservative projected bounds including asymmetric crowns and trunks."""
    x, y = project(tree.x, tree.y, tree.z)
    dx = SCALE * (A * tree.radius_x + B * tree.radius_y)
    dy = SCALE * C * (B * tree.radius_x + A * tree.radius_y)
    rise = SCALE * D * tree.height
    foot = min(0, tree.root_offset[2]) if tree.root_offset else 0
    return x - dx, y - dy - rise, x + dx, y + dy - SCALE * D * foot
