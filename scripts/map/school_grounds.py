"""Kißlegg schools and sports ground. DOP20 registration: docs/rendering.md."""

import albert_schweitzer
import numpy as np
from raster import project
from shapely import LineString, Point, Polygon, box
from shapely.affinity import affine_transform

# Unlike the other pitches the OSM polygon encloses the running lanes too.
# These are the four painted corners inside it, clockwise from the north-west.
FIELD = [(644.2, 17.4), (749.1, 22.2), (752.1, -43.7), (647.2, -48.5)]
CLAY, SAND, WHITE = "#c87960", "#ead4a6", "#fff4db"


def surfaces():
    """Metric layout along the common bearing of the field and the courts."""
    marks = []

    def area(tone, shape, x, y):
        marks.append(
            (tone, affine_transform(shape, [0.999, -0.046, 0.046, 0.999, x, y]))
        )

    def stripe(a, b, x, y, width=0.09, colour=WHITE):
        area(colour, LineString([a, b]).buffer(width / 2, cap_style="flat"), x, y)

    # Six sprint lanes. Start, intermediate ticks and finish are visible in DOP20.
    x, y = 653, 24.9
    area(
        CLAY,
        Polygon(
            [
                (-19, -4),
                (-19, 3.8),
                (115, 3.8),
                (115, -6),
                (111, -12),
                (104, -4),
                (-10, -4),
                (-18, -9),
            ]
        ),
        x,
        y,
    )
    for i in range(7):
        v = (i - 3) * 1.22
        stripe((0, v), (115, v), x, y)
        if i < 6:
            for u in (1, 2, 3, 10, 30, 50, 70, 90, 110):
                stripe((u, v), (u, v + 0.42), x, y)
    for u in (0, 100, 115):
        stripe((u, -3.66), (u, 3.66), x, y, 0.16)

    # Western throwing fan, two concrete rings and landing mats.
    x, y = 640.6, -16.3
    area(CLAY, Point(18, 0).buffer(39) & box(-22, -33, 0, 33), x, y)
    for side in (-1, 1):
        for r, tone in ((1.24, WHITE), (1.09, "#b2ada0")):
            area(tone, Point(-4, side * 24).buffer(r, 12), x, y)
        for v in (-1, 1):
            stripe((-3, side * 24), (0, side * 24 + v * 1.45), x, y)
        area("#82969c", box(-4, side * 15 - 3, 0, side * 15 + 3), x, y)
    for v in (-2, 2):
        stripe((-20, v), (0, v), x, y)

    # Eastern runway, take-off board and sand pit.
    x, y = 757.4, -10.6
    area(CLAY, box(-3, -22, 3, 22), x, y)
    area(SAND, box(-3.2, 22, 3.2, 30), x, y)
    for u in (-2.8, -0.94, 0.94, 2.8):
        stripe((u, -22), (u, 22), x, y)
    stripe((-2.8, 20.5), (2.8, 20.5), x, y, 0.26)

    # Southern all-weather and beach courts. Line patterns are illustrative.
    x, y = 732, -71.7
    area(CLAY, box(-23.5, -14.9, 23.5, 14.9), x, y)
    for w, h, tone in ((20, 10, WHITE), (14, 7.5, "#f7ca79")):
        edge = box(-w, -h, w, h)
        area(tone, edge - edge.buffer(-0.1), x, y)
    stripe((0, -10), (0, 10), x, y)
    for u in (-14, 0, 14):
        disc = Point(u, 0).buffer(3, 20)
        area(WHITE, disc - disc.buffer(-0.1), x, y)
    for side in (-1, 1):
        for v in (-3, 3):
            stripe((side * 14, v), (side * 20, v), x, y)
    x, y = 765.8, -67.7
    area(SAND, box(-8.9, -14, 8.9, 14), x, y)
    court = box(-4, -8, 4, 8)
    area("#517b98", court - court.buffer(-0.12), x, y)
    # Pavers below the covered walk and a curved planting island in the yard.
    area("#c9bfab", box(-25, -3.7, 25, 3.7), 828, 4.1)
    area("#54493e55", box(-15.9, -1.65, 15.9, 1.65), 835.9, 7.4)
    # Deck in front of the south wing, between the yard and the garden.
    area("#c2b5a6", box(-6.3, 11, 0, 22.8), 820.98, -34.42)
    bed = Polygon([(795, -4), (810, -5), (803, -9), (797, -16), (794, -21)])
    marks.extend([("#d6ceb7", bed.buffer(0.5)), ("#91ae70", bed)])
    return marks


