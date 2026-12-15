"""Vehicles of the dressed scenes as lit low-poly models in metres.

A `Mesh` collects faces about a point on the ground and renders them into a
flat painter (`Paint`) with the camera, the per-pixel height and the sun of
the road traffic in `traffic.py`. Local coordinates are metres along the
heading, metres to its left and metres above the ground. The heading counts
in radians anticlockwise from east, like a road vehicle's.
"""

import math
from itertools import pairwise

import numpy as np
import sun
from PIL import Image, ImageDraw
from raster import SCALE, A, B, C, D, triangle
from traffic import CELL, DENSITY, car

TYRE, HUB = (48, 47, 41), (157, 151, 129)
IRON, STEEL = (74, 73, 68), (165, 170, 163)
GLASS, GLASS_SIDE = (119, 151, 154), (75, 98, 101)
LAMP, REAR_LAMP = (244, 220, 167), (157, 53, 40)
AWAY = np.array([sun.EAST, sun.NORTH]) / math.hypot(sun.EAST, sun.NORTH)
# A road car's side panels: 0.88 of the roof's tone towards the sun, 0.72 on
# the far side of it.
SIDE, SWING = 0.80, 0.08


def heading(dx, dy):
    """The heading of a native-pixel direction on the map."""
    across, into = dx / SCALE, -dy / (SCALE * C)
    return math.atan2(into, across) - math.atan2(B, A)


def mixed(colour, tone):
    return np.clip(np.asarray(colour, float) * tone, 0, 249)


