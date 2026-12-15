"""Original metre-scale miniature people, equipment and vehicles for local activities."""

import itertools
import math
from functools import lru_cache

import numpy as np
import sun
from raster import SCALE, A, B, C, D, triangle
from traffic import car

SIZE = 32
BASE, DETAIL = 2, 16
PAINT = ["a74d3e", "41877e", "5b779b", "d59a50", "97799b", "dcd9c8", "f5f4f0"]
SKIN = ["d9a47e", "b77a57", "efbd94", "bd8b6a"]
WOOD, STEEL = "a47547", "9eaead"
BOX_REACH = 0.39
# The browser casts the shadow of these roles at run time, as for road traffic.
VEHICLES = ("parked", "punto", "tour-car")


def cast(role, shade, heading, phase=0):
    """The solid in src/lib/cast-shadow.ts beneath a vehicle and its heading."""
    if role in VEHICLES:
        kind = "punto" if role == "punto" else "wagon" if shade == 5 else "car"
        return kind, heading % 32


class Miniature:
    def __init__(self, heading, density):
        self.density = density
        n = SIZE * density
        self.rgb = np.zeros((n, n, 3), np.uint8)
        self.z = np.full((n, n), -100, np.float32)
        h = heading * math.tau / 32
        self.co, self.si = math.cos(h), math.sin(h)

    def face(self, points, colour, light=1):
        lng, side, z = np.array(points, float).T
        x, y = self.co * lng - self.si * side, self.si * lng + self.co * side
        u = SIZE / 2 + SCALE * (A * x - B * y)
        v = SIZE / 2 - SCALE * (C * (B * x + A * y) + D * z)
        q = np.column_stack((u * self.density, v * self.density, z, lng))
        ink = np.minimum(255, np.array(tuple(bytes.fromhex(colour))) * light)
        for i in range(1, len(q) - 1):
            triangle(self.rgb, self.z, q[[0, i, i + 1]], ink)

    def box(self, x, y, z, w, d, h, colour):
        ring = [
            (x - w / 2, y - d / 2),
            (x + w / 2, y - d / 2),
            (x + w / 2, y + d / 2),
            (x - w / 2, y + d / 2),
        ]
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            self.face(
                [(*a, z), (*b, z), (*b, z + h), (*a, z + h)], colour, 0.72 + 0.07 * i
            )
        self.face([(*p, z + h) for p in ring], colour)

    def rod(self, a, b, r, colour):
        a, b = np.array(a), np.array(b)
        axis = b - a
        axis = axis / np.linalg.norm(axis)
        side = np.cross(axis, [1, 0, 0] if abs(axis[0]) < 0.8 else [0, 1, 0])
        side /= np.linalg.norm(side)
        up = np.cross(axis, side)
        ring = [
            r * (side * math.cos(t) + up * math.sin(t))
            for t in np.arange(8) * math.tau / 8
        ]
        for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
            self.face(
                [a + p, b + p, b + q, a + q],
                colour,
                0.84 + 0.15 * math.cos(i * math.tau / 8),
            )
        self.face([b + p for p in ring], colour)

    def oval(self, centre, radii, colour):
        rings = []
        for lat in np.linspace(-1.54, 1.54, 6):
            rings.append(
                [
                    np.array(centre)
                    + np.array(radii)
                    * [
                        math.cos(lat) * math.cos(t),
                        math.cos(lat) * math.sin(t),
                        math.sin(lat),
                    ]
                    for t in np.arange(8) * math.tau / 8
                ]
            )
        for j, (low, high) in enumerate(itertools.pairwise(rings)):
            for i in range(8):
                k = (i + 1) % 8
                self.face(
                    [low[i], low[k], high[k], high[i]],
                    colour,
                    0.74 + 0.05 * j + 0.05 * math.cos(i),
                )


