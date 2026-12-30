"""Hotel-Gasthof Ochsen, Herrenstraße 21. See docs/inn-details.md."""

from functools import cache

from inn_fronts import (
    BRASS,
    GLASS,
    IRON,
    casement,
    door,
    panel,
    together,
    wall,
)

SEED = 209041559
BASE = 6.896
WIDTH = 34.81
LEFT = (88.38, 88.03)
RIGHT = (122.99, 91.74)
PINE, GOLD, SEA = "3b7c58", "ddae49", "588a9e"
PLASTER = "efe9d9"


def ox(m):
    """The small gilt animal projects at right angles to Herrenstraße."""
    x = 6.14
    m.bar((x, 0, 5.51), (x, -1.32, 5.51), 0.038, IRON)
    m.bar((x, 0, 6.13), (x, -1.28, 5.52), 0.031, IRON)
    for y in (-0.48, -1.04):
        m.bar((x, y, 5.51), (x, y, 4.93), 0.024, IRON)
        for u in (y - 0.07, y + 0.07):
            m.west(x, u, 4.50, 0.065, 0.26, BRASS)
    m.face(
        [
            (x, y, z)
            for y, z in (
                (-1.18, 4.88),
                (-1.04, 5.01),
                (-0.44, 4.99),
                (-0.36, 4.83),
                (-0.49, 4.67),
                (-1.02, 4.69),
            )
        ],
        BRASS,
    )
    m.west(x, -1.27, 4.76, 0.20, 0.22, "da9937")
    m.bar((x, -1.15, 4.94), (x, -1.26, 5.07), 0.029, BRASS)


def front(m):
    m.south(0, 0, -0.15, WIDTH, 8.15, PLASTER)
    m.south(0, -0.02, -0.15, WIDTH, 0.56, "baa998")
    for a, ridge, b, top in ((0, 7.7, 15.6, 12.35), (21.9, 28.3, WIDTH, 11.59)):
        panel(m, [(a, 7.93), (ridge, top - 0.07), (b, 7.93)], 0, PLASTER)
    # The hotel photo shows five axes under the west gable, three across
    # the link and four under the smaller gable. The two doors are offset.
    axes = (1.7, 4.7, 7.7, 10.7, 13.7, 16.8, 18.8, 20.8, 23.5, 26.65, 29.8, 32.95)
    for i, x in enumerate(axes):
        width = 0.93 if 5 <= i <= 7 else 1.26
        for z in (1.17, 4.49):
            if z < 2 and x in (7.7, 32.95):
                continue
            casement(m, x, z, width, 1.69)
            for dx, tone in zip(
                (-width / 2 - 0.43, width / 2 + 0.04),
                ((PINE, GOLD), (SEA, GOLD), (GOLD, PINE), (GOLD, SEA))[i % 4],
            ):
                m.south(x + dx, -0.08, z, 0.39, 1.69, tone)
    for x, z, shade in (
        (4.7, 7.64, SEA),
        (7.7, 7.64, GOLD),
        (10.7, 7.64, SEA),
        (7.7, 9.82, GOLD),
        (26.9, 8.11, PINE),
        (29.7, 8.11, SEA),
    ):
        casement(m, x, z, 1.07, 1.34, shutters=shade)
    for x, width, sill in ((7.7, 1.95, 0.18), (32.95, 1.62, 0.24)):
        for edge in (x - width / 2 - 0.42, x + width / 2):
            m.south(edge, -0.064, sill, 0.42, 2.48, "a4ac4b")
        door(m, x, sill, width, 2.48, "544136", glazed=True)
    for x in (6.14, 9.26):
        m.block(x - 0.24, -0.63, -0.03, 0.48, 0.48, 0.65, "827564", "a49882", "644435")
        panel(m, [(x - 0.26, 0.62), (x + 0.26, 0.62), (x, 1.29)], 0.4, "476b47")
    ox(m)
    for x in (0.32, 15.6, 21.9, WIDTH - 0.27):
        m.bar((x, -0.11, 0.06), (x, -0.11, 7.96), 0.072, "727673")


def roof_field(m, x, y, z, slope, rows, cols):
    """Illustrated mullions over the gridded fields visible in the orthophoto."""

    def pane(u, v, width, length, lift, tint):
        m.face(
            [
                (x + a, y + b, z + a * slope + lift)
                for a, b in (
                    (u, v),
                    (u + width, v),
                    (u + width, v + length),
                    (u, v + length),
                )
            ],
            tint,
        )

    pane(0, 0, cols * 1.16, rows * 1.46, 0.09, "b6b9b3")
    for i in range(cols):
        for j in range(rows):
            pane(
                1.16 * i + 0.055,
                1.46 * j + 0.055,
                1.05,
                1.35,
                0.12,
                ("485965", "516571")[(i + 2 * j) % 3 == 0],
            )


