"""The Berghof tank, the APEG yard and the neighbouring coachbuilder."""

import math
from functools import cache
from itertools import pairwise

import numpy as np
from industry_models import FRAME, Works
from raster import AZIMUTH
from sun import EAST, NORTH
from works_east_coach import coachworks


def panels(model, faces):
    """Share vertices and one draw record per paint within a small object."""
    groups = {}
    for corners, tint in faces:
        points, triangles = groups.setdefault(tuple(map(int, tint)), ({}, []))
        ids = [points.setdefault(tuple(p), len(points)) for p in corners]
        for i in range(1, len(ids) - 1):
            triangles.append([ids[0], ids[i], ids[i + 1]])
    for tint, (points, triangles) in groups.items():
        xyz = np.array(list(points)) @ model.axes + model.origin
        model.faces.append((xyz, triangles, np.array(tint, float), 0, 0, 0))


@cache
def dome():
    """The white circular cover south of the three older LoD2 tanks."""
    m = Works((1365.5, -1730.5), (1366.5, -1730.5), 40.16)
    angles = math.pi - AZIMUTH + np.arange(33) * math.tau / 32
    radial = np.column_stack((np.cos(angles), np.sin(angles)))
    radial[-1] = radial[0]
    light = np.array([-EAST, -NORTH, 1.0])
    light /= np.linalg.norm(light)
    faces = []

    def ring(r, z):
        return np.column_stack((r * radial, np.full(len(radial), z)))

    def shade(points, tint):
        points = np.asarray(points)
        normal = np.cross(points[1] - points[0], points[-1] - points[0])
        incidence = (normal @ light) / np.linalg.norm(normal)
        tone = 0.66 + 0.34 * round(incidence * 24) / 24
        faces.append((points, np.array(tint) * tone))

    # Centimetres above the centre. Sample both edges of the concrete on
    # the 10 m terrain grid and its two screen interpolations. The outer
    # edge falls more steeply on the left. Keep a 5 cm reveal above grade.
    def base(r, near, far):
        edge = ring(r, 0)
        edge[:, 2] = (np.array(near + far + near[:1]) + 5) / 100
        return edge

    foot = base(
        14.2,
        [33, -5, -30, -46, -60, -68, -76, -82, -83, -82, -77, -73, -66, -59, -48, -33],
        [-12, 12, 36, 57, 73, 86, 97, 103, 103, 107, 112, 115, 114, 106, 90, 65],
    )
    apron = base(
        15.25,
        [37, -3, -29, -47, -61, -70, -77, -84, -85, -84, -80, -78, -71, -63, -51, -36],
        [-14, 12, 38, 60, 77, 91, 102, 106, 108, 112, 117, 122, 121, 114, 98, 72],
    )
    for j in range(32):
        faces.append(([apron[j], apron[j + 1], foot[j + 1], foot[j]], (179, 178, 165)))
    a = foot
    for z, colour in (
        (0.62, (146, 153, 145)),
        (4.38, (201, 207, 191)),
        (4.53, (162, 171, 165)),
        (8.34, (204, 211, 199)),
        (8.62, (113, 132, 135)),
    ):
        b = ring(14.2, z)
        for j in range(16):
            shade([a[j], a[j + 1], b[j + 1], b[j]], colour)
        a = b
    # Fine joints in the precast base, with a continuous top ring.
    for j in range(1, 16, 2):
        x, y = radial[j]
        u, v = 14.23 * radial[j]
        shade(
            [
                (u - w * y, v + w * x, h)
                for w, h in (
                    (-0.045, 0.62),
                    (0.045, 0.62),
                    (0.045, 8.34),
                    (-0.045, 8.34),
                )
            ],
            (164, 174, 170),
        )
    m.roofs.append((2, [a[:-1] + m.origin]))

    # Radial profile from nDOM1 plus terrain. The outer skirt turns more
    # sharply than the crown. Each band joins the same meridians.
    white = (246, 245, 236)
    for r, z in ((13.2, 9.91), (11.3, 11.23), (8.4, 12.56), (5.1, 13.63), (2.4, 14.24)):
        b = ring(r, z)
        for j in range(32):
            shade([a[j], a[j + 1], b[j + 1], b[j]], white)
        a = b
    for j in range(32):
        shade([a[j], a[j + 1], np.array([0, 0, 14.53])], white)
    panels(m, faces)
    return m


