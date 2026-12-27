"""Parkstraße 6. The west-facing engine bays and pitched wings in survey metres."""

from functools import cache

from civic_models import Model

SEED = 2479130554
PLASTER = "f1e8d5"
GLASS = "394b56"
ZINC = "55565a"
TRIM = "f6f0dc"


def appliance_bay(m, wall, centre, span, modern):
    """Three sectional doors on the extension, four red folding doors on the old hall."""
    left = centre - span / 2
    height = 3.96 if modern else 3.54
    m.west(wall - 0.02, left - 0.09, -0.02, span + 0.18, height + 0.17, "877765")
    m.west(wall - 0.05, left, 0, span, height, "e3dfcc" if modern else "b43930")
    sill = 1.13 if modern else 0.73
    if modern:
        m.west(wall - 0.08, left, 0, span, sill - 0.08, "db402c")
        m.west(wall - 0.10, left, 0.52, span, 0.05, "ac372a")
    else:
        for i in range(1, 4):
            m.west(wall - 0.08, left + span * i / 4 - 0.03, 0, 0.06, height, "762e28")
        m.west(wall - 0.10, centre - 0.14, 0.38, 0.09, 0.36, ZINC)
    rows = 4 if modern else 3
    w, h = span / 4, (height - sill) / rows
    gap = 0.05 if modern else 0.095
    for i in range(4):
        for j in range(rows):
            y, z = left + i * w + gap, sill + j * h
            colour = ("35444e", "435660", "576b72")[(i + 2 * j) % 3]
            m.west(wall - 0.09, y, z, w - 2 * gap, h - 2 * gap, colour)


def window(m, x, y, z, width, height, *, south=False):
    """Pale mullions and a narrow stone ledge."""

    def pane(offset, u, v, w, h, tone):
        if south:
            m.south(x + u, y - offset, z + v, w, h, tone)
        else:
            m.west(x - offset, y + u, z + v, w, h, tone)

    pane(0.03, -0.12, -0.09, width + 0.24, height + 0.21, "c4b8a6")
    pane(0.06, 0, 0, width, height, GLASS)
    pane(0.08, 0, height * 0.63, width, 0.06, "bfc9bf")
    pane(0.09, width / 2 - 0.05, 0, 0.1, height, TRIM)
    pane(0.12, -0.14, -0.11, width + 0.28, 0.14, TRIM)


def radio_room(m):
    # Projecting, chamfered bay between the two door styles.
    outline = [
        (-0.2, 22.8),
        (-1.6, 23.65),
        (-1.6, 25.55),
        (-0.2, 26.4),
        (1.2, 26.4),
        (1.2, 22.8),
    ]
    peak = (-0.23, 24.6, 3.97)
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        m.face([(*a, 0), (*b, 0), (*b, 2.85), (*a, 2.85)], PLASTER)
        if i < 3:

            def at(t, z, a=a, b=b):
                return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)

            for l, r in [(0.12, 0.48), (0.52, 0.88)]:
                # Set each pane a little proud of the wall, including the
                # angled returns, so a change in sampling cannot erase it.
                glass = [at(l, 1.07), at(r, 1.07), at(r, 2.23), at(l, 2.23)]
                m.face([(x - 0.035, y, z) for x, y, z in glass], GLASS)
                for z in (1.08, 1.62, 2.23):
                    m.bar(at(l, z), at(r, z), 0.057, "694b39")
                for t in (l, r):
                    m.bar(at(t, 1.08), at(t, 2.24), 0.056, "694b39")
            m.bar(at(0.06, 0.98), at(0.94, 0.98), 0.085, "ad9f88")
        m.face(
            [(*a, 2.85), (*b, 2.85), peak],
            ("4d5361", "606675", "383f4e")[i % 3],
            shadow=True,
        )
        m.bar((*a, 2.85), peak, 0.045, "252f38")
    m.block(-1.75, 24.36, 0.45, 0.17, 0.47, 0.32, "ad9264", "866743", "d2b88a")
    m.west(-1.76, 24.4, 0.68, 0.38, 0.06, ZINC)


