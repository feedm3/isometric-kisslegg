"""Summarize geometry quality and browser performance for the same scene."""

import json
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image
from scipy.ndimage import sobel

directory = Path(__file__).resolve().parents[2] / ".cache/renderer-benchmark"


def pixels(name):
    with Image.open(directory / (name + ".png")) as im:
        return np.asarray(im.convert("RGB"), dtype=float)


def main():
    reference = pixels("reference")
    gray = reference.mean(axis=2)
    edges = np.hypot(sobel(gray, axis=0), sobel(gray, axis=1)) > 32
    print(f"Mean absolute channel error across {edges.sum()} reference edge pixels")
    for mode in ("raster-1", "raster-2", "webgl"):
        error = np.abs(pixels(mode) - reference)
        print(f"  {mode}: {error[edges].mean():.2f}")

    for backend in ("results", "results-software"):
        runs = json.loads((directory / (backend + ".json")).read_text())
        print(backend, next(row["renderer"] for row in runs if row.get("renderer")))
        for mode, throttle in sorted({(r["mode"], r["throttle"]) for r in runs}):
            rows = [r for r in runs if r["mode"] == mode and r["throttle"] == throttle]
            fps = median(r["fps"] for r in rows)
            p95 = median(r["p95FrameMs"] for r in rows)
            print(
                f"  {mode}, CPU {throttle}x, {len(rows)} runs: {fps:.1f} fps, p95 {p95:.1f} ms"
            )


if __name__ == "__main__":
    main()