def roof(m):
    # nDOM1 shows two long ridges enclosing a lower centre, and a cross
    # roof connecting the front ends. LoD2 gives the perimeter and eaves.
    for left, ridge, right, top, end in (
        (-0.35, 7.7, 15.6, 12.35, 17.73),
        (21.9, 28.3, 35.67, 11.59, 16.75),
    ):
        for a, za, b, zb, tone in (
            (left, 7.92, ridge, top, "b47054"),
            (ridge, top, right, 7.92, "915443"),
        ):
            m.face(
                [(a, -0.44, za), (b, -0.44, zb), (b, end, zb), (a, end, za)],
                tone,
                tile=True,
            )
            panel(m, [(a, za), (a, za - 0.17), (b, zb - 0.17), (b, zb)], 0.44, "67463b")
        m.bar((ridge, -0.48, top), (ridge, end, top), 0.105, "cc8b6a")
    m.top(15.6, 0, 21.9, 16.42, 7.92, "897e72", shadow=True)
    for y, tone in ((-0.44, "bd7657"), (8.32, "814b3b")):
        m.face(
            [
                (15.6, y, 7.92),
                (21.9, y, 7.92),
                (26.4, 4.25, 10.48),
                (11.0, 4.25, 10.48),
            ],
            tone,
            tile=True,
        )
    m.bar((11.1, 4.25, 10.48), (26.45, 4.25, 10.48), 0.1, "d98e6c")
    m.south(15.6, -0.44, 7.77, 6.3, 0.15, "614a40")
    slope = (7.92 - 12.35) / (15.6 - 7.7)
    roof_field(m, 9.24, 10.42, 12.35 + 1.54 * slope, slope, 3, 4)
    slope = (7.92 - 11.59) / (35.67 - 28.3)
    roof_field(m, 29.08, 0.62, 11.59 + 0.78 * slope, slope, 4, 4)
    # Two light patches on the street slope and a higher stack on the east ridge.
    for x in (15.36, 19.41):
        for width, start, end, lift, tint in (
            (1.29, 0.94, 2.64, 0.12, "d7c6a9"),
            (1.06, 1.05, 2.53, 0.15, GLASS),
        ):
            m.face(
                [
                    (u, v, lift + 7.92 + (v + 0.44) * 2.56 / 4.69)
                    for u, v in (
                        (x - width / 2, start),
                        (x + width / 2, start),
                        (x + width / 2, end),
                        (x - width / 2, end),
                    )
                ],
                tint,
            )
    m.block(27.84, 7.12, 10.9, 1.34, 1.49, 3.06, "bd8666", "a86a54", "dba07b")
    m.block(27.7, 6.98, 13.96, 1.62, 1.77, 0.22, "615956", "534c49", "93867f")
    for x in (27.91, 28.59):
        m.top(x, 7.41, x + 0.53, 8.31, 14.19, IRON)
    # Retain the chamfered north extension. Its lower roof meets the west wing.
    inset = [
        (0.265, 16.4),
        (15.15, 16.4),
        (15.07, 21.03),
        (3.18, 21.06),
        (2.06, 20.05),
        (0.284, 17.57),
    ]
    m.face([(x, y, 6.28 - 0.093 * (y - 16.4)) for x, y in inset], "a69e8c", shadow=True)
    for (x, y), (u, v) in zip(inset[3:], inset[4:] + inset[:1]):
        m.face(
            [
                (x, y, 0),
                (u, v, 0),
                (u, v, 6.28 - 0.093 * (v - 16.4)),
                (x, y, 6.28 - 0.093 * (y - 16.4)),
            ],
            "e4d7bf",
        )


@cache
def ochsen():
    m = wall(LEFT, RIGHT, BASE)
    front(m)
    roof(m)
    side = wall((86.895, 104.369), LEFT, BASE)
    side.south(0, 0, 0, 16.41, 8.02, "f7f0de")
    m.west(-0.35, -0.44, 7.75, 18.17, 0.17, "67463b")
    for x in (2.24, 5.28, 8.02, 11.09, 14.4):
        for z in (1.17, 4.49):
            casement(side, x, z, 1.26, 1.39)
    return together(m, side)
