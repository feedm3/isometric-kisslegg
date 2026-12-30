"""Kisslegg Käsefreunde. Plant axes from the LoD2 loading apron, metres."""

import math
from functools import cache

from industry_models import CREAM, FRAME, ZINC, Works

BLUE = "4883ae"
STEEL = "74858e"


def tank_bank(m):
    """Four tall vessels visible between the two LoD2 tank rows in DOP20."""
    # nDOM1 gives approximately 34.3 m above the datum on the centre line.
    # Seen from the south-west, the longer vessels shade one another.
    metal = (
        "869397",
        "9eacac",
        "bdc8c4",
        "e1e5d9",
        "cad1ce",
        "a6b4b2",
        "7c8b93",
        "61707b",
    )
    # Start on the camera tangent, in the coordinates of the loading apron.
    start = math.pi - m.bearing
    angles = [start + i * math.tau / 16 for i in range(16)]
    for y in (39.5, 43.76, 48.02, 52.28):
        x = 63.18
        rim = [(x + 1.97 * math.cos(a), y + 1.97 * math.sin(a)) for a in angles]
        for i, tint in enumerate(metal):
            a, b = rim[i], rim[i + 1]
            m.face([(*a, -0.3), (*b, -0.3), (*b, 20.62), (*a, 20.62)], tint)
            for h in (13.5, 19.96):
                p = (a[0] - 0.045, a[1] - 0.045)
                q = (b[0] - 0.045, b[1] - 0.045)
                m.face([(*p, h), (*q, h), (*q, h + 0.13), (*p, h + 0.13)], STEEL)
        m.face([(*p, 20.62) for p in rim], STEEL, shadow=True)
        m.face(
            [(x + 1.81 * math.cos(a), y + 1.81 * math.sin(a), 20.72) for a in angles],
            "d7ddd4",
        )
        m.block(x - 0.38, y - 0.38, 20.7, 0.76, 0.76, 0.23, ZINC, STEEL, CREAM)
    # The survey fits two of the adjacent vessels with a shallow gable.
    # Cap them in zinc so they do not get the default terracotta tile finish.
    for x, y, top in ((69.3, 41.96, 8.55), (69.36, 47.1, 8.64)):
        rim = [(x + 1.99 * math.cos(a), y + 1.99 * math.sin(a)) for a in angles]
        lid = top + 0.02
        for i, tint in enumerate(metal):
            a, b = rim[i], rim[i + 1]
            m.face([(*a, top - 0.55), (*b, top - 0.55), (*b, lid), (*a, lid)], tint)
        m.face([(*p, lid) for p in rim], "b9c3c0")
        m.block(x - 0.35, y - 0.35, top, 0.7, 0.7, 0.16, STEEL, STEEL, CREAM)
    # Walkway and short connections, sized against the tank diameter.
    m.block(60.05, 37.6, 19.18, 1.4, 16.9, 0.3, FRAME, STEEL, "a9b3b0")
    for y in (37.7, 40.5, 43.3, 46.1, 48.9, 51.7, 54.4):
        m.west(60.06, y, 19.47, 0.09, 1.02, FRAME)
    for z in (19.9, 20.39):
        m.west(60.0, 37.7, z, 16.79, 0.1, STEEL)
    for x in (60.24, 60.75):
        m.bar((x, 37.75, 4.1), (x, 37.75, 19.2), 0.14, ZINC)
        m.bar((x, 37.75, 4.1), (x, 34.9, 4.1), 0.14, STEEL)


def rooftop_plant(m):
    # The west roof breaks at the long cross seam. Three pale caps are
    # visible just inside its eastern edge, plus a short fourth at the front.
    m.top(0.35, 35.25, 50.97, 51.17, 7.12, "7c818a")
    m.south(0.29, 35.19, 7.05, 50.68, 0.23, "d2d3c8")
    for x, y in ((29.7, 8.3), (29.7, 14.2), (29.7, 20.3), (53.15, 5.3)):
        level = 7.07 if x < 50 else 6.32
        m.block(x - 0.64, y - 0.86, level, 1.28, 1.72, 0.31, STEEL, ZINC, CREAM)
    # The highest east roof is 23.31 m above datum. nDOM1 reaches about
    # 27 m along two of the three parallel rows of machinery.
    for x, y, length, width, top in (
        (68.3, 9.84, 12.35, 2.92, 13.55),
        (68.3, 15.26, 12.35, 2.92, 13.55),
        (68.3, 20.77, 3.2, 6.65, 12.09),
    ):
        m.top(x, y, x + length + 1.2, y + width + 0.74, 9.96, "767a7b")
        m.block(x, y, 9.86, length, width, top - 9.86, "87949a", "aebaba", "e3e5dc")
        for h in (top - 0.45, top - 0.79, top - 1.13):
            m.south(x + 0.18, y - 0.06, h, length - 0.36, 0.15, STEEL)
        for i in range(4 if length > width else 2):
            cx = x + (1.56 + i * 3.07 if length > width else 1.6)
            cy = y + (1.46 if length > width else 1.7 + i * 3.1)
            for radius, lift, tint in ((1.15, 0.05, ZINC), (0.95, 0.11, FRAME)):
                m.face(
                    [
                        (
                            cx + radius * math.cos(a),
                            cy + radius * math.sin(a),
                            top + lift,
                        )
                        for a in (j * math.pi / 5 for j in range(10))
                    ],
                    tint,
                )
            m.top(cx - 0.92, cy - 0.11, cx + 0.92, cy + 0.11, top + 0.17, "bdcacc")
            m.top(cx - 0.11, cy - 0.92, cx + 0.11, cy + 0.92, top + 0.17, "bdcacc")


