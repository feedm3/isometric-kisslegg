"""Generate a repeating translucent brush texture for close-up cloud banks."""

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates


def export_cloud_detail(directory):
    rng = np.random.default_rng(1544)
    size = 768
    yy, xx = np.indices((size, size), dtype=np.float32)

    def noise(sigma):
        values = gaussian_filter(
            rng.standard_normal((size, size)).astype(np.float32), sigma, mode="wrap"
        )
        return values / values.std()

    # Curl elongated brushstrokes around soft lobes. All sampling wraps to give
    # adjoining tiles identical filaments even at the edge of the source image.
    flow = [yy + 16 * noise(37) + 3 * noise(12), xx + 23 * noise(48)]
    broad = map_coordinates(noise((14, 33)), flow, order=1, mode="grid-wrap")
    wisps = map_coordinates(noise((3, 19)), flow, order=1, mode="grid-wrap")
    fibres = map_coordinates(noise((1.1, 7)), flow, order=1, mode="grid-wrap")
    # Emphasise the sunward lip of each curl. Air between strokes stays transparent.
    light = 0.52 * broad + 0.44 * wisps + 0.17 * fibres
    light += 2.4 * (np.roll(broad, 3, axis=0) - np.roll(broad, -3, axis=0))
    warm, cool = [255, 249, 235], [103, 126, 158]
    rgb = np.where((light > 0)[:, :, None], warm, cool)
    alpha = np.clip((np.abs(light) - 0.15) * 35, 0, 77)
    image = Image.fromarray(np.dstack((rgb, alpha)).round().astype(np.uint8))
    image.save(directory / "cloud-detail.webp", quality=78, alpha_quality=50, method=4)