@cache
def station():
    # Southwest gable, aligned to the LoD2 ridge. DOP20 and nDOM1 carry the
    # higher roof to the radio room, beyond the split in the original mesh.
    m = Model((253.56, 250.92, 9.69), -0.061)
    # On the east side the low pitch continues past the tower underneath
    # the taller hall. Its south end still follows the LoD2 split at 15.53.
    for x, y, end, right, ridge, eave, peak, rear, rear_eave in [
        (0, 0, 24.15, 13.1, 7.07, 6.92, 9.79, 0, 7.26),
        (0.97, 24.15, 41.92, 16.93, 7.55, 4.72, 7.34, 15.53, 3.08),
    ]:
        m.west(x, y, -0.4, end - y, eave + 0.4, PLASTER)
        m.face(
            [
                (x, y, -0.4),
                (right, y, -0.4),
                (right, y, rear_eave),
                (ridge, y, peak),
                (x, y, eave),
            ],
            "e0d6c6",
        )
        for edge, start, z, tone in [
            (x - 0.36, y, eave, "ae5a3d"),
            (right + 0.35, rear, rear_eave, "894531"),
        ]:
            m.face(
                [
                    (edge, start - 0.24, z),
                    (edge, end + 0.24, z),
                    (ridge, end + 0.24, peak),
                    (ridge, start - 0.24, peak),
                ],
                tone,
                tile=True,
            )
            m.bar((edge, start - 0.24, z), (ridge, start - 0.24, peak), 0.09, "743e32")
        m.bar((ridge, y - 0.24, peak), (ridge, end + 0.24, peak), 0.11, "ce7953")
        m.west(x - 0.37, y - 0.25, eave - 0.18, end - y + 0.5, 0.2, "544940")

    # The low workshop and the hose tower sit behind the northern pitch.
    m.face(
        [
            (13, 15.53, -0.3),
            (16.93, 15.53, -0.3),
            (16.93, 15.53, 3.08),
            (13, 15.53, 4.88),
        ],
        "d9cdb9",
    )
    m.bar((17.28, 15.29, 3.07), (17.28, 25, 3.07), 0.09, "544940")
    m.south(16.9, 30.66, -0.25, 1.94, 2.68, PLASTER)
    m.face(
        [
            (19.08, 30.48, 2.3),
            (19.08, 42.16, 2.3),
            (17, 42.16, 3.21),
            (17, 30.48, 3.21),
        ],
        "95513b",
        tile=True,
    )
    m.block(14.24, 25.0, -0.3, 4.16, 3.42, 10.85, "dfd6bd", "d2c8b7", "59585a")
    m.block(14.17, 24.93, 10.02, 4.3, 3.56, 0.98, "5b5860", "444950", "74777a")
    for x in (14.56, 15.54, 16.52, 17.5):
        m.south(x, 24.9, 10.12, 0.67, 0.69, "242f38")
        for i in range(3):
            m.south(x, 24.88, 10.23 + i * 0.18, 0.67, 0.046, "56565a")
    m.bar((14.9, 26, 11), (14.9, 26, 15.5), 0.051, "626672")
    m.block(7.84, 3.02, 8.44, 0.94, 0.85, 1.58, "8c8170", "aba494", "5a5650")

    # South gable. The window divisions are illustrative.
    m.south(0, -0.02, -0.13, 13.1, 0.81, "aea696")
    for z in (1.12, 4.47):
        for x in (1.5, 4.15, 7.48, 10.17):
            window(m, x, 0, z, 1.4, 1.6, south=True)
    window(m, 6.23, 0, 7.25, 1.34, 1.19, south=True)
    m.west(-0.05, 0.4, 0, 2.18, 2.44, "887461")
    m.west(-0.08, 0.55, 0, 1.88, 2.29, "4b5c5b")
    m.west(-0.1, 1.43, 0, 0.1, 2.29, TRIM)
    m.west(-0.1, 0.52, 1.74, 1.96, 0.09, TRIM)
    for i in range(3):
        x = -0.33 * (i + 1)
        m.block(
            x, 0.26, -0.4, 0.34, 2.46, 0.68 - i * 0.13, "ae9d87", "907e6d", "d4c9b8"
        )
    # Sepia-toned mural above the entrance. No reproduction of the artwork.
    m.west(-0.04, 0.28, 3.29, 2.64, 3.1, "d6c6ad")
    m.face(
        [
            (-0.07, 0.59, 5.79),
            (-0.07, 2.61, 5.79),
            (-0.07, 2.61, 4.31),
            (-0.07, 1.6, 3.64),
            (-0.07, 0.59, 4.31),
        ],
        "b09c80",
    )
    for a, b in ((0.91, 2.29), (2.29, 0.91)):
        m.bar((-0.15, a, 5.34), (-0.15, b, 4.35), 0.075, "f0debc")
        m.west(-0.17, a - 0.22, 5.19, 0.45, 0.23, "906447")
    m.west(-0.22, 1.35, 4.72, 0.50, 0.43, "8c5239")
    m.west(-0.24, 1.15, 4.69, 0.91, 0.10, "7b4933")
    for i in range(4):
        centre = 5.61 + 4.89 * i
        appliance_bay(m, 0, centre, 4.15, False)
        window(m, 0, centre - 0.81, 4.73, 1.62, 1.46)
    m.face(
        [
            (-1.07, 2.78, 3.86),
            (-1.07, 23.56, 3.86),
            (0.02, 23.56, 4.34),
            (0.02, 2.78, 4.34),
        ],
        "a65335",
        tile=True,
    )
    m.west(-1.08, 2.78, 3.73, 20.78, 0.16, ZINC)
    for y in (0.08, 12.96, 41.7):
        x = 0.83 if y > 24 else -0.14
        m.west(x, y, 0, 0.16, 4.7 if y > 24 else 6.91, ZINC)

    for i in range(3):
        appliance_bay(m, 0.97, 28.96 + 5.14 * i, 4.4, True)
        y = 26.93 + 4.63 * i
        m.block(2.1, y - 0.92, 5.13, 2.96, 1.84, 1.5, "484957", "373d43", "8f503c")
        window(m, 2.1, y - 0.58, 5.28, 1.16, 1.09)
        m.top(1.98, y - 1.07, 5.65, y + 1.07, 6.67, "995238")
    radio_room(m)
    return m
