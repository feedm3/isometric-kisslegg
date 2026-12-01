"""Check the delivered cloud matte against the client-side clipping polygon."""

import json
import math
import unittest

from footprint import OUT, ROOT
from PIL import Image


class CloudEdgeTests(unittest.TestCase):
    def test_clouds_hide_polygon_at_street_zoom(self):
        manifest = json.loads((ROOT / "src/data/footprint.json").read_text())
        west, north, east, south = manifest["cloudBounds"]
        outline = manifest["outline"]
        with Image.open(OUT / "clouds.webp") as image:
            alpha = image.getchannel("A")
            for (x, y), (next_x, next_y) in zip(outline, outline[1:] + outline[:1]):
                dx, dy = next_x - x, next_y - y
                length = math.hypot(dx, dy)
                for distance in range(0, math.ceil(length), 24):
                    # Sample just inland, where terrain can expose a hard tile cut.
                    px = x + (distance * dx - 12 * dy) / length
                    py = y + (distance * dy + 12 * dx) / length
                    sample = (
                        int((px - west) * image.width / (east - west)),
                        int((py - north) * image.height / (south - north)),
                    )
                    self.assertGreaterEqual(alpha.getpixel(sample), 245, (px, py))
