"""Reviewed DOP20 roof fields. One coplanar quad per field, including its seams."""

import json
from functools import cache

import numpy as np
from roof_arrays import TRIANGLES
from roof_fixtures import register
from roof_materials import source_editions
from sources import ROOT

SOURCE = ROOT / "data/roof-inlays.json"
GLASS = np.array([63, 81, 103])
LIGHT = np.array([180, 195, 199])


@cache
def catalogue():
    data = json.loads(SOURCE.read_text())
    if data["survey"] != source_editions()["survey"]:
        raise ValueError("Check roof outlines against the new LoD2 edition")
    checks = data["checks"]
    result = {(seed, face): fields for seed, face, _, _, fields in checks}
    if len(result) != len(checks):
        raise ValueError("Repeated roof observation")
    for seed, planes in register().items():
        for face, items in planes.items():
            if (seed, face) in result:
                raise ValueError(f"Duplicate roof insert {seed}/{face}")
            fields = [r for r in items if r[0] in ("blue", "pale")]
            if fields:
                result[seed, face] = fields
    return result


def quads(seed, face, origin, normal):
    """Keep the original plane. UV coordinates count illustrated modules."""
    for kind, *coords in catalogue().get((seed, face), ()):
        a, b, c = np.reshape(coords, (3, 2))
        xy = np.array([a, b, c, a + (c - b)])
        z = origin[2] - ((xy - origin[:2]) @ normal[:2]) / normal[2]
        points = np.column_stack([xy, z])
        width, height = np.linalg.norm(np.diff(points[:3], axis=0), axis=1)
        if kind == "blue":
            yield (
                points,
                TRIANGLES,
                GLASS,
                19,
                max(1, round(height / 1.65)),
                max(1, round(width / 1.15)),
            )
        elif kind == "pale":
            yield points, TRIANGLES, LIGHT, 20, 1, max(1, round(width / 2.6))
        else:
            raise ValueError(f"Unknown roof observation {kind}")


def round_lid(points):
    """Fit the inscribed circle of a level tank, leaving irregular roofs alone."""
    if len(points) < 16 or np.ptp(points[:, 2]) > 0.01:
        return
    low, high = points[:, :2].min(axis=0), points[:, :2].max(axis=0)
    centre = (low + high) / 2
    radii = np.linalg.norm(points[:, :2] - centre, axis=1)
    if radii.min() < 1 or radii.max() > radii.min() * 1.035:
        return
    # One square of ink, clipped to a disc in the two painters. Inscribe it
    # inside every surveyed chord so the corners cannot protrude into the sky.
    edges = np.roll(points[:, :2], -1, axis=0) - points[:, :2]
    radius = np.sqrt(
        max(0, radii.min() ** 2 - np.max(np.sum(edges * edges, axis=1)) / 4)
    )
    if radius < 0.95 * radii.min():
        return
    xy = centre + radius * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    return np.column_stack([xy, np.full(4, points[0, 2])]), radius
