"""Paint roof details over the LoD2 houses at the north side of the Achweg junction."""

import hashlib
import json
import math
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / ".cache/sources/buildings.zip"
URL = "https://opengeodata.lgl-bw.de/data/lod2/LoD2_32_565_5292_2_bw.zip"
SHA256 = "d31619f7aa851ec67a104ec54086fc8e74b63490e7acac75413a271b917db5b2"
GML = "{http://www.opengis.net/gml}"
A, B = math.cos(math.radians(25)), math.sin(math.radians(25))
C, D = math.sin(math.radians(38)), math.cos(math.radians(38))


def project(point):
    x, y, z = point
    return 2048 + 3.8 * (A * x - B * y), 1536 - 3.8 * (C * (B * x + A * y) + D * z)


def survey():
    if not ARCHIVE.exists():
        ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(URL, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise ValueError("Unexpected LoD2 survey")
        ARCHIVE.write_bytes(data)
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected LoD2 survey")
    with zipfile.ZipFile(ARCHIVE) as archive:
        name = next(path for path in archive.namelist() if path.endswith("566_5292_1_BW.gml"))
        root = ET.fromstring(archive.read(name))
    return root


def surveyed_roofs(root):
    for building in root.iter():
        key = building.get(f"{GML}id", "")
        if key not in {"DEBW_001000dhiE2", "DEBW_001000dhiE3", "DEBW_001000dhiE5"}:
            continue
        for plate in building.iter():
            if not plate.tag.endswith("}RoofSurface"):
                continue
            for ring in plate.iter(f"{GML}posList"):
                raw = list(map(float, ring.text.split()))
                points = [
                    (e - 566000, n - 5293000, h - 640)
                    for e, n, h in zip(raw[::3], raw[1::3], raw[2::3])
                ][:-1]
                # The southern planes are visible in the atlas camera.
                if min(p[1] for p in points) < {"E2": -29, "E3": -42, "E5": -43}[key[-2:]]:
                    if max(p[2] for p in points) > 13:
                        yield key[-2:], points


def elevation(poly, x, y):
    for p, q, r in combinations(poly, 3):
        ux, uy, uz = [j - i for i, j in zip(p, q)]
        vx, vy, vz = [j - i for i, j in zip(p, r)]
        dz = ux * vy - uy * vx
        if abs(dz) > 1e-8:
            return p[2] - ((uy * vz - uz * vy) * (x - p[0]) + (uz * vx - ux * vz) * (y - p[1])) / dz
    raise ValueError("Degenerate survey roof")



def points(seq):
    return " ".join(f"{x:.3f},{y:.3f}" for x, y in seq)


def main():
    root = survey()
    roofs = dict(surveyed_roofs(root))
    if set(roofs) != {"E2", "E3", "E5"}:
        raise ValueError("Expected three south-facing survey planes")
    footprints = [project(p) for roof in roofs.values() for p in roof]
    left = math.floor(min(p[0] for p in footprints)) - 1
    right = math.ceil(max(p[0] for p in footprints)) + 1
    top = math.floor(min(p[1] for p in footprints)) - 1
    bottom = math.ceil(max(p[1] for p in footprints)) + 1
    art = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{right-left}" height="{bottom-top}" viewBox="{left} {top} {right-left} {bottom-top}">',
        "<defs>",
    ]
    for key, roof in roofs.items():
        art.append(f'<clipPath id="{key}"><polygon points="{points(map(project, roof))}"/></clipPath>')
    art.append("</defs>")

    def polygon(roof, corners, style):
        return f'<polygon points="{points(project((x, y, elevation(roof, x, y))) for x, y in corners)}" {style}/>'

    def panel(roof, x, y, w, h, fill, rim, stroke):
        return polygon(roof, [(x, y), (x+w, y), (x+w, y+h), (x, y+h)],
                       f'fill="{fill}" stroke="{rim}" stroke-width="{stroke}"')

    for key, roof in roofs.items():
        art.append(f'<g clip-path="url(#{key})">')
        y0, y1 = min(p[1] for p in roof), max(p[1] for p in roof)
        x0, x1 = min(p[0] for p in roof), max(p[0] for p in roof)
        if key == "E5":
            art.append(f'<polygon points="{points(map(project, roof))}" fill="#b87151" fill-opacity=".72"/>')
        for course in range(math.ceil((y1-y0)/0.42)):
            y = y0 + course*0.42
            a, b = [project((x, y, elevation(roof, x, y))) for x in (x0-1, x1+1)]
            art.append(f'<polyline points="{points([a,b])}" fill="none" stroke="#573d33" stroke-width=".15" opacity=".37"/>')
            if key == "E5":
                # Stagger the short tile joints; keep them below the course contrast.
                joints = []
                for col in range(math.ceil((x1-x0)/0.48)):
                    x = x0 + (col + 0.5 * (course % 2)) * 0.48
                    a, b = [project((x, v, elevation(roof, x, v))) for v in (y, y+0.38)]
                    joints.append(f"M{points([a])}L{points([b])}")
                art.append(f'<path d="{''.join(joints)}" fill="none" stroke="#674638" stroke-width=".12" opacity=".35"/>')
        if key == "E2":
            # DOP20 shows three banks, with breaks for the roof projections.
            for x, y, columns, rows in [(18.2,-28.3,3,4),(22.5,-29.9,6,3),(30.0,-27.9,4,4)]:
                for col in range(columns):
                    for row in range(rows):
                        art.append(panel(roof, x+.85*col, y+.9*row, .81, .86,
                                         "#536575", "#99a6aa", .12))
        if key == "E3":
            for x, y in [(33.0,-40.2),(39.0,-40.1),(43.0,-40.0)]:
                art.append(panel(roof, x, y, .72, .87, "#566377", "#a79d91", .19))
        if key == "E5":
            art.append(panel(roof, 22.35,-39.8,.66,.72,"#774537","#c89173",.27))
            art.append(panel(roof, 23.2,-42.0,.76,.83,"#907a6b","#e2b59b",.25))
        art.append("</g>")
    art.append("</svg>")
    output = ROOT / "public/map/achweg"
    output.mkdir(exist_ok=True)
    (output / "roofs.svg").write_text("\n".join(art) + "\n")
    def projected(shape):
        return [[round(value, 3) for value in project(p)] for p in shape]

    def facade(a, b, low, high):
        return projected([(*a, low), (*b, low), (*b, high), (*a, high)])

    # Fit the glazes over the atlas's existing southwest-façade openings.
    # Omit the lower south apertures the foreground gable hides.
    windows = [
        facade((x, -43.23), (x + 1.62, -43.23), 8.08, 9.46)
        for x in [18.59, 21.48, 24.33]
    ] + [
        facade((18.59, -43.23), (20.21, -43.23), 5.42, 6.78),
    ] + [
        facade((17.95, y), (17.95, y - 1.57), z, z + 1.35)
        for z in [8.04, 5.34]
        for y in [-35.26, -40.05]
    ]
    deck_world = [(30.96, -46.6), (35.07, -46.06), (34.96, -43.4), (30.98, -43.55)]
    deck = projected([(*xy, 9.59) for xy in deck_world])

    # The foreground pitched roof hides part of the flat roof. Keep that
    # silhouette in front of the guests rather than putting the party over it.
    masks = []
    for building in root.iter():
        if building.get(f"{GML}id") not in {"DEBW_001000dhiE1", "DEBW_001000dhiE5"}:
            continue
        for plate in building.iter():
            if not plate.tag.endswith(("}RoofSurface", "}WallSurface")):
                continue
            for ring in plate.iter(f"{GML}posList"):
                raw = list(map(float, ring.text.split()))
                face = [
                    (e - 566000, n - 5293000, h - 640)
                    for e, n, h in zip(raw[::3], raw[1::3], raw[2::3])
                ][:-1]
                crop = []
                for a, b in zip(face, face[1:] + face[:1]):
                    if a[2] > 9.68:
                        crop.append(a)
                    if (a[2] > 9.68) != (b[2] > 9.68):
                        k = (9.68 - a[2]) / (b[2] - a[2])
                        crop.append(tuple(i + k * (j - i) for i, j in zip(a, b)))
                if len(crop) < 3:
                    continue
                shape = projected(crop)
                if (max(p[0] for p in shape) >= 2222 and min(p[0] for p in shape) <= 2245
                        and max(p[1] for p in shape) >= 1556 and min(p[1] for p in shape) <= 1577):
                    masks.append(shape)

    points2d = [p for shape in windows + [deck] for p in shape]
    party_bounds = [
        math.floor(min(p[0] for p in points2d)) - 2,
        math.floor(min(p[1] for p in points2d)) - 10,
        math.ceil(max(p[0] for p in points2d)) + 2,
        math.ceil(max(p[1] for p in points2d)) + 2,
    ]
    record = {
        "bounds": [left, top, right, bottom],
        "partyBounds": party_bounds,
        "point": [2206, 1563],
        "windows": windows,
        "deck": deck,
        "deckOccluders": masks,
    }
    (ROOT / "src/data/achweg.json").write_text(json.dumps(record, indent=2) + "\n")
    print({key: record[key] for key in ('bounds', 'partyBounds', 'point')})


if __name__ == "__main__":
    main()