def figure(m, role, shade, t):
    skin, shirt = SKIN[shade % 4], PAINT[shade % 6]
    hair = ["5b4438", "755438", "4c3a31", "a67c4f"][shade % 4]
    stride = math.sin(t)
    if role in ("swim", "breaststroke"):
        # The water hides the lower body. Alternating elbows break the surface,
        # with a cap and a widening wake behind the shoulders.
        for side in (-1, 1):
            m.rod(
                (0.27, side * 0.26, 0.025), (-0.34, side * 0.31, 0.025), 0.037, "bfded6"
            )
            m.rod(
                (-0.40, side * 0.32, 0.025),
                (-0.89, side * 0.43, 0.025),
                0.030,
                "a3d3d0",
            )
            if role == "breaststroke":
                extend = (1 + math.cos(t)) / 2
                elbow = (0.23 + 0.25 * extend, side * (0.46 - 0.28 * extend), 0.10)
                hand = (0.18 + 0.58 * extend, side * (0.34 - 0.25 * extend), 0.06)
            else:
                reach = side * stride
                elbow = (0.28 + 0.19 * reach, side * 0.36, 0.12 + 0.17 * max(0, reach))
                hand = (0.35 + 0.40 * reach, side * 0.26, 0.055)
            m.rod((0.22, side * 0.15, 0.12), elbow, 0.084, skin)
            m.rod(elbow, hand, 0.062, skin)
        m.oval((0, 0, 0.07), (0.41, 0.21, 0.115), skin)
        m.oval((-0.31, 0, 0.045), (0.19, 0.20, 0.075), shirt)
        m.oval((0.41, 0, 0.17), (0.16, 0.14, 0.15), skin)
        m.oval((0.39, 0, 0.24), (0.16, 0.15, 0.13), shirt)
        m.rod((0.52, -0.095, 0.20), (0.52, 0.095, 0.20), 0.027, "465b62")
        return
    if role in ("sunbathe", "beach-sitter", "beach-reader"):
        m.box(0, 0, 0, 2.1, 0.94, 0.035, shirt)
        m.box(-0.74, 0, 0.036, 0.12, 0.94, 0.025, "f6ebcf")
        if role != "sunbathe":
            reading = role == "beach-reader"
            m.oval((-0.15, 0, 0.22), (0.24, 0.24, 0.19), PAINT[(shade + 2) % 6])
            m.rod(
                (-0.15, 0, 0.27),
                (-0.17 if reading else -0.32, 0, 0.74),
                0.19,
                "efe2be" if reading else skin,
            )
            head = -0.12 if reading else -0.34
            m.oval((head, 0, 0.93), (0.16, 0.15, 0.19), skin)
            m.oval((head - 0.04, 0, 1.03), (0.16, 0.15, 0.12), hair)
            for side in (-1, 1):
                knee = (0.27, side * 0.18, 0.34 if reading else 0.45)
                m.rod((-0.12, side * 0.13, 0.22), knee, 0.096, skin)
                m.rod(knee, (0.65, side * 0.20, 0.09), 0.075, skin)
                m.oval((0.70, side * 0.20, 0.10), (0.12, 0.07, 0.059), skin)
                elbow = (-0.01 if reading else -0.48, side * 0.27, 0.43)
                hand = (
                    0.23 if reading else -0.62,
                    side * 0.19,
                    0.59 if reading else 0.10,
                )
                m.rod((head - 0.02, side * 0.16, 0.70), elbow, 0.079, skin)
                m.rod(elbow, hand, 0.066, skin)
                if reading:
                    m.face(
                        [
                            (0.11, 0, 0.49),
                            (0.12, side * 0.20, 0.55),
                            (0.33, side * 0.20, 0.66),
                            (0.32, 0, 0.60),
                        ],
                        "fcf1d2",
                    )
            return
        m.oval((0.2, 0, 0.16), (0.42, 0.22, 0.14), skin)
        m.oval((-0.18, 0, 0.17), (0.23, 0.21, 0.13), PAINT[(shade + 2) % 6])
        for side in (-1, 1):
            m.rod((-0.30, side * 0.11, 0.14), (-0.83, side * 0.15, 0.10), 0.075, skin)
            m.oval((-0.87, side * 0.15, 0.13), (0.065, 0.07, 0.11), skin)
            elbow = (0.12, side * 0.32, 0.12)
            m.rod((0.39, side * 0.17, 0.19), elbow, 0.075, skin)
            m.rod(elbow, (-0.10, side * 0.13, 0.28), 0.063, skin)
        m.oval((0.65, 0, 0.24), (0.17, 0.15, 0.17), skin)
        m.oval((0.64, 0, 0.34), (0.165, 0.15, 0.12), hair)
        return
    small = role in ("swing", "slide", "child", "climb")
    scale = 0.72 if small else 1

    def p(x, y, z):
        return np.array([x, y, z]) * scale

    seated = role in ("swing", "slide", "fries")
    walking = role in ("worker", "courier", "boxes", "shopper", "basket", "child")
    squat = 0.13 * (1 - math.cos(t)) if role == "yoga" else 0
    hip = 0.62 if seated else 0.90 - squat
    top = hip + 0.52
    if role == "yoga":
        m.box(0, 0, 0, 1.95, 0.76, 0.045, PAINT[(shade + 2) % 6])
    for s in (-1, 1):
        # The supporting foot stays on the ground while the other passes it.
        step = s * stride * 0.31 if walking else 0
        lift = 0.11 * max(0, s * math.cos(t)) if walking else 0
        foot = p(step, s * 0.13, 0.075 + lift)
        knee = p(step * 0.5 + 0.08 + lift, s * 0.13, 0.50 + lift)
        if role == "yoga":
            foot = p(0.06, s * 0.27, 0.12)
            knee = p(0.14 + squat * 0.92, s * 0.21, 0.52 - squat / 2)
        elif role == "climb":
            reach = (1 + s * stride) / 2
            foot = p(0.20 + reach * 0.22, s * 0.13, 0.08 + reach * 0.36)
            knee = p(0.28 + reach * 0.09, s * 0.13, 0.53 + reach * 0.20)
        elif seated:
            knee = p(0.40, s * 0.13, hip - 0.04)
            if role == "slide":
                foot = p(0.80, s * 0.13, hip - 0.06)
            elif role == "swing":
                foot = p(0.66 + 0.11 * stride, s * 0.13, 0.31 + 0.13 * stride)
            else:
                foot = p(0.48, s * 0.13, 0.08)
        m.rod(p(0, s * 0.11, hip), knee, 0.099 * scale, "394c57")
        m.rod(knee, foot, 0.078 * scale, "435664")
        m.oval(foot, p(0.15, 0.09, 0.075), "574d42")
    m.oval(
        p(0, 0, hip + 0.26),
        p(0.18, 0.25, 0.36),
        "d38432" if role in ("worker", "sample") else shirt,
    )
    if role in ("worker", "sample"):
        m.oval(p(0, 0, hip + 0.25), p(0.184, 0.254, 0.067), "e9dfa2")
    m.oval(p(0.02, 0, top + 0.24), p(0.148, 0.15, 0.19), skin)
    helmet = role in ("worker", "sample")
    m.oval(
        p(0, 0, top + 0.345),
        p(0.177 if helmet else 0.151, 0.162, 0.117),
        "edc758" if helmet else hair,
    )
    # Shade the face under the fringe or hard hat, with a small nose and
    # eyes on the front only so the direction of travel reads at close zoom.
    if helmet:
        m.oval(p(0.09, 0, top + 0.32), p(0.15, 0.17, 0.031), "edc758")
    else:
        m.oval(p(-0.09, 0, top + 0.25), p(0.081, 0.146, 0.134), hair)
    m.oval(p(0.156, 0, top + 0.22), p(0.035, 0.041, 0.039), skin)
    for s in (-1, 1):
        m.oval(p(0.141, s * 0.059, top + 0.252), p(0.018, 0.017, 0.019), "48362c")
    # Keep props and hands on the same joint throughout each cycle.
    bag_x = 0.08 - 0.11 * stride
    bite = (1 - math.cos(t)) / 2
    fry_hand = (0.30 - 0.13 * bite, 0.03, 1.26 + 0.015 * bite)
    sampler = (0.36, -0.20, top - 0.22 + 0.12 * stride)
    for s in (-1, 1):
        swing = -s * stride if walking else 0
        elbow = p(0.03 + 0.12 * swing, s * 0.29, top - 0.26)
        hand = p(0.13 + 0.22 * swing, s * 0.29, top - 0.50)
        if role == "yoga":
            # Keep shoulders, elbows and wrists on a single arc during
            # the seated-chair pose. Feet remain on the mat.
            reach = 0.28 + 1.15 * (1 + math.cos(t)) / 2
            elbow = p(0.30 * math.cos(reach), s * 0.24, top + 0.30 * math.sin(reach))
            hand = p(0.62 * math.cos(reach), s * 0.19, top + 0.62 * math.sin(reach))
        elif role in ("boxes", "handover", "accept"):
            elbow = p(0.14, s * 0.28, top - 0.24)
            hand = p(BOX_REACH, s * 0.208, top - 0.16)
        elif role == "fries":
            elbow = p(0.13, s * 0.26, top - 0.18)
            hand = fry_hand if s == 1 else p(0.27, -0.18, 1.08)
        elif role == "sample" and s == -1:
            hand = sampler
        elif role == "basket" and s == 1:
            hand = (bag_x, 0.36, 0.90)
        elif role == "guest" and s == -1:
            hand = p(0.38, -0.26 - 0.12 * stride, top - 0.03 + 0.08 * stride)
        elif role == "swing":
            elbow = p(0.07, s * 0.43, top - 0.14)
            # The ropes tilt with the seat. The child's hands slide only
            # along those ropes, never through the air in front of them.
            rise = 0.46
            hand = (-rise * math.tan(0.43 * stride), s * 0.43, hip * scale + rise)
        elif role == "slide":
            hand = p(0.32, s * 0.26, top - 0.41)
        elif role == "climb":
            elbow = p(0.21, s * 0.28, top - 0.06)
            hand = p(0.58, s * 0.22, top + 0.11 - s * stride * 0.09)
        m.rod(
            p(0, s * 0.19, top), elbow, 0.087 * scale, shirt if not helmet else "e5a944"
        )
        m.rod(elbow, hand, 0.066 * scale, skin)
        m.oval(hand, p(0.071, 0.066, 0.079), skin)
    if role in ("boxes", "handover"):
        for i in range(3):
            m.box(
                BOX_REACH,
                0,
                top - 0.20 + i * 0.075,
                0.43,
                0.43,
                0.065,
                "e6bf86" if i % 2 else "edd3a1",
            )
            m.box(BOX_REACH, 0, top - 0.134 + i * 0.075, 0.15, 0.15, 0.009, "a14d37")
    if role == "sample":
        # A sample case stands just back from the lip of the basin.
        m.box(-0.67, 0.27, 0, 0.49, 0.32, 0.26, "5f796e")
        m.box(-0.67, 0.27, 0.26, 0.50, 0.33, 0.06, "e2ddba")
        for i in (-1, 1):
            m.oval((-0.67 + i * 0.11, 0.27, 0.38), (0.053, 0.053, 0.085), "97b7ad")
            m.box(-0.67 + i * 0.11, 0.27, 0.445, 0.07, 0.07, 0.035, "e7dfc7")
        cup = (0.73, -0.20, sampler[2] - 1.00)
        m.rod(sampler, cup, 0.028, STEEL)
        m.oval(cup, (0.12, 0.12, 0.08), "7199a1")
    if role == "basket":
        m.box(bag_x, 0.36, 0.33, 0.39, 0.22, 0.35, "bb915d")
        m.oval((bag_x - 0.08, 0.38, 0.73), (0.065, 0.065, 0.20), "d8a85c")
        m.oval((bag_x + 0.10, 0.37, 0.70), (0.061, 0.061, 0.16), "e4b770")
        m.oval((bag_x + 0.04, 0.32, 0.70), (0.11, 0.08, 0.08), "74934c")
        for side in (-1, 1):
            m.rod(
                (bag_x + side * 0.16, 0.27, 0.67), (bag_x, 0.36, 0.90), 0.019, "785b3d"
            )
    if role == "fries":
        if t <= math.pi:
            m.rod(
                fry_hand,
                (fry_hand[0] - 0.025, 0.02, fry_hand[2] + 0.078),
                0.019,
                "f5c55b",
            )
        m.box(0.28, -0.09, 1, 0.21, 0.17, 0.17, "bc4638")
        for i in range(5):
            m.box(
                0.21 + i * 0.032,
                -0.10 + (i % 2) * 0.05,
                1.17,
                0.029,
                0.03,
                0.095 + 0.02 * (i % 3),
                "f6cc58",
            )