def parked(m, x, y, z, angle, paint, wagon):
    """Reuse the 4.4 m traffic body, omitting the unseen wheels and bodywork."""
    from traffic import car_faces

    car = Works((x, y), (x + math.cos(angle), y + math.sin(angle)), z)
    eye = -math.sin(car.bearing), -math.cos(car.bearing)
    faces = []

    def face(corners, tint):
        points = np.asarray(corners)
        if np.ptp(points[:, 0]) > 0 and np.max(points[:, 1] * eye[1]) < 0:
            return
        if np.ptp(points[:, 0]) == 0 and points[0, 0] * eye[0] < 0:
            return
        faces.append((points, tint))

    car_faces(angle, tuple(bytes.fromhex(paint)), wagon, face, detailed=False)
    panels(car, faces)
    car.top(-2.01, -0.81, 2.01, 0.81, 0, "817f78")
    m.faces.extend(car.faces)


def stock():
    """Three rows from the DOP20. Keep the wide drive on the east open."""
    from vehicle_yard import PAINT, PITCH

    # Heights at the first bay, the low point and the end of each row.
    for k, (x, y, bays, start, low, end) in enumerate(
        (
            (823.65, -1839.3, "1.2..3145243", 15.51, 15.51, 15.59),
            (829.36, -1839.7, "425314421254", 15.52, 15.43, 15.50),
            (837.17, -1840.1, "35.412.4624", 15.45, 15.36, 15.39),
        )
    ):
        for i, colour in enumerate(bays):
            if colour == ".":
                continue
            angle = math.radians(-3 if k != 2 else -16)
            if (i + k) % 4:
                angle += math.pi
            z = np.interp(i, [0, 8, len(bays) - 1], [start, low, end])
            stop = ((k + i * 2) % 5 - 2) * 0.11
            yield (
                x - 0.13 * i + stop,
                y - PITCH * i,
                z,
                angle,
                PAINT[int(colour) - 1],
                (k + i) % 3 == 1,
            )


@cache
def automarket():
    m = Works((833.69, -1827.8), (854.25, -1828.95), 15.55)
    red = "af3936"
    # The survey base follows the north end, 1.25 m below the south door.
    # The 10 m grid drops 32 cm at the eastern end and crests just before
    # the door. Give each strip a shared threshold and a 5 cm reveal.
    edges = (-1.32, 7.86, 12.75, 16.9, 20.66)
    grades = (
        (-4.85, (0, -3, -5, -6, -36)),
        (-1.1, (1, 4, 3, 2, -30)),
        (0, (0, 2, 1, 1, -31)),
    )
    for (y, front), (back, rear) in pairwise(grades):
        for i, (x, right) in enumerate(pairwise(edges)):
            m.face(
                [
                    (x, y, (front[i] + 5) / 100),
                    (right, y, (front[i + 1] + 5) / 100),
                    (right, back, (rear[i + 1] + 5) / 100),
                    (x, back, (rear[i] + 5) / 100),
                ],
                "c1bfb5" if i == 1 else "b8b6aa",
            )
    for y, start, end, stop in ((0, 0.05, 28, -0.06), (28, -0.06, 31.7, -0.13)):
        m.face(
            [(-1.32, y, start), (0, y, start), (0, end, stop), (-1.32, end, stop)],
            "b8b6aa",
        )
    m.top(7.86, -4.72, 12.75, -4.54, 0.05, "858984")
    m.south(0, -0.09, -1.26, 20.59, 5.41, "dfdfd6")
    m.face([(0, -0.09, 4.15), (20.59, -0.09, 4.15), (10.42, -0.09, 6)], "dfdfd6")
    for x in (0.81, 13.58):
        m.ribbon(x, -0.16, 0.65, 6.27, 2.55, 4)
        m.south(x, -0.18, 3.34, 6.27, 0.19, red)
    m.shutter(8.12, -0.18, 4.38, 3.72, FRAME)
    m.sign("APEG", 7.59, -0.24, 4.32, 5.51, 0.98, red)
    m.west(-0.09, 0, -1.26, 47.83, 5.37, "c1c6c2")
    m.west(-0.14, 0, 3.85, 47.83, 0.31, FRAME)
    for bay in range(8):
        y = 0.58 + 5.83 * bay
        m.west(-0.16, y, 0.34, 5.15, 2.68, FRAME)
        for j in range(3):
            m.west(-0.22, y + 0.13 + j * 1.67, 0.48, 1.54, 2.4, "577785")
        m.west(-0.26, y, 3.22, 5.15, 0.17, red)
    for place in stock():
        parked(m, *place)
    return m


# The tank is attached to the surveyed neighbour on the same terrain level.
BUILDINGS = {1377075190: dome, 641072255: coachworks, 217607686: automarket}