def loading_gates(m):
    """The six service nodes on OSM way 351949969, fitted to the LoD2 walls."""
    # The eastern opening sits at a 1 m step in the wall under the
    # lower canopy. A short return closes the reveal on its western edge.
    m.west(84.32, 2.81, -0.04, 1.12, 3.68, STEEL)
    for x, y, width, height in (
        (85.98, 2.81, 3.32, 3.64),  # 13718286471
        (28.88, -0.19, 4.35, 4.5),  # 13718286472
        (21.75, -0.19, 4.35, 4.5),  # 13718286473
    ):
        left = x - width / 2
        m.south(left, y, -0.04, width, height, FRAME)
        m.south(left + 0.18, y - 0.06, -0.04, width - 0.36, height - 0.23, ZINC)
        for i in range(1, round(height / 0.58)):
            m.south(left + 0.18, y - 0.12, i * 0.58, width - 0.36, 0.06, "bcc4be")

    # The other three docks (13718286468–470) project north, behind the
    # hall in the atlas. nDOM1 gives roughly 4.8 m at their outer ends.
    for x in (16.57, 21.94, 28.59):
        m.west(x - 1.92, 51.34, -0.22, 3.55, 5.02, STEEL)
        m.top(x - 1.92, 51.34, x + 1.92, 54.89, 4.8, "a9b5b7", shadow=True)


@cache
def dairy():
    m = Works((879.86, -944.92), (914.43, -935.94), 13.45)
    tank_bank(m)
    rooftop_plant(m)
    # The shorter roof over the first loading bays projects another 4 m.
    m.south(0, -0.08, -0.42, 35.72, 7.2, "e3e6dc")
    m.south(0, -0.14, 6.42, 35.72, 0.42, BLUE)
    m.south(0, -0.13, -0.44, 35.72, 1.14, ZINC)
    loading_gates(m)
    m.ribbon(3.14, -0.19, 1.36, 9.84, 2.08, 6)
    m.west(-0.1, 0, -0.6, 30, 7.42, "bfd1cc")
    m.west(-0.17, 0, 6.42, 30, 0.42, "3a6e93")
    m.west(-0.16, 0, -0.62, 30, 1.32, STEEL)
    for y in (1, 7.2, 13.4, 19.6):
        m.west(-0.23, y, 3.65, 5.08, 1.42, FRAME)
        m.west(-0.3, y + 0.12, 3.77, 4.84, 1.18, "718e97")
        m.west(-0.35, y + 2.46, 3.77, 0.15, 1.18, CREAM)
    # Piping along the existing smaller tank row on the west flank.
    for z in (5.35, 5.85):
        m.bar((-0.15, 26.65, z), (-5.85, 26.65, z), 0.12, STEEL)
        m.bar((-5.85, 26.65, z), (-5.85, 44.25, z), 0.12, ZINC)
        for y in (29.5, 33.65, 39.25, 44.25):
            m.bar((-5.85, y, z), (-4.65, y, z), 0.1, STEEL)
    # nDOM1 resolves an extra 2.3 m of cover at the east end. Keep
    # columns and glazing clear of the service opening at x = 85.98.
    m.block(35.74, -0.28, 4.03, 49.95, 4.3, 0.31, ZINC, BLUE, "e2e4dc")
    m.block(68.64, -2.57, 3.94, 18.11, 2.29, 0.32, ZINC, BLUE, "e2e4dc")
    for x in (36.14, 44.3, 52.46, 60.62, 68.78, 76.94):
        m.block(x, 0.02, -0.52, 0.28, 0.28, 4.56, FRAME, ZINC, ZINC)
    for x in (36, 51.34, 67.55):
        m.ribbon(x, 3.66, 0.9, 14.32, 2.16, 7)
    m.south(67.28, 3.8, 4.64, 18.62, 5.17, "e9e9df")
    m.ribbon(68.05, 3.7, 6.07, 17.07, 2.34, 10)
    m.south(67.28, 3.7, 9.31, 18.62, 0.55, BLUE)
    return m
