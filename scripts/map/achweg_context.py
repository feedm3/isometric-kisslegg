"""Small, surveyed Achweg setting. DOP20 guides materials; DGM1 sets the ground."""

import gzip
import hashlib
import json
import math
import urllib.request
import zipfile

from shapely import Point, Polygon, get_parts, union_all
from shapely.affinity import scale

from achweg_roofs import GML, ROOT, points, project, survey

ARCHIVE = ROOT / ".cache/sources/terrain.zip"
URL = "https://opengeodata.lgl-bw.de/data/dgm/dgm1_32_565_5292_2_bw.zip"
SHA256 = "ce9e021e2ddba09b46a1c42489d067adeb01308ae19c8fdbc6fad2e6f19536f4"

# Follow material boundaries in the wider true ortho reference, in local
# ETRS89/UTM metres. Do not redraw road geometry or infer private access.
SURFACES = (
    ("west forecourt", "#cec4ae", .44, [
        (-33,-49), (-25,-45), (-21,-40), (-11,-38), (-7,-35),
        (1,-28), (4,-30), (5,-37), (5.5,-50), (1,-51.5), (-13,-51), (-24,-53),
    ]),
    ("shared court and drive", "#cfc3ae", .57, [
        (15.8,-30.1), (23.3,-30.8), (34,-30.6), (38.2,-28.5),
        (39.5,-23.9), (47.5,-22.3), (51.7,-23.7), (54.4,-29.4),
        (55.9,-34.2), (60.8,-36.7), (62.0,-40.0), (59.6,-44.3),
        (56.1,-43.1), (53.5,-39.8), (49.1,-38.7), (47.2,-34),
        (38.7,-32.8), (31.7,-33.1), (23.2,-33.0), (16.3,-33.8),
    ]),
    ("approach paving", "#c1b6a4", .34, [
        (18,-53), (23,-56), (29,-57), (33,-56), (43,-52), (46,-52),
        (42,-56), (32,-60), (24,-62), (19,-60),
    ]),
    ("north lawn", "#86955f", .27, [
        (28,1), (32,7), (47,8), (54,4), (54,-4), (49,-10),
        (39,-10), (34,-7), (28,-5),
    ]),
    ("southwest court", "#d0c4ae", .31, [
        (-13,-68), (0,-68), (6,-69), (9,-74), (8,-83),
        (-3,-84), (-12,-81), (-14,-74),
    ]),
)

# The hedge is kept on the verge behind the forecourt, including its
# observed opening. These are dark planted edges on the ground, not walls.
HEDGES = [
    [(3.1,-21.5),(5.5,-21.9),(5.6,-30.1),(5.9,-36.8),(3.8,-37.4),(3.1,-31.0)],
    [(-8.5,-43.1),(-1.6,-43.4),(2.8,-42.9),(3.0,-44.3),(-1.4,-45.0),(-8.0,-44.8)],
    [(18,-11), (27,-12), (39,-14), (48,-17.5), (49,-20), (37,-16.5), (25,-15), (16,-13)],
]


def height_grid():
    if not ARCHIVE.exists():
        ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL, timeout=90) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError("Unexpected DGM1 survey")
        ARCHIVE.write_bytes(data)
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected DGM1 survey")
    grid = {}
    with zipfile.ZipFile(ARCHIVE) as archive:
        for name in archive.namelist():
            if not name.endswith(".xyz"):
                continue
            with archive.open(name) as text:
                for row in text:
                    east, north, z = map(float, row.split())
                    x, y = math.floor(east - 566000), math.floor(north - 5293000)
                    if -72 <= x <= 88 and -112 <= y <= 39:
                        grid[x, y] = z - 640
    return grid


def terrain(grid, x, y):
    i, j = math.floor(x - .5), math.floor(y - .5)
    u, v = x - i - .5, y - j - .5
    return ((1 - v) * ((1 - u) * grid[i, j] + u * grid[i + 1, j])
            + v * ((1 - u) * grid[i, j + 1] + u * grid[i + 1, j + 1]))


def shape(grid, ring):
    projected = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        n = max(1, math.ceil(math.dist(a, b) / 3))
        for t in range(n):
            x, y = (u + (v-u)*t/n for u, v in zip(a, b))
            projected.append(project((x, y, terrain(grid, x, y))))
    return projected


