"""Fit vehicle gates to unique, unobstructed drives on the surveyed terrain."""

import gzip
import hashlib
import json
import math
import zipfile
from functools import cache

import numpy as np
from roads import ROAD
from shapely import (
    LineString,
    Polygon,
    STRtree,
    area,
    intersection,
    make_valid,
    polygons,
    union_all,
)
from sources import ORIGIN, ROOT

OUTPUT = ROOT / "data/gate-approaches.json"


def sources():
    return {
        name: hashlib.sha256((ROOT / "data" / name).read_bytes()).hexdigest()
        for name in (
            "region-survey.json",
            "building-supplement.json",
            "hardstanding.json.gz",
            "garden-borders.json.gz",
            "osm/region.json.gz",
        )
    }


@cache
def register():
    data = json.loads(OUTPUT.read_text())
    if data["sources"] != sources():
        raise ValueError("Access survey changed. Run scripts/map/gate_approaches.py")
    return {seed: edge for seed, edge in data["gates"]}


def edge_key(floor):
    """Local endpoints, independent of vertex order and camera projection."""
    return sorted(np.round(floor[:, :2], 3).tolist())


class Access:
    """Choose a gate conservatively. More surfaces can rule one out than justify it."""

    def __init__(self, yards, roads, parking=()):
        self.pads = STRtree(yards)
        self.roads = STRtree(roads)
        self.surfaces = STRtree([*yards, *roads, *parking])

    def road_connected(self, pads, section, obstacles):
        """Only accept a straight drive running all the way to a street."""
        reach = Polygon(section(1) + section(18)[::-1])
        hits = self.roads.query(reach, predicate="intersects")
        if not len(hits):
            return False
        road = union_all(self.roads.geometries[hits])
        # A shared yard may reach the road only through a hedge, the building
        # itself or a narrow corner behind it. Require a whole car width both
        # on the road and across any intervening footway (up to 1.85 m).
        for distance in np.arange(4.5, 18.1, 0.5):
            end = section(distance)
            if road.covers(LineString(end)):
                approach = Polygon(section(0.02) + end[::-1])
                if len(obstacles.query(approach, predicate="intersects")):
                    return False
                extension = Polygon(section(1) + end[::-1])
                kerb = road.buffer(2)
                return any(
                    self.pads.geometries[i].union(kerb).covers(extension) for i in pads
                )
        return False

    def plausible(self, centre, across, out, width):
        # The simplified yard edge can clip a corner of the approach.
        # Also count access straight from a street or across a kerb.
        near, far = centre + out, centre + 4.5 * out
        half = across * (width / 2)
        apron = Polygon([near - half, far - half, far + half, near + half])
        hits = self.surfaces.query(apron, predicate="intersects")
        if not len(hits):
            return False
        # Sweep the entire wall, including both ends. At most 10 cm of a
        # rival lane can be missed between samples. Count that strip as
        # paved so a borderline case always suppresses the illustrated gate.
        travel = width - 2.4
        steps = max(1, math.ceil(travel / 0.2))
        offsets = np.linspace(-travel / 2, travel / 2, steps + 1)
        half = 1.2 * across
        corners = np.array([near - half, far - half, far + half, near + half])
        lanes = polygons(corners + offsets[:, None, None] * across)
        covered = intersection(union_all(self.surfaces.geometries[hits]), lanes)
        return area(covered).max() >= 3.5 * (0.85 * 2.4 - travel / (2 * steps))


