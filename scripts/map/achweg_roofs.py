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
    # nDOM1 566-5292 shows the terrace in the eastern end of E5 and a
    # low extension east of E1. LoD2 bridges both height breaks with tiles.
    original = roofs.copy()
    roofs["E5"] = [original["E5"][0], original["E5"][1],
                   (27.7, -43.17, 11.28), (27.7, -38.39, 17.12)]
    roofs["E1"] = [*original["E1"][:3], (31.8, -56.04, 12.12), original["E1"][-1]]
    footprints = [project(p) for roof in original.values() for p in roof]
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

    def face(colour, shape, edge="none", width=.1):
        art.append(f'<polygon points="{points(map(project, shape))}" fill="{colour}" '
                   f'stroke="{edge}" stroke-width="{width}"/>')

    def seam(colour, width, *vertices):
        art.append(f'<polyline points="{points(map(project, vertices))}" fill="none" '
                   f'stroke="{colour}" stroke-width="{width}"/>')

    def window(a, b, low, high, opened=False, shutter=0):
        shape = [(*a, low), (*b, low), (*b, high), (*a, high)]
        seam("#a79784", .52, shape[0], shape[3], shape[2])
        face("#493f3b" if opened else "#50606a", shape, "#ede5d7", .29)
        if opened:
            open_windows.append(shape)
            seam("#f9f2df", .32, *shape, shape[0])
        else:
            mid = [(u+v)/2 for u, v in zip(a, b)]
            seam("#d3cabb", .13, (*mid, low), (*mid, high))
        if shutter:
            face("#d6cfc2", [(*a, high-shutter), (*b, high-shutter), shape[2], shape[3]])
        seam("#817569", .33, shape[0], shape[1])
        seam("#fff0d6", .2, (*a, low+.05), (*b, low+.05))

    open_windows = []
    # The upper terrace is level with the white house's eaves. Its rear
    # end is recessed along the ridge, above the lower connecting roofs.
    deck = [(27.7,-44.81,11.25), (30.78,-44.60,11.25),
            (30.41,-35.85,11.25), (27.7,-35.85,11.25)]

    def house():
        # Street gable and south wall. The two open windows face the court.
        face("#cec9ba", [(17.98,-33.63,4), (18.01,-43.2,4), roofs["E5"][1],
                         roofs["E5"][0], (17.98,-33.63,11.38)])
        for y in [-34.6, -36.8, -39.0, -41.2]:
            window((18,y), (18,y-1.09), 8.18, 9.79, shutter=.16)
        for y in [-36.7, -39.22]:
            window((18,y), (18,y-1), 11.79, 13.17, shutter=.18)
        for y in [-34.8, -40.05]:
            window((18,y), (18,y-1.75), 5.24, 6.78, shutter=.39)
        arch = [(18, -38.49+.78*math.cos(i*math.pi/12), 5.72+.78*math.sin(i*math.pi/12))
                for i in range(13)]
        face("#65564c", [(18,-37.71,4.14), *arch, (18,-39.27,4.14)], "#ada699", .3)
        face("#eee6d4", [(18,-43.2,4), (26.61,-43.17,4),
                         (26.61,-43.17,11.28), roofs["E5"][1]])
        seam("#a59682", .56, roofs["E5"][1], (26.61,-43.17,11.28))
        for x in [18.97, 22.09, 24.79]:
            window((x,-43.2), (x+1.18,-43.2), 8.2, 9.74, opened=x>21,
                   shutter=.94 if x<20 else 0)
            window((x,-43.2), (x+1.18,-43.2), 5.32, 6.79, shutter=.42)
        face("#bdb7a9", [(26.61,-43.17,4), (26.62,-44.92,4),
                         (26.62,-44.92,11.25), (26.61,-43.17,11.25)])
        face("#e1dac9", [(26.62,-44.92,4), (30.8,-44.61,4),
                         (30.8,-44.61,11.25), (26.62,-44.92,11.25)])
        window((26.98,-44.89), (28.2,-44.8), 8.22, 9.76)
        seam("#8a8173", .26, (26.71,-44.92,4), (26.71,-44.92,11.25))
        # Cap the LoD2 overhang behind the terrace with the shaded return.
        face("#d5ccba", [roofs["E5"][-1], original["E5"][-1],
                         original["E3"][0], deck[2], deck[3]])
        seam("#a09585", .4, roofs["E5"][-1], original["E5"][-1], original["E3"][0])
        face("#635854", [original["E5"][-1], original["E3"][0],
                         original["E3"][1], original["E5"][-2]])
        face("#756663", [original["E3"][0], original["E3"][1],
                         (30.78,-44.60,9.48), deck[2]])
        face("#d2c8b7", [deck[3], deck[2], (30.41,-35.85,13.43), (27.7,-35.85,13.43)])
        window((28.56,-35.85), (30.01,-35.85), 11.34, 13.27)
        face("#b2a292", [deck[1], deck[2], (30.78,-44.60,9.48)])
        face("#998876", [(26.62,-44.92,11.25), deck[1], deck[2], deck[3],
                         (27.7,-43.17,11.25), (26.61,-43.17,11.25)])
        for i in range(1, 21):
            y = -44.67 + .42*i
            seam("#73685b", .095, (27.7,y,11.25), (30.78-.04*(y+44.6),y,11.25))
        seam("#655c55", .36, (26.62,-44.92,11.25), deck[1], deck[2])
        # Return the front guard to the wall across the narrow west lip.
        for j in range(5):
            x = 26.62 + j*.27
            y = -44.92 + j*.0275
            seam("#4d4944", .09, (x,y,11.25), (x,y,12.25))
        seam("#4d4944", .2, (26.62,-43.17,12.25), (26.62,-44.92,12.25), (27.7,-44.81,12.25))
        seam("#4d4944", .11, (26.62,-43.17,11.25), (26.62,-43.17,12.25))

    def foreground():
        # Split the red house and the two flat roofs. Cover the old hip
        # and its wall before painting the shorter tiled slope on top.
        face("#bcb3a3", [(30.7,-44.62,9.5), (35.2,-42.87,9.47),
                         (35.6,-46.54,12.29), (36.6,-54.93,12.29),
                         (36.6,-54.93,4.3), (30.25,-56.39,4.3), (30.25,-56.39,12.06)])
        face("#b9b4a7", [(30.7,-42.88,9.58), (35.17,-42.88,9.58),
                         (36.6,-52.7,9.24), (31.2,-52.7,9.24)])
        face("#bbb9ad", [(31.2,-52.7,9.24), (36.6,-52.7,9.24),
                         (36.6,-54.93,7.27), (31.3,-56.14,7.27)])
        seam("#716c64", .34, (31.2,-52.7,9.24), (36.6,-52.7,9.24))
        for x in [32.15,34.34]:
            y = -56.04+(x-31.8)*.23
            face("#857e73", [(x,y,4.38),(x+1.98,y+.46,4.38),
                             (x+1.98,y+.46,6.91),(x,y,6.91)], "#d6cbbb", .3)
            for i in range(1,7):
                z = 4.38+i*.36
                seam("#aa9e90", .13, (x,y,z), (x+1.98,y+.46,z))
        face("#8b4843", [(18.88,-49.03,4.3), (20.21,-57.95,4.3),
                         (20.21,-57.95,12.29), (19.55,-53.49,15.95), (18.88,-49.03,12.29)])
        seam("#643d38", .43, (18.88,-49.03,12.29), (19.55,-53.49,15.95), (20.21,-57.95,12.29))
        for i, count in enumerate([3, 2, 1]):
            for j in range(count):
                y = -53.48 - (j-(count-1)/2)*2.65
                x = 19.55 - (y+53.48)*.149
                window((x-.09,y+.6), (x+.09,y-.6), 5.5+i*3.1, 6.86+i*3.1, shutter=.46)
        face("#bf6962", [(20.21,-57.95,4.3), (31.8,-56.04,4.3),
                         (31.8,-56.04,12.12), (20.21,-57.95,12.29)])
        for i in range(4):
            x = 21.3 + i*2.7
            y = -57.95 + (x-20.21)*.165
            window((x,y), (x+1.24,y+.2), 9.15,10.64, shutter=.27 if i%2 else 0)
            if i == 1:
                face("#665954", [(x,y,4.42),(x+1.2,y+.2,4.42),
                                 (x+1.2,y+.2,6.85),(x,y,6.85)], "#e0d1bb", .23)
            else:
                window((x,y), (x+1.24,y+.2), 5.42,6.92, shutter=.57)
        seam("#75473f", .56, (20.21,-57.95,12.29), (31.8,-56.04,12.12))

    for key in ["E2", "E3n", "E3", "PVn", "PV", "E5", "E1", "SWn", "SW", "SEn", "SE"]:
        if key == "E5":
            house()
        if key == "E1":
            foreground()
        roof = roofs[key]
        art.append(f'<g clip-path="url(#{key})">')
        y0, y1 = min(p[1] for p in roof), max(p[1] for p in roof)
        x0, x1 = min(p[0] for p in roof), max(p[0] for p in roof)
        tone = {
            "E1": "#8f7764", "E2": "#896953", "E3": "#685b59", "E3n": "#453f42",
            "E5": "#b87151", "SW": "#ba7e60", "SWn": "#95654e", "SE": "#ac634b",
            "SEn": "#925641", "PV": "#b67c5f", "PVn": "#9f6a54",
        }[key]
        alpha = "1" if key in {"E1", "E5"} else ".73" if key in other_roofs else ".79"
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
            for x, y in [(22.05, -54.7), (25.95, -54.1)]:
                # Broad shed dormers on the south slope.
                floor = elevation(roof, x, y)
                front = [(x-1.23, y, floor), (x+1.23, y, floor),
                         (x+1.23, y, floor+1.27), (x-1.23, y, floor+1.27)]
                back = [(u, y+1.65, elevation(roof, u, y+1.65)+.08) for u in (x-1.23, x+1.23)]
                face("#a55248", front)
                face("#7d443f", [front[0], front[3], back[0]])
                face("#685854", [front[3], front[2], back[1], back[0]])
                window((x-1, y), (x+1, y), floor+.18, floor+1.06)
            for i in range(3):
                for j in range(4):
                    art.append(panel(roof, 28.1+i*.82, -55.55+j*.85, .79, .82,
                                     "#495662", "#9d9a8f", .08))
        if key == "PV":
            for col in range(10):
                for row in range(2):
                    art.append(panel(roof, 59.35 + .84*col, -38.55 + row, .80, .95,
                                     "#4f5c69", "#8d9ba4", .11))
        if key == "E5":
            # Brick stack, with two visible faces and a cap.
            corners = [(22.35,-39.8), (23.01,-39.8), (23.01,-39.08), (22.35,-39.08)]
            stack_cap = [(*p,17.74) for p in corners]
            for i, shade in [(3,"#815244"),(0,"#b47a5f")]:
                j = (i+1)%4
                face(shade, [stack_cap[i], stack_cap[j], (*corners[j],elevation(roof,*corners[j])),
                             (*corners[i],elevation(roof,*corners[i]))])
            face("#544442", stack_cap, "#9d8a76", .22)
            art.append(panel(roof, 23.2,-42.0,.76,.83,"#907a6b","#e2b59b",.25))
        art.append("</g>")
        if key in {"E1","E5"}:
            seam("#665649", .34, *roof[1:3] if key=="E5" else roof[1:4])
    art.append("</svg>")
    output = ROOT / "public/map/achweg"
    output.mkdir(exist_ok=True)
    (output / "roofs.svg").write_text("\n".join(art) + "\n")

    def projected(shape):
        return [[round(value, 3) for value in project(p)] for p in shape]

    record = {
        "bounds": [left, top, right, bottom],
        "partyBounds": [2192, 1540, 2228, 1583],
        "point": [2210, 1562],
        "opaqueRoofWitness": projected([(25.4, -40, elevation(roofs["E5"], 25.4, -40))])[0],
        "windows": [projected(shape) for shape in open_windows],
        "deck": projected(deck),
        "slope": projected(roofs["E5"]),
    }
    rows = []
    for key, value in record.items():
        data = json.dumps(value)
        if isinstance(value[0], list) and len(f'  "{key}": {data},') > 100:
            data = "[\n    " + ",\n    ".join(map(json.dumps, value)) + "\n  ]"
        rows.append(f'  "{key}": {data}')
    (ROOT / "src/data/achweg.json").write_text("{\n" + ",\n".join(rows) + "\n}\n")
    print({key: record[key] for key in ('bounds', 'partyBounds', 'point')})


if __name__ == "__main__":
    main()
