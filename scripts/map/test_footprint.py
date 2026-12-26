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
        outline = manifest["terrain"]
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

    def test_clouds_leave_edge_farmyards_and_their_approaches_readable(self):
        manifest = json.loads((ROOT / "src/data/footprint.json").read_text())
        west, north, east, south = manifest["cloudBounds"]
        settlements = {
            site["name"]: site["point"]
            for site in json.loads((ROOT / "src/data/settlements.json").read_text())
        }
        # Native-pixel windows checked against the regional imagery. These
        # include the lakeside lane at Wuhrmühle, the detached eastern barn at
        # Schattenhof, and the elongated group on both sides of the Bayums road.
        farmyards = {
            "Wuhrmühle": (-100, -45, 180, 180),
            "Schattenhof": (-70, -48, 235, 150),
            "Bayums": (-290, -225, 260, 125),
        }
        with Image.open(OUT / "clouds.webp") as image:
            alpha = image.getchannel("A")
            sx = image.width / (east - west)
            sy = image.height / (south - north)
            for name, (left, top, right, bottom) in farmyards.items():
                with self.subTest(name=name):
                    x, y = settlements[name]
                    context = alpha.crop(
                        (
                            math.floor((x + left - west) * sx),
                            math.floor((y + top - north) * sy),
                            math.ceil((x + right - west) * sx),
                            math.ceil((y + bottom - north) * sy),
                        )
                    )
                    # Allow faint mist over the approaches while preserving roof contrast.
                    self.assertLessEqual(context.getextrema()[1], 32)

    def test_skipped_cloud_rows_are_fully_transparent_with_filter_margin(self):
        manifest = json.loads((ROOT / "src/data/footprint.json").read_text())
        west, north, east, south = manifest["cloudBounds"]
        sky = manifest["clearSky"]
        with Image.open(OUT / "clouds.webp") as image:
            sx, sy = image.width / (east - west), image.height / (south - north)
            alpha = image.getchannel("A")
            for row, edges in enumerate(sky["rows"]):
                self.assertEqual(len(edges) % 2, 0)
                self.assertEqual(sorted(set(edges)), edges)
                for l, r in zip(edges[::2], edges[1::2], strict=True):
                    t = sky["top"] + row * sky["span"]
                    area = alpha.crop(
                        (
                            math.floor((l - west) * sx) - 2,
                            math.floor((t - north) * sy) - 2,
                            math.ceil((r - west) * sx) + 2,
                            math.ceil((t + sky["span"] - north) * sy) + 2,
                        )
                    )
                    self.assertIsNone(area.getbbox(), (row, l, r))

    def test_camera_boundary_stays_over_visible_land(self):
        from shapely import LinearRing

        manifest = json.loads((ROOT / "src/data/footprint.json").read_text())
        west, north, east, south = manifest["cloudBounds"]
        coast = LinearRing(manifest["camera"])
        self.assertTrue(coast.is_simple)
        with Image.open(OUT / "clouds.webp") as image:
            alpha = image.getchannel("A")
            for distance in range(0, math.ceil(coast.length), 16):
                p = coast.interpolate(distance)
                sample = (
                    int((p.x - west) * image.width / (east - west)),
                    int((p.y - north) * image.height / (south - north)),
                )
                self.assertLess(alpha.getpixel(sample), 160, (p.x, p.y))

    def test_traffic_crossings_disappear_in_mist(self):
        from moor_mist import exits
        from shapely import Polygon

        manifest = json.loads((ROOT / "src/data/footprint.json").read_text())
        west, north, east, south = manifest["cloudBounds"]
        with Image.open(OUT / "clouds.webp") as image:
            alpha = image.getchannel("A")
            points = list(exits(Polygon(manifest["outline"])))
            self.assertGreater(len(points), 5)
            for x, y in points:
                i = int((x - west) * image.width / (east - west))
                j = int((y - north) * image.height / (south - north))
                self.assertEqual(
                    alpha.crop((i - 2, j - 2, i + 3, j + 3)).getextrema(),
                    (255, 255),
                    (x, y),
                )
