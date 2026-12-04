"""Original isometric garden miniatures, drawn in native map pixels at any density."""

import math

from PIL import Image, ImageDraw

SIZE = 38
AX, AY = 19, 23
INK, WOOD, HONEY = "#413c39", "#74523c", "#d0a469"
LEAF, MINT, LINEN = "#486b47", "#85a866", "#f7e9c9"
CORAL, BLUE, GOLD, PINK = "#d9604d", "#5489ae", "#edbc56", "#c47391"
COATS = [
    (CORAL, "#9d4038"),
    ("#78a69b", "#43776d"),
    (GOLD, "#ae7037"),
    ("#7992b3", "#4b5c82"),
    ("#b17f9e", "#81586d"),
    ("#7b9d65", "#536f4e"),
]
SKINS = [
    ("#eab98b", "#6c4734"),
    ("#bc815d", "#483932"),
    ("#e5ad87", "#875a37"),
    ("#ae7757", "#433b33"),
    ("#e9bd9e", "#766257"),
    ("#d39872", "#574237"),
]


class Paint:
    def __init__(self, density):
        self.d = density
        self.image = Image.new("RGBA", (SIZE * density,) * 2)
        self.height = Image.new("L", self.image.size)
        self.pen = ImageDraw.Draw(self.image)
        self.heights = ImageDraw.Draw(self.height)

    def xy(self, x, y):
        return round((x + AX) * self.d), round((y + AY) * self.d)

    def shape(self, method, pts, fill, z, width=0):
        points = [self.xy(x, y) for x, y in pts]
        kwargs = {"width": max(1, round(width * self.d))} if method == "line" else {}
        for draw, value in ((self.pen, fill), (self.heights, round(max(0, z) * 32))):
            getattr(draw, method)(points, fill=value, **kwargs)

    def poly(self, pts, fill, z=0.1):
        self.shape("polygon", pts, fill, z)

    def line(self, pts, fill, width=0.25, z=0.7):
        self.shape("line", pts, fill, z, width)

    def oval(self, x, y, rx, ry, fill, z=0.1):
        self.shape("ellipse", [(x - rx, y - ry), (x + rx, y + ry)], fill, z)

    def shadow(self, x, y, rx=1.5, ry=0.48):
        self.oval(x + 0.38, y + 0.13, rx, ry, (56, 49, 41, 58), 0.02)


def person(
    p,
    x,
    y,
    shade,
    *,
    hands=((0.0, -2.2), (1.2, -2.3)),
    facing=1,
    step=0,
    size=1,
    lean=0,
    hat=False,
    seated=False,
):
    """Three-quarter figure. Hand offsets follow the pose and face direction."""
    shirt, dark = COATS[shade % len(COATS)]
    skin, hair = SKINS[shade % len(SKINS)]
    dy = 1.15 if seated else 0

    def at(a, b):
        return x + (a * facing + lean * min(1, -b / 5)) * size, y + (
            b + dy * min(1, -b / 2)
        ) * size

    def oval(a, b, rx, ry, color):
        p.oval(
            *at(a, b), rx * size, ry * size, color, max(0.06, -(b + dy) * size / 3.5)
        )

    def stroke(points, color, width, z):
        p.line([at(*s) for s in points], color, width * size, z * size)

    def poly(points, color, z):
        p.poly([at(*s) for s in points], color, z * size)

    p.shadow(x, y, 1.3 * size, 0.42 * size)
    for side in (-1, 1):
        h = side * 0.42
        foot = h + side * step * 0.55 + (0.65 if seated else 0)
        stroke(
            [(h, -2.5), (h + (0.7 if seated else 0.1), -1.13), (foot, -0.23)],
            "#3c5056" if side < 0 else "#4b6269",
            0.57,
            0.45,
        )
        oval(foot + 0.15, -0.16, 0.46, 0.22, INK)
    poly([(-0.74, -4.65), (0.54, -4.53), (0.72, -2.48), (-0.64, -2.35)], dark, 0.95)
    poly([(-0.40, -4.59), (0.47, -4.44), (0.56, -2.56), (-0.29, -2.54)], shirt, 1.02)
    for side, (hx, hy) in zip((-1, 1), hands):
        start = (side * 0.59, -4.30)
        elbow = ((hx + start[0]) * 0.52, (hy + start[1]) * 0.50 + 0.22)
        stroke([start, elbow, (hx, hy)], skin, 0.36, 1.09)
        stroke([start, elbow], dark if side < 0 else shirt, 0.48, 1.13)
        oval(hx, hy, 0.21, 0.22, skin)
    oval(0.03, -5.27, 0.68, 0.82, hair)
    oval(0.19, -5.12, 0.56, 0.65, skin)
    oval(0.10, -5.72, 0.52, 0.27, hair)
    oval(-0.33, -5.40, 0.22, 0.43, hair)
    oval(0.61, -5.08, 0.15, 0.12, skin)
    oval(0.43, -5.28, 0.075, 0.075, INK)
    if hat:
        oval(0.03, -5.86, 0.70, 0.38, HONEY)
        stroke([(-0.72, -5.73), (0.97, -5.65)], "#dac08d", 0.23, 1.7)
    return at