def play_tower(m, x, y, deck, roof):
    half = 0.67
    m.box(x, y, deck - 0.12, 1.48, 1.45, 0.15, "948067")
    for dx in (-half, half):
        for dy in (-half, half):
            m.box(x + dx, y + dy, 0.04, 0.15, 0.15, roof, "786855")
    for side in (-1, 1):
        m.face(
            [
                (x - 0.87, y + side * 0.88, roof),
                (x + 0.87, y + side * 0.88, roof),
                (x + 0.87, y, roof + 0.43),
                (x - 0.87, y, roof + 0.43),
            ],
            "625c55",
            1 if side < 0 else 0.84,
        )
        m.face(
            [
                (x + side * 0.68, y - 0.76, roof),
                (x + side * 0.68, y + 0.76, roof),
                (x + side * 0.68, y, roof + 0.39),
            ],
            "a37651",
        )
    m.box(x, y + 0.65, deck + 0.05, 1.38, 0.08, 0.74, "55656a")


def tube_slide(m):
    # Cross-sections follow the bend. The upper half ends before the lip
    # so the hollow dark mouth and the polished open runout read from above.
    rings = []
    centers = np.array(
        [
            (-0.45, 0, 2.38),
            (0.12, -0.02, 2.22),
            (0.94, -0.10, 1.76),
            (1.72, -0.34, 1.22),
            (2.28, -0.73, 0.78),
            (2.59, -1.34, 0.60),
            (2.67, -2.05, 0.59),
        ]
    )
    for i, center in enumerate(centers):
        forward = centers[min(i + 1, len(centers) - 1)] - centers[max(0, i - 1)]
        forward /= np.linalg.norm(forward)
        side = np.cross([0, 0, 1], forward)
        side /= np.linalg.norm(side)
        up = np.cross(forward, side)
        rings.append(
            [
                center + 0.46 * (math.cos(a) * side + math.sin(a) * up)
                for a in np.arange(16) * math.tau / 16
            ]
        )
    for n, (a, b) in enumerate(itertools.pairwise(rings)):
        for k in range(16):
            if n == len(rings) - 2 and k < 8:
                continue
            j = (k + 1) % 16
            light = 0.78 + 0.22 * math.sin((k + 0.5) * math.tau / 16)
            m.face([a[k], a[j], b[j], b[k]], "c3cdd1", light)
        if n in (1, 3, 5):
            for k in range(16):
                m.rod(a[k], a[(k + 1) % 16], 0.023, "929b9f")
    # Recessed opening at the last enclosed ring.
    m.face(rings[-2], "454c50")
    for k in range(16):
        m.rod(rings[-2][k], rings[-2][(k + 1) % 16], 0.035, "c3cbcb")


