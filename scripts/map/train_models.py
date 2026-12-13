"""Low-poly railway vehicles in the same metre-based camera as road vehicles."""

import itertools
import math
from functools import lru_cache

import numpy as np
from raster import HEIGHT, WIDTH, draw_face

CELL = 224
DENSITY = 2
# Coupler-to-coupler metres. FLIRT intermediate sections use the 16.1 m
# increment between the three- and four-section versions of the same family.
LENGTHS = {
    "ice": (27.45, 25.90, 25.90, 27.45),
    "arverio": (21.25, 16.10, 16.10, 21.25),
    "bodo": (25.50, 25.50),
}
PADDING = CELL // (2 * DENSITY) + 2


def formation(kind):
    """Signed centre offsets along the rail, in fixed order even when reversing."""
    lengths = LENGTHS[kind]
    left = -sum(lengths) / 2
    coaches = []
    for length in lengths:
        coaches.append({"length": length, "shift": round(left + length / 2, 3)})
        left += length
    return coaches


def regioshuttle(face, panel, cross, end):
    """Double-ended railcar with a raked cab, yellow doors and RS1 window braces."""
    white, yellow = [232, 232, 219], [240, 197, 50]
    glass, skirt = [55, 74, 80], [64, 71, 70]
    upper = end - 0.88
    panel(-end, end, 1.36, 0.52, 1.0, skirt)
    panel(-upper, upper, 1.44, 1.0, 3.64, white)
    panel(-upper, upper, 1.455, 2.00, 3.06, glass)
    panel(-upper, upper, 1.46, 3.45, 3.65, yellow)
    for x in np.arange(-upper + 1.0, upper - 0.8, 1.92):
        for side in (-1, 1):
            lean = 0.50 if x < 0 else -0.50
            face(
                [
                    (x, side * 1.47, 2.0),
                    (x + 0.13, side * 1.47, 2.0),
                    (x + lean + 0.13, side * 1.47, 3.06),
                    (x + lean, side * 1.47, 3.06),
                ],
                skirt,
            )
    for x in (-end * 0.49, end * 0.49):
        panel(x - 0.87, x + 0.87, 1.48, 0.88, 3.29, yellow)
        for side in (-0.43, 0.43):
            panel(x + side - 0.27, x + side + 0.27, 1.49, 1.87, 2.98, glass)
        panel(x - 0.04, x + 0.04, 1.50, 0.93, 3.24, skirt)
    face(
        [
            (-upper, -1.4, 3.66),
            (upper, -1.4, 3.66),
            (upper, 1.4, 3.66),
            (-upper, 1.4, 3.66),
        ],
        [185, 186, 173],
    )
    for sign in (-1, 1):
        a, b = sign * upper, sign * end
        for side in (-1, 1):
            face(
                [
                    (a, side * 1.44, 3.64),
                    (b, side * 1.4, 1.68),
                    (b, side * 1.4, 0.98),
                    (a, side * 1.44, 0.98),
                ],
                white,
            )
        face(
            [(a, -1.43, 3.64), (a, 1.43, 3.64), (b, 1.40, 1.68), (b, -1.40, 1.68)],
            yellow,
        )
        face(
            [
                (a + 0.14 * sign, -1.22, 3.46),
                (a + 0.14 * sign, 1.22, 3.46),
                (b - 0.20 * sign, 1.22, 2.07),
                (b - 0.20 * sign, -1.22, 2.07),
            ],
            glass,
        )
        cross(b, 1.4, 0.98, 1.69, yellow)
        for side in (-1, 1):
            face(
                [
                    (b + 0.01 * sign, side * 0.86, 1.27),
                    (b + 0.01 * sign, side * 1.22, 1.27),
                    (b + 0.01 * sign, side * 1.22, 1.45),
                    (b + 0.01 * sign, side * 0.86, 1.45),
                ],
                [254, 243, 202],
            )
        panel(a * 0.73 - 1.25, a * 0.73 + 1.25, 1.13, 0.19, 0.86, skirt)
    # Roof-mounted cooling box with yellow sides.
    panel(-2.2, 2.2, 0.83, 3.65, 3.93, yellow)
    face(
        [
            (-2.2, -0.83, 3.93),
            (2.2, -0.83, 3.93),
            (2.2, 0.83, 3.93),
            (-2.2, 0.83, 3.93),
        ],
        [169, 172, 164],
    )