def flowers(p, x, y):
    p.poly(
        [(x - 2, y), (x + 1.6, y - 0.8), (x + 2.7, y + 0.1), (x - 0.9, y + 0.9)],
        "#816144",
    )
    for j in range(6):
        X = x - 1.2 + j * 0.56
        Y = y + 0.25 - math.sin(j) * 0.45
        p.line([(X, Y), (X + 0.15, Y - 1.5)], LEAF, 0.16, 0.25)
        p.oval(X - 0.15, Y - 0.7, 0.33, 0.16, MINT, 0.3)
        p.oval(X + 0.18, Y - 1.5, 0.35, 0.29, [GOLD, CORAL, PINK][j % 3], 0.5)
        p.oval(X + 0.18, Y - 1.52, 0.11, 0.1, LINEN, 0.52)


def table(p, x, y, cloth):
    for dx, dy in [(-2, -0.3), (2.2, 0), (0, 1.1)]:
        p.line([(x + dx, y + dy - 2), (x + dx, y + dy)], WOOD, 0.35, 0.34)
    p.poly(
        [
            (x - 2.8, y - 2.2),
            (x + 0.2, y - 3.1),
            (x + 3.0, y - 2.15),
            (x - 0.2, y - 1.1),
        ],
        cloth,
        0.78,
    )
    p.poly(
        [
            (x - 2.8, y - 2.2),
            (x - 0.2, y - 1.1),
            (x + 3, y - 2.15),
            (x + 2.95, y - 1.65),
            (x - 0.2, y - 0.65),
            (x - 2.8, y - 1.70),
        ],
        "#a46f58",
        0.6,
    )


