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


class Layout:
    def __init__(self, seed, faces, base, top, role):
        from raster import A, B

        palette = {8: TIMBER, 14: CLADDING}.get(role, PLASTER)
        self.colour = np.array(palette[seed % len(palette)])
        shutters = role == 6 and top - base <= 10 and seed % 3 == 0
        self.sides = {}
        self.entrance = None
        # Choose one broad, visible face. Project the top edge onto screen x
        # to favour the short end on garages and a wider elevation on barns.
        best = 0.0
        for kind, rings in faces:
            if kind != 1 or len(rings) != 1 or len(rings[0]) < 4:
                continue
            p = rings[0]
            floor = p[p[:, 2] < base + 0.12]
            if len(floor) != 2:
                continue
            height = min(p[p[:, 2] >= base + 0.12, 2]) - base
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
            self.sides[key] = (role + 16 * (levels + 32 * shutters), width)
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
def tone(kind, u, z, width):
    """Shade a wall in local metres. Keep in sync with regional-geometry.ts."""
    role = kind % 16
    n = kind // 16
    if role == 6 or role == 7:
        shutters = n >= 32
        n %= 32
        # Integral bays leave a reveal at both ends, even on a narrow return.
        count = max(1, math.floor(width / 3.25 + 0.5))
        pitch = width / count
        x = u - pitch * (math.floor(u / pitch) + 0.5)
        side = abs(x)
        if role == 7 and abs(u - pitch * (count // 2 + 0.5)) < 0.78 and z < 2.45:
            if side > 0.63 or z > 2.28:
                return 0.78
            if side < 0.44 and 1.28 < z < 2.02:
                return 0.43
            return 0.57 if x < 0.46 else 0.68
        if z < 0.48:
            return 0.82
        level = z % 3.0
        if z < n * 3 and 0.86 < level < 2.42:
            if (
                shutters
                and pitch >= 2.95
                and 0.82 <= side < 1.32
                and 1.0 < level < 2.4
                and not (role == 7 and z < 3 and math.floor(u / pitch) == count // 2)
            ):
                return 0.61
            if side >= 0.82:
                return 1.0
            if level < 0.97:
                return 1.13
            if side < 0.055:
                return 0.95
            if x < -0.65 or level > 2.25:
                return 0.38
            if x > 0.68 or level < 1.08:
                return 0.78
            return 0.51 if x < 0 else 0.55
        return 1.0
    if role == 9 or role == 11:
        # A single opening, with a centre joint and diagonal braces on barn doors.
        half = min(width * 0.39, 2.05 if role == 9 else 1.48)
        side = abs(u - width * 0.5)
        height = n * 0.5
        if side < half + 0.14 and z < height + 0.14:
            if side > half or z > height:
                return 0.54
            if side < 0.055 or z > height - 0.15:
                return 0.42
            if role == 11:
                return 0.63 if z % 0.43 < 0.07 else 0.79
            if abs(side - half * z / height) < 0.09:
                return 0.86
            return 0.64
    if role == 14 or role == 15:
        gate = min(width * 0.36, 2.1)
        side = abs(u - width * 0.5)
        high = min(n * 0.5 - 0.18, 4.0)
        if role == 15 and side < gate and z < high:
            if z > high - 0.15 or side > gate - 0.12:
                return 0.48
            return 0.63 if z % 0.52 < 0.06 else 0.73
        if n >= 12 and 0.65 < u < width - 0.65 and n * 0.5 - 1.6 < z < n * 0.5 - 0.55:
            return 0.9 if u % 1.3 < 0.11 else 0.55
        return 0.78 if z < 0.44 else 1.0
    if role == 12:
        return 0.8 if z % 1.35 < 0.095 else 1.0
    if role == 13:
        pitch = width / max(1, math.floor(width / 3.5 + 0.5))
        return 1.0 if (u + 0.14) % pitch < 0.28 else 0.58
    if z < 0.44:
        return 0.78
    if role == 8 or role == 9:
        return 0.88 if u % 0.52 < 0.07 else 1.0
    return 1.0
