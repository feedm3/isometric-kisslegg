"""Hotel-Gasthof Ochsen, Herrenstraße 21. See docs/inn-details.md."""

from functools import cache

from inn_fronts import (
    BRASS,
    CREAM,
    GLASS,
    IRON,
    casement,
    door,
    flowers,
    oval,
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


def ox(m, x, z):
    """A small gilded ox on an iron bracket between the centre casements."""
    for dx in (-0.94, 0.94):
        m.bar((x + dx, 0, z + 0.82), (x + dx, -0.62, z + 0.82), 0.055, IRON)
        m.bar((x + dx, 0, z + 0.45), (x + dx, -0.62, z + 0.82), 0.045, IRON)
        m.bar((x + dx, -0.62, z + 0.82), (x + dx, -0.62, z), 0.042, IRON)
    m.bar((x - 1.21, -0.62, z + 0.82), (x + 1.21, -0.62, z + 0.82), 0.06, IRON)
    oval(m, x, z, 1.23, 0.81, 0.64, IRON)
    oval(m, x, z, 1.17, 0.75, 0.67, BRASS)
    oval(m, x, z, 1.11, 0.69, 0.70, "165441")
    # The silhouette is original. Keep both horns distinct from the ears.
    oval(m, x + 0.11, z + 0.03, 0.62, 0.29, 0.72, BRASS)
    for dx in (-0.4, -0.18, 0.29, 0.5):
        m.south(x + dx, -0.73, z - 0.43, 0.107, 0.39, BRASS)
    for dx in (-0.79, -0.5):
        panel(
            m,
            [(x + dx, z + 0.48), (x + dx + 0.14, z + 0.22), (x + dx - 0.06, z + 0.20)],
            0.73,
            CREAM,
        )
    oval(m, x - 0.56, z + 0.11, 0.26, 0.19, 0.75, BRASS)
    oval(m, x - 0.71, z - 0.005, 0.15, 0.11, 0.78, "f8d694")
    oval(m, x - 0.61, z + 0.15, 0.044, 0.044, 0.8, IRON)
    panel(
        m,
        [
            (x + 0.6, z + 0.2),
            (x + 0.83, z + 0.11),
            (x + 0.91, z - 0.29),
            (x + 0.74, z - 0.14),
        ],
        0.75,
        BRASS,
    )


def entrance(m):
    x = WIDTH / 2
    door(m, x, 0.18, 2.19, 2.42)
    m.block(x - 1.46, -1.11, 2.69, 2.92, 1.16, 0.16, IRON, "2b5246", "5a8174")
    for dx in (-1.25, 1.25):
        m.bar((x + dx, 0, 2.16), (x + dx, -1.05, 2.68), 0.047, IRON)
        m.block(
            x + dx - 0.25, -0.7, -0.09, 0.5, 0.52, 0.83, "8c543c", "a0674c", "644435"
        )
        for bottom, radius, depth, tint in (
            (0.74, 0.38, 0.47, "476b47"),
            (1.11, 0.29, 0.5, "609057"),
        ):
            m.face(
                [
                    (x + dx - radius, -depth, bottom),
                    (x + dx + radius, -depth, bottom),
                    (x + dx, -depth, bottom + 0.72),
                ],
                tint,
            )
    ox(m, x, 4.26)


def front(m):
    m.south(0, 0, -0.15, WIDTH, 8.15, PLASTER)
    m.south(0, -0.02, -0.15, WIDTH, 0.71, "baa998")
    m.south(0, -0.03, 2.91, WIDTH, 0.14, "c4b8a2")
    for a, ridge, b, top in ((0, 7.7, 15.6, 12.35), (21.9, 28.3, WIDTH, 11.59)):
        panel(m, [(a, 7.93), (ridge, top - 0.07), (b, 7.93)], 0, PLASTER)
        for x in (ridge - 1.28, ridge + 1.28):
            casement(m, x, 8.47, 1.0, 1.22, shutters=PINE)
        oval(m, ridge, top - 1.03, 0.32, 0.33, 0.03, "ab9682")
        oval(m, ridge, top - 1.03, 0.23, 0.24, 0.05, GLASS)
    # The illustrated colour rhythm echoes the shutters of the inn.
    for i in range(-6, 7):
        x = WIDTH / 2 + i * 2.64
        shade = (PINE, SEA, PINE, GOLD, PINE, SEA, GOLD)[abs(i)]
        casement(m, x, 6.02, 1.22, 1.39, shutters=shade)
        if i:
            casement(m, x, 3.65, 1.22, 1.42, shutters=shade)
            casement(m, x, 0.92, 1.58, 1.57, frame="e5d7b6")
        if i in (-5, -3, 3, 5):
            flowers(m, x, 0.68, 1.61)
    entrance(m)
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
        for z in (1.09, 3.65, 6.02):
            casement(side, x, z, 1.26, 1.39)
    return together(m, side)