def render_carriage(kind, cab, heading, density=DENSITY):
    """A coach or cab car. Cab noses face the positive longitudinal axis."""
    angle = heading * math.tau / 256
    co, si = math.cos(angle), math.sin(angle)
    cell = CELL * density // DENSITY
    rgb = np.zeros((cell, cell, 3), np.uint8)
    depth = np.full((cell, cell), -100.0, np.float32)
    offset = (WIDTH / 2 - cell / (2 * density), HEIGHT / 2 - cell / (2 * density))
    regional = kind == "arverio"
    body = np.array([43, 140, 188] if regional else [237, 236, 222])
    stripe = [234, 236, 225] if regional else [196, 60, 53]
    roof = [76, 155, 188] if regional else [184, 189, 184]
    glass = [54, 77, 85]
    end = (LENGTHS[kind][0 if cab else 1] - 0.3) / 2
    shoulder = end - (2.1 if regional else 4.5) if cab else end
    top = 3.9 if regional else 3.89

    def face(points, colour):
        a, b, z = np.asarray(points).T
        # Scale the existing panels, windows and trim as one cross-section.
        b = b * ({"ice": 2.85, "arverio": 2.88, "bodo": 2.90}[kind] / 3)
        if kind == "bodo":
            z = z * (3.70 / 3.94)
        vertices = np.column_stack((a * co - b * si, a * si + b * co, z))
        draw_face(
            rgb,
            depth,
            vertices,
            [[0, i, i + 1] for i in range(1, len(a) - 1)],
            colour,
            offset=offset,
            density=density,
        )

    def panel(a, b, halfwidth, bottom, upper, colour):
        for side in (-halfwidth, halfwidth):
            face(
                [
                    (a, side, bottom),
                    (b, side, bottom),
                    (b, side, upper),
                    (a, side, upper),
                ],
                colour,
            )

    def cross(a, w, low, high, colour):
        face([(a, -w, low), (a, w, low), (a, w, high), (a, -w, high)], colour)

    def roof_grilles(a, b, halfwidth, height):
        for x in np.arange(a, b, 0.18):
            face(
                [
                    (x, -halfwidth, height),
                    (x + 0.055, -halfwidth, height),
                    (x + 0.055, halfwidth, height),
                    (x, halfwidth, height),
                ],
                [100, 115, 116],
            )

    if kind == "bodo":
        regioshuttle(face, panel, cross, end)
        if density > DENSITY:
            roof_grilles(-1.88, 1.90, 0.65, 3.94)
        y, x = np.where(depth > -99)
        return x, y, depth[y, x], rgb[y, x]

    # Recessed bogies, skirting, inset glazing and a bevelled roof shoulder.
    axle_offset = end - 3 if regional else 9.5
    for axle in (-axle_offset, axle_offset):
        panel(axle - 1.6, axle + 1.6, 1.15, 0.15, 0.9, [68, 72, 70])
    panel(-end, shoulder, 1.37, 0.63, 1.08, [118, 125, 121])
    panel(-end, shoulder, 1.44, 1.08, top - 0.35, body * 0.87)
    if regional:
        # The white flank on the Allgäu FLIRT sweeps up into its paired doors.
        for side in (-1, 1):
            y = side * 1.455
            # Upper and lower edges in longitudinal metres and height.
            wave = [
                (-end + 0.15, 2.12, 2.12),
                (-end * 0.65, 1.66, 1.40),
                (-end * 0.25, 1.51, 1.15),
                (0, 1.70, 1.25),
                (shoulder * 0.5, 2.43, 2.02),
                (shoulder - 0.7, 2.70, 2.70),
            ]
            for (a, upper_a, lower_a), (b, upper_b, lower_b) in itertools.pairwise(
                wave
            ):
                face(
                    [
                        (a, y, upper_a),
                        (b, y, upper_b),
                        (b, y, lower_b),
                        (a, y, lower_a),
                    ],
                    stripe,
                )
    else:
        panel(-end, shoulder, 1.46, 1.3, 1.64, stripe)
    for x in np.arange(-end + 1.3, shoulder - 1.1, 1.83):
        panel(x, min(x + 1.55, shoulder - 0.35), 1.46, 2.1, 3.04, glass)
        if density > DENSITY:
            panel(
                x + 0.04,
                min(x + 1.51, shoulder - 0.39),
                1.465,
                2.92,
                3.01,
                [97, 129, 139],
            )
    for x in [-1.0, 0.0] if regional else [-end + 0.5]:
        panel(x, x + 0.85, 1.48, 1.05, 3.18, stripe if regional else [193, 198, 193])
        panel(x + 0.15, x + 0.70, 1.50, 2.1, 2.95, glass)
    for side in (-1, 1):
        face(
            [
                (-end, side * 1.44, top - 0.35),
                (shoulder, side * 1.44, top - 0.35),
                (shoulder, side * 1.12, top),
                (-end, side * 1.12, top),
            ],
            body,
        )
    face(
        [
            (-end, -1.12, top),
            (shoulder, -1.12, top),
            (shoulder, 1.12, top),
            (-end, 1.12, top),
        ],
        roof,
    )
    cross(-end, 1.4, 0.7, top - 0.25, [97, 106, 105])
    if not cab:
        cross(end, 1.4, 0.7, top - 0.25, [97, 106, 105])
    else:
        mid = shoulder + (end - shoulder) * 0.48
        low = 2.45 if regional else 2.17
        for a, b, wa, wb, za, zb, colour in [
            (shoulder, mid, 1.14, 1.22, top, low, glass),
            (mid, end, 1.22, 0.74, low, 1.48, body),
        ]:
            face([(a, -wa, za), (a, wa, za), (b, wb, zb), (b, -wb, zb)], colour)
            for sign in (-1, 1):
                face(
                    [
                        (a, sign * wa, za),
                        (b, sign * wb, zb),
                        (b, sign * wb, 0.77),
                        (a, sign * 1.44, 0.77),
                    ],
                    body * 0.86,
                )
        # Side cab glass wraps into the windscreen.
        for sign in (-1, 1):
            face(
                [
                    (shoulder, sign * 1.445, 2.25),
                    (mid - 0.18, sign * 1.30, low - 0.06),
                    (shoulder + 0.18, sign * 1.23, top - 0.26),
                ],
                glass,
            )
        cross(end, 0.74, 0.77, 1.48, body * 0.83)
        for side in (-1, 1):
            face(
                [
                    (end + 0.01, side * 0.35, 1.13),
                    (end + 0.01, side * 0.67, 1.13),
                    (end + 0.01, side * 0.67, 1.37),
                    (end + 0.01, side * 0.35, 1.37),
                ],
                [255, 243, 183],
            )
    if regional:
        # Raised roof equipment on the shorter FLIRT cars.
        panel(-3.2, 1.6, 0.79, top, top + 0.32, [117, 130, 134])
        face(
            [
                (-3.2, -0.79, top + 0.32),
                (1.6, -0.79, top + 0.32),
                (1.6, 0.79, top + 0.32),
                (-3.2, 0.79, top + 0.32),
            ],
            [151, 162, 162],
        )
    if density > DENSITY:
        if regional:
            roof_grilles(-2.78, 1.14, 0.60, top + 0.33)
        else:
            roof_grilles(-end + 1.8, -end + 4.1, 0.66, top + 0.01)
        panel(-end + 0.1, shoulder - 0.1, 1.445, 1.08, 1.13, [80, 90, 87])
    y, x = np.where(depth > -99)
    return x, y, depth[y, x], rgb[y, x]


carriage = lru_cache(maxsize=256)(render_carriage)
