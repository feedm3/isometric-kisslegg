"""Fit illustrated doors and window bays to surveyed walls. See docs/facades.md."""

import math

import numpy as np
from numba import njit

# LGL ALKIS AX_Gebaeude, attribute GFK. Keep non-residential public and
# commercial buildings on their existing styles.
HOMES = {
    "31001_1010",
    "31001_1020",
    "31001_1022",
    "31001_1121",
    "31001_1122",
    "31001_1123",
    "31001_1131",
    "31001_1222",
    "31001_1312",
}
FARM = {"31001_2721", "31001_2724", "31001_2726", "31001_2729"}
SHEDS = {"31001_1313", "31001_2723"}
GARAGE = "31001_2463"
STORAGE = {"51003_1201", "51003_1205"}
CANOPY = "51009_1610"
TRANSFORMER = "31001_2523"
HALLS = {"31001_2111", "31001_2112", "31001_2120", "31001_2140"}

PLASTER = (
    (246, 238, 216),
    (236, 218, 183),
    (243, 224, 206),
    (225, 224, 208),
    (245, 233, 201),
    (229, 217, 202),
    (223, 225, 211),
    (240, 218, 195),
)
TIMBER = ((181, 142, 103), (190, 155, 117), (164, 129, 99), (175, 143, 111))
CLADDING = ((202, 205, 199), (214, 214, 201), (192, 199, 197))


class SurveyFaces(list):
    """Keep the original LoD2 face list plus the use needed by the painter."""

    def __init__(self, faces, function):
        super().__init__(faces)
        self.function = function


def edge_key(a, b):
    return tuple(sorted((a.tobytes(), b.tobytes())))


class Layout:
    def __init__(self, seed, faces, base, top, role):
        from raster import A, B

        palette = {8: TIMBER, 14: CLADDING}.get(role, PLASTER)
        self.colour = np.array(palette[seed % len(palette)])
        shutters = role == 6 and top - base <= 10 and seed % 3 == 0
        boxes = role == 6 and top - base <= 10 and seed % 5 in (1, 2)
        self.sides = {}
        self.entrance = None
        # Choose one broad, visible face. Project the top edge onto screen x
        # to favour the short end on garages and a wider elevation on barns.
        best = 0.0
        eaves = set()
        ends = []
        for kind, rings in faces:
            if kind != 1 or len(rings) != 1:
                continue
            p = rings[0]
            if len(p) < 4:
                if len(p) == 3 and role in (6, 8):
                    ends.append(p)
                continue
            floor = p[p[:, 2] < base + 0.12]
            if len(floor) != 2:
                continue
            upper = p[p[:, 2] >= base + 0.12]
            height = min(upper[:, 2]) - base
            width = round(math.hypot(*(floor[1, :2] - floor[0, :2])), 2)
            if width < 2.2 or height < 2.15:
                continue
            # The floor must span the full wall. Higher vertices may describe a
            # gable or a split edge at a roof junction. Stop below the lowest.
            if math.hypot(*np.ptp(p[:, :2], axis=0)) > width + 0.06:
                continue
            # Adjacent surfaces can share their first vertex. Triangulation
            # stacks the rings into a new array, preserving the vertex order.
            key = p.tobytes()
            if role == 6:
                levels = math.floor((height + 0.42) / 3)
                if not levels:
                    continue
            elif role == 14:
                levels = math.floor(height * 2)
            else:
                limit = 2.5 if role == 10 or faces.function in SHEDS else 4.0
                levels = math.floor(min(limit, height - 0.15) * 2)
                if role == 8 and levels >= 7 and height > levels / 2 + 1.05:
                    levels += 16  # A full ventilation band fits below the eaves.
            self.sides[key] = (role + 16 * (levels + 32 * shutters + 64 * boxes), width)
            if len(upper) == 2 and role in (6, 8) and 4 <= width <= 28:
                a, b = upper
                if (
                    abs(a[2] - b[2]) <= 0.05
                    and abs(math.hypot(*(a[:2] - b[:2])) - width) < 0.02
                ):
                    eaves.add(edge_key(a, b))
            if width < (4.8 if role in (6, 14) else 3.1):
                continue
            # The signed projected area also handles cyclically rotated rings.
            q = p[:, 0] * A - p[:, 1] * B
            apparent = sum(
                q[i] * (p[(i + 1) % len(p), 2] - p[i - 1, 2]) for i in range(len(p))
            )
            score = apparent / (2 * height)
            if role == 10:
                score /= max(1.0, width - 3.0)
            if score > best:
                best = score
                self.entrance = key
        # LoD2 often splits a plain gable from its wall. Match the entire
        # shared edge in 3D so short returns and roof intersections stay bare.
        for p in ends:
            a, b, peak = p[p[:, 2].argsort()]
            if edge_key(a, b) not in eaves:
                continue
            rise = peak[2] - (a[2] + b[2]) / 2
            if (
                not 1.8 <= rise < 8
                or math.hypot(*(peak[:2] - (a[:2] + b[:2]) / 2)) > 0.15
            ):
                continue
            width = round(math.hypot(*(a[:2] - b[:2])), 2)
            self.sides[p.tobytes()] = (
                round(rise * 20) * 16 + (4 if role == 8 else 3),
                width,
            )

    def style(self, points):
        key = points.tobytes()
        code, width = self.sides.get(key, (5, 0.0))
        return code + int(key == self.entrance), width, self.colour