def _west_end(quad, plane, east, north, up):
    """South wing as seen from the pitches in the school's drone photograph."""
    # The cladding follows the sloping eave for the full 29 m wall.
    base = np.array([820.98, -34.42, 13.71]) - 0.15 * east
    end = base + 28.95 * north
    quad(
        [base - 0.17 * up, end, end + 5.84 * up, base + 8.34 * up],
        "9f8876",
    )
    seams = plane(base - 0.03 * east, north, up)
    for z in np.arange(0.5, 8, 0.57):
        seams(0, z, min(28.95, (8.25 - z) / 0.087), z + 0.05, "866f61")

    # Dark glazing facing the deck, with no projecting entrance roof.
    frames = plane(base - 0.05 * east, north, up)
    frames(11, 0.22, 22.8, 3.24, "493f3b")
    glass = plane(base - 0.08 * east, north, up)
    for a in np.linspace(11.13, 20.78, 6):
        glass(a, 0.34, a + 1.81, 3.12, "485761")
    glass(8.35, 3.35, 10.77, 6.05, "404e57")

    # The stair rises northwards to a small landing beside the glazing.
    run, rise, count = 0.28, 0.18, 19
    foot = base + 2.93 * north - 0.07 * up
    tread = plane(foot, north, -east)
    for i in range(count):
        tread(i * run, 0, (i + 1) * run, 1.4, "babbb4", (i + 1) * rise)
    length = run * count
    landing = foot + length * north + rise * count * up
    plane(landing, north, -east)(0, 0, 2.64, 1.4, "bfc2bd")
    side = plane(landing - 1.4 * east, north, up)
    side(0, -0.2, 2.64, 0, "686663")
    side(0, 0.94, 2.64, 1, "c4c6c3")
    side(2.58, 0, 2.64, 1, "a7aaa7")
    plane(landing + 2.64 * north, -east, up)(0, 0.94, 1.4, 1, "c4c6c3")
    rail = plane(foot - 1.4 * east, north + up * (rise / run), up)
    rail(0, -0.2, length, 0.08, "77736d")
    rail(0, 0.94, length, 1, "c4c6c3")
    for n in np.linspace(0, length - 0.06, 4):
        rail(n, 0, n + 0.06, 1, "a7aaa7")


