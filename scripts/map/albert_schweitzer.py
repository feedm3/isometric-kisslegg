"""Albert-Schweitzer-Schule, Gebrazhofer Straße 29. See docs/rendering.md."""

import numpy as np
from concrete_plant import lettering
from shapely import LineString, Point, Polygon


def grounds():
    """Garden and approach paths traced on DOP20, north up."""
    lawn = Polygon(
        [
            (900, -51),
            (915, -32),
            (938, -23),
            (963, -23),
            (978, -40),
            (977, -62),
            (966, -72),
            (950, -65),
            (933, -57),
            (901, -68),
        ]
    )
    garden_path = LineString([(908, -63), (922, -50), (937, -41), (945, -38)])
    approach = LineString(
        [(896, -114), (904, -109), (913, -105), (920, -101), (921, -97)]
    )
    return [
        ("#9db875", lawn.buffer(3)),
        ("#d5c9b3", approach.buffer(3.1)),
        ("#cec2aa", garden_path.buffer(1.3)),
        ("#e0cba3", Point(925, -48).buffer(4.5, 8)),
        ("#e7d5b1", Point(940, -41).buffer(5, 8)),
        ("#d4c8b3", Polygon([(938, -55), (948, -53), (954, -62), (950, -69)])),
    ]


def building(quad, plane):
    """Split the single surveyed roof into the wings visible in the orthophoto."""
    from venue_survey import elevation, pixel

    up = np.array([0, 0, 1])
    eave = 21.48
    # Planted west roof, perimeter flashing and five white roof lights.
    rim = np.array([(871.4, -74.8), (895.6, -79.2), (902.7, -61.3), (881.6, -49)])
    centre = rim.mean(0)
    for scale, z, colour in (
        (1, eave, "777672"),
        (0.974, 21.57, "c4c0af"),
        (0.95, 21.61, "88915f"),
    ):
        quad([(*p, z) for p in centre + scale * (rim - centre)], colour)
    east = np.array([0.93, -0.37, 0])
    north = np.array([0.37, 0.93, 0])
    for x, y in [
        (885.5, -69.4),
        (887.2, -64.6),
        (889.7, -67.7),
        (892, -68.6),
        (896.5, -70),
    ]:
        light = plane((x, y, 21.64), east, north)
        light(-0.74, -0.78, 0.64, 0.64, "696e56")
        light(-0.57, -0.57, 0.57, 0.57, "fff6da", 0.12)
        light(-0.4, -0.4, 0.4, 0.4, "c4dcde", 0.18)

    # Roof valleys meet at the small central lantern. Ridge heights and the
    # shallow falls towards the surveyed eaves are illustrative.
    hub = (930.5, -85.8, 24.7)
    edges = [
        (901, -69, 21.5),
        (924, -59.9, 21.5),
        (934, -61, 21.5),
        (932, -70, 23.9),
        (937.6, -56.6, 21.5),
        (953.6, -72.6, 21.5),
        (954, -81.8, 21.5),
        (942, -84, 22.9),
        (936, -91, 23.6),
        (924.8, -100.4, 21.5),
        (914, -93, 21.5),
        (911, -77, 23.6),
    ]
    colours = (
        "787171",
        "70696a",
        "524f53",
        "60585a",
        "847879",
        "766b70",
        "665e63",
        "585255",
        "73696c",
        "837876",
        "60585c",
        "897e7c",
    )
    for a, b, colour in zip(edges, edges[1:] + edges[:1], colours, strict=True):
        quad([hub, a, b, hub], colour)
    # South classroom wing, east return and sheltered west entrance.
    for a, b, c, d, colour in [
        ((919.9, -114.7), (946.7, -110.1), (944.8, -98.9), (930, -89), "877979"),
        ((930, -89), (944.8, -98.9), (964.7, -95.5), (961.8, -85.2), "786d71"),
        ((961.8, -85.2), (964.7, -95.5), (971.4, -98), (976.3, -84.6), "86787a"),
        ((963, -83), (975.8, -83.1), (977.8, -72.8), (965, -75), "6a6066"),
        ((903.8, -80.3), (905.6, -107), (918.2, -95.6), (912, -78), "716569"),
    ]:
        quad([(*a, 21.5), (*b, 21.5), (*c, 21.96), (*d, 22.4)], colour)
    quad(
        [(919.9, -114.7, 21.52), (930, -89, 22.4), hub, (924.8, -100.2, 22.3)], "62595c"
    )
    for corners in (
        [(898, -73), (907.6, -76.8), (903.5, -70), (900.1, -68)],
        [(961.8, -85.2), (976.3, -84.6), (975.8, -83.1), (962.4, -81.7)],
    ):
        quad([(*p, 21.55) for p in corners], "736c6d")
    # Rooflight above the south wing.
    light = plane((934.5, -105, 22.19), east, north)
    light(-1.35, -1.35, 1.35, 1.35, "dedad0")
    light(-1.01, -1.01, 1.01, 1.01, "b5d1d6", 0.06)
    top = np.array(hub) + up * 1.28
    corner = np.array(hub) + up * 0.08
    for i, colour in enumerate(("dae9e6", "acc4c9", "6995a4", "8baeb9")):
        a, b = [east, north, -east, -north, east][i : i + 2]
        quad([corner + 1.95 * a, corner + 1.95 * b, top, top], colour)

    def facade(a, b, bays, *, hall=False, entrance=False):
        delta = np.subtract(b, a)
        width = np.linalg.norm(delta)
        along = np.array([*delta, 0]) / width
        out = np.cross(along, up)
        origin = np.array([*a, 0]) + out * 0.14
        wall = plane(origin, along, up)
        wall(0, 12.6, width, eave, "e3dfd1" if hall else "eee8d8")
        frame = plane(origin + out * 0.07, along, up)
        glass = plane(origin + out * 0.14, along, up)
        step = width / bays
        for i in range(bays):
            x = i * step
            foot = origin + along * (x + step / 2)
            grade = elevation(*pixel(foot[:2]))
            for level in [17.6] if hall or entrance else [14.2, 17.6]:
                low = max(grade + 0.66, level + 0.7)
                if low > level + 2.2:
                    continue
                frame(x + 0.21, low - 0.14, x + step - 0.21, level + 2.84, "8c4940")
                # Leave the mullion exposed between the panes. Overlapping
                # colours on one plane can fight for depth in close views.
                mid = x + step / 2
                for l, r in ((x + 0.34, mid - 0.07), (mid + 0.07, x + step - 0.34)):
                    glass(l, low, r, level + 2.25, "506b76")
                    glass(l, level + 2.25, r, level + 2.73, "93b5bc")
        frame(0, 20.98, width, 21.42, "64595a")
        if entrance:
            frame(1.1, 13.95, width - 1.1, 17.44, "864137")
            for x in np.linspace(1.3, width - 1.3, 5, endpoint=False):
                glass(x, 14.15, x + (width - 2.6) / 5 - 0.11, 17.2, "405861")
            plane(origin + up * 18.24, along, out)(0, 0, width, 2.4, "a19d95")
            fascia = plane(origin + out * 2.4, along, up)
            fascia(0, 17.22, width, 18.24, "fff8e9")
            for x in (0.5, width - 0.8):
                fascia(x, 13.85, x + 0.32, 17.22, "d7cdb9")
            sign = plane(origin + out * 2.44, along, up)
            for l, r, bottom, t in lettering("ALBERT SCHWEITZER SCHULE"):
                sign(
                    0.45 + l * (width - 0.9),
                    17.45 + 0.56 * bottom,
                    0.45 + r * (width - 0.9),
                    17.45 + 0.56 * t,
                    "585657",
                )

    facade((871.4, -74.8), (895.6, -79.2), 7, hall=True)
    facade((881.6, -49), (871.4, -74.8), 8, hall=True)
    facade((898, -73), (907.6, -76.8), 3)
    facade((904.1, -80.5), (904.5, -84.7), 2)
    facade((904.5, -84.7), (905.9, -84.4), 1)
    facade((905.9, -84.4), (906.1, -87.2), 1)
    facade((904.7, -87.4), (905.6, -98.5), 3)
    facade((905.6, -98.5), (906.9, -97.7), 1)
    facade((906.9, -97.7), (907.3, -100.9), 1)
    facade((905.9, -101), (906.2, -105.6), 2)
    facade((906.2, -105.6), (918.2, -95.6), 4)
    facade((918.2, -95.6), (924.9, -100.2), 3, entrance=True)
    facade((924.9, -100.2), (919.9, -114.7), 4)
    facade((919.9, -114.7), (946.7, -110.1), 8)
    facade((942.1, -83.1), (953.2, -81.4), 3)
    facade((944.8, -98.9), (964.7, -95.5), 6)
    facade((964.7, -95.5), (971.4, -98), 2)

    # Low timber platforms in the two sand areas.
    for centre in [(925, -48), (940, -41)]:
        base = np.array([*centre, elevation(*pixel(centre))])
        for x in (-1.25, 1):
            plane(base - north * 0.7, east, up)(x, 0, x + 0.25, 0.45, "73513f")
        plane(base - north * 0.8, east, up)(-1.6, 0.38, 1.6, 0.56, "805840")
        deck = plane(base + up * 0.56, east, north)
        for i in range(5):
            deck(-1.6, -0.8 + 0.32 * i, 1.6, -0.51 + 0.32 * i, "bc895a")
