"""Generalise open DOP20 and nDOM1 into illustrated ground-level hard surfaces."""

import gzip
import io
import json
import zipfile

import cv2
import numpy as np
from bridges import SurveyDeck, is_span
from building_supplement import by_tile
from landscape import survey_models
from orthophotos import coverage, prepare
from orthophotos import filepath as orthophoto
from PIL import Image, ImageDraw
from region_sources import BOUNDS, cells, filepath
from region_sources import prepare as prepare_survey
from roads import ROAD, surfaces
from scipy.ndimage import distance_transform_edt
from shapely import STRtree, box, get_parts, make_valid, set_precision, union_all
from shapely.geometry import LineString, Polygon
from sources import ORIGIN, ROOT

OUT = ROOT / "data/hardstanding.json.gz"
cv2.setNumThreads(1)


def building_footprints():
    roof_faces, slabs = [], []
    for e, n in cells():
        with zipfile.ZipFile(filepath("buildings", e, n)) as archive:
            for _, faces, _, _ in survey_models(archive, BOUNDS):
                for kind, rings in faces:
                    if kind == 2:
                        target = slabs if isinstance(faces, SurveyDeck) else roof_faces
                        target.append(Polygon(rings[0][:, :2]))
        for model in by_tile().get((e, n), []):
            roof_faces.append(Polygon(model["rings"][0], model["rings"][1:]))
    return roof_faces, STRtree(roof_faces), slabs


def mapped_ground(slabs):
    features = json.loads(
        gzip.decompress((ROOT / "data/osm/region.json.gz").read_bytes())
    )
    roads, exclusions, residential = [], list(slabs), []
    for tags, rings in features:
        if (
            tags.get("landuse")
            in {
                "cemetery",
                "grass",
                "orchard",
                "meadow",
                "farmland",
                "allotments",
                "recreation_ground",
                "forest",
                "basin",
                "reservoir",
            }
            or tags.get("leisure") in {"garden", "park", "pitch"}
            or tags.get("natural")
            in {
                "water",
                "wetland",
                "wood",
                "scrub",
            }
            or tags.get("amenity") == "grave_yard"
        ):
            if len(rings[0]) >= 3:
                exclusions.append(make_valid(Polygon(rings[0], rings[1:])))
        elif tags.get("landuse") == "residential":
            residential.append(make_valid(Polygon(rings[0], rings[1:])))
        kind = tags.get("highway")
        # The orthophoto sees the elevated deck here. Its pixels cannot
        # establish a paved yard on the ground beneath the crossing.
        if is_span(tags) and kind in ROAD:
            for surface, ring in surfaces(tags, rings[0]):
                if surface in {"curb", "sidewalk"}:
                    exclusions.append(make_valid(Polygon(ring)))
        if kind in ROAD and kind not in {"footway", "cycleway", "path", "steps"}:
            roads.append(
                LineString(rings[0]).buffer(
                    ROAD[kind] / 2, cap_style="flat", join_style="mitre"
                )
            )
    return (
        roads,
        STRtree(roads),
        exclusions,
        STRtree(exclusions),
        residential,
        STRtree(residential),
    )


def context(
    e,
    n,
    roofs,
    roof_index,
    roads,
    road_index,
    exclusions,
    exclusion_index,
    residential,
    housing_index,
):
    west = e * 1000 - ORIGIN[0]
    north = (n + 1) * 1000 - ORIGIN[1]
    halo = 55
    bounds = box(west - halo, north - 1000 - halo, west + 1000 + halo, north + halo)

    def occupancy(shapes, index):
        mask = Image.new("L", (1000 + 2 * halo,) * 2)
        draw = ImageDraw.Draw(mask)
        for i in index.query(bounds):
            shape = shapes[i]
            for part in getattr(shape, "geoms", (shape,)):
                if not isinstance(part, Polygon) or part.is_empty:
                    continue
                draw.polygon(
                    [
                        (x - west + halo, north - y + halo)
                        for x, y in part.exterior.coords
                    ],
                    fill=1,
                )
                for hole in part.interiors:
                    draw.polygon(
                        [(x - west + halo, north - y + halo) for x, y in hole.coords],
                        fill=0,
                    )
        return np.asarray(mask)

    def distance(mask):
        return cv2.distanceTransform(np.uint8(mask), cv2.DIST_L2, 5)[
            halo:-halo, halo:-halo
        ]

    buildings = occupancy(roofs, roof_index)
    carriageways = occupancy(roads, road_index)

    def core(mask):
        return mask[halo:-halo, halo:-halo].astype(bool)

    return (
        distance(1 - buildings),
        distance(buildings),
        distance(1 - carriageways),
        distance(carriageways),
        core(occupancy(exclusions, exclusion_index)),
        core(occupancy(residential, housing_index)),
    )