def details():
    """Small coloured faces for the regional depth pass, in survey metres."""
    from venue_survey import elevation, pixel

    faces = []

    def quad(points, colour):
        x, y, z = np.array(points).T
        u, v = project(x, y, z)
        faces.append((np.column_stack((u, v, z, 0 * u)), list(bytes.fromhex(colour))))

    def plane(origin, along, up):
        def panel(a, b, c, d, colour, offset=0):
            quad(
                [
                    origin + np.array(along) * i + np.array(up) * j + [0, 0, offset]
                    for i, j in ((a, b), (c, b), (c, d), (a, d))
                ],
                colour,
            )

        return panel

    east = np.array([0.999, 0.046, 0])
    north = np.array([-0.046, 0.999, 0])
    up = np.array([0, 0, 1])
    # Each array follows its own surveyed roof plane, including the two
    # sloping legs of the L. Leave the light wells and central roof clear.
    for origin, width, length, slope, rows in (
        ((821.5, -33.9, 22.23), 53.5, 9.2, -0.087, 6),
        ((821, -21.2, 21.10), 17.4, 14.8, -0.085, 10),
        ((805.6, 16.9, 23.43), 44.6, 20, 0, 13),
        ((863.1, -18.3, 21.9), 33.2, 14.8, 0, 10),
        ((862.35, -3.05, 21.9), 8, 19.5, 0, 13),
        ((887.9, -1.87, 21.9), 7.7, 19.5, 0, 13),
        ((861.45, 16.95, 21.9), 33.2, 6.3, 0, 4),
    ):
        panel = plane(origin, east, north + up * slope)
        panel(0, 0, width, length, "445972")
        for i in range(rows + 1):
            y = i * length / rows
            panel(0, y, width, y + 0.09, "acbcc1", 0.04)
        for x in np.linspace(0, width, round(width / 2) + 1):
            panel(x, 0, x + 0.07, length, "8499ab", 0.05)

    _west_end(quad, plane, east, north, up)
    # Classroom windows and projecting sills.
    for origin, along, outward, bays in (
        ((820.98, -34.42, 13.71), east, -north, 18),
        ((862.54, -19.06, 13.71), north, -east, 13),
    ):
        front = np.array(origin) + 0.15 * outward
        wall = plane(front, along, up)
        glass = plane(front + 0.05 * outward, along, up)
        trim = plane(front + 0.11 * outward, along, up)
        for row in (0, 1):
            base = row * 3.15
            wall(0, base, bays * 3, base + 3.14, "e6ddc9")
            for i in range(bays):
                a = i * 3
                bottom = base + 0.95
                if not row:
                    # The ground rises towards the north end of the east wing.
                    ends = (front + along * u for u in (a + 0.18, a + 2.82))
                    grade = max(elevation(*pixel(pt[:2])) for pt in ends)
                    bottom = max(bottom, grade - front[2] + 0.16)
                glass(
                    a + 0.18,
                    bottom,
                    a + 2.82,
                    base + 2.72,
                    "617b85",
                )
                trim(a + 0.2, base + 2.2, a + 2.8, base + 2.69, "96b7bf")
                trim(a + 1.38, bottom, a + 1.49, base + 2.72, "ede3c9")
                trim(
                    a,
                    base + 2.85,
                    a + 3,
                    base + 3.14,
                    "bd593f" if i % 4 == 0 else "ac9069",
                )
        if bays == 18:
            # Close off the generic third row of windows below the high eave.
            wall(0, 6.28, 54, 8.29, "ddd2b9")
            trim(0, 7.88, 54, 8.25, "9e795c")

    # Hall arcade, clerestory and south-facing columns.
    front = np.array([819.24, 8.5, 13.95])
    wall = plane(front, east, up)
    wall(0, 0, 31.7, 8.9, "c3b9a2")
    panel = plane(front - north * 0.08, east, up)
    for i in range(10):
        panel(3.16 * i, 5.2, 3.16 * i + 3, 8.45, "709197")
        panel(3.16 * i, 0, 3.16 * i + 3, 3, "495857")
    plane(front + up * 3.45, east, -north)(0, 0, 31.7, 4.4, "a69e8c")
    fascia = plane(front - north * 4.4, east, up)
    fascia(0, 3.1, 31.7, 3.45, "eaead9")
    for i in range(8):
        a = i * 4.47
        fascia(a, 0, a + 0.36, 3.1, "d8ccae")
        plane(front - north * 4.4 + east * a, north, up)(0, 0, 0.45, 3.1, "938672")

    # Beach net secured outside the touchlines.
    centre = (765.8, -67.7)
    net = plane((*centre, elevation(*pixel(centre))), east, up)
    for x in (-4.65, 4.65):
        net(x - 0.08, 0, x + 0.08, 2.44, "35788a")
    for z in np.arange(1.15, 2.2, 0.19):
        net(-4.65, z, 4.65, z + 0.035, "6f6454")
    for x in np.arange(-4.6, 4.6, 0.28):
        net(x, 1.15, x + 0.035, 2.2, "6f6454")
    net(-4.65, 2.15, 4.65, 2.28, "fff6da")
    albert_schweitzer.building(quad, plane)
    return faces
