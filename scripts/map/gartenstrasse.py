"""Reviewed court and neighbouring sheep pasture, in local LGL survey metres."""

from functools import cache

import numpy as np
from garden_borders import layers
from ground_surfaces import indexed
from roof_observations import field_meshes
from shapely import LineString, Polygon

# Reserve the whole paddock, including the hedges, in both household surveys.
PASTURE = Polygon([(-157, 432), (-126, 441), (-116, 424), (-146, 413)])
# LoD2 west halves and rear return, ALKIS east house and outbuildings.
SOUTH, NORTH, RETURN = 361312763, 2357223489, 4219949271
EAST, GARAGE, STORE = 1077531303, 3191943002, 3213051245
BUILDINGS = {SOUTH, NORTH, RETURN, EAST, GARAGE, STORE}
PLASTER = (240, 233, 216)
TRIM = (213, 209, 195)
# The facade material packs a role with either storeys or half-metres of door height.
WINDOWS = 6 + 16 * 2
ENTRANCE = 7 + 16 * 2
GARAGE_DOOR = 11 + 16 * 5


@cache
def surfaces():
    # Carry the driveway to the garage thresholds and both frontages.
    court = [
        (-219.5, 394),
        (-219, 396.9),
        (-213, 398.2),
        (-214, 404),
        (-217.8, 413),
        (-215.6, 418),
        (-207, 419.8),
        (-205, 421),
        (-195.6, 426.6),
        (-189, 431),
        (-184.8, 427.2),
        (-179, 417),
        (-185, 413),
        (-181.5, 406.5),
        (-182, 404),
        (-201, 395.8),
        (-211, 392.7),
        (-216, 391.5),
    ]
    records = [
        ("yard-asphalt", [court]),
        ("pasture", [list(PASTURE.exterior.coords)]),
    ]
    # Pale edge lines at the apron and two short bays near its southern edge.
    for line in [
        [(-204.3, 421.2), (-200.5, 411.9)],
        [(-205, 409), (-192.3, 417.1)],
        [(-190.5, 401.4), (-192.2, 405.5), (-185.4, 408.3), (-183.7, 404.4)],
        [(-187.1, 402.8), (-188.8, 406.9)],
    ]:
        strip = LineString(line).buffer(0.065, cap_style="flat", join_style="mitre")
        records.append(("apron-line", [list(strip.exterior.coords)]))
    for row in [
        (-156, 432, -126, 440.5, 1.5, 1.5),
        (-146, 413.5, -116, 424.4, 1.1, 1.2),
        (-156, 432, -147, 416, 1.0, 1.4),
        (-125.8, 440.2, -118.5, 428, 1.2, 1.5),
        (-180.5, 404, -161.5, 411.5, 1.2, 1.4),
    ]:
        side, top = layers(np.asarray(row, float))
        records.extend([("hedge-side", [side.tolist()]), ("hedge-top", [top.tolist()])])
    return indexed(records)