def low_ground(e, n):
    parent = (e - (e - 1) % 2, n - n % 2)
    with zipfile.ZipFile(filepath("canopy", *parent)) as archive:
        name = next(
            name
            for name in archive.namelist()
            if name.endswith(f"_32_{e}_{n}_1_bw.tif")
        )
        with Image.open(io.BytesIO(archive.read(name))) as im:
            heights = np.array(im)
    return np.isfinite(heights) & (heights > -2) & (heights < 1.8)


def preserves_lawn(points, contour, area, planting):
    l, t, _, _ = cv2.boundingRect(np.asarray(points, dtype=np.float32))
    l, t = max(0, l), max(0, t)
    r, b = (
        min(1000, int(np.max(points[..., 0])) + 2),
        min(1000, int(np.max(points[..., 1])) + 2),
    )
    if r <= l or b <= t:
        return False
    extra = np.zeros((b - t, r - l), np.uint8)
    cv2.fillPoly(extra, [np.rint(points).astype(np.int32) - [l, t]], 1)
    cv2.drawContours(extra, [contour], 0, 0, -1, offset=(-l, -t))
    return np.count_nonzero(extra & planting[t:b, l:r]) <= min(16, max(3, area * 0.015))


def yard_polygons(
    e, n, roof_distance, roof_interior, road_distance, road_interior, protected, housing
):
    with Image.open(orthophoto(e, n)) as im:
        rgb = np.asarray(im.resize((1000, 1000), Image.Resampling.BOX), dtype=np.int16)
    red, green, blue = rgb.transpose(2, 0, 1)
    neutral = (green - red < 7) & (green - blue < 22) & (red - blue < 44)
    neutral &= (red > 29) & (red < 237) & (2 * green - red - blue < 14)
    with Image.open(orthophoto(e, n, infrared=True)) as im:
        infrared, visible_red, visible_green = np.asarray(im, dtype=np.int16).transpose(
            2, 0, 1
        )
    # The CIR WMS displays reflected near infrared in red. A strong excess
    # over both visible channels distinguishes gardens and leafy canopy,
    # including dark vegetation that looks nearly neutral in RGB.
    vegetation = (
        (infrared - visible_red > 24)
        & (infrared > 1.32 * visible_red)
        & (infrared > 1.24 * visible_green)
    )
    vegetation &= (roof_interior < 1.5) & (road_interior < 1)
    neutral &= ~vegetation
    low = low_ground(e, n)
    # Vote over neighbouring low samples. Unobserved parts under vehicles and
    # eaves may bridge a small gap; a positive grass observation still counts.
    observed = low & (roof_distance > 0) & (road_interior < 1.5)
    pavement = np.uint8(neutral & observed & (roof_distance < 48))
    votes = cv2.GaussianBlur(pavement.astype(np.float32), (0, 0), 2)
    visible = cv2.GaussianBlur(observed.astype(np.float32), (0, 0), 2)
    inferred = (votes > 0.52 * visible) & (votes > 0.20)
    # Join to a wall or kerb only where a nearby measured hard surface leads
    # there. A lawn between the two blocks the connection.
    grass = ((green - red >= 3) & (green - blue >= 12)) | (2 * green - red - blue >= 17)
    grass &= (roof_distance > 0) & (road_interior < 1)
    # Stable vegetation on low ground distinguishes a lawn from an overhanging
    # tree. Uncertain ground under a canopy follows its open surroundings.
    grass = (grass & low) | vegetation
    planting = cv2.GaussianBlur(grass.astype(np.float32), (0, 0), 1) > 0.5
    unsupported = cv2.distanceTransform(1 - pavement, cv2.DIST_L2, 5)
    edge = np.minimum(roof_distance, road_distance)
    apron = (edge < 3) & (edge + unsupported < 5) & ~planting
    mask = np.uint8((inferred | apron) & (roof_distance < 48) & (road_interior < 1.5))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask[planting | protected | (road_interior >= 1.5) | (roof_interior > 1.5)] = 0
    # Keep individual driveways separate in residential streets. The final
    # edge snap extends verified approaches back underneath the road ribbon.
    mask[housing & (road_distance < 1.5)] = 0
    # Inner roof pixels can only be extrapolated a few metres under the
    # eaves. They remove bright green seams between a yard and its building.
    mask[unsupported > 6] = 0
    mask = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    )
    # Anchor vertices to a wall or the inside of a carriageway instead of
    # leaving a one-pixel lawn stripe between two independently drawn layers.
    support = (road_interior >= 1.5) | (roof_distance == 0)
    anchor_distance, anchors = distance_transform_edt(~support, return_indices=True)
    contours, hierarchy = cv2.findContours(
        mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    if hierarchy is None:
        return
    west = e * 1000 - ORIGIN[0]
    north = (n + 1) * 1000 - ORIGIN[1]

    def ring(coords):
        coords = np.clip(coords.reshape(-1, 2), 0, 999)
        coords = np.where(coords == 999, 1000, np.where(coords == 0, 0, coords + 0.5))
        return (
            np.column_stack((west + coords[:, 0], north - coords[:, 1]))
            .round(1)
            .tolist()
        )

    for i, (_, _, child, parent) in enumerate(hierarchy[0]):
        contour = contours[i]
        area = cv2.contourArea(contour)
        if parent >= 0 or area < 48:
            continue
        x, y, w, h = cv2.boundingRect(contour)
        sl = np.s_[y : y + h, x : x + w]
        if min(w, h) < 4:
            continue
        local = np.zeros((h, w), np.uint8)
        cv2.drawContours(local, [contour], 0, 1, -1, offset=(-x, -y))
        hole_contours = []
        while child >= 0:
            hole = contours[child]
            if cv2.contourArea(hole) > 18:
                # Roof interiors and small vehicle occlusions do not create
                # islands of lawn. Retain sizeable, visible open-ground holes.
                hx, hy, hw, hh = cv2.boundingRect(hole)
                interior = np.zeros((hh, hw), np.uint8)
                cv2.drawContours(interior, [hole], 0, 1, -1, offset=(-hx, -hy))
                visible_hole = interior.astype(bool) & (
                    roof_distance[hy : hy + hh, hx : hx + hw] > 0
                )
                grass_samples = planting[hy : hy + hh, hx : hx + hw] & visible_hole
                if visible_hole.sum() >= 16 and (
                    grass_samples.sum() >= 8 or visible_hole.sum() >= 120
                ):
                    cv2.drawContours(local, [hole], 0, 0, -1, offset=(-x, -y))
                    hole_contours.append(hole)
            child = hierarchy[0][child][0]
        pixels = local.astype(bool)
        if (
            not pixels.any()
            or cv2.distanceTransform(np.pad(local, 1), cv2.DIST_L2, 5).max() < 2.3
        ):
            continue
        if roof_distance[sl][pixels].min() > 5 and road_distance[sl][pixels].min() > 3:
            continue
        # Prefer a complete four-sided yard when its measured outline fills
        # the rectangle and the fitted corners don't swallow a patch of lawn.
        rectangle = cv2.boxPoints(cv2.minAreaRect(contour))
        rectangle_area = cv2.contourArea(rectangle)
        hull = cv2.convexHull(contour)

        # Recheck all proposed facets against measured vegetation, including
        # corners extending beyond the original contour's bounding box.
        if (
            area >= 0.77 * rectangle_area
            and rectangle_area < 2000
            and preserves_lawn(rectangle, contour, area, planting)
        ):
            shell = np.rint(rectangle)
        else:
            outline = (
                hull
                if cv2.contourArea(hull) < area * 1.07
                and preserves_lawn(hull, contour, area, planting)
                else contour
            )
            tolerance = max(2.8, min(5.5, np.sqrt(area) * 0.07))
            shell = cv2.approxPolyDP(outline, tolerance, True)
            if not preserves_lawn(shell, contour, area, planting):
                shell = cv2.approxPolyDP(contour, tolerance * 0.65, True)
        if len(shell) < 3:
            continue
        shell = np.clip(shell.reshape(-1, 2), 0, 999).astype(int)
        for vertex in shell:
            px, py = vertex
            if (
                0 < px < 999
                and 0 < py < 999
                and anchor_distance[py, px] <= 3.5
                and unsupported[py, px] < 4.5
                and not planting[py, px]
            ):
                ay, ax = anchors[:, py, px]
                if not planting[(py + ay) // 2, (px + ax) // 2]:
                    vertex[:] = ax, ay
        shape = make_valid(Polygon(ring(shell)))
        holes = []
        for hole in hole_contours:
            simple = cv2.approxPolyDP(hole, 2.1, True)
            if len(simple) >= 3:
                holes.append(make_valid(Polygon(ring(simple))))
        if holes:
            shape = shape.difference(union_all(holes))
        light = (red[sl][pixels] > 160).mean() > 0.6
        touches_border = x == 0 or y == 0 or x + w == 1000 or y + h == 1000
        material = "light-paving" if light and not touches_border else "hardstanding"
        # Simplification can pinch a narrow passage. Publish simple, valid
        # polygons, each with its own interior rings, on a half-metre lattice.
        for part in get_parts(set_precision(shape, 0.5)):
            if isinstance(part, Polygon) and part.area >= 32:
                yield [
                    material,
                    [list(r.coords)[:-1] for r in (part.exterior, *part.interiors)],
                ]


def main():
    prepare()
    prepare(infrared=True)
    prepare_survey()
    roofs, roof_index, slabs = building_footprints()
    mapping = mapped_ground(slabs)
    exclusions, exclusion_index = mapping[2:4]
    records = []
    for e, n in coverage():
        surroundings = context(e, n, roofs, roof_index, *mapping)
        if (surroundings[0] < 48).any():
            records.extend(yard_polygons(e, n, *surroundings))
    # Fine DOP20 review resolves the planted island around the small
    # structures in Bayums, whose northern edge is obscured by tree shadow.
    islands = union_all(
        [
            Polygon(site["outline"])
            for site in json.loads((ROOT / "data/yard-planting.json").read_text())
        ]
        + [
            Polygon(hole)
            for site in json.loads((ROOT / "data/forecourts.json").read_text())
            for hole in site["rings"][1:]
        ]
    )
    corrected = []
    for kind, rings in records:
        shape = Polygon(rings[0], rings[1:])
        conflicts = [
            exclusions[i] for i in exclusion_index.query(shape, predicate="intersects")
        ]
        if not conflicts and not shape.intersects(islands):
            corrected.append([kind, rings])
            continue
        shape = set_precision(shape.difference(union_all([islands, *conflicts])), 0.1)
        for part in get_parts(shape):
            if isinstance(part, Polygon) and part.area >= 32:
                corrected.append(
                    [
                        kind,
                        [list(r.coords)[:-1] for r in (part.exterior, *part.interiors)],
                    ]
                )
    data = json.dumps(corrected, separators=(",", ":")).encode()
    temporary = OUT.with_suffix(".tmp")
    temporary.write_bytes(gzip.compress(data, mtime=0))
    temporary.replace(OUT)
    print(f"{len(corrected)} polygons in {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