class Utility:
    """Neutral banded tanks and recessed bays under roofed structures."""

    def __init__(self, role):
        self.role = role
        self.colour = np.array((200, 201, 188) if role == 12 else (209, 195, 168))

    def style(self, points):
        if self.role == 13:
            width = round(math.hypot(*np.ptp(points[:, :2], axis=0)), 2)
            if width >= 0.3:
                return 13, width, self.colour
            return 5, 0.0, self.colour
        return self.role, 0.0, self.colour


def layout(seed, faces, base, top):
    function = getattr(faces, "function", None)
    if function in HOMES:
        role = 6
    elif function in FARM or function in SHEDS:
        role = 8
    elif function == GARAGE:
        role = 10
    elif function in HALLS:
        role = 14
    elif function in STORAGE:
        return Utility(12)
    elif function == CANOPY:
        return Utility(13)
    elif function == TRANSFORMER:
        return Utility(5)
    else:
        return None
    return Layout(seed, faces, base, top, role)


@njit(cache=True)
def grey(amount):
    return amount, amount, amount


def roof(points, normal, metal):
    """Fit whole tile courses between the eave and ridge of a surveyed plane."""
    low = points[:, 2].min()
    rise = round(float(points[:, 2].max() - low), 2)
    slope = math.hypot(*normal[:2])
    if rise < 0.4 or slope < 0.09:
        # Membrane seams run across the longest dimension of a nearly flat roof.
        from raster import face_coordinate

        return 18, 0.0, round(float(np.ptp(face_coordinate(points, 18))), 2)
    rows = max(1, round(rise / (slope * 0.58)))
    return 16 * rows + int(metal), low, rise


@njit(cache=True)
def roof_tone(role, rows, u, z, span):
    if role == 2:
        edge = min(u, span - u)
        if edge < 0.16:
            return 1.09
        if edge < 0.31:
            return 0.77
        seam = u % 1.54
        return 0.91 if seam < 0.09 else (1.035 if seam < 0.18 else 1.0)
    row = z * rows / span
    if row < 0.23:
        return 0.66
    if row > rows - 0.27:
        return 1.13
    if role == 1:
        seam = u % 0.84
        return 0.88 if seam < 0.085 else (1.06 if seam < 0.17 else 1.0)
    if row % 1.0 < 0.16:
        return 0.925
    joint = (u + math.floor(row) * 0.32) % 0.64
    return 0.95 if joint < 0.095 else (1.035 if joint < 0.22 else 1.0)