def playground(m, role, t):
    if role == "slide-tower":
        m.face(
            [
                (x, y, 0.05)
                for x, y in [
                    (-2.45, -1.74),
                    (-1.75, -2.20),
                    (1.95, -2.76),
                    (3.18, -2.53),
                    (3.46, -1.76),
                    (3.18, -0.38),
                    (1.50, 1.24),
                    (-2.45, 1.40),
                ]
            ],
            "c9bda4",
        )
        play_tower(m, -1.16, 0, 1.96, 3.54)
        m.box(-0.48, 0, 1.95, 0.11, 1.35, 1.34, "475c68")
        for side in (-1, 1):
            m.rod(
                (-1.16 + side * 0.44, -1.86, 0.12),
                (-1.16 + side * 0.44, -0.67, 2.00),
                0.055,
                WOOD,
            )
        for i in range(7):
            f = i / 7
            m.rod(
                (-1.60, -1.86 + f * 1.19, 0.15 + f * 1.85),
                (-0.72, -1.86 + f * 1.19, 0.15 + f * 1.85),
                0.04,
                STEEL,
            )
        tube_slide(m)
    elif role == "play-decks":
        m.face(
            [
                (x, y, 0.05)
                for x, y in [
                    (-3.26, -0.72),
                    (-2.65, -1.51),
                    (2.74, -1.75),
                    (2.74, 1.40),
                    (-1.88, 1.36),
                    (-3.15, 0.82),
                ]
            ],
            "c9bda4",
        )
        play_tower(m, -1.02, 0, 1.0, 2.55)
        play_tower(m, 1.15, 0, 1.46, 3.02)
        for start, end, low, high in [
            (-0.37, 0.48, 1.0, 1.46),
            (1.82, 3.35, 1.46, 1.96),
        ]:
            for z in (0, 0.77):
                for y in (-0.48, 0.48):
                    m.rod((start, y, low + z), (end, y, high + z), 0.046, WOOD)
            for i in range(6):
                f = i / 5
                m.box(
                    start + (end - start) * f,
                    0,
                    low + (high - low) * f - 0.08,
                    0.22,
                    1.0,
                    0.11,
                    "8f795b",
                )
        for y in (-0.45, 0.45):
            m.rod((-2.9, y, 0.11), (-1.68, y, 1.05), 0.06, WOOD)
        for i in range(6):
            f = i / 6
            m.box(-2.9 + f * 1.22, 0, 0.1 + f * 0.94, 0.22, 0.93, 0.09, "927c62")
    elif role == "swing-set":
        m.box(0, 0, 0, 3.8, 4.0, 0.045, "c8af85")
        m.box(0, 0, 0.045, 3.64, 3.84, 0.022, "dac49c")
        for y in (-1.6, 1.6):
            for x in (-1, 1):
                m.rod((x, y, 0.04), (0, y, 2.75), 0.092, WOOD)
        m.rod((0, -1.8, 2.74), (0, 1.8, 2.74), 0.103, "956843")
        ang = 0.43 * math.sin(t)
        x, z = 2.16 * math.sin(ang), 2.74 - 2.16 * math.cos(ang)
        for y in (-0.43, 0.43):
            m.rod((0, y, 2.74), (x, y, z), 0.027, "66716e")
        # A shallow basket seat with a braided rim and a web of ropes.
        rim = [
            (x + 0.54 * math.cos(a), 0.48 * math.sin(a), z + 0.04)
            for a in np.arange(12) * math.tau / 12
        ]
        for a, b in itertools.pairwise([*rim, rim[0]]):
            m.rod(a, b, 0.055, "477c83")
            m.rod(a, (x, 0, z - 0.12), 0.022, "566967")
        return x, z


