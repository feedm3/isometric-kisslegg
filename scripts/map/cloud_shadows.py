"""Generate the tileable cloud-shadow coverage that drifts across the atlas.

The browser stretches one tile over `PERIOD` native pixels in both screen
directions and moves it one period east per world loop. Standalone: needs no
survey data. Run `.venv/bin/python scripts/map/cloud_shadows.py`.
"""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

SIZE = 256  # texels per period
PERIOD = 8192  # native pixels per tile, matches src/lib/cloud-shadows.ts
# The camera looks down at 38°. A round shadow on the ground is about 1.6 times
# wider than tall on screen, so the noise is stretched along screen x.
FORESHORTENING = 1 / np.sin(np.radians(38))
OUT = Path(__file__).resolve().parents[2] / "public/map/weather"


def coverage(seed=20261214):
    rng = np.random.default_rng(seed)

    def noise(sigma):
        values = gaussian_filter(
            rng.standard_normal((SIZE, SIZE)).astype(np.float32),
            (sigma, sigma * FORESHORTENING),
            mode="wrap",
        )
        return values / values.std()

    # Broad banks with a few smaller cumulus between them.
    field = noise(17) + 0.42 * noise(8) + 0.1 * noise(4)
    field /= field.std()
    # About a third of the ground is shaded. Each rim fades over roughly 100 m
    # so a passing edge reads as changing light.
    edge = np.quantile(field, 0.62)
    shade = np.clip((field - edge) / 0.8, 0, 1)
    shade = shade * shade * (3 - 2 * shade)
    return gaussian_filter(shade, 1.8, mode="wrap")


def export_cloud_shadows(directory=OUT):
    directory.mkdir(parents=True, exist_ok=True)
    alpha = np.clip(coverage() * 255, 0, 255).round().astype(np.uint8)
    # A cool, slightly blue shade keeps sunlit roofs from turning grey.
    rgba = np.dstack([np.full_like(alpha, c) for c in (24, 34, 52)] + [alpha])
    Image.fromarray(rgba).save(
        directory / "cloud-shadow.webp", lossless=True, exact=True, method=6
    )


if __name__ == "__main__":
    export_cloud_shadows()