@njit(cache=True)
def house(n, entrance, u, z, width):
    boxes = n >= 64
    shutters = n % 64 >= 32
    levels = n % 32
    # Integral bays leave a reveal at both ends, even on a narrow return.
    count = max(1, math.floor(width / 3.25 + 0.5))
    pitch = width / count
    bay = math.floor(u / pitch)
    x = u - pitch * (bay + 0.5)
    side = abs(x)
    if entrance and bay == count // 2 and z < 2.51:
        if side < 0.78:
            if side > 0.63 or z > 2.28:
                return grey(0.78)
            if z < 0.13 or side > 0.55:
                return grey(0.44)
            if side < 0.44 and 1.28 < z < 2.02:
                return (0.28, 0.43, 0.52) if z < 1.83 else (0.42, 0.56, 0.65)
            if 0.24 < x < 0.5 and 1.01 < z < 1.12:
                return 1.04, 0.87, 0.48
            if side < 0.42 and 0.28 < z < 0.96:
                return 0.49, 0.40, 0.32
            return 0.63, 0.52, 0.43
        return grey(0.82 if z < 0.48 else 1.0)
    if z < 0.48:
        return grey(0.82)
    level = z % 3.0
    if z >= levels * 3 or level < 0.58 or level > 2.51:
        return grey(1.0)
    # A few illustrated window boxes, always clear of the entrance.
    if boxes and side < 0.74 and 0.62 < level < 1.13:
        if level < 0.84:
            return 0.73, 0.43, 0.28
        sprig = (x + 0.74) % 0.36
        if abs(sprig - 0.18) + abs(level - 1.01) < 0.14:
            return 0.95, 0.34, 0.32
        if level < 0.97:
            return 0.36, 0.53, 0.27
    if side >= 0.82:
        if shutters and pitch >= 2.95 and side < 1.32 and 1.0 < level < 2.4:
            if 0.9 < side < 1.24 and level % 0.23 < 0.06:
                return 0.32, 0.48, 0.42
            return 0.40, 0.59, 0.52
        if side < 0.91 and 0.86 < level < 2.5:
            return grey(0.89)
        return grey(1.0)
    if level <= 0.86:
        return grey(1.0)
    if level >= 2.42:
        return grey(0.86)
    if level < 0.97:
        return grey(1.13)
    if side < 0.055:
        return grey(0.95)
    if x < -0.65 or level > 2.25:
        return grey(0.38)
    if x > 0.68 or level < 1.08:
        return grey(0.78)
    if level > 1.91:
        return grey(0.90) if level < 2.0 else (0.50, 0.63, 0.72)
    return (0.4182, 0.51, 0.5916) if x < 0 else (0.451, 0.55, 0.638)


@njit(cache=True)
def hall(n, entrance, u, z, width):
    gate = min(width * 0.36, 2.1)
    side = abs(u - width * 0.5)
    eave = n * 0.5
    high = min(eave - 0.18, 4.0)
    if entrance and side < gate and z < high:
        if z > high - 0.15 or side > gate - 0.12 or z < 0.15:
            return grey(0.44)
        if 1.55 < z < 1.96 and side < gate - 0.33 and side % 0.85 > 0.12:
            return 0.32, 0.45, 0.55
        return grey(0.56 if z % 0.52 < 0.06 else 0.73)
    if z < 0.44:
        return grey(0.78)
    if 0 < eave - z < 0.19:
        return grey(0.67)
    if (
        n >= 8
        and 0.65 < u < width - 0.65
        and 0.55 < eave - z < 1.6
        and (not entrance or side > gate + 0.18 or eave >= 6)
    ):
        if u % 1.3 < 0.11 or eave - z > 1.49:
            return grey(0.9)
        return 0.43, 0.55, 0.63
    if width > 9 and side > gate and u % 6.0 < 0.16:
        return grey(0.87)
    return grey(0.94 if u % 0.62 < 0.075 else 1.0)