def runner(m, shade, phase):
    # A planted shoe travels backwards relative to the hip for four frames.
    # The heel then folds up behind the knee before the next landing.
    ankle = (
        (0.32, 0.095),
        (0.16, 0.095),
        (0, 0.095),
        (-0.16, 0.095),
        (-0.32, 0.11),
        (-0.46, 0.22),
        (-0.51, 0.35),
        (-0.43, 0.44),
        (-0.25, 0.44),
        (0.01, 0.37),
        (0.25, 0.26),
        (0.35, 0.15),
    )
    turning = phase == 12
    t = (phase - 2) * math.tau / 12
    hip = 0.90 if turning else 0.895 - 0.04 * math.cos(2 * t)
    shirt = ("e65439", "148c91", "8853bd", "edaf28", "2777bf")[shade]
    skin = SKIN[shade % len(SKIN)]
    hair = ("563626", "382a2a", "945231", "44332a", "8e6241")[shade]
    shorts, white = "273550", "fff7dc"
    m.oval((0.045, 0, hip + 0.29), (0.18, 0.225, 0.32), shirt)
    m.oval((0, 0, hip + 0.025), (0.17, 0.22, 0.135), shorts)
    m.oval((0.13, 0, hip + 0.73), (0.155, 0.155, 0.19), skin)
    m.oval((0.09, 0, hip + 0.815), (0.17, 0.165, 0.122), hair)
    if shade in (0, 4):
        m.oval((0.13, 0, hip + 0.845), (0.177, 0.175, 0.10), white)
        m.oval((0.27, 0, hip + 0.82), (0.13, 0.15, 0.025), white)
    elif shade in (1, 2):
        m.oval(
            (-0.105, 0, hip + 0.77 + 0.03 * math.sin(2 * t)), (0.11, 0.09, 0.12), hair
        )
    for side in (-1, 1):
        y = 0.108 * side
        x, z = (0, 0.095) if turning else ankle[(phase + (6 if side < 0 else 0)) % 12]
        # Solve the forward knee of two 46 cm segments in the sagittal plane.
        drop = hip - z
        bend = math.sqrt(max(0, 0.46**2 / (x * x + drop * drop) - 0.25))
        knee = (0.5 * x + bend * drop, y, hip - drop * 0.5 + bend * x)
        m.rod((0, y, hip), knee, 0.088, skin)
        m.rod(
            (0, y, hip),
            (0.64 * knee[0], y, hip + 0.64 * (knee[2] - hip)),
            0.109,
            shorts,
        )
        m.oval(knee, (0.088,) * 3, skin)
        m.rod(knee, (x, y, z), 0.066, skin)
        toe = min(0.13, z - 0.095) if x < -0.3 else 0
        m.oval((x, y, z - 0.015), (0.093, 0.083, 0.08), white)
        m.rod((x, y, z - 0.015), (x + 0.12, y, z - toe - 0.015), 0.073, white)
        m.oval((x + 0.115, y, z - toe - 0.035), (0.086, 0.083, 0.06), white)
        m.rod((x - 0.045, y, z - 0.073), (x + 0.17, y, z - toe - 0.073), 0.022, shirt)
        m.oval((0.257, side * 0.077, hip + 0.73), (0.017,) * 3, shorts)
        swing = 0 if turning else side * math.sin(t)
        shoulder = (0.08, side * 0.215, hip + 0.47)
        elbow = (0.005 + 0.20 * swing, side * 0.29, hip + 0.23 - 0.06 * swing)
        hand = (elbow[0] + 0.21, side * 0.225, elbow[2] + 0.105 + 0.16 * swing)
        m.oval(shoulder, (0.108,) * 3, shirt)
        m.rod(shoulder, elbow, 0.075, skin)
        m.oval(elbow, (0.073,) * 3, skin)
        m.rod(elbow, hand, 0.064, skin)
        m.oval(hand, (0.075,) * 3, skin)


