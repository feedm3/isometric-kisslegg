"""Fittings on a surveyed wall. Local x follows the wall and -y faces out."""

import math
from itertools import pairwise

from civic_models import Model
from raster import A, B

CREAM = "fff4da"
GLASS = "375263"
IRON = "3b3e40"
STONE = "9a8974"
WOOD = "6a4030"
BRASS = "f4bc51"


class Wall(Model):
    """Keep the two visible sides of fittings on a rotated survey wall."""

    def block(self, x, y, z, width, length, height, side, front, lid):
        # The camera looks along (B, A). On the west-facing café entrance
        # the near end is at x + width. The garden opposite exposes y + length.
        dx, dy = self.axes[:2, :2] @ (-B, -A)
        self.west(x + width if dx > 0 else x, y, z, length, height, side)
        self.south(x, y + length if dy > 0 else y, z, width, height, front)
        self.top(x, y, x + width, y + length, z + height, lid, shadow=True)


def wall(a, b, base):
    """Run from left to right as seen from outside, preserving the LoD2 bearing."""
    return Wall((*a, base), math.atan2(b[1] - a[1], b[0] - a[0]))


def together(first, *rest):
    for model in rest:
        first.faces.extend(model.faces)
        first.roofs.extend(model.roofs)
    return first


def panel(m, points, depth, colour):
    m.face([(x, -depth, z) for x, z in points], colour)


def oval(m, x, z, rx, rz, depth, colour):
    panel(
        m,
        [
            (x + rx * math.cos(i * math.pi / 6), z + rz * math.sin(i * math.pi / 6))
            for i in range(12)
        ],
        depth,
        colour,
    )


def casement(m, x, z, width, height, *, frame=CREAM, shutters=None):
    """A pair of inset panes with one brighter reflection and a stone sill."""
    l, r = x - width / 2, x + width / 2
    m.south(l - 0.07, -0.05, z - 0.05, width + 0.14, height + 0.14, "9e9282")
    m.south(l, -0.07, z, width, height, frame)
    m.south(l + 0.085, -0.09, z + 0.08, width - 0.17, height - 0.16, GLASS)
    m.south(l + 0.1, -0.11, z + 0.1, width / 2 - 0.15, height * 0.61, "69868a")
    m.south(x - 0.04, -0.13, z, 0.08, height, frame)
    m.south(l, -0.13, z + height * 0.69, width, 0.065, frame)
    m.south(l - 0.1, -0.16, z - 0.1, width + 0.2, 0.1, STONE)
    if shutters:
        for start in (l - 0.53, r + 0.09):
            m.south(start, -0.07, z, 0.44, height, shutters)
            for dz in (0.18, height - 0.24):
                m.south(start + 0.04, -0.09, z + dz, 0.36, 0.065, IRON)


def doorway(m, x, z, width, height, frame):
    """The stone sill projects outwards from the documented wall."""
    m.south(x - width / 2, -0.07, z, width, height, frame)
    m.top(x - width / 2, -0.23, x + width / 2, 0, z + 0.02, STONE)


def door(m, x, z, width, height, frame=WOOD, *, glazed=False):
    """A pair of glazed leaves, with or without timber kick panels."""
    doorway(m, x, z, width, height, frame)
    for start in (x - width / 2 + 0.1, x + 0.05):
        sill = 0.1 if glazed else 0.56
        m.south(start, -0.09, z + sill, width / 2 - 0.15, height - 0.11 - sill, GLASS)
        m.south(start, -0.10, z + 0.62, width / 2 - 0.21, 0.96, "61747a")
        if not glazed:
            m.south(start, -0.11, z + 0.13, width / 2 - 0.15, 0.32, "995b3b")
    for dx in (-0.12, 0.05):
        m.south(x + dx, -0.14, z + 0.91, 0.07, 0.35, BRASS)