@njit(cache=True)
def attic(timber, rise, u, z, width):
    side = abs(u - width * 0.5)
    below = rise * (1 - 2 * side / width) - z
    if below < 0.13:
        return grey(0.55)
    if below < 0.28:
        return grey(0.78 if timber else 0.86)
    if timber:
        if z < 0.12:
            return grey(0.7)
        if side < min(width * 0.14, 1.26) and 0.42 < z < min(1.43, rise * 0.52):
            if side < 0.07 or z < 0.52:
                return grey(0.72)
            return grey(0.46 if side % 0.27 < 0.16 else 0.78)
        return grey(0.78 if u % 0.38 < 0.06 else 0.95)
    centre = 0.43 * rise
    v = abs(z - centre)
    if rise < 2.575 or width < 5.295:
        radius = math.hypot(side, v)
        if radius < 0.22:
            return (0.33, 0.41, 0.42)
        return grey(0.81 if radius < 0.34 else 1.0)
    if width > 10.205 and rise > 3.175:
        side = abs(side - 1.0)
    if side < 0.57 and 0.57 < centre - z < 0.68:
        return grey(0.7)
    if side < 0.49 and v < 0.57:
        if side > 0.385 or v > 0.49:
            return grey(0.86)
        if side < 0.04 or abs(z - centre - 0.18) < 0.04:
            return grey(0.91)
        return (0.36, 0.49, 0.59) if z > centre - 0.33 else (0.29, 0.39, 0.45)
    return grey(1.0)


@njit(cache=True)
def paint(kind, u, z, width):
    """RGB multipliers in local metres. Keep in sync with regional-geometry.ts."""
    role = kind % 16
    n = kind // 16
    if role <= 2:
        return grey(roof_tone(role, n, u, z, width))
    if role == 3 or role == 4:
        return attic(role == 4, n * 0.05, u, z, width)
    if role == 6 or role == 7:
        return house(n, role == 7, u, z, width)
    if role == 9 or role == 11:
        half = min(width * 0.39, 2.05 if role == 9 else 1.48)
        side = abs(u - width * 0.5)
        height = (n % 16) * 0.5
        if side < half + 0.14 and z < height + 0.14:
            if side > half or z > height:
                return grey(0.54)
            if side < 0.055 or z > height - 0.15 or z < 0.12:
                return grey(0.42)
            if side < 0.28 and 0.93 < z < 1.07:
                return grey(0.34)
            if role == 11:
                if height > 2.2 and 1.4 < z < 1.67 and 0.14 < side < half - 0.18:
                    return 0.39, 0.51, 0.60
                return grey(0.63 if z % 0.43 < 0.07 else 0.79)
            if abs(side - half * z / height) < 0.09 or z < 0.27:
                return grey(0.86)
            return grey(0.54 if side % 0.4 < 0.05 else 0.64)
    if role == 14 or role == 15:
        return hall(n, role == 15, u, z, width)
    if role == 12:
        return grey(0.8 if z % 1.35 < 0.095 else 1.0)
    if role == 13:
        pitch = width / max(1, math.floor(width / 3.5 + 0.5))
        return grey(1.0 if (u + 0.14) % pitch < 0.28 else 0.58)
    if z < 0.44:
        return grey(0.78)
    if role == 8 or role == 9:
        # Dark ventilation slots in timber above the gate line.
        if (
            n >= 16
            and (n - 16) * 0.5 + 0.31 < z < (n - 16) * 0.5 + 0.94
            and 0.7 < u < width - 0.7
            and 0.48 < u % 2.6 < 1.88
        ):
            return grey(0.73 if u % 0.26 < 0.065 else 0.45)
        if width > 8 and u % 4.0 < 0.19:
            return grey(0.77)
        return grey(0.86 if u % 0.52 < 0.07 else 1.0)
    return grey(1.0)