def artwork(role, shade, heading, phase, density):
    m = Miniature(heading, density)
    t = phase * math.tau / 12
    if role == "runner":
        runner(m, shade, phase)
    elif role in ("parked", "punto", "tour-car"):
        rgb, z = car(
            heading * math.tau / 32,
            tuple(bytes.fromhex(PAINT[shade])),
            shade == 5,
            density,
            punto=role == "punto",
            open_hatch=role == "punto" and phase == 1,
        )
        pad = (len(m.z) - len(z)) // 2
        m.z[pad : pad + len(z), pad : pad + len(z)] = z
        m.rgb[pad : pad + len(z), pad : pad + len(z)] = rgb
    elif role == "play-decks" or (role == "slide-tower" and 24 <= phase < 30):
        playground(m, role, t)
    elif role in ("slide-tower", "swing-set"):
        seat = playground(m, role, t)
        if seat:
            x, z = seat
            east, north, lift = m.co * x, m.si * x, z - 0.62 * 0.72
            child_role, child_heading = "swing", heading
        else:
            # One depth-tested model keeps the child in front of the slide
            # and behind the appropriate posts throughout the circuit.
            keys = np.array(
                [
                    (0, -1.16, -2.02, 0.08),
                    (12, -1.16, -1.00, 1.68),
                    (14, -1.16, -0.67, 1.96),
                    (19, -1.16, 0, 1.96),
                    (22, -0.81, 0, 1.61),
                    (23, -0.55, 0, 1.61),
                    (30, 2.62, -1.55, -0.24),
                    (32, 2.67, -2.04, -0.24),
                    (34, 2.68, -2.37, 0.05),
                    (35, 2.70, -2.48, 0.05),
                    (54, -1.16, -2.48, 0),
                    (60, -1.16, -2.02, 0.08),
                ]
            )
            east, north, lift = (
                np.interp(phase, keys[:, 0], axis) for axis in keys[:, 1:].T
            )
            child_role = (
                "climb" if phase < 13 else "slide" if 22 <= phase < 34 else "child"
            )
            if child_role == "climb":
                t = phase * math.pi / 2
            child_heading = (
                8
                if phase < 19
                else 0
                if phase < 30
                else 24
                if phase < 35
                else 16
                if phase < 54
                else 8
            )
        child = Miniature(child_heading, density)
        figure(child, child_role, shade, t)
        dx = round(SCALE * (A * east - B * north) * density)
        dy = round(-SCALE * (C * (B * east + A * north) + D * lift) * density)
        depth = np.roll(child.z, (dy, dx), (0, 1))
        visible = (depth > -99) & (depth + lift >= m.z)
        m.z[visible] = depth[visible] + lift
        m.rgb[visible] = np.roll(child.rgb, (dy, dx), (0, 1))[visible]
    elif role == "parasol":
        m.rod((0, 0, 0.03), (0, 0, 2.4), 0.045, WOOD)
        m.box(0, 0, 0.71, 0.74, 0.72, 0.07, "aa8f68")
        for i in range(8):
            a, b = i * math.tau / 8, (i + 1) * math.tau / 8
            m.face(
                [
                    (1.47 * math.cos(a), 1.47 * math.sin(a), 1.97),
                    (1.47 * math.cos(b), 1.47 * math.sin(b), 1.97),
                    (0, 0, 2.48),
                ],
                "e8dfbc" if i % 2 else "f4ecd0",
            )
    elif role == "fries":
        # Share the seat's origin and depth buffer with the diner so the
        # knees fit beneath the table and the carton sits in the hand.
        m.box(0.67, 0, 0.73, 0.72, 1.85, 0.08, "bc915c")
        for x in (0, 1.34):
            m.box(x, 0, 0.42, 0.29, 1.85, 0.10, WOOD)
        for y in (-0.66, 0.66):
            m.box(0.67, y, 0.35, 1.54, 0.09, 0.07, WOOD)
            for s in (-1, 1):
                m.rod(
                    (0.67 + s * 0.62, y, 0.02),
                    (0.67 - s * 0.25, y, 0.75),
                    0.065,
                    "78694e",
                )
        figure(m, role, shade, t)
    else:
        figure(m, role, shade, t)
    alpha = np.uint8(m.z > -99) * 255
    if role not in ("swim", "breaststroke", *VEHICLES):
        # Cast each opaque sample onto the ground along the atlas sun. Sand,
        # towels and other cover below 8 cm darken with the ground instead.
        flat = m.z < 0.08
        rise = np.rint(m.z.clip(0) * sun.RISE * density).astype(int)
        rise[flat] = 0
        # The play decks fill the cell. The far corner of their shadow loses
        # half a base sample.
        cover = sun.ground_shadow(
            alpha, -rise, density, margin=0, clip=role == "play-decks"
        )
        cover = np.asarray(cover) > 0
        cover[rise > 0] = False
        m.rgb[cover & (alpha > 0)] = m.rgb[cover & (alpha > 0)] * (
            1 - sun.TONE[3] / 255
        )
        cover &= alpha == 0
        m.rgb[cover] = sun.TONE[:3]
        m.z[cover] = 0.025
        alpha[cover] = sun.TONE[3]
    return np.dstack((m.rgb, alpha)), m.z


# Many road samples reuse a base pose. Close models are baked once per strip
# and released immediately to keep the contributor build small in memory.
@lru_cache(maxsize=256)
def base_art(role, shade, heading, phase):
    return artwork(role, shade, heading, phase, BASE)
