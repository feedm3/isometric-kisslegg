"""Check the published approach tracks against the atlas's settlement locations."""

import json
import unittest

import numpy as np
from raster import AZIMUTH, C
from shapely import LineString, Point
from sources import ROOT


class StationApproaches(unittest.TestCase):
    def test_services_reach_their_assigned_branches(self):
        data = ROOT / "src/data"
        railway = json.loads((data / "railway.json").read_text())
        villages = {
            entry["name"]: Point(entry["point"])
            for entry in json.loads((data / "settlements.json").read_text())
        }
        west = villages["Reute (bei Kißlegg)"]
        south = villages["Wallmusried"]
        for kind in ("ice", "arverio"):
            with self.subTest(kind=kind):
                approach = LineString([p[1:3] for p in railway[kind] if p[0] <= 0])
                self.assertLess(approach.distance(south), 600)
                self.assertGreater(approach.distance(west), 5000)
                # The train continues beyond the station to the upper-right edge.
                self.assertGreater(railway[kind][-1][1], approach.coords[-1][0])
                self.assertLess(railway[kind][-1][2], approach.coords[-1][1])
        shuttle = LineString([p[1:3] for p in railway["bodo"]])
        self.assertLess(shuttle.distance(west), 600)
        self.assertGreater(shuttle.distance(south), 5000)
        station = json.loads((data / "station.json").read_text())
        bodo = next(s for s in station["services"] if s["id"] == "bodo")
        # The first published segment brackets the nose at the terminus.
        nose = bodo["stop"] - 25.5
        self.assertLessEqual(railway["bodo"][0][0], nose)
        self.assertGreater(railway["bodo"][1][0], nose)

    def test_every_overview_heading_has_carriage_art(self):
        routes = json.loads((ROOT / "src/data/railway.json").read_text())
        station = json.loads((ROOT / "src/data/station.json").read_text())
        artwork = ROOT / "public/map/railway-art"
        required = set()
        for kind, route in routes.items():
            service = next(s for s in station["services"] if s["id"] == kind)
            rail = np.array(route)
            headings = {row[3] for row in route[:-1]}
            for coach in service["coaches"]:
                half = coach["length"] / 2
                d = np.arange(rail[0, 0] + half, rail[-1, 0] - half, 0.125)
                dx, dy = (
                    np.interp(d + half, rail[:, 0], axis)
                    - np.interp(d - half, rail[:, 0], axis)
                    for axis in rail[:, 1:3].T
                )
                angle = np.arctan2(-dy / C, dx) - AZIMUTH
                headings.update((np.rint(angle * 64 / np.pi).astype(int) * 2) % 256)
            for heading in headings:
                # Both outward-facing cabs are drawn. Only the longer trains
                # have intermediate carriages, which face along the route.
                names = [f"{kind}-1-{heading}", f"{kind}-1-{(heading + 128) % 256}"]
                if kind != "bodo":
                    names.append(f"{kind}-0-{heading}")
                required.update(f"{name}.webp" for name in names)
        self.assertSetEqual({path.name for path in artwork.glob("*.webp")}, required)

    def test_mask_pages_match_the_published_manifest(self):
        manifest = json.loads((ROOT / "src/data/rail-masks.json").read_text())
        expected = {f"{kind}-{n}.pack" for kind, pages in manifest.items() for n in pages}
        folder = ROOT / "public/map/rail-masks"
        self.assertSetEqual({path.name for path in folder.glob("*.pack")}, expected)