def bunting(p, w):
    for x, y in [(-7, 0), (6, -0.6)]:
        p.line([(x, y), (x, y - 11.1)], WOOD, 0.24, 1.5)
    points = [
        (-7 + i * 0.65, -11.1 + 1.15 * math.sin(math.pi * i / 20) - 0.6 * i / 20)
        for i in range(21)
    ]
    p.line(points, INK, 0.13, 2.4)
    for i in range(1, 19, 3):
        x, y = points[i]
        p.poly(
            [(x, y), (x + 1, y + 0.05), (x + 0.57 + w * 0.12, y + 1.25)],
            [CORAL, GOLD, BLUE, LINEN, PINK, MINT][i // 3],
            2.35,
        )


def artwork(kind, phase, shade, density):
    p = Paint(density)
    angle = math.tau * phase
    w = math.sin(angle)
    # A short rest within each repeated gesture.
    a = math.tau * min(1.0, phase / 0.79)
    motion = math.sin(a)
    rise = (1 - math.cos(a)) / 2

    if kind == "gartenfest":
        bunting(p, w)
        toast = -3.65 - 1.55 * rise
        raised_hand = person(
            p, -2.9, -3.5, 1, hands=((-1.05, -2.95), (1.45, toast)), step=w * 0.45
        )(1.45, toast)
        x, y = raised_hand
        p.poly(
            [
                (x - 0.18, y - 0.1),
                (x + 0.18, y - 0.1),
                (x + 0.24, y - 0.65),
                (x - 0.25, y - 0.65),
            ],
            "#e9c27a",
            1.4,
        )
        p.line([(x - 0.24, y - 0.65), (x + 0.24, y - 0.65)], LINEN, 0.11, 1.45)
        table(p, 0, 1.3, LINEN)
        for x, y in [(-1, -1.4), (1.45, -0.6)]:
            p.oval(x, y, 0.32, 0.18, BLUE, 0.85)
        p.oval(0, -1.5, 0.85, 0.53, "#ce826b", 0.90)
        p.oval(0, -1.80, 0.84, 0.34, "#fff1c9", 1.01)
        for i in (-1, 0, 1):
            p.line([(i * 0.36, -1.8), (i * 0.36, -2.34)], CORAL, 0.13, 1.1)
            p.oval(i * 0.36, -2.48, 0.09, 0.14, GOLD, 1.13)
        person(
            p,
            -4.6,
            2.5,
            0,
            hands=((-1, -3.5), (1.45, -4.8 + 0.6 * motion)),
            step=motion,
        )
        person(
            p,
            3.8,
            1.8,
            3,
            hands=((-0.7, -3.4), (1.3, -4.2 - 0.7 * w)),
            facing=-1,
            step=-w,
        )
        person(
            p,
            0.6 + 1.25 * w,
            4.55 + 0.27 * math.cos(angle),
            2,
            size=0.76,
            lean=0.35 * w,
            hands=((-1.4, -4.05 + 1.35 * motion), (1.3, -4.05 - 1.35 * motion)),
            step=1.5 * math.sin(2 * angle),
        )
    elif kind == "gartendrachen":
        person(
            p, -2, 1, shade, hands=((-0.55, -3.0), (1.35, -4.55)), step=0.3, hat=True
        )
        kx, ky = 4.5 + 1.6 * w, -12.1 + 0.5 * math.cos(angle)
        p.line([(-0.65, -3.55), (1.7, -6.8), (kx, ky)], "#84765b", 0.14, 2)
        p.poly(
            [
                (kx, ky - 2.1),
                (kx + 1.65, ky - 0.3),
                (kx, ky + 2.5),
                (kx - 1.65, ky - 0.3),
            ],
            CORAL,
            3.5,
        )
        p.poly([(kx, ky - 2.1), (kx - 1.65, ky - 0.3), (kx, ky - 0.3)], GOLD, 3.6)
        p.poly([(kx, ky + 2.5), (kx + 1.65, ky - 0.3), (kx, ky - 0.3)], BLUE, 3.6)
        p.line(
            [(kx, ky + 2.45), (kx + 0.8 * w, ky + 3.5), (kx - 0.7, ky + 4.4)],
            CORAL,
            0.22,
            3.1,
        )
    elif kind == "seifenblasen":
        person(p, -1.5, 1.3, shade, size=0.91, hands=((-0.55, -2.7), (1.23, -4.5)))
        p.line([(-0.4, -2.75), (0, -3.2)], GOLD, 0.18, 1.2)
        p.oval(0.15, -3.45, 0.3, 0.29, "#c0dede", 1.22)
        for i in range(5):
            f = (phase + i / 5) % 1
            X, Y = 0.45 + 5 * f, -3.55 - 5 * f + 0.38 * math.sin(5 * f + i)
            r = 0.24 + 0.58 * f
            p.oval(X, Y, r, r, "#9cc3cd", 1.3 + f)
            p.oval(
                X + 0.04, Y + 0.02, r * 0.73, r * 0.70, (223, 237, 221, 115), 1.3 + f
            )
            p.oval(X - r * 0.33, Y - r * 0.46, r * 0.2, r * 0.14, "#fff9e1", 1.3 + f)
    elif kind == "gartentischtennis":
        person(
            p,
            -4.4,
            -0.7,
            1,
            hands=((-0.65, -2.75), (1.7, -3.2 + 0.65 * motion)),
            step=motion * 0.5,
        )
        table(p, 0, 1.0, "#568b82")
        p.line(
            [(-2.45, -1.1), (0.2, -1.95), (2.65, -1.17), (-0.2, -0.28), (-2.45, -1.1)],
            LINEN,
            0.13,
            0.79,
        )
        p.line(
            [(-0.85, -1.8), (0.75, -1.18), (0.75, -1.75), (-0.85, -2.38)],
            "#dfdfc5",
            0.2,
            1,
        )
        p.oval(-2.4, -4 + 0.65 * motion, 0.42, 0.56, CORAL, 1.15)
        person(
            p,
            4.6,
            2.2,
            0,
            facing=-1,
            hands=((-0.9, -2.7), (1.85, -3.4 - 0.65 * motion)),
            step=-motion * 0.55,
        )
        p.oval(2.55, -1.55 - 0.65 * motion, 0.46, 0.55, BLUE, 1.05)
        p.oval(
            2.7 * math.cos(angle),
            -2.05 - 1.45 * abs(w) + 0.6 * math.cos(angle),
            0.23,
            0.22,
            LINEN,
            1.12,
        )
    elif kind == "gartenatelier":
        for end in [(0.8, 0.85), (4.1, 1.25), (3.8, -0.15)]:
            p.line([(2.45, -5.7), end], WOOD, 0.27, 0.78)
        p.poly([(0.9, -5.1), (3.9, -5.55), (3.85, -2.25), (0.65, -1.75)], HONEY, 1.18)
        p.poly([(1.1, -4.9), (3.66, -5.25), (3.61, -2.47), (0.94, -2.02)], LINEN, 1.23)
        p.poly(
            [
                (1.1, -3.15),
                (1.65, -4.12),
                (2.3, -3.55),
                (3.52, -4.35),
                (3.5, -2.55),
                (1.1, -2.18),
            ],
            "#81a299",
            1.25,
        )
        p.oval(2.77, -4.64, 0.26, 0.26, GOLD, 1.26)
        person(
            p,
            -1.9,
            1.15,
            shade,
            hands=((-0.5, -2.95), (1.5, -4.2 + 0.55 * motion)),
            hat=True,
        )
        p.line(
            [(-0.35, -3 + 0.55 * motion), (1.22, -3.65 + 0.55 * motion)],
            WOOD,
            0.15,
            1.2,
        )
        p.oval(-2.45, -2, 0.64, 0.34, HONEY, 1)
    elif kind in ("blumendusche", "blumenpflege"):
        flowers(p, 2, 1.0)
        flowers(p, 3.4, 1.8)
        person(
            p,
            -1.5 + 0.32 * motion,
            1.0,
            shade,
            lean=0.42 * rise,
            hat=True,
            hands=((-0.2, -3.1), (1.45, -2.72 - 0.3 * rise)),
        )
        p.oval(0.4, -1.35, 0.58, 0.49, "#5b9294", 0.67)
        p.line([(0.72, -1.31), (1.62, -1.8)], "#477d80", 0.23, 0.63)
        for i in range(4):
            t = (phase * 2 + i / 4) % 1
            p.oval(
                1.68 + 0.76 * t,
                -1.77 + 1.80 * t * t,
                0.12,
                0.14,
                "#9dc8d9",
                0.6 * (1 - t),
            )
    elif kind == "hundetrick":
        person(p, -1.6, 1.4, shade, hands=((-0.55, -2.6), (1.65, -3.65 - 0.8 * rise)))
        p.oval(1.7, -2.3 - 0.52 * rise, 0.33, 0.13, GOLD, 1.05)
        x, y = 2.8, 1.1 - 1.45 * rise
        p.shadow(x, 1.1, 1.13)
        for dx in (-0.56, 0.48):
            p.line(
                [(x + dx, y - 0.57), (x + dx + 0.24 * rise, y + 0.12)],
                WOOD,
                0.28,
                0.24 + rise * 0.3,
            )
        p.oval(x, y - 0.93, 0.86, 0.61, "#bd8753", 0.4 + rise * 0.4)
        p.oval(x - 0.65, y - 1.55, 0.47, 0.5, HONEY, 0.6 + rise * 0.4)
        p.oval(x - 0.38, y - 1.41, 0.17, 0.35, WOOD, 0.62 + rise * 0.4)
        p.oval(x - 1.05, y - 1.54, 0.18, 0.13, INK, 0.62 + rise * 0.4)
        p.line(
            [(x + 0.7, y - 1.08), (x + 1.1, y - 1.58 + 0.3 * w)],
            WOOD,
            0.25,
            0.58 + rise * 0.4,
        )
    elif kind == "seilspringen":
        p.shadow(0, 1)
        y = 1 - 1.25 * rise
        person(
            p, 0, y, shade, size=0.84, hands=((-1.0, -3.3), (1.0, -3.3)), step=0.35 * w
        )
        p.line(
            [
                (-0.85, y - 2.75),
                (-1.85, y - 2.75 + 2.9 * w),
                (0, y - 2.75 + 3.2 * w),
                (1.85, y - 2.75 + 2.9 * w),
                (0.85, y - 2.75),
            ],
            CORAL,
            0.2,
            0.85,
        )
    elif kind == "papierflieger":
        person(
            p,
            -2.6,
            1.2,
            shade,
            size=0.92,
            hands=((-0.6, -2.7), (1.5, -4.3 - 0.55 * motion)),
        )
        t = phase
        x, y = -1.05 + 7 * t, -3.25 - 2.6 * math.sin(math.pi * t) + 1.4 * t
        p.poly(
            [
                (x - 0.85, y - 0.42),
                (x + 1.3, y - 0.5),
                (x - 0.33, y + 0.63),
                (x - 0.36, y + 0.02),
            ],
            LINEN,
            1.2,
        )
        p.poly(
            [(x - 0.36, y + 0.02), (x + 1.3, y - 0.5), (x - 0.33, y + 0.63)],
            "#9cb8c0",
            1.2,
        )
    elif kind == "apfelernte":
        p.line([(2.5, 1.0), (2.15, -4.0), (3.05, -6.2)], WOOD, 0.55, 1.05)
        for dx, dy in [(-1.15, -4.55), (0.65, -5.65), (1.35, -4.2)]:
            p.oval(2.4 + dx, dy, 1.47, 1.20, LEAF, 1.5)
            p.oval(2.1 + dx, dy - 0.32, 1.0, 0.70, MINT, 1.7)
            p.oval(2.65 + dx, dy + 0.45, 0.32, 0.35, CORAL, 1.5)
        person(
            p,
            -0.5,
            1.7,
            shade,
            hands=((-0.65, -2.5), (1.2, -4.0 - 1.25 * rise)),
            lean=0.3 * rise,
        )
        p.oval(-2.05, 1.8, 0.98, 0.45, WOOD, 0.16)
        p.oval(-2.05, 1.56, 0.82, 0.30, HONEY, 0.24)
        for dx in (-0.35, 0.2):
            p.oval(-2 + dx, 1.41, 0.25, 0.24, CORAL, 0.33)
    elif kind == "gartenmusik":
        person(
            p,
            -1.7,
            0.4,
            shade,
            hands=((-0.65, -3.5), (1.25, -3.5 + 0.4 * motion)),
            step=motion * 0.35,
        )
        p.oval(-1.05, -2.35, 0.76, 0.92, HONEY, 1.0)
        p.oval(-0.52, -2.8, 0.48, 0.62, HONEY, 1.02)
        p.oval(-0.82, -2.48, 0.25, 0.28, WOOD, 1.05)
        p.line([(-0.45, -2.86), (1.2, -4.22)], WOOD, 0.26, 1.2)
        p.line(
            [(-1.4, -2.2), (-0.82, -2.60 + 0.35 * motion)],
            SKINS[shade % 6][0],
            0.25,
            1.18,
        )
        person(
            p,
            2.6,
            1.35,
            4,
            size=0.86,
            facing=-1,
            hands=((-0.05, -3.6), (1.15 - 0.47 * rise, -3.6)),
            step=w * 0.7,
        )
    elif kind == "lesestunde":
        p.line([(-1.45, -0.90), (-1.45, 0.65)], WOOD, 0.3)
        p.line([(1.4, -1.1), (1.4, 0.42)], WOOD, 0.3)
        p.poly([(-2, -1.5), (1.25, -1.95), (2.2, -1.35), (-1.3, -0.80)], HONEY, 0.5)
        person(p, 0, 0.45, shade, seated=True, hands=((0.2, -3.35), (1.15, -3.3)))
        p.poly(
            [
                (-0.05, -2.15),
                (0.85, -1.98),
                (1.72, -2.35),
                (1.65, -1.39),
                (0.85, -1.07),
                (-0.05, -1.27),
            ],
            BLUE,
            0.92,
        )
        p.poly(
            [
                (0.84, -1.99),
                (1.53 - 0.45 * rise, -2.52),
                (1.55 - 0.4 * rise, -1.5),
                (0.85, -1.13),
            ],
            LINEN,
            0.95,
        )
    elif kind == "hofkehren":
        x = -0.65 + 1.05 * motion
        person(
            p, x, 0.72, shade, hands=((0.28, -3.1), (1.02, -4.10)), step=0.7 * motion
        )
        p.line([(x + 0.75, -3.88), (x + 2.25 + 0.7 * rise, 0.42)], WOOD, 0.21, 0.64)
        p.poly(
            [
                (x + 2.0 + 0.7 * rise, 0.10),
                (x + 2.52 + 0.7 * rise, -0.15),
                (x + 2.96 + 0.7 * rise, 0.78),
                (x + 1.87 + 0.7 * rise, 1.10),
            ],
            HONEY,
            0.14,
        )
    else:
        raise ValueError(f"Unknown garden scene {kind}")
    return p