class Mesh:
    """Faces about the ground point at native pixel (x, y) of a painter."""

    def __init__(self, p, x, y, angle):
        self.p = p
        self.foot = p.xy(x, y)
        self.unit = p.d * p.scale
        self.angle = angle
        self.co, self.si = math.cos(angle), math.sin(angle)
        size = p.image.size[::-1]
        self.rgb = np.zeros((*size, 3), np.uint8)
        self.z = np.full(size, -100.0, np.float32)
        self.shadow = Image.new("L", p.image.size)
        self.pen = ImageDraw.Draw(self.shadow)

    def ground(self, points):
        """East, north and height of local points."""
        along, side, up = np.asarray(points, float).T
        return np.column_stack(
            (along * self.co - side * self.si, along * self.si + side * self.co, up)
        )

    def screen(self, points):
        """Canvas samples of local points."""
        east, north, up = self.ground(points).T
        return np.column_stack(
            (
                self.foot[0] + self.unit * SCALE * (A * east - B * north),
                self.foot[1]
                - self.unit * SCALE * (C * (B * east + A * north) + D * up),
            )
        )

    def lit(self, points, colour, out=None):
        """The colour of a flat face. `out` is a local direction away from it."""
        a, b, c = np.asarray(points[:3], float)
        normal = np.cross(b - a, c - a)
        size = np.linalg.norm(normal)
        if size < 1e-9:
            return mixed(colour, SIDE)
        normal /= size
        if normal @ np.asarray(out if out is not None else (0, 0, 1), float) < 0:
            normal = -normal
        along, side, up = normal
        east = along * self.co - side * self.si
        north = along * self.si + side * self.co
        far = float(np.clip(2 * (np.array([east, north]) @ AWAY), -1, 1))
        rise = max(0.0, up)
        return mixed(colour, rise + (1 - rise) * (SIDE - SWING * far))

    def face(self, points, colour, *, out=None, plain=False, cast=True):
        """A convex face. With `plain` the colour is final, as for glass."""
        tone = mixed(colour, 1) if plain else self.lit(points, colour, out)
        q = np.column_stack(
            (self.screen(points), np.asarray(points)[:, 2], np.zeros(len(points)))
        )
        for i in range(1, len(q) - 1):
            triangle(self.rgb, self.z, q[[0, i, i + 1]], tone)
        if cast:
            self.cast(points)

    def cast(self, points):
        """Darken the ground behind a face without painting it."""
        east, north, up = self.ground(points).T
        flat = np.column_stack(
            (east + sun.EAST * up, north + sun.NORTH * up, np.zeros(len(up)))
        )
        x = self.foot[0] + self.unit * SCALE * (A * flat[:, 0] - B * flat[:, 1])
        y = self.foot[1] - self.unit * SCALE * C * (B * flat[:, 0] + A * flat[:, 1])
        self.pen.polygon([(a, b) for a, b in zip(x, y, strict=True)], fill=255)

    def prism(self, outline, left, right, colour, *, edge=None):
        """A convex side profile of (along, up), extruded between two sides."""
        middle = np.mean(outline, axis=0)
        for side, out in ((left, (0, -1, 0)), (right, (0, 1, 0))):
            self.face([(a, side, z) for a, z in outline], colour, out=out)
        for (a, za), (b, zb) in pairwise([*outline, outline[0]]):
            out = ((a + b) / 2 - middle[0], 0, (za + zb) / 2 - middle[1])
            self.face(
                [(a, left, za), (a, right, za), (b, right, zb), (b, left, zb)],
                edge or colour,
                out=out,
            )

    def box(self, rear, front, left, right, bottom, top, colour):
        self.prism(
            [(rear, bottom), (front, bottom), (front, top), (rear, top)],
            left,
            right,
            colour,
        )

    def rod(self, a, b, radius, colour):
        """A square bar between two local points."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = (b - a) / np.linalg.norm(b - a)
        u = np.cross(axis, (0, 0, 1) if abs(axis[2]) < 0.9 else (0, 1, 0))
        u *= radius / np.linalg.norm(u)
        v = np.cross(axis, u)
        corners = [u + v, u - v, -u - v, v - u]
        for c, d in pairwise([*corners, corners[0]]):
            self.face([a + c, a + d, b + d, b + c], colour, out=c + d)
        self.face([b + c for c in corners], colour, out=axis)

    def lathe(self, rings, centre, colour, *, side=0.0, sides=14, bands=None):
        """A drum along the heading: rings of (along, radius) about a height."""
        z = centre
        loops = [
            [
                (a, side + r * math.cos(math.tau * i / sides), z + r * math.sin(math.tau * i / sides))
                for i in range(sides)
            ]
            for a, r in rings
        ]
        for n, (near, far) in enumerate(pairwise(loops)):
            tone = (bands or {}).get(n, colour)
            for i in range(sides):
                j = (i + 1) % sides
                angle = math.tau * (i + 0.5) / sides
                slope = rings[n][1] - rings[n + 1][1]
                out = (slope * 4, math.cos(angle), math.sin(angle))
                self.face([near[i], far[i], far[j], near[j]], tone, out=out)
        self.face(loops[0], colour, out=(-1, 0, 0))
        self.face(loops[-1], colour, out=(1, 0, 0))

    def wheel(self, along, side, radius, width, *, hub=HUB, rim=0.56, sides=16):
        """A tyre on the ground with its outer wall at `side`."""
        inner = side - math.copysign(width, side)
        loop = [
            (
                along + radius * math.cos(math.tau * i / sides),
                radius + radius * math.sin(math.tau * i / sides),
            )
            for i in range(sides)
        ]
        for wall in (inner, side):
            self.face([(a, wall, z) for a, z in loop], TYRE, plain=True)
        for (a, za), (b, zb) in pairwise([*loop, loop[0]]):
            out = ((a + b) / 2 - along, 0, (za + zb) / 2 - radius)
            self.face(
                [(a, inner, za), (a, side, za), (b, side, zb), (b, inner, zb)],
                (62, 60, 54),
                out=out,
            )
        for share, tone, lift in ((rim, hub, 0.01), (0.16, IRON, 0.02)):
            wall = side + math.copysign(lift, side)
            self.face(
                [
                    (along + share * (a - along), wall, radius + share * (z - radius))
                    for a, z in loop
                ],
                tone,
                plain=True,
                cast=False,
            )

    def at(self, along, side, up):
        """Native position on the painter of a local point, for small touches."""
        ((u, v),) = self.screen([(along, side, up)])
        ox, oy, _ = self.p.origin
        zero = self.p.xy(0, 0)
        return (u - zero[0]) / self.unit, (v - zero[1]) / self.unit

    def paint(self):
        """Lay the rendered faces and their shadow over the painter."""
        p = self.p
        solid = self.z > -99
        image = np.array(p.image)
        image[solid, :3] = self.rgb[solid]
        image[solid, 3] = 255
        height = np.array(p.height)
        height[solid] = np.clip(np.rint(self.z[solid] * 32), 0, 255)
        # Each sample stands above the ground point beneath it.
        rows = np.arange(len(solid))[:, None]
        beneath = np.rint(rows + np.maximum(0, self.z) * self.unit * SCALE * D)
        stand = np.array(p.stand)
        stand[solid] = beneath[solid] + 1
        for target, value in ((p.image, image), (p.height, height), (p.stand, stand)):
            target.paste(Image.fromarray(value.astype(np.asarray(target).dtype)))
        p.cover(self.shadow)


def wheels(mesh, places, radius, width, **options):
    for along, side in places:
        for hand in (-1, 1):
            mesh.wheel(along, hand * side, radius, width, **options)


def tractor(mesh, x, red=(190, 72, 52)):
    """A compact 60 kW tractor: 4.0 m long, 2.0 m wide, 2.7 m to the roof.

    `x` is the middle of the vehicle along the mesh's heading. The rear tyres
    are 1.58 m across and the front ones 1.0 m, on a track of 1.7 m.
    """
    cream = (236, 226, 200)
    wheels(mesh, [(x - 1.21, 1.02)], 0.79, 0.4, hub=cream, rim=0.62)
    wheels(mesh, [(x + 1.3, 0.96)], 0.5, 0.26, hub=cream, rim=0.6)
    mesh.box(x - 1.6, x + 1.55, -0.26, 0.26, 0.5, 1.02, IRON)
    mesh.rod((x + 1.3, -0.8, 0.5), (x + 1.3, 0.8, 0.5), 0.07, IRON)
    mesh.rod((x - 1.21, -0.8, 0.79), (x - 1.21, 0.8, 0.79), 0.12, IRON)
    mesh.rod((x - 1.95, 0, 0.52), (x - 1.5, 0, 0.6), 0.06, IRON)
    # The bonnet falls a little towards a dark grille with two lamps.
    mesh.prism(
        [
            (x + 0.0, 0.95),
            (x + 1.86, 0.88),
            (x + 1.98, 1.1),
            (x + 1.9, 1.56),
            (x + 1.7, 1.66),
            (x + 0.0, 1.74),
        ],
        -0.37,
        0.37,
        red,
    )
    for left, right, low, high, tone in (
        (-0.27, 0.27, 1.02, 1.34, IRON),
        (-0.33, -0.11, 1.38, 1.5, LAMP),
        (0.11, 0.33, 1.38, 1.5, LAMP),
    ):
        nose = lambda z: x + 2.0 - 0.17 * max(0, z - 1.1)
        mesh.face(
            [
                (nose(low), left, low),
                (nose(low), right, low),
                (nose(high), right, high),
                (nose(high), left, high),
            ],
            tone,
            plain=True,
            cast=False,
        )
    for side in (-0.376, 0.376):
        mesh.face(
            [(x + a, side, z) for a, z in ((0.55, 1.1), (1.6, 1.1), (1.6, 1.4), (0.55, 1.44))],
            IRON,
            plain=True,
            cast=False,
        )
        for a in (0.8, 1.05, 1.3):
            mesh.face(
                [
                    (x + a, side * 1.01, 1.08),
                    (x + a + 0.07, side * 1.01, 1.08),
                    (x + a + 0.07, side * 1.01, 1.44),
                    (x + a, side * 1.01, 1.44),
                ],
                red,
                out=(0, side, 0),
                cast=False,
            )
    mesh.rod((x + 0.42, -0.42, 1.5), (x + 0.42, -0.42, 2.45), 0.045, IRON)
    # Cab: painted sill, glass between raked pillars and a pale roof.
    rear, front, low, sill, top = x - 1.62, x + 0.08, 0.95, 1.42, 2.54
    mesh.box(rear, front, -0.6, 0.6, low, sill, red)
    in_rear, in_front, wide, slim = rear + 0.16, front - 0.14, 0.6, 0.54
    corners = {
        (end, hand): ((a, hand * wide, sill), (b, hand * slim, top))
        for end, a, b in ((0, rear, in_rear), (1, front, in_front))
        for hand in (-1, 1)
    }

    def pane(first, last, tone):
        (a, b), (c, d) = corners[first], corners[last]
        mesh.face([a, c, d, b], tone, plain=True)

    pane((1, -1), (1, 1), GLASS)
    pane((0, -1), (0, 1), (79, 107, 111))
    for hand in (-1, 1):
        pane((0, hand), (1, hand), GLASS_SIDE)
        low_mid = np.mean([corners[0, hand][0], corners[1, hand][0]], axis=0)
        top_mid = np.mean([corners[0, hand][1], corners[1, hand][1]], axis=0)
        mesh.rod(low_mid, top_mid, 0.035, red)
    for low_end, high_end in corners.values():
        mesh.rod(low_end, high_end, 0.05, red)
    mesh.box(x - 1.6, x + 0.1, -0.66, 0.66, 2.52, 2.7, cream)
    # Mudguards follow the rear tyres.
    for hand in (-1, 1):
        arc = [
            (
                x - 1.21 + 0.87 * math.cos(math.radians(d)),
                0.79 + 0.87 * math.sin(math.radians(d)),
            )
            for d in (18, 45, 72, 99, 126, 153)
        ]
        left, right = sorted((hand * 0.58, hand * 1.04))
        for (a, za), (b, zb) in pairwise(arc):
            mesh.face(
                [(a, left, za), (a, right, za), (b, right, zb), (b, left, zb)],
                red,
                out=((a + b) / 2 - x + 1.21, 0, (za + zb) / 2 - 0.79),
            )
        mesh.box(x - 1.9, x - 1.84, hand * 0.8 - 0.1, hand * 0.8 + 0.1, 1.1, 1.22, REAR_LAMP)


def round_baler(mesh, x, green=(82, 138, 104)):
    """A round baler, 3.6 m with its drawbar, 2.1 m wide and 2.4 m tall.

    `x` is the eye of the drawbar along the mesh's heading.
    """
    pale = (226, 216, 186)
    middle, drum = x - 2.3, 1.42
    for hand in (-1, 1):
        mesh.rod((x, 0, 0.58), (x - 1.35, hand * 0.5, 0.72), 0.06, IRON)
    mesh.rod((middle - 0.1, -0.95, 0.45), (middle - 0.1, 0.95, 0.45), 0.08, IRON)
    wheels(mesh, [(middle - 0.1, 1.05)], 0.45, 0.28, hub=pale, rim=0.58)
    # The pick-up reel between the wheels, its tines a hand above the swath.
    reel = [
        (x - 1.35 + 0.27 * math.cos(math.tau * i / 8), 0.36 + 0.27 * math.sin(math.tau * i / 8))
        for i in range(8)
    ]
    mesh.prism(reel, -0.9, 0.9, IRON)
    outline = [
        (middle + 1.0 * math.cos(math.radians(a)), drum + 0.98 * math.sin(math.radians(a)))
        for a in range(12, 372, 24)
    ]
    outline = [(a - 0.28 if a < middle - 0.3 else a, max(0.5, z)) for a, z in outline]
    mesh.prism(outline, -0.74, 0.74, green)
    for hand in (-1, 1):
        side = hand * 0.75
        # The tailgate's joint, the round chamber and a pale service flap.
        ring = [
            (middle + 0.66 * math.cos(math.tau * i / 14), drum + 0.64 * math.sin(math.tau * i / 14))
            for i in range(14)
        ]
        mesh.face([(a, side, z) for a, z in ring], green, plain=False, out=(0, hand, 0.6), cast=False)
        mesh.face(
            [
                (middle + a, side * 1.01, drum + z)
                for a, z in ((-0.16, -0.95), (-0.1, -0.95), (-0.1, 0.95), (-0.16, 0.95))
            ],
            (44, 74, 57),
            plain=True,
            cast=False,
        )
        mesh.face(
            [
                (middle + a, side * 1.015, drum + z)
                for a, z in ((0.12, -0.32), (0.56, -0.2), (0.56, 0.22), (0.12, 0.34))
            ],
            pale,
            out=(0, hand, 0),
            cast=False,
        )
    mesh.box(middle - 1.3, middle - 1.24, -0.5, -0.3, 1.1, 1.24, REAR_LAMP)
    mesh.box(middle - 1.3, middle - 1.24, 0.3, 0.5, 1.1, 1.24, REAR_LAMP)


def haymaking_rig(p, x, y, angle):
    """Tractor and round baler on one drawbar, 7.4 m, hitched at (x, y)."""
    mesh = Mesh(p, x, y, angle)
    round_baler(mesh, 0.1)
    tractor(mesh, 2.05)
    mesh.paint()
    return mesh


def water_tank(p, x, y, angle, green=(88, 146, 108)):
    """A pasture water tank on one axle: 2.7 m of barrel, 1.7 m to its top.

    About 2000 litres. The drawbar rests on a jack in front, the drinking
    bowl hangs at the rear.
    """
    mesh = Mesh(p, x, y, angle)
    dark = (58, 104, 76)
    mesh.box(-1.2, 1.2, -0.42, 0.42, 0.5, 0.62, STEEL)
    for hand in (-1, 1):
        mesh.rod((1.15, hand * 0.38, 0.55), (2.3, 0, 0.5), 0.05, STEEL)
    mesh.rod((2.1, 0, 0.0), (2.1, 0, 0.75), 0.05, STEEL)
    mesh.rod((-0.1, -0.8, 0.375), (-0.1, 0.8, 0.375), 0.06, IRON)
    wheels(mesh, [(-0.1, 0.9)], 0.375, 0.24, hub=(201, 194, 168), rim=0.55)
    radius = 0.55
    mesh.lathe(
        [
            (-1.35, 0.24),
            (-1.27, 0.43),
            (-1.12, radius),
            (-0.72, radius),
            (-0.65, radius),
            (0.65, radius),
            (0.72, radius),
            (1.12, radius),
            (1.27, 0.43),
            (1.35, 0.24),
        ],
        1.15,
        green,
        bands={3: dark, 5: dark},
    )
    # The filler cap, and the bowl with its float valve.
    mesh.prism(
        [(0.17 * math.cos(math.tau * i / 8), 1.74 + 0.05 * math.sin(math.tau * i / 8)) for i in range(8)],
        -0.16,
        0.16,
        IRON,
    )
    mesh.rod((-1.3, 0, 0.75), (-1.62, 0, 0.5), 0.04, STEEL)
    rim = [
        (-1.86 + 0.3 * math.cos(math.tau * i / 12), 0.3 * math.sin(math.tau * i / 12))
        for i in range(12)
    ]
    for (a, b), (c, d) in pairwise([*rim, rim[0]]):
        mesh.face(
            [
                (a, b, 0.46),
                (c, d, 0.46),
                (-1.86 + (c + 1.86) * 0.6, d * 0.6, 0.2),
                (-1.86 + (a + 1.86) * 0.6, b * 0.6, 0.2),
            ],
            STEEL,
            out=((a + c) / 2 + 1.86, (b + d) / 2, 0),
        )
    mesh.face([(a, b, 0.46) for a, b in rim], (196, 200, 192))
    mesh.face(
        [(-1.86 + (a + 1.86) * 0.78, b * 0.78, 0.47) for a, b in rim],
        (127, 183, 201),
        plain=True,
    )
    mesh.rod((-1.86, 0, 0), (-1.86, 0, 0.22), 0.04, STEEL)
    mesh.paint()
    return mesh


def road_car(p, x, y, angle, paint):
    """The atlas passenger car of `traffic.car`, 4.41 m long, as a mesh.

    Returns the unpainted mesh for decorations that share its depth.
    """
    mesh = Mesh(p, x, y, angle)
    density = round(mesh.unit)
    assert density == mesh.unit, "the road car renders at whole densities"
    rgb, z = car(angle, paint, density=density)
    half = CELL * density // DENSITY // 2
    left, top = mesh.foot[0] - half, mesh.foot[1] - half
    u0, v0 = max(0, -left), max(0, -top)
    rows, cols = mesh.z.shape
    part = np.s_[v0 : min(2 * half, rows - top), u0 : min(2 * half, cols - left)]
    whole = np.s_[
        max(0, top) : min(rows, top + 2 * half), max(0, left) : min(cols, left + 2 * half)
    ]
    mesh.rgb[whole], mesh.z[whole] = rgb[part], z[part]
    # The same solid as the browser's shadow of a road car.
    for points in (
        [(-2.2, -0.65, 0), (-2.2, 0.65, 0), (-1.88, 0.87, 0), (1.05, 0.89, 0),
         (2.2, 0.64, 0), (2.2, -0.64, 0), (1.05, -0.89, 0), (-1.88, -0.87, 0)],
        [(-2.2, -0.65, 0.72), (-2.2, 0.65, 0.72), (-1.88, 0.87, 0.88), (1.05, 0.89, 0.88),
         (2.2, 0.64, 0.68), (2.2, -0.64, 0.68), (1.05, -0.89, 0.88), (-1.88, -0.87, 0.88)],
        [(-0.91, -0.65, 1.45), (-0.91, 0.65, 1.45), (0.34, 0.65, 1.45), (0.34, -0.65, 1.45)],
    ):
        mesh.cast(points)
    for hand in (-1, 1):
        side = [(-2.2, 0), (2.2, 0), (2.2, 0.68), (1.03, 0.88), (0.34, 1.45), (-0.91, 1.45), (-1.55, 0.88), (-2.2, 0.72)]
        mesh.cast([(a, hand * (0.65 if z > 1 else 0.8), z) for a, z in side])
    for a, b in (((1.03, 0.79, 0.88), (0.34, 0.65, 1.45)), ((-1.55, 0.79, 0.88), (-0.91, 0.65, 1.45))):
        mesh.cast([a, b, (b[0], -b[1], b[2]), (a[0], -a[1], a[2])])
    return mesh