@cache
def faces(seed, base):
    """Fit the two frontages to their own measured bearings and ground levels."""
    result = []
    if seed in (SOUTH, NORTH, RETURN):
        # Both cadastral halves share one ridge. The north return includes the
        # low garage beside it, whose panelled roof is missing from LoD2.
        start, axis = (-224.6, 395.3), (0.966, 0.259)
        base = 4.45
    else:
        start, axis = (-179, 416.6), (0.826, 0.564)
    transform = np.array([axis, (-axis[1], axis[0])])

    def xyz(points):
        p = np.array(points, float)
        p[:, :2] = p[:, :2] @ transform + start
        p[:, 2] += base
        return p

    def add(points, colour, kind=0, width=0):
        result.append((xyz(points), np.array(colour), kind, base, width))

    def slab(x, y, w, d, z, colour):
        add([(x, y, z), (x + w, y, z), (x + w, y + d, z), (x, y + d, z)], colour)

    def wall(a, b, low, high, colour, kind=0):
        add(
            [(*a, low), (*b, low), (*b, high), (*a, high)],
            colour,
            kind,
            np.linalg.norm(np.subtract(a, b)),
        )

    def garage(x, y, w, d, west=False):
        for i in range(2):
            wall(
                (x, y + d * i / 2),
                (x, y + d * (i + 1) / 2),
                -0.4,
                2.95,
                TRIM,
                GARAGE_DOOR if west else 0,
            )
            wall(
                (x + w * i / 2, y),
                (x + w * (i + 1) / 2, y),
                -0.4,
                2.95,
                PLASTER,
                0 if west else GARAGE_DOOR,
            )
        slab(x, y, w, d, 2.95, (156, 154, 144))
        slab(x + 0.15, y + 0.15, w - 0.3, d - 0.3, 3.01, (205, 202, 189))

    def panels(x, y, w, d, height):
        for xy, _, tone, lift in field_meshes([("dark", x, y, x + w, y, x + w, y + d)]):
            for quad in xy.reshape(-1, 4, 2):
                add([(u, v, height(u) + lift) for u, v in quad], tone)

    if seed in (SOUTH, NORTH, RETURN):
        y, length = {SOUTH: (0, 8.05), NORTH: (8.05, 8.05), RETURN: (16.1, 4)}[seed]
        wall(
            (0, y + length),
            (0, y),
            -0.35,
            7.15,
            TRIM,
            WINDOWS if seed == RETURN else ENTRANCE,
        )
        if seed == SOUTH:
            wall((0, 0), (11.6, 0), -0.35, 7.15, PLASTER, WINDOWS)
            add([(0, 0, 7.15), (11.6, 0, 7.15), (5.8, 0, 9.9)], PLASTER)
        for x in (-0.18, 11.78):
            z = 9.9 - abs(x - 5.8) * 2.75 / 5.8
            add(
                [(x, y, z), (5.8, y, 9.9), (5.8, y + length, 9.9), (x, y + length, z)],
                (83, 83, 87) if x < 5.8 else (67, 69, 76),
                2,
            )
        if seed == NORTH:
            for x in (0.55, 6.6):
                panels(x, 8.5, 4.4, 6.8, lambda u: 9.9 - abs(u - 5.8) * 2.75 / 5.8)
        if seed == RETURN:
            garage(11.6, 13.2, 8.7, 6.9)
            panels(14.1, 13.7, 5.6, 5.5, lambda _: 3.01)
    elif seed == EAST:
        # Split the long wall into two equal homes beneath one planted roof.
        wall((0, 14.4), (0, 0), -0.4, 6.2, TRIM, WINDOWS)
        for x in (0, 11.5):
            wall((x, 0), (x + 11.5, 0), -0.4, 6.2, PLASTER, ENTRANCE)
            slab(x + 0.35, -2.7, 10.8, 2.7, 0.16, (202, 192, 166))
            # The two light patio canopies visible at opposite ends.
            edge = x + (0.5 if x == 0 else 6)
            for dx in (0.15, 4.85):
                wall(
                    (edge + dx - 0.06, -2.42),
                    (edge + dx + 0.06, -2.42),
                    0.1,
                    2.73,
                    (113, 105, 87),
                )
            wall((edge, -2.5), (edge + 5, -2.5), 2.65, 2.84, TRIM)
            slab(edge, -2.5, 5, 2.55, 2.84, (250, 243, 224))
        slab(0, 0, 23, 14.4, 6.2, (176, 172, 156))
        slab(0.28, 0.28, 22.44, 13.84, 6.24, (141, 156, 111))
        slab(0.45, 11.6, 22.1, 2.28, 6.28, (106, 125, 94))
        for x in (10.4, 12.1):
            wall((x, 8), (x + 1, 8), 6.24, 6.9, TRIM)
            wall((x, 9), (x, 8), 6.24, 6.9, (130, 128, 120))
            slab(x, 8, 1, 1, 6.9, (205, 202, 191))
    elif seed == GARAGE:
        garage(-10.2, -0.1, 5.2, 8.25, west=True)
    else:
        # Narrow store on the field edge, well below the adjacent garage.
        wall((-8, 17.45), (0, 17.45), -0.3, 2.15, TRIM)
        wall((-8, 19.35), (-8, 17.45), -0.3, 2.15, (175, 164, 143))
        slab(-8, 17.45, 8, 1.9, 2.15, (190, 188, 171))
    return result