def drive(faces, base, access, obstacles, ground):
    """Return one eligible wall, or nothing if the approach is ambiguous."""
    walls = []
    candidate = None
    for kind, rings in faces:
        if kind != 1:
            continue
        # Count access at all bottom edges *before* checking which faces
        # can take an illustrated gate. Include the edge closing the ring.
        p = rings[0]
        for i, end in enumerate(p):
            start = p[i - 1]
            if max(start[2], end[2]) >= base + 0.12:
                continue
            a, b = start[:2], end[:2]
            width = np.linalg.norm(b - a)
            if width < 2.4:
                continue
            centre = (a + b) * 0.5
            across = (b - a) / width
            out = np.array([across[1], -across[0]])
            wall = (centre, across, out, width)
            walls.append(wall)
            if width < 3.1:
                continue
            far = centre + 4.5 * out
            half = 1.2 * across
            # The first metre may lie under the eave in the DOP20 mask.
            near = centre + out
            lane = Polygon([near - half, far - half, far + half, near + half])
            pads = access.pads.query(lane, predicate="covered_by")
            if len(pads):
                if candidate is not None:
                    return
                candidate = start, end, wall, pads
    if candidate is None:
        return
    start, end, chosen, pads = candidate
    if any(access.plausible(*wall) for wall in walls if wall is not chosen):
        return
    centre, across, out, _ = chosen

    def cross_section(distance):
        middle = centre + distance * out
        return [middle - 1.2 * across, middle + 1.2 * across]

    # Check all the way to the threshold, leaving two centimetres for survey
    # rounding. A covered carport is passable, a neighbour's wall is not.
    if not access.road_connected(pads, cross_section, obstacles):
        return
    # A car has to fit inside too. In particular, paving along the long
    # side of a 3 x 6 m single garage cannot indicate a drive-in gate there.
    bay = Polygon(cross_section(-0.02) + cross_section(-4.5)[::-1])
    if not footprint(faces).covers(bay):
        return
    # A raised bank or buried threshold would leave too little headroom.
    for distance in (0, 1, 4.5):
        samples = [*cross_section(distance), centre + distance * out]
        heights = np.array([ground(*xy) for xy in samples])
        if not np.all(np.isfinite(heights)) or np.any(np.ptp(heights, axis=0) > 0.25):
            return
        if np.max(abs(heights - base)) > 0.2 + 0.1 * distance:
            return
    return edge_key(np.array([start, end]))


def footprint(faces):
    return union_all(
        [
            make_valid(Polygon(rings[0][:, :2], [r[:, :2] for r in rings[1:]]))
            for kind, rings in faces
            if kind == 2
        ]
    )


def survey():
    import facades
    from bridges import SurveyDeck, is_span
    from building_supplement import by_tile
    from landscape import survey_models
    from region_scene import Terrain, detailed_terrain
    from region_sources import BOUNDS, cells, filepath, prepare
    from tree_scene import sample_ground

    def records(name):
        return json.loads(gzip.decompress((ROOT / "data" / name).read_bytes()))

    prepare()
    yards = [Polygon(r[0], r[1:]) for _, r in records("hardstanding.json.gz")]
    roads, parking = [], []
    for tags, rings in records("osm/region.json.gz"):
        kind = tags.get("highway")
        if tags.get("amenity") == "parking":
            parking.append(make_valid(Polygon(rings[0], rings[1:])))
        elif (
            kind in ROAD
            and kind not in {"footway", "cycleway", "path", "steps", "pedestrian"}
            and not kind.startswith(("motorway", "trunk"))
            and tags.get("motorcar", tags.get("vehicle")) != "no"
            and not is_span(tags)
        ):
            roads.append(LineString(rings[0]).buffer(ROAD[kind] / 2, cap_style="flat"))
    access = Access(yards, roads, parking)
    obstructions = [
        LineString([(x, y), (u, v)]).buffer(width / 2)
        for x, y, u, v, width, _ in records("garden-borders.json.gz")
    ]
    sites = {}
    grids = {}
    coarse = Terrain(cells())
    for e, n in cells():
        grids[e, n] = detailed_terrain(e, n)
        coarse.add(e, n)
        for item in by_tile().get((e, n), ()):
            rings = item["rings"]
            obstructions.append(Polygon(rings[0], rings[1:]))
        with zipfile.ZipFile(filepath("buildings", e, n)) as archive:
            for seed, faces, base, _ in survey_models(archive, BOUNDS):
                if isinstance(faces, SurveyDeck) or faces.function == facades.CANOPY:
                    continue
                obstructions.append(footprint(faces))
                if faces.function == facades.GARAGE or faces.function in facades.FARM:
                    sites[seed] = faces, base

    def ground(x, y):
        # Two-kilometre LGL tiles start at odd eastings and even northings.
        e = int((ORIGIN[0] + x - 1000) // 2000) * 2 + 1
        n = int((ORIGIN[1] + y) // 2000) * 2
        if (e, n) not in grids:
            return np.nan, np.nan
        # A low threshold on the 1 m DEM can still be buried under the
        # regional mesh, which spans several metres between samples.
        height = sample_ground(
            grids[e, n], x, y, e * 1000 - ORIGIN[0], n * 1000 - ORIGIN[1]
        )
        return height, coarse.at(x, y)

    obstacles = STRtree(obstructions)
    for seed, (faces, base) in sorted(sites.items()):
        edge = drive(faces, base, access, obstacles, ground)
        if edge:
            yield seed, edge


if __name__ == "__main__":
    gates = list(survey())
    OUTPUT.write_text(
        json.dumps({"sources": sources(), "gates": gates}, separators=(",", ":")) + "\n"
    )
    print(len(gates), "unambiguous vehicle approaches")
