"""Freight, recycling skips and parked cars on the surveyed Zaisenhofen aprons."""

import math
from itertools import chain

import numpy as np
from civic_models import Model
from farm_bays import Yard, rgb
from works_east import panels, parked

WEST, EAST = (565, 5290), (567, 5290)
RED, TEAL = rgb("c65845"), rgb("48949e")
IVORY, SILVER = rgb("eeeadd"), rgb("cad2d0")
STEEL, FRAME = rgb("849297"), rgb("44505a")
TYRE, GLASS = rgb("383c3d"), rgb("486672")
LAMP, AMBER = rgb("f6dfaa"), rgb("e7a55b")


class Equipment(Yard):
    """X points along the vehicle toward the cab. Y runs across its axles."""

    def __init__(self, x, y, angle, elevation):
        super().__init__({"centre": (x, y), "angle": angle}, elevation)
        self.angle = math.radians(angle)
        self.mesh = Model((x, y, 0), self.angle)
        self.plates = []
        self.end, self.side = np.sign(self.view)
        self.end_tone, self.side_tone = 0.81 + 0.23 * self.light * np.sign(self.view)

    def supports(self, rear, front):
        # Keep each rigid body planar even at the break in slope at the
        # south kerb. A drawbar trailer rests on a separate pair of axles.
        feet = np.array([(x, y) for x in (rear, front) for y in (-1, 1)])
        ground = self.elevation(*(feet @ self.basis + self.centre).T)
        plane = np.column_stack((feet, np.ones(4)))
        self.grade = np.linalg.lstsq(plane, ground, rcond=None)[0]

    def face(self, corners, tint):
        points = np.array(corners, float)
        points[:, 2] += points[:, :2] @ self.grade[:2] + self.grade[2]
        self.plates.append((points, tint))

    def flank(self, a, b, y, lo, hi, tint):
        y *= self.side
        self.face([(a, y, lo), (b, y, lo), (b, y, hi), (a, y, hi)], tint)

    def cross(self, x, a, b, lo, hi, tint):
        self.face([(x, a, lo), (x, b, lo), (x, b, hi), (x, a, hi)], tint)

    def lid(self, a, b, y0, y1, z, tint):
        self.face([(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], tint)

    def model(self, seed, shadows):
        panels(self.mesh, self.plates)
        self.plates.clear()
        self.faces = [
            (xyz, triangles, tint) for xyz, triangles, tint, *_ in self.mesh.faces
        ]
        points = np.vstack([p for p, _, _ in self.faces])
        if not np.isfinite(points).all():
            raise ValueError(f"Missing terrain under yard object at {self.centre}")
        for bounds, poly in self.shadows:
            shadows.add(bounds, poly)
        return seed, self, points[:, 2].min(), points[:, 2].max()

    def shell(self, a, b, w, lo, hi, tint, roof=None):
        end = b if self.end > 0 else a
        self.flank(a, b, w, lo, hi, tint * self.side_tone)
        self.cross(end, -w, w, lo, hi, tint * self.end_tone)
        self.lid(a, b, -w, w, hi, tint if roof is None else roof)

    def axle(self, x, r=0.51, track=1.21):
        # The visible sidewall, recessed hub, and tread wrapping the
        # underside. The tread still reads when the row faces away.
        y = track * self.side
        ground = self.elevation(*(np.array([x, y]) @ self.basis + self.centre))
        z = r + ground - np.dot((x, y, 1), self.grade)
        angle = np.arange(12) * math.tau / 12
        c, s = np.cos(angle), np.sin(angle)
        ring = np.column_stack((x + r * c, np.full(12, y), z + r * s))
        self.face(ring, TYRE)
        self.face(
            [
                (x + 0.48 * r * u, y * 1.02, z + 0.48 * r * v)
                for u, v in zip(c[::2], s[::2])
            ],
            SILVER * 0.8,
        )
        for k in (0, 9, 10, 11) if self.end > 0 else (5, 6, 7, 8):
            a, b = ring[k], ring[(k + 1) % 12]
            width = [0, self.side * r * 0.68, 0]
            self.face([a, b, b - width, a - width], TYRE * 0.76)


def cab(m, nose, paint, low_roof=None):
    """Forward-control cab with either a low cap or a raised roof fairing."""
    back = nose - 2.36
    top = 2.84 if low_roof is None else 2.56
    m.shell(back, nose, 1.18, 0.86, 1.94, paint)
    if low_roof is None:
        m.shell(back, nose - 0.23, 1.11, top, 3.42, paint)
        m.shell(back + 0.06, nose - 0.48, 1.04, 3.42, 3.76, paint * 1.06)
        m.lid(back + 0.78, back + 1.22, -0.37, 0.37, 3.78, paint * 0.71)
    else:
        m.shell(back, nose - 0.23, 1.16, top, 2.70, low_roof)
    y = m.side * 1.16
    m.face(
        [(back, y, 1.94), (nose, y, 1.94), (nose - 0.23, y, top), (back, y, top)],
        paint * m.side_tone,
    )
    m.face(
        [
            (x, m.side * 1.18, z)
            for x, z in (
                (back + 0.56, 1.99),
                (nose - 0.16, 1.99),
                (nose - 0.36, top - 0.09),
                (back + 0.56, top - 0.09),
            )
        ],
        GLASS,
    )
    m.flank(nose - 0.41, nose - 0.23, 1.34, 2.08, top - 0.22, FRAME)
    m.cross(nose - 0.27, m.side * 1.16, m.side * 1.34, top - 0.39, top - 0.27, FRAME)
    m.flank(back + 0.12, nose - 0.18, 1.19, 1.12, 1.22, paint * 0.7)
    m.flank(back + 0.48, back + 0.78, 1.21, 1.73, 1.81, FRAME)
    m.face(
        [
            (nose, -1.16, 1.94),
            (nose, 1.16, 1.94),
            (nose - 0.23, 1.16, top),
            (nose - 0.23, -1.16, top),
        ],
        GLASS,
    )
    if m.end > 0:
        m.cross(nose + 0.02, -0.75, 0.75, 1.03, 1.75, FRAME)
        for z in (1.13, 1.42, 1.65):
            m.cross(nose + 0.04, -0.68, 0.68, z, z + 0.065, STEEL)
        for side in (-1, 1):
            m.cross(nose + 0.02, 0.81 * side, 1.11 * side, 1.04, 1.29, LAMP)
    else:
        m.cross(back, -1.16, 1.16, 1.94, top, paint * m.end_tone)
    m.shade(back, nose, -1.16, 1.16, 3.67 if low_roof is None else 2.70)


def load_body(m, a, b, accent, *, height=3.92):
    """Closed neutral body, with its visible sill and paired rear shutters."""
    width = 1.265
    m.shell(a, b, width, 1.16, height, SILVER, IVORY)
    m.flank(a, b, 1.28, 1.19, 1.93, accent * m.side_tone)
    m.flank(a, b, 1.28, height - 0.13, height, STEEL)
    for x in (a + 0.14, b - 0.27):
        m.flank(x, x + 0.13, 1.285, 1.19, height - 0.13, IVORY * 0.85)
        m.flank(x, x + 0.21, 1.28, 1.04, 1.14, AMBER)
    for y in (-1.20, 1.11):
        m.lid(a, b, y, y + 0.09, height + 0.035, SILVER)
    if m.end < 0:
        m.cross(a - 0.02, -1.20, 1.20, 1.23, height - 0.12, IVORY * m.end_tone)
        m.cross(a - 0.04, -0.04, 0.04, 1.23, height - 0.12, STEEL)
        m.cross(a - 0.02, -1.18, 1.18, 0.78, 1.16, FRAME)
        for sign in (-1, 1):
            m.cross(a - 0.04, 0.34 * sign, 0.44 * sign, 1.37, height - 0.24, STEEL)
            m.cross(a - 0.04, 0.68 * sign, 1.08 * sign, 0.86, 1.03, RED)
    m.shade(a, b, -width, width, height)


def landing_legs(m, x):
    for y in (-1, 1):
        m.cross(x, y * 0.77, y * 0.94, -0.03, 1.13, FRAME)
        m.flank(x - 0.17, x, y * 0.94, -0.03, 1.13, STEEL)


def semi(m, paint=None, *, open_deck=False):
    """A 13.55 m trailer, coupled to a tractor or standing on both legs."""
    a = -8.17 if paint is not None else -6.775
    b = a + 13.55
    m.supports(a + 3.88, b - 1.64)
    m.shell(a, b, 1.07, 0.74, 1.16, FRAME)
    m.flank(a + 6.32, b - 3.32, 1.09, 0.51, 0.98, STEEL)
    m.flank(a + 6.32, b - 3.32, 1.11, 0.68, 0.78, FRAME)
    for x in (a + 2.57, a + 3.88, a + 5.19):
        m.axle(x)
    if open_deck:
        m.shell(a, b, 1.25, 1.16, 1.34, STEEL, rgb("9c8974"))
        for y in (-1.20, 1.09):
            m.lid(a, b, y, y + 0.11, 1.36, SILVER)
        for x in (a + 0.24, b - 0.71):
            m.lid(x, x + 0.47, -1.21, 1.21, 1.36, SILVER)
        m.shade(a, b, -1.25, 1.25, 1.34)
    else:
        load_body(m, a, b, paint if paint is not None else STEEL)
    if paint is None:
        landing_legs(m, b - 1.64)
    else:
        m.supports(b - 1.64, b + 1.47)
        m.shell(b - 2.63, b + 2.8, 1.12, 0.61, 0.96, paint)
        m.axle(b - 1.64)
        m.axle(b + 1.47)
        cab(m, b + 2.80, paint)


def rigid(m, paint, low_roof=None, *, drawbar=False):
    """Rigid three-axle box truck, optionally towing a centre-axle trailer."""
    rear = -0.72 if drawbar else -4.92
    front = rear + 9.91
    m.supports(rear + 2.46, front - 1.27)
    m.shell(rear, front, 1.12, 0.66, 1.16, FRAME)
    m.flank(rear + 4.12, front - 2.62, 1.13, 0.52, 1.12, STEEL)
    for x in (rear + 1.78, rear + 3.14, front - 1.27):
        m.axle(x)
    load_body(m, rear, front - 2.57, paint)
    cab(m, front, paint, low_roof)
    if drawbar:
        m.supports(-6.40, -4.12)
        m.shell(-9.24, -1.82, 1.1, 0.77, 1.16, FRAME)
        m.shell(-1.82, rear, 0.16, 0.76, 0.96, STEEL)
        for x in (-5.91, -4.60):
            m.axle(x)
        load_body(m, -9.24, -1.82, paint)


def road_train(m, paint):
    rigid(m, paint, drawbar=True)


def short_body(m):
    m.supports(-0.66, 3.1)
    m.shell(-3.7, 3.7, 1.1, 0.77, 1.16, FRAME)
    for x in (-0.66, 0.66):
        m.axle(x)
    landing_legs(m, 3.1)
    load_body(m, -3.7, 3.7, STEEL)


def on_trestles(m):
    m.supports(-2.45, 2.45)
    landing_legs(m, -2.45)
    landing_legs(m, 2.45)
    load_body(m, -3.05, 3.05, STEEL, height=3.45)


def flatbed(m):
    semi(m, open_deck=True)


def van(m, length=6.0, height=2.39):
    """The high-roof van and two shorter panel vans with a raked windscreen."""
    rear, nose = -length / 2, length / 2
    post, roof, bonnet = nose - 1.96, nose - 1.39, nose - 0.53
    belt, width = min(1.24, height * 0.55), 0.90 if length < 5 else 0.97
    axles = -1.91 * (length / 6), 1.84 * (length / 6)
    m.supports(*axles)
    m.shell(rear, nose - 0.03, width, 0.38, belt, IVORY)
    m.shell(rear, post, width, belt, height, IVORY)
    m.lid(post, roof, -width, width, height, IVORY)
    m.face(
        [
            (roof, -width, height),
            (roof, width, height),
            (bonnet, width, belt),
            (bonnet, -width, belt),
        ],
        GLASS,
    )
    m.face(
        [
            (x, m.side * width, z)
            for x, z in ((post, belt), (bonnet, belt), (roof, height), (post, height))
        ],
        IVORY,
    )
    m.face(
        [
            (x, m.side * (width + 0.03), z)
            for x, z in (
                (post - 0.28, belt + 0.03),
                (bonnet - 0.20, belt + 0.03),
                (roof - 0.05, height - 0.21),
                (post - 0.28, height - 0.21),
            )
        ],
        GLASS,
    )
    m.flank(rear, nose - 0.08, width + 0.02, 0.69, 0.82, FRAME)
    if m.end > 0:
        m.cross(nose, -0.63, 0.63, 0.63, 1.06, FRAME)
        for side in (-1, 1):
            m.cross(nose, 0.66 * side, 0.9 * side, 0.88, 1.07, LAMP)
    else:
        m.cross(rear - 0.02, -0.04, 0.04, 0.54, height - 0.05, STEEL)
        for side in (-1, 1):
            m.cross(
                rear - 0.02,
                (width - 0.26) * side,
                (width - 0.05) * side,
                0.67,
                1.22,
                RED,
            )
    for x in axles:
        m.axle(x, 0.32 if length < 5 else 0.36, width + 0.05)
    m.shade(rear, nose - 0.26, 0.02 - width, width - 0.02, height - 0.03)


def container(m, paint, height, fill, length=6.9, freeboard=0.48):
    """The far walls remain visible inside an open roll-off container."""
    a, b = -length / 2, length / 2
    m.supports(a, b)
    rim = paint * 1.15
    end = b * m.end
    m.flank(a, b, 1.15, -0.07, height, paint * m.side_tone)
    m.cross(end, -1.15, 1.15, -0.07, height, paint * m.end_tone)
    for x in np.linspace(a + 0.06, b - 0.19, 5):
        m.flank(x, x + 0.13, 1.19, 0.12, height, paint)
    for y in (-1.09, -0.06, 0.96):
        m.cross(end + m.end * 0.04, y, y + 0.13, 0.12, height, paint)
    m.cross(end + m.end * 0.05, -1.12, 1.12, height - 0.17, height - 0.04, rim)
    m.cross(end + m.end * 0.05, -1.1, 1.1, 0.11, 0.24, paint * 0.66)
    if fill == "lid":
        m.lid(a, b, -1.15, 1.15, height, rim)
        for x in (a + 0.12, -0.06, b - 0.24):
            m.lid(x, x + 0.12, -1.15, 1.15, height + 0.04, paint)
    else:
        z = height - freeboard if fill else 0.15
        m.lid(a, b, -1.15, 1.15, z, rgb(fill) * 0.6 if fill else paint * 0.50)
        m.flank(a, b, -1.15, z, height, paint * 0.72)
        m.cross(-end, -1.15, 1.15, z, height, paint * 0.65)
        for y in (-1.2, 1.06):
            m.lid(a, b, y, y + 0.14, height + 0.02, rim)
        for x in (a, b - 0.14):
            m.lid(x, x + 0.14, -1.15, 1.15, height + 0.02, rim)
        if fill:
            # Faceted heaps inside the lip, with the longer fragments at an angle.
            for i, (t, y) in enumerate(
                ((0.16, 0.35), (0.28, -0.41), (0.47, 0.28), (0.66, -0.36), (0.79, 0.35))
            ):
                x = a + t * length
                tip = (x + y, y + 0.08, height + 0.03 - freeboard * (i % 3) / 4)
                edges = (
                    (x - 0.78, y - 0.46, z),
                    (x + 0.84, y - 0.66, z),
                    (x + 0.51, y + 0.58, z),
                    (x - 0.82, y + 0.72, z),
                )
                for k, point in enumerate(edges):
                    m.face(
                        [point, edges[k - 1], tip],
                        rgb(fill) * (1 - 0.11 * ((i + k) % 4)),
                    )
    m.shade(a, b, -1.15, 1.15, height)


def stock(m, length, height):
    """Pale strapped bundles separated by narrow horizontal joints."""
    a, b = -length / 2, length / 2
    m.supports(a, b)
    m.shell(a, b, 0.88, -0.05, height, IVORY)
    for z in np.arange(0.13, height - 0.2, 0.54):
        m.flank(a, b, 0.90, z, z + 0.07, STEEL)
        m.cross((b + 0.02) * m.end, -0.88, 0.88, z, z + 0.07, STEEL)
    for x in (a + 0.57, b - 0.67):
        m.lid(x, x + 0.1, -0.89, 0.89, height + 0.025, STEEL)
        m.flank(x, x + 0.1, 0.92, 0.07, height, STEEL)
    m.shade(a, b, -0.89, 0.89, height)


def freight():
    # Friedrich-List-Straße 20. Roof centres and directions from DOP20,
    # including two drawbar sets and one semi in front of the hall.
    yield 1013.85, -1989.46, 169, road_train, RED
    yield 1011.65, -1992.90, 168, road_train, RED
    yield 1007.65, -1996.20, 167, semi, RED
    # The cab ends line up along the slant of the southern apron.
    yield 978.45, -2056.24, 87.6, road_train, RED
    yield 982.15, -2056.95, 86.5, road_train, TEAL
    yield 985.95, -2056.08, 86.8, semi, RED
    yield 989.50, -2057.50, 87.5, semi, RED
    yield 993.16, -2057.68, 87.4, semi, RED
    yield 996.70, -2058.15, 87.0, semi, RED
    yield 1000.27, -2060.92, 86.8, road_train, TEAL
    yield 1004.11, -2059.93, 86.4, semi, RED
    yield 1007.58, -2061.61, 86.1, road_train, RED
    yield 1011.17, -2062.63, 87.3, road_train, RED
    yield 1014.73, -2062.95, 86.8, road_train, RED
    yield 1018.50, -2062.44, 86.6, semi, RED
    yield 1022.03, -2063.60, 86.9, semi, RED
    # Leave the measured crown at (1027.9, -2078.4) clear of the last roof.
    yield 1025.01, -2069.77, 87.2, semi
    yield 1025.76, -2058.64, 85.8, short_body
    yield 1026.50, -2050.26, 87.5, short_body
    yield 1030.84, -2055.50, -92, van
    yield 1030.20, -2062.56, -92, van

    # South of number 28. Only four of the seven diagonal trailers
    # reach 4 m in nDOM1. Keep the low open decks between them.
    yield 1135.53, -2025.06, 31.6, semi
    yield 1136.32, -2028.95, 31.6, flatbed
    yield 1137.27, -2032.84, 31.6, semi
    yield 1137.67, -2036.95, 31.0, semi
    yield 1138.31, -2040.77, 31.3, flatbed
    yield 1138.88, -2044.68, 31.6, flatbed
    yield 1139.61, -2048.62, 31.6, semi
    yield 1156.95, -2040.55, 98.5, road_train, RED
    yield 1164.90, -2023.16, 98.6, semi
    yield 1166.83, -2012.04, 99.3, short_body
    yield 1144.45, -1988.90, 99.1, semi
    yield 1143.38, -2001.31, -81.9, rigid, RED
    # DOP20 shows a red collar and white cab roof. nDOM1 drops to
    # 2.7 m at the east end of this otherwise full-height truck.
    yield 1116.23, -2024.40, 11.8, rigid, RED, IVORY
    yield 1102.05, -1961.56, 7.4, on_trestles
    yield 916.93, -1918.46, -94, van
    yield 916.25, -1938.57, -3, van

    # South of the roastery. The three white vans face the open east aisle.
    yield 903.00, -2035.10, -93.5, semi
    yield 892.40, -2045.17, 1.0, van, 4.60, 1.72
    yield 892.35, -2048.36, -1.5, van, 4.60, 1.78
    yield 892.84, -2051.37, -1.0, van, 5.55, 2.08


def stores():
    rust, ochre, slate = rgb("994b41"), rgb("c08d57"), rgb("617984")
    # Pale 2.67 m high rectangle against the south end of the mbk hall.
    yield 1002.77, -1937.74, -2, container, SILVER, 2.63, "lid", 6.14
    # Wertstoffhof. Two different banks, with a clear drive between.
    # DOP20 shows two closed lids at the west end and a low open load
    # at the east end. The smoothed nDOM1 surface bridges the empty skips.
    for i, body in enumerate(
        (
            (2.75, "lid"),
            (2.48, "lid"),
            (2.19, None),
            (2.19, "a58b75"),
            (2.19, None),
            (2.19, "ded5bf"),
            (2.19, None),
            (2.19, "c4c7bc"),
            (2.19, "9c917d"),
            (1.15, "b3ab8b", 6.90, 0.20),
        )
    ):
        yield 927.95 + i * 3.80, -2027.49 - 0.21 * i, 87, container, rust, *body
    for x, y, fill in (
        (943.10, -2055.75, "lid"),
        (946.38, -2056.02, "lid"),
        (949.28, -2056.28, None),
        (952.21, -2056.50, "lid"),
    ):
        yield x, y, 86, container, rust, 2.67, fill
    yield 944.16, -2048.34, 86, container, rust, 2.67, "lid", 6.22
    # Two shallow open skips. nDOM1 gives 0.73 and 0.58 m over the fill.
    yield 955.38, -2052.4, 86, container, rust, 0.93, "ded5bf", 6.05, 0.20
    yield 958.32, -2052.6, 86, container, rust, 0.78, "b3ab8b", 6.05, 0.20

    # Short bins either side of service way 365550089 and at the rear
    # of the works to the south. The cross drive remains open throughout.
    yield 715.83, -1813, 92, container, rust, 1.72, None, 4.28
    yield 722.89, -1812.88, 88, container, slate, 1.98, "lid", 4.68
    yield 726.05, -1812.61, 91, container, rust, 1.64, None, 4.48
    yield 716.12, -1831.2, 53, container, TEAL, 2.25, None, 6.45
    yield 722.69, -1831.9, 87, container, ochre, 2.06, "b5a489"
    # A pale load reaches nearly to the rim across the centre of this bin.
    yield 725.92, -1831.5, 85, container, rust, 2.17, "c9baa5", 5.84, 0.10
    yield 729.33, -1831.4, 88, container, ochre, 1.62, "b3ab8b", 6.25
    yield 790.84, -1909.13, -2, container, rust, 1.27, "lid", 6.66
    # The westernmost skip and its shadow are behind the line of crowns.
    for i, fill in enumerate(("c6b6a1", None, "c39d82", None), start=1):
        yield (
            794.62 + i * 3.05,
            -1925.60 + 0.44 * i,
            99,
            container,
            rust,
            1.53,
            fill,
            5.9,
        )

    # Light stock behind Raiffeisenstraße 6. Use the nDOM1 median
    # inside each footprint, before adding the narrow straps.
    for x, y, angle, length, height in (
        (867.68, -1839.3, 88, 5.2, 2.01),
        (871.7, -1835.8, 118, 5.1, 1.99),
        (875.7, -1835.9, 87, 5.2, 2.06),
        (871.4, -1843.4, -3, 5.4, 2.23),
        (876.3, -1840.1, -4, 6.2, 2.17),
        (883.5, -1840.4, -3, 6.4, 2.43),
        (883.2, -1843.1, -3, 6.3, 2.58),
        (889.6, -1843.05, 86.5, 7.2, 2.66),
        (892.0, -1843.2, 86.5, 6.8, 2.61),
        (894.42, -1843.15, 87.8, 6.05, 1.95),
        (902.60, -1857.9, 88, 5.1, 1.39),
        (905.75, -1857.3, 87, 5.5, 2.22),
        (908.31, -1857.5, 90, 5.1, 2.57),
        (910.63, -1857.1, 90, 4.4, 2.68),
    ):
        yield x, y, angle, stock, length, height


def car(m, colour, wagon):
    x, y = m.centre
    parked(m.mesh, x, y, 0, m.angle, colour, wagon)
    for xyz, *_ in m.mesh.faces:
        xyz[:, 2] += m.elevation(*xyz[:, :2].T)
    m.shade(-2.10, 2.10, -0.86, 0.86, 1.31)


def parking():
    from vehicle_yard import PAINT, PITCH

    # Same 4.40 m traffic body as APEG. Short irregular rows at the
    # factories and two longer runs either side of the northern aisle.
    # Omit bays hidden by the adjacent roofs and trees in the fixed view.
    # The separate ALDI scene supplies the cars on its planted apron.
    for x, y, angle, colours in (
        (786.61, -1875.46, 87, "..5435431"),
        (785.91, -1889.31, 87, "41.35.341"),
        (785.63, -1894.75, 87, "44351.312"),
        (835.8, -1642.56, 84, "1.42"),
        (846.1, -1644.04, 73, "24.53164.1243.324"),
        (894.6, -1655.05, 73, "42.143.345.41412"),
        (835.4, -1653.15, 73, "354.24"),
        (861.9, -1661.36, 73, "354.61.121......314.541.321"),
        (1078.58, -1975.15, 9, "411"),
        (1051.80, -1971.23, 8, "12.6"),
        (946.27, -1975.80, -5, "244"),
        (1111.7, -1964.98, 94, "6"),
        (1026.01, -1839.06, 88, "1"),
        (1038.73, -1854.18, 88, "4.3"),
        (1036.31, -1833.78, 93, "2"),
        (1118.40, -2027.00, 8, "43"),
    ):
        a = math.radians(angle)
        for i, colour in enumerate(colours):
            if colour != ".":
                yield (
                    x + PITCH * i * math.sin(a),
                    y - PITCH * i * math.cos(a),
                    angle + (180 if i % 3 else 0),
                    car,
                    PAINT[int(colour) - 1],
                    i % 4 == 2,
                )


def shelters(elevation, shadows):
    """The three stepped covers west of the detached trailer and vans."""
    m = Equipment(891.35, -2033.82, -3.8, elevation)
    level = elevation(*m.centre)

    def cover(right, front, back, plane, paint, height):
        # A rigid roof plane fitted to DGM1 + nDOM1. Posts meet the
        # rendered terrain individually, including on the steeper west.
        dx, dy, z = plane
        m.grade = (dx, dy, level + z)
        m.lid(-7, right, front, back, 0, paint)
        m.flank(-7, right, -front, -0.22, 0, paint * 0.79)
        m.cross(-7, front, back, -0.22, 0, paint * 0.65)
        for x in (-6.6, right - 0.6):
            for y in (front + 0.48, (front + back) / 2, back - 0.48):
                xy = np.array([x, y]) @ m.basis + m.centre
                foot = elevation(*xy) - np.dot((x, y, 1), m.grade) - 0.04
                m.flank(x - 0.09, x + 0.09, 0.09 - y, foot, -0.16, STEEL)
                m.cross(x - 0.09, y - 0.09, y + 0.09, foot, -0.16, FRAME)
        m.shade(-7, right, front, back, height)

    cover(7, -7, 7, (0.008, 0.126, 4.45), STEEL, 4.4)
    # Module pitches of about 0.86 and 1.15 m in the colour orthophoto.
    m.lid(-6.83, 6.83, -6.83, 6.83, 0.04, rgb("415061"))
    rail = rgb("778791")
    for x in np.linspace(-6.83, 6.83, 17)[1:-1]:
        m.lid(x - 0.032, x + 0.032, -6.83, 6.83, 0.06, rail)
    for y in np.linspace(-6.83, 6.83, 13)[1:-1]:
        m.lid(-6.83, 6.83, y - 0.032, y + 0.032, 0.06, rail)
    cover(-2, -19.5, -7, (-0.114, 0.033, 2.67), rgb("b76c55"), 3)
    cover(3.8, -26.9, -19.5, (0, 0, 2.35), rgb("cfaf93"), 2.5)
    return m.model(-2_000_001_000, shadows)


def models(tiles, elevation, shadows):
    """Emit the same object meshes for base, detail, inspection and vectors."""
    if WEST not in tiles and EAST not in tiles:
        return
    for i, (x, y, angle, shape, *params) in enumerate(
        chain(freight(), stores(), parking())
    ):
        # Reserve 25 m on each side of the x=1000 survey cut for half a
        # vehicle, its shadow and the terrain's 10 m interpolation stencil.
        if (x < 1025 and WEST not in tiles) or (x > 975 and EAST not in tiles):
            continue
        yard = Equipment(x, y, angle, elevation)
        shape(yard, *params)
        yield yard.model(-2_000_000_000 - i, shadows)