def silhouettes(root, bounds):
    l, t, r, b = bounds
    for building in root.iter():
        if not building.tag.endswith(("}Building", "}BuildingPart")):
            continue
        for pos in building.iter(GML + "posList"):
            values = list(map(float, pos.text.split()))
            if len(values) < 12:
                continue
            triples = list(zip(values[::3], values[1::3], values[2::3]))
            if max(p[0] for p in triples) < 565942 or min(p[0] for p in triples) > 566087:
                continue
            if max(p[1] for p in triples) < 5292890 or min(p[1] for p in triples) > 5293040:
                continue
            projected = [project((x-566000, y-5293000, z-640)) for x, y, z in triples]
            if (max(p[0] for p in projected) >= l and min(p[0] for p in projected) <= r
                    and max(p[1] for p in projected) >= t and min(p[1] for p in projected) <= b):
                yield Polygon(projected).buffer(0)


def carriageways(grid):
    # Existing OSM carriageways and their near kerbs keep their full render.
    # Widths include a small margin so a surface change cannot interrupt the lines.
    ways = json.loads((ROOT / "data/osm/centre.json").read_text())
    for tags, nodes, _ in ways:
        name = tags.get("name")
        if name not in {"Fürst-Maximilian-Straße", "Achweg"}:
            continue
        half = 4.6 if name == "Fürst-Maximilian-Straße" else 3.2
        for a, b in zip(nodes, nodes[1:]):
            if (max(a[0], b[0]) < -4 or min(a[0], b[0]) > 73
                    or max(a[1], b[1]) < -108 or min(a[1], b[1]) > 32):
                continue
            # Interpolate then crop to the small terrain grid before projecting.
            length = math.dist(a, b)
            nx, ny = (b[1] - a[1]) / length * half, (a[0] - b[0]) / length * half
            steps = max(1, math.ceil(length/2))
            for i in range(steps):
                p, q = [[x+(y-x)*j/steps for x,y in zip(a,b)] for j in (i, i+1)]
                if not all(-61 < x < 78 and -105 < y < 33 for x,y in (p,q)):
                    continue
                quad = [(p[0]+nx,p[1]+ny), (q[0]+nx,q[1]+ny),
                        (q[0]-nx,q[1]-ny), (p[0]-nx,p[1]-ny)]
                yield Polygon(shape(grid, quad)).buffer(0)


def crowns(grid):
    # Existing surveyed tree models remain untouched. Remove the patch under
    # their projected envelopes rather than drawing new foliage over them.
    with gzip.open(ROOT / "data/tree-inventory.json.gz") as source:
        trees = json.load(source)["tiles"]
    for key in ("565-5292", "565-5293", "566-5292", "566-5293"):
        for _, x, y, height, ew, ns, *_ in trees.get(key, []):
            if not (-66 <= x < 82 and -104 <= y < 33):
                continue
            z = terrain(grid, x, y)
            cx, cy = project((x, y, z + height * .64))
            rx = max(2, 1.94 * max(ew, ns))
            ry = max(1, .6 * rx + height * .6)
            yield scale(Point(cx, cy).buffer(1, quad_segs=24), rx, ry)


def main():
    grid = height_grid()
    areas = [
        (colour, opacity, shape(grid, ring)) for _, colour, opacity, ring in SURFACES
    ] + [("#62704c", .41, shape(grid, ring)) for ring in HEDGES]
    vertices = [p for _, _, polygon in areas for p in polygon]
    bounds = [
        math.floor(min(p[0] for p in vertices))-2, math.floor(min(p[1] for p in vertices))-2,
        math.ceil(max(p[0] for p in vertices))+2, math.ceil(max(p[1] for p in vertices))+2,
    ]
    l, t, r, b = bounds
    width, height = r-l, b-t
    # Clip once in the generator. A live SVG mask otherwise needs a surface
    # the size of the whole junction on every zoom, including empty pixels.
    cover = union_all([
        *(face for e in (565, 566) for n in (5292, 5293)
          for face in silhouettes(survey(f"{e}_{n}"), bounds)),
        *crowns(grid),
        *carriageways(grid),
    ], grid_size=0.001)
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="{l} {t} {width} {height}">',
    ]
    for colour, opacity, polygon in areas:
        visible = Polygon(polygon).buffer(0).difference(cover, grid_size=0.001)
        path = "".join(
            f"M{points(ring.coords)}Z"
            for part in get_parts(visible) if part.area > 0
            for ring in [part.exterior, *part.interiors]
        )
        if path:
            svg.append(f'<path d="{path}" fill-rule="evenodd" fill="{colour}" opacity="{opacity}"/>')
    svg.append("</svg>")
    output = ROOT / "public/map/achweg"
    output.mkdir(exist_ok=True)
    (output / "setting.svg").write_text("\n".join(svg) + "\n")
    (ROOT / "src/data/achweg-setting.json").write_text(
        f'{{\n  "bounds": {json.dumps(bounds)}\n}}\n'
    )
    print("Achweg setting", bounds)


if __name__ == "__main__":
    main()
