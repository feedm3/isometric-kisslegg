"""Sportheim at the Rötenbacher Straße pitch. Metres in the rotated façade frame."""

import math
from functools import cache

from civic_models import Model
from shapely import LineString, Polygon
from shapely.affinity import affine_transform

SEED = 2291187438
ORIGIN = (-636.04, 805.16, 10.535)
ANGLE = math.radians(7.36)
C, S = math.cos(ANGLE), math.sin(ANGLE)
# The 2001 event hall overlooks the pitch through full-height glazing.
FRAME, GLASS, ZINC = "f1ece0", "405862", "737877"
GREEN, SHADE, RAIL = "abc16e", "8ba258", "476858"


def point(x, y):
    return ORIGIN[0] + C * x - S * y, ORIGIN[1] + S * x + C * y


def surfaces():
    def place(shape):
        return affine_transform(shape, [C, -S, S, C, *ORIGIN[:2]])

    # The goal net reaches y=17.6, the goal line is at y=19.5. A fenced path and a paved
    # apron link the western stand to the entrance around the east gable.
    yield (
        "pitch-side",
        place(
            Polygon(
                [
                    (-38, 6),
                    (-25, 6),
                    (-25, 2),
                    (-16, 2),
                    (-9, 4),
                    (7, 5),
                    (17, 12),
                    (16, 17.4),
                    (-38, 17.4),
                ]
            )
        ),
    )
    yield (
        "club-path",
        place(
            LineString([(-39, 16.4), (-4, 16.4), (-4, 17.1), (15.5, 17.1)]).buffer(
                0.85, cap_style="flat"
            )
        ),
    )
    yield (
        "club-path",
        place(
            Polygon(
                [
                    (-22.8, 7.7),
                    (6.4, 7.1),
                    (6.4, 0),
                    (22, 0),
                    (22.5, 12),
                    (16, 16.4),
                    (-4.2, 16.4),
                    (-7, 12.5),
                    (-21.4, 12.5),
                ]
            )
        ),
    )
    yield "club-path", place(LineString([(-21.7, 16.4), (-21.7, 11)]).buffer(0.84))
    yield (
        "club-path",
        place(
            Polygon(
                [
                    (-24, 0),
                    (-15, 0),
                    (-15, -3),
                    (-3.15, -3),
                    (-3.15, -7.3),
                    (18, -7.15),
                    (22, -5.7),
                    (22, -13),
                    (-24, -4.8),
                ]
            )
        ),
    )


def glazing(m, x, y, z, width, height, count, *, west=False):
    """White window frames with the opening lights along the top."""

    def pane(distance, along, up, w, h, tone):
        if west:
            m.west(x - distance, y + along, z + up, w, h, tone)
        else:
            m.south(x + along, y - distance, z + up, w, h, tone)

    pane(0.045, 0, 0, width, height, FRAME)
    spacing = width / count
    for i in range(count):
        u = 0.075 + spacing * i
        pane(
            0.07,
            u,
            0.085,
            spacing - 0.15,
            height - 0.17,
            (GLASS, "56727d", "50646b")[i % 3],
        )
        if height > 1:
            pane(0.09, u, 0.7 * height, spacing - 0.14, 0.062, FRAME)
    pane(0.1, -0.07, -0.07, width + 0.14, 0.1, ZINC)


def wing(m, x, east, y, north, ridge, highest, eave, *, north_eave=None):
    """Ribbed sheet metal over three staggered ridges and lime render."""
    left, right = x - 0.35, east + 0.4
    m.south(x, y, -0.25, east - x, eave + 0.25, GREEN)
    m.south(x, y - 0.021, -0.25, east - x, 1.1, "b8b39f")
    m.south(x, y - 0.025, eave - 0.81, east - x, 0.81, "d1d1cb")
    for step in range(1, int((east - x) / 0.28)):
        m.south(x + step * 0.28, y - 0.054, eave - 0.8, 0.044, 0.79, "a9b0a9")
    fascia = eave - 0.65
    m.west(x, y, -0.25, north - y, fascia + 0.25, SHADE)
    m.west(x - 0.014, y, -0.25, north - y, 1.1, "96917f")
    m.face(
        [
            (x, y, fascia),
            (x, north, fascia),
            (x, north, north_eave or eave),
            (x, ridge, highest),
            (x, y, eave),
        ],
        "a9afa9",
    )
    for pos, edge, tint in [
        (y - 0.58, eave, "c4c6c3"),
        (north + 0.73, north_eave or eave, "a6aeaf"),
    ]:

        def roof(u, v, pos=pos, edge=edge):
            return u, v, highest + (v - ridge) * (edge - highest) / (pos - ridge)

        m.face(
            [roof(left, pos), roof(right, pos), roof(right, ridge), roof(left, ridge)],
            tint,
            shadow=True,
        )
        for i in range(1, round((right - left) / 0.73)):
            u = left + 0.73 * i
            m.bar(
                roof(u, pos), roof(u, ridge), 0.025, "adb5b4" if pos < y else "949e9f"
            )
        m.bar(roof(left, pos), roof(right, pos), 0.09, ZINC)
        m.bar(roof(left, ridge), roof(left, pos), 0.09, "7f8988")
        m.bar(roof(right, ridge), roof(right, pos), 0.085, "9aa3a3")
    m.bar((left, ridge, highest), (right, ridge, highest), 0.096, "969d9b")
    for u in (x + 0.17, east - 0.17):
        m.bar((u, y - 0.105, 0.09), (u, y - 0.105, eave - 0.2), 0.073, ZINC)
        m.bar((u, y - 0.105, eave - 0.2), (u, y - 0.58, eave), 0.073, ZINC)


