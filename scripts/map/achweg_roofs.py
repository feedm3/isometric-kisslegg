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


def survey(cell="566_5292"):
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
        name = next(path for path in archive.namelist() if path.endswith(f"{cell}_1_BW.gml"))
        root = ET.fromstring(archive.read(name))
    return root


def surveyed_roofs(root):
    for building in root.iter():
        key = building.get(f"{GML}id", "")
        if key not in {f"DEBW_001000dhi{name}" for name in ("E1", "E2", "E3", "E5")}:
            continue
        name = key[-2:]
        for plate in building.iter():
            if not plate.tag.endswith("}RoofSurface"):
                continue
            for ring in plate.iter(f"{GML}posList"):
                raw = list(map(float, ring.text.split()))
                face = [
                    (e - 566000, n - 5293000, h - 640)
                    for e, n, h in zip(raw[::3], raw[1::3], raw[2::3])
                ][:-1]
                south_limit = {"E1": -56.0, "E2": -29, "E3": -42, "E5": -43}[name]
                if max(p[2] for p in face) <= 13:
                    continue
                if min(p[1] for p in face) < south_limit:
                    yield name, face
                elif name == "E3":
                    yield "E3n", face



def surroundings(root, west):
    # Source-identified roofs in the opposite courtyard and across Achweg.
    targets = {"DEBW_001000dhiHK": ("SW", -64), "DEBW_001000dhiEe": ("SE", -68),
               "DEBW_001000oQFnL": ("PV", -38)}
    for city in (root, west):
        for building in city.iter():
            key = building.get(f"{GML}id")
            if key not in targets:
                continue
            name, south = targets[key]
            for plate in building.iter():
                if not plate.tag.endswith("}RoofSurface"):
                    continue
                for ring in plate.iter(f"{GML}posList"):
                    raw = list(map(float, ring.text.split()))
                    face = [(e-566000, n-5293000, h-640)
                            for e,n,h in zip(raw[::3],raw[1::3],raw[2::3])][:-1]
                    extent = max(p[0] for p in face) - min(p[0] for p in face)
                    if name == "SW" and extent < 20:
                        # Keep the separate light round tower and its smaller roof planes.
                        continue
                    if min(p[1] for p in face) <= south:
                        yield name, face
                    else:
                        yield name + "n", face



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
    main_roofs = dict(surveyed_roofs(root))
    other_roofs = dict(surroundings(root, survey("565_5292")))
    roofs = main_roofs | other_roofs
    if set(main_roofs) != {"E1", "E2", "E3", "E3n", "E5"} or len(other_roofs) != 6:
        raise ValueError("Unexpected Achweg roof plates")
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

    for key in ["E2", "E3n", "E3", "PVn", "PV", "E5", "E1", "SWn", "SW", "SEn", "SE"]:
        roof = roofs[key]
        art.append(f'<g clip-path="url(#{key})">')
        y0, y1 = min(p[1] for p in roof), max(p[1] for p in roof)
        x0, x1 = min(p[0] for p in roof), max(p[0] for p in roof)
        tone = {
            "E1": "#8f7764", "E2": "#896953", "E3": "#685b59", "E3n": "#453f42",
            "E5": "#b87151", "SW": "#ba7e60", "SWn": "#95654e", "SE": "#ac634b",
            "SEn": "#925641", "PV": "#b67c5f", "PVn": "#9f6a54",
        }[key]
        alpha = ".73" if key in other_roofs else ".79" if key != "E5" else ".72"
        art.append(f'<polygon points="{points(map(project, roof))}" fill="{tone}" fill-opacity="{alpha}"/>')
        for course in range(math.ceil((y1-y0)/0.42)):
            y = y0 + course*0.42
            a, b = [project((x, y, elevation(roof, x, y))) for x in (x0-1, x1+1)]
            art.append(f'<polyline points="{points([a,b])}" fill="none" stroke="#573d33" stroke-width=".15" opacity=".37"/>')
            if key in {"E1", "E2", "E5", "SE", "SW"}:
                # Stagger the short tile joints; keep them below the course contrast.
                joints = []
                for col in range(math.ceil((x1-x0)/0.48)):
                    x = x0 + (col + 0.5 * (course % 2)) * 0.48
                    a, b = [project((x, v, elevation(roof, x, v))) for v in (y, y+0.38)]
                    joints.append(f"M{points([a])}L{points([b])}")
                art.append(f'<path d="{''.join(joints)}" fill="none" stroke="#674638" stroke-width=".12" opacity=".35"/>')
        if key == "E2":
            # Use the measured bank envelopes, including the breaks around the projections.
            for x, y, w, h, columns, rows in [
                (17.4, -29.0, 4.3, 4.6, 4, 5),
                (22.6, -30.7, 7.9, 4.6, 8, 5),
                (31.2, -28.1, 4.7, 4.3, 5, 5),
            ]:
                dx, dy = w / columns, h / rows
                for col in range(columns):
                    for row in range(rows):
                        art.append(panel(roof, x + dx * col, y + dy * row, dx - .045,
                                         dy - .045, "#49596a", "#9aa7ad", .10))
        if key == "E3":
            art.append(panel(roof, 42.6, -40.9, 2.8, 1.6, "#514849", "#806d63", .18))
            art.append(panel(roof, 37.25, -39.35, .63, .73, "#443a3a", "#a2897a", .12))
            art.append(panel(roof, 37.85, -39.18, .34, .55, "#b8a496", "#988879", .11))
        if key == "E3n":
            for x, y in [(34.7, -36.1), (38.0, -36.05), (41.9, -35.95)]:
                art.append(panel(roof, x, y, .69, .65, "#5e656f", "#867974", .14))
        if key == "E1":
            for x, y in [(22.0, -54.4), (25.0, -53.8)]:
                # The two small hoods are an illustration of the dark DOP20
                # projections. Only their plan positions come from the image.
                front = y - .52
                floor = elevation(roof, x, front)
                end = y + .69
                ridge = (x, front, floor + .91)
                tip = (x, end, elevation(roof, x, end) + .21)
                west = (x - .62, front, floor + .15)
                east = (x + .62, front, floor + .15)
                back_w = (x - .56, end, elevation(roof, x - .56, end))
                back_e = (x + .56, end, elevation(roof, x + .56, end))
                front_shape = (
                    (x - .57, front, floor), (x + .57, front, floor),
                    east, ridge, west,
                )
                for colour, shape in [
                    ("#604b42", (ridge, tip, back_e, east)),
                    ("#84695a", (west, back_w, tip, ridge)),
                    ("#be9a78", front_shape),
                    ("#423943", ((x-.17, front, floor+.12), (x+.17, front, floor+.12),
                                 (x+.17, front, floor+.43), (x-.17, front, floor+.43))),
                ]:
                    art.append(f'<polygon points="{points(map(project, shape))}" fill="{colour}"/>')
        if key == "PV":
            for col in range(10):
                for row in range(2):
                    art.append(panel(roof, 59.35 + .84*col, -38.55 + row, .80, .95,
                                     "#4f5c69", "#8d9ba4", .11))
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
        "point": [2204, 1559],
        "opaqueRoofWitness": projected([(22.5, -41, elevation(roofs["E5"], 22.5, -41))])[0],
        "windows": windows,
        "deck": deck,
        "deckOccluders": masks,
    }
    (ROOT / "src/data/achweg.json").write_text(json.dumps(record, indent=2) + "\n")
    print({key: record[key] for key in ('bounds', 'partyBounds', 'point')})


if __name__ == "__main__":
    main()