def steps(m, x, z, width, count, rise=0.16, *, rails=True):
    """Short exterior flight with the landing level with the door sill."""
    half = width / 2
    base = z - count * rise - 0.18
    for i in range(count):
        front = -0.58 - i * 0.32
        height = z - i * rise
        m.block(
            x - half,
            front,
            base,
            width,
            0.58 if not i else 0.32,
            height - base,
            "887f72",
            "a3998a",
            "ded6c4",
        )
    if not rails:
        return
    end = -0.41 - (count - 1) * 0.32
    for u in (x - half + 0.07, x + half - 0.07):
        for y, h in ((-0.41, z), (end, z - (count - 1) * rise)):
            m.bar((u, y, h), (u, y, h + 0.92), 0.035, IRON)
        m.bar((u, -0.41, z + 0.92), (u, end, z - (count - 1) * rise + 0.92), 0.04, IRON)


def flowers(m, x, z, width=1.36):
    m.block(x - width / 2, -0.36, z, width, 0.32, 0.22, "76402d", "a35336", "743f32")
    for i, blossom in enumerate(("fa7241", "fbc35b", "c93142", "ef815d", "c83141")):
        u = x - width / 2 + (i + 0.5) * width / 5
        top = z + 0.38 + 0.09 * (i % 2)
        m.south(u - 0.15, -0.28, z + 0.22, 0.3, top - z - 0.22, "4c7947")
        m.south(u - 0.085, -0.31, top - 0.09, 0.17, 0.15, blossom)


def parasol(m, x, y, ground, radius, tones):
    """A freestanding octagonal parasol with a weighted foot and wide valance."""
    rim = ground + 2.15
    m.block(x - 0.21, y - 0.21, ground - 0.14, 0.42, 0.42, 0.23, IRON, IRON, STONE)
    m.bar((x, y, ground), (x, y, rim + 0.61), 0.042, WOOD)
    corners = [
        (x + radius * math.cos(i * math.pi / 4), y + radius * math.sin(i * math.pi / 4))
        for i in range(8)
    ]
    for i, (a, b) in enumerate(pairwise([*corners, corners[0]])):
        m.face([(*a, rim), (*b, rim), (x, y, rim + 0.51)], tones[i % 2], shadow=True)
        m.face([(*a, rim), (*b, rim), (*b, rim - 0.16), (*a, rim - 0.16)], tones[2])


def bistro(m, x, y, z, tones=None):
    """A two-seat café table. Keep the centre line free for the parasol."""
    for dx in (-0.77, 0.77):
        u = x + dx
        m.block(u - 0.23, y - 0.22, z + 0.41, 0.46, 0.44, 0.07, WOOD, WOOD, "b57543")
        for side in (-0.17, 0.17):
            m.west(u + side, y - 0.18, z - 0.11, 0.36, 0.52, IRON)
        m.west(u + math.copysign(0.22, dx), y - 0.22, z + 0.48, 0.44, 0.46, WOOD)
    m.block(x - 0.49, y - 0.37, z + 0.71, 0.98, 0.74, 0.07, "82543a", WOOD, "c6864a")
    for dx in (-0.25, 0.25):
        m.top(x + dx - 0.12, y - 0.12, x + dx + 0.12, y + 0.12, z + 0.8, CREAM)
    if tones:
        parasol(m, x, y, z, 1.24, tones)
    else:
        for dx in (-0.31, 0.31):
            m.west(x + dx, y - 0.23, z - 0.11, 0.46, 0.83, IRON)


def table(m, x, y, ground):
    """A trestle table and two benches. Legs continue below uneven paving."""
    for offset, top, width in (
        (0, 0.78, 0.62),
        (-0.66, 0.46, 0.28),
        (0.66, 0.46, 0.28),
    ):
        front = y + offset - width / 2
        m.block(
            x - 1.05,
            front,
            ground + top - 0.09,
            2.1,
            width,
            0.09,
            "8c4f30",
            "995635",
            "d5934b",
        )
        for u in (x - 0.72, x + 0.63):
            m.block(
                u,
                front + 0.05,
                ground - 0.23,
                0.09,
                width - 0.1,
                top + 0.15,
                "28554f",
                "264846",
                "527859",
            )