def collectors(m, x, y, count, rise, height, depth):
    def corner(u, v, lift=0):
        return x + u, y + v, height + rise * v + lift

    def panel(u, v, w, d, z, colour):
        m.face(
            [
                corner(u, v, z),
                corner(u + w, v, z),
                corner(u + w, v + d, z),
                corner(u, v + d, z),
            ],
            colour,
        )

    panel(-0.02, -0.02, count * 1.02 + 0.04, depth + 0.04, 0, "a9aeae")
    for i in range(count):
        panel(
            1.02 * i + 0.03,
            0.04,
            0.96,
            depth - 0.09,
            0.035,
            ("35495d", "465569")[i % 2],
        )


def terrace(m):
    # The north-facing panes are mostly hidden. On the west end of the hall
    # the wraparound glass and the shallow viewing platform are in full view.
    glazing(m, -18.44, 1.64, 1.73, 5.18, 2.92, 4, west=True)
    for i in range(4):
        glazing(m, -18.44, 1.68 + i * 1.3, 0.72, 1.13, 0.69, 1, west=True)
    m.west(-18.54, 1.42, 4.68, 5.55, 0.27, FRAME)
    m.block(-23.81, 3.12, 1.19, 5.31, 3.78, 0.37, "c9c7bc", "dedbcc", "cdc5b0")
    m.west(-18.57, 4.31, 1.56, 1.13, 0.25, FRAME)
    m.bar((-18.6, 4.48, 2.45), (-18.6, 4.48, 2.69), 0.064, FRAME)
    for x in (-23.45, -21.52, -18.86):
        for y in (3.3, 6.65):
            m.bar((x, y, -0.1), (x, y, 1.21), 0.096, ZINC)
    for a, b in [
        ((-23.71, 3.16), (-18.55, 3.16)),
        ((-23.71, 3.16), (-23.71, 6.83)),
        ((-23.71, 6.83), (-18.55, 6.83)),
    ]:
        for z in (1.66, 2.55):
            m.bar((*a, z), (*b, z), 0.055, RAIL)
        for i in range(5):
            x, y = (u + i / 4 * (v - u) for u, v in zip(a, b, strict=True))
            m.bar((x, y, 1.55), (x, y, 2.57), 0.049, RAIL)
    # A scarf over the rail, in the club's green and white.
    for i in range(6):
        m.south(
            -22.95 + i * 0.32,
            3.08,
            2.12,
            0.32,
            0.47,
            "357559" if i % 2 == 0 else "fffae5",
        )
    # A couple of green and white seats on the hardstanding by the pitch.
    for x in (4.25, 8.15):
        for u in (x + 0.27, x + 2.67):
            m.block(u, 15.01, 0.26, 0.18, 0.59, 0.64, RAIL, RAIL, RAIL)
        m.block(x, 15, 0.9, 3.1, 0.6, 0.1, RAIL, RAIL, FRAME)
        for i in range(7):
            m.south(
                x + 0.45 * i, 14.98, 0.98, 0.4, 0.49, "39815b" if i % 2 == 0 else FRAME
            )


@cache
def sports_club():
    m = Model(ORIGIN, ANGLE)
    wing(m, -18.44, -3.4, -1.08, 7.01, 3.1, 6.18, 5.24)
    wing(m, 6.73, 19.96, -7.25, 2.0, -2.63, 6.03, 4.8)
    wing(m, -3.41, 6.75, -7.46, 7.01, -0.77, 7.79, 6.11, north_eave=5.96)
    terrace(m)
    for x in (-17.64, -14.91, -12.18, -9.45):
        glazing(m, x, -1.08, 2.62, 2.23, 1.65, 2)
        glazing(m, x, -1.08, 1.01, 1.47, 0.59, 1)
    for x in (-2.47, 0.62, 3.71):
        glazing(m, x, -7.46, 3.04, 2.25, 1.43, 2)
        glazing(m, x, -7.46, 1.34, 1.93, 0.64, 1)
    for x in (8.02, 10.85, 13.68, 16.51):
        glazing(m, x, -7.25, 2.59, 1.89, 0.79, 2)
        glazing(m, x, -7.25, 1.26, 1.89, 0.65, 1)
    for i in range(3):
        glazing(m, -3.41, -6.86 + 1.94 * i, 3.21, 1.37, 1.27, 1, west=True)
    # A sheltered players' entrance in the return between the two tall wings.
    m.south(-6.48, -1.16, 0.49, 2.36, 2.68, "3d6c4a")
    glazing(m, -6.14, -1.21, 1.08, 1.73, 1.96, 2)
    m.block(-6.77, -2.93, 3.54, 3.02, 1.87, 0.19, ZINC, "77956c", "a6ad9e")
    for i in range(3):
        m.block(
            -6.65,
            -2.25 + 0.37 * i,
            0.02,
            2.73,
            0.39,
            0.45 + 0.14 * i,
            "7b766a",
            "939083",
            "ccc9bb",
        )
    for j in range(2):
        v = j * 2.05
        collectors(m, -3.15, -7.57 + v, 9, 0.231, 6.35 + v * 0.231, 2.02)
    collectors(m, 2.98, -3.48, 3, 0.231, 7.30, 2.02)
    collectors(m, -3.15, -3.48, 1, 0.231, 7.30, 2.02)
    collectors(m, 9.48, -5.88, 5, 0.23, 5.45, 2.23)
    return m
