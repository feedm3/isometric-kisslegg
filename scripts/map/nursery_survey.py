"""Recheck the observed silver planting rows against local DOP20 and nDOM1."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

import cv2
import numpy as np
from farm_bays import axes
from nurseries import SOURCE, TILE, survey_sources
from PIL import Image
from region_sources import filepath
from scipy.ndimage import gaussian_filter, maximum_filter
from shapely import Polygon, contains_xy
from sources import ORIGIN, canopy_grid


def centres(colour, height, inside, threshold):
    """Separate blue-green highlights on crowns from soil and shaded branches."""
    red, green, blue = colour.transpose(2, 0, 1).astype(float)
    tint = np.clip((blue - red - 2) / 18, 0, 1) * np.clip(
        (blue - green + 13) / 11, 0, 1
    )
    signal = gaussian_filter(np.maximum(0, blue - 68) * tint, 1)
    peaks = (signal == maximum_filter(signal, size=7)) & (signal >= threshold) & inside
    y, x = np.nonzero(peaks)
    upper = maximum_filter(np.where(np.isfinite(height), height, 0).astype("f"), size=9)
    # Seed with the strongest response. Keep at most one tip within 1.38 m.
    chosen = []
    for i in np.argsort(-signal[y, x], kind="stable"):
        u, v = int(x[i]), int(y[i])
        z = upper[v, u]
        if not 1.4 <= z < 8.5:
            continue
        if any((u - a) ** 2 + (v - b) ** 2 < (5 * 1.38) ** 2 for a, b, _ in chosen):
            continue
        chosen.append((u, v, z))
    return np.array(chosen).reshape(-1, 3)


def aligned(points, direction, tolerance):
    """One other observed tip along the row, no synthetic gap filling."""
    along, across = axes({"angle": direction})
    delta = points[:, None] - points[None]
    distance = np.abs(delta @ along)
    neighbours = (
        (np.abs(delta @ across) <= tolerance) & (distance >= 1.37) & (distance <= 2.9)
    )
    return neighbours.any(axis=1)


def sample(site, plot, photo, canopy):
    x, y, w, h, direction, threshold, tolerance, *rows = plot
    e, _, _, n = site["image"][0]
    u, v = np.meshgrid(
        np.arange(-w * 2.5, w * 2.5) / 5, np.arange(h * 2.5, -h * 2.5, -1) / 5
    )
    xy = np.dstack((u, v)) @ axes(site) + (
        np.array([x, y]) @ axes(site) + site["centre"]
    )
    east, north = (xy + ORIGIN[:2]).transpose(2, 0, 1)
    image = cv2.remap(
        photo,
        (5 * (east - e) - 0.5).astype("f"),
        (5 * (n - north) - 0.5).astype("f"),
        cv2.INTER_LINEAR,
    )
    a, b = (
        np.floor(xy + ORIGIN[:2] - np.array(TILE) * 1000).astype(int).transpose(2, 0, 1)
    )
    if (
        a.min() < 0
        or b.min() < 0
        or a.max() >= canopy.shape[1]
        or b.max() >= canopy.shape[0]
    ):
        raise ValueError("Planting plot extends beyond the supplied canopy survey")
    height = canopy[b, a]
    boundary = Polygon(site["boundary"])
    inside = contains_xy(boundary, *xy.transpose(2, 0, 1))
    i, j, z = centres(image, height, inside, threshold).T
    points = np.column_stack((i / 5 - w / 2 + x, h / 2 + y - j / 5))
    positions = points @ axes(site) + site["centre"]
    keep = contains_xy(boundary.buffer(-1.3), *positions.T)
    if rows:
        lines, margin = rows
        keep &= np.abs(points[:, 1, None] - lines).min(axis=1) < margin
    # A rejected peak cannot establish a row. The neighbour relation is
    # symmetric, so every retained pair survives this pass together.
    keep[keep] = aligned(points[keep], direction, tolerance)
    return np.column_stack(
        (np.round(points[keep], 1), np.rint(z[keep] * 2) / 2)
    ).tolist()


def survey(record, folder):
    if record["survey"] != survey_sources():
        raise ValueError(
            "Check nursery measurements against the changed regional survey"
        )
    archive = filepath("canopy", *TILE)
    with archive.open("rb") as stream:
        if (
            hashlib.file_digest(stream, "sha256").hexdigest()
            != record["survey"]["canopy"]
        ):
            raise ValueError("Unexpected canopy archive for the nursery")
    with zipfile.ZipFile(archive) as source:
        canopy = canopy_grid(source, *TILE)
    for site in record["sites"]:
        bounds, digest = site["image"]
        path = folder / f"b{site['way']}.jpg"
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Review the changed crop {path.name} before using it")
        with Image.open(path) as image:
            if image.size != tuple((np.subtract(bounds[2:], bounds[:2]) * 5).tolist()):
                raise ValueError("Expected 20 cm per pixel")
            photo = np.asarray(image.convert("RGB"))
        site["stock"] = sorted(
            row for plot in site["plots"] for row in sample(site, plot, photo, canopy)
        )
        print(f"{site['way']} · {len(site['stock'])} tips")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    register = json.loads(SOURCE.read_text())
    survey(register, args.folder)
    if args.write:
        SOURCE.write_text(
            json.dumps(register, separators=(",", ":"), allow_nan=False) + "\n"
        )
    elif register != json.loads(SOURCE.read_text()):
        raise SystemExit(
            "Check changes in the nursery observations before using --write"
        )
