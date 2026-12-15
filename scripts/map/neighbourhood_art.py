"""Original isometric garden miniatures, drawn in native map pixels at any density."""

import math
from copy import copy

import numpy as np
import sun
from PIL import Image, ImageChops, ImageDraw
from resident_reactions import noticing

SIZE = 40  # anchor to the right edge leaves room for the shadow of a tall prop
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
    covers = None  # shadows of rendered models, projected face by face

    def __init__(self, density):
        self.d = density
        self.scale = 1.0
        self.origin = (0, 0, 0)
        self.image = Image.new("RGBA", (SIZE * density,) * 2)
        self.height = Image.new("L", self.image.size)
        # Where each sample meets the ground, for the sun: see `ground`.
        self.stand = Image.new("I", self.image.size)
        self.pen = ImageDraw.Draw(self.image)
        self.heights = ImageDraw.Draw(self.height)
        self.stands = ImageDraw.Draw(self.stand)
        self.footing = [0, False]  # row and lock, shared by scaled groups
        self.cast = None
        self.mirror = None

    def scaled(self, factor, x=0, y=0, z=0):
        """Share the canvas and depth mask, keeping a contact point fixed.

        x and y are native pixels. z is the height in metres above the site.
        """
        group = copy(self)
        group.origin = tuple(
            offset + pivot * self.scale * (1 - factor)
            for offset, pivot in zip(self.origin, (x, y, z))
        )
        group.scale *= factor
        return group

    def moved(self, dx, dy):
        """Share the canvas, shifted in native pixels: a hop above its own shadow."""
        group = copy(self)
        group.origin = (self.origin[0] + dx, self.origin[1] + dy, self.origin[2])
        return group

    def mirrored(self, x):
        """Share the canvas, flipped left to right about a local column."""
        group = copy(self)
        group.mirror = x
        return group

    def xy(self, x, y):
        if self.mirror is not None:
            x = 2 * self.mirror - x
        ox, oy, _ = self.origin
        return (
            round((AX + ox + x * self.scale) * self.d),
            round((AY + oy + y * self.scale) * self.d),
        )

    def shape(self, method, pts, fill, z, width=0):
        points = [self.xy(x, y) for x, y in pts]
        if self.mirror is not None and method == "ellipse":
            (a, top), (b, bottom) = points  # the two corners of its box
            points = [(min(a, b), top), (max(a, b), bottom)]
        kwargs = (
            {"width": max(1, round(width * self.scale * self.d))}
            if method == "line"
            else {}
        )
        z = self.origin[2] + z * self.scale
        solid = isinstance(fill, str) or len(fill) < 4 or fill[3] >= 128
        for draw, value in (
            (self.pen, fill),
            (self.heights, round(max(0, z) * 32)),
            (self.stands, self.footing[0] if solid else 0),
        ):
            getattr(draw, method)(points, fill=value, **kwargs)

    def poly(self, pts, fill, z=0.1):
        self.shape("polygon", pts, fill, z)

    def line(self, pts, fill, width=0.25, z=0.7):
        self.shape("line", pts, fill, z, width)

    def oval(self, x, y, rx, ry, fill, z=0.1):
        self.shape("ellipse", [(x - rx, y - ry), (x + rx, y + ry)], fill, z)

    def ground(self, y=None, rise=None):
        """Say where the following parts meet the ground, for their sun shadow.

        Upright parts stand on native row y: a sample painted above that row
        is that far above the ground. With `rise`, in native pixels, the parts
        instead lie level at that height, like a table top or a hovering disc.
        Without arguments the parts cast nothing: use that for flat ground
        cover, ripples, wakes and reflections.
        """
        if self.footing[1]:
            return
        if y is None:
            self.footing[0] = 0
        elif rise is None:
            self.footing[0] = self.xy(0, y)[1] + 1
        else:
            self.footing[0] = -max(1, round(rise * self.scale * self.d))

    def afloat(self):
        """Keep the whole picture out of the sun pass.

        Open water and roofs carry their own painted shade, and a flat ground
        shadow would hang in the air beside them.
        """
        self.footing[:] = 0, True

    def outline(self):
        """Hard coverage of the ground shadow that the painted parts cast."""
        cast = sun.ground_shadow(self.image.getchannel("A"), self.stand, self.d)
        return ImageChops.lighter(cast, self.covers) if self.covers else cast

    def cover(self, shadow):
        """Add the ground that a depth-tested model darkens.

        A painted sample only casts for the side that faces the camera.
        """
        box = shadow.getbbox()
        if box and (min(box[:2]) < 1 or box[2] >= self.image.width or box[3] >= self.image.height):
            raise ValueError("A shadow leaves the work area")
        self.covers = ImageChops.lighter(self.covers, shadow) if self.covers else shadow

    def shade(self):
        """Feathered shadow coverage, and the painted ground cover it darkens."""
        if self.cast is None:
            flat = np.asarray(self.stand) == 0
            self.cast = sun.feather(self.outline(), self.d), flat
        return self.cast

    def lit(self, *, grade=True):
        """Artwork over its shadow, for sites without a foreground survey.

        Ground decor that continues the baked terrain keeps its own colours.
        """
        image = sun.graded(self.image, self.stand, self.d) if grade else self.image
        return sun.shaded(image, *self.shade())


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
    gaze=0,
    airborne=0,
    turn=1,
):
    """Local hands follow the pose. Airborne is in native pixels, above the feet's shadow.

    With turn=-1 the head looks back over the shoulder.
    """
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

    def head(a):
        return a if turn > 0 else 0.06 - a

    p.ground(y + airborne)
    for side in (-1, 1):
        h = side * 0.42
        foot = h + side * step * 0.55 + (0.65 if seated else 0)
        # A seated knee comes out from the seat, then the shin drops to the shoe.
        knee = (h + 0.88, -2.35) if seated else (h + 0.1 + 0.32 * airborne, -1.13)
        stroke(
            [(h, -2.5), knee, (foot, -0.23)],
            "#3c5056" if side < 0 else "#4b6269",
            0.57,
            0.45,
        )
        oval(foot + 0.15, -0.16, 0.46, 0.22, INK)
    poly([(-0.74, -4.65), (0.54, -4.53), (0.72, -2.48), (-0.64, -2.35)], dark, 0.95)
    poly([(-0.40, -4.59), (0.47, -4.44), (0.56, -2.56), (-0.29, -2.54)], shirt, 1.02)
    stroke([(-0.12, -4.55), (0.2, -4.31), (0.46, -4.53)], dark, 0.14, 1.08)
    for side, hand in zip((-1, 1), hands):
        if hand is None:  # The scene painter wraps this arm around a foreground figure.
            continue
        hx, hy = hand
        start = (side * 0.59, -4.30)
        # Elbows bend down for close work and out when the hand is lifted.
        bend = max(0, 0.88 - 0.38 * math.dist(start, (hx, hy)))
        elbow = (
            (hx + start[0]) / 2 + side * bend * (0.85 if hy < -4 else 0.55),
            (hy + start[1]) / 2 + bend,
        )
        stroke([start, elbow, (hx, hy)], skin, 0.36, 1.09)
        stroke([start, elbow], dark if side < 0 else shirt, 0.48, 1.13)
        oval(hx, hy, 0.21, 0.22, skin)
    oval(head(0.03), -5.27, 0.68, 0.82, hair)
    oval(head(0.19), -5.12, 0.56, 0.65, skin)
    oval(head(0.10), -5.72, 0.52, 0.27, hair)
    oval(head(-0.33), -5.40, 0.22, 0.43, hair)
    oval(head(0.61), -5.08, 0.15, 0.12, skin)
    oval(head(-0.12), -5.05, 0.12, 0.16, skin)
    oval(head(0.43), -5.28 + gaze, 0.075, 0.085, INK)
    stroke(
        [(head(0.31), -4.88), (head(0.40), -4.82), (head(0.54), -4.84)],
        hair,
        0.095,
        1.43,
    )
    if hat:
        oval(head(0.03), -5.86, 0.70, 0.38, HONEY)
        stroke([(head(-0.58), -5.86), (head(0.66), -5.78)], WOOD, 0.16, 1.7)
        stroke([(head(-0.72), -5.73), (head(0.97), -5.65)], "#dac08d", 0.23, 1.7)
    return at


def table(p, x, y, cloth):
    for dx, dy in [(-2, -0.3), (2.2, 0), (0, 1.1)]:
        p.ground(y + dy)
        p.line([(x + dx, y + dy - 2), (x + dx, y + dy)], WOOD, 0.35, 0.34)
    # The top and whatever is laid on it afterwards are level, 2 px up.
    p.ground(y, rise=2)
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


def garden_party(p, phase, wave):
    # The arriving guest stands just behind the right pole, at (+7.2, -1.65).
    for x, y in ((-7, 0), (5.15, -0.75)):
        p.ground(y)
        p.line([(x, y), (x, y - 10.4)], WOOD, 0.24, 1.5)
        p.oval(x, y - 10.4, 0.19, 0.20, HONEY, 3.1)
    points = [
        (-7 + 12.15 * t, -10.4 + 0.95 * math.sin(math.pi * t) - 0.75 * t)
        for t in (i / 20 for i in range(21))
    ]
    p.line(points, INK, 0.13, 2.8)
    for i, tone in zip(
        range(1, 19, 3), (CORAL, GOLD, BLUE, LINEN, PINK, MINT), strict=True
    ):
        x, y = points[i]
        p.poly([points[i], points[i + 2], (x + 0.6 + wave * 0.16, y + 1.22)], tone, 2.6)

    # A toast first at the back, then an answering gesture across the table.
    def toast(x, y, shade, facing, delay):
        lift = max(0, math.sin(math.tau * (phase - delay)))
        hand = 1.37, -3.48 - 1.44 * lift
        pose = person(
            p,
            x,
            y,
            shade,
            facing=facing,
            hands=((-0.9, -2.62), hand),
            lean=facing * 0.14 * lift,
        )
        u, v = pose(*hand)
        p.poly(
            [
                (u - 0.18, v + 0.07),
                (u + 0.18, v + 0.07),
                (u + 0.24, v - 0.51),
                (u - 0.24, v - 0.51),
            ],
            "#c68045",
            1.3,
        )
        p.line([(u - 0.24, v - 0.51), (u + 0.24, v - 0.51)], LINEN, 0.12, 1.42)
        p.oval(u - 0.09 * facing, v - 0.07, 0.16, 0.1, SKINS[shade][0], 1.3)

    toast(-2.2, -2.6, 1, 1, 0)
    table(p, 0, 1.3, LINEN)
    for x, y in [(-1.53, -0.79), (1.54, -0.75)]:
        p.oval(x, y, 0.47, 0.19, BLUE, 0.82)
        p.oval(x, y - 0.04, 0.35, 0.12, LINEN, 0.84)
    p.oval(0, -0.90, 0.85, 0.45, "#ce826b", 0.89)
    p.oval(0, -1.24, 0.84, 0.34, "#fff1c9", 1.01)
    for i in (-1, 0, 1):
        p.line([(i * 0.36, -1.24), (i * 0.36, -1.78)], CORAL, 0.13, 1.1)
        p.oval(i * 0.36 + 0.06 * wave, -1.92, 0.09, 0.14, GOLD, 1.13)
    toast(-4.4, 1.6, 0, 1, 0.12)
    toast(4.0, 1.55, 3, -1, 0.22)
    hop = max(0, 1 - (1.72 * wave) ** 2) * 0.46
    person(
        p,
        -0.15 + wave * 1.03,
        4.65 - hop,
        2,
        size=0.73,
        lean=0.23 * wave,
        hands=((-1.4, -4.05 + wave), (1.3, -4.05 - wave)),
        step=0.3,
        airborne=hop,
    )


def kite(p, shade, wave, wind):
    grip = 1.38 + 0.21 * wave, -4.8 + 0.25 * wind
    pose = person(
        p,
        -2,
        1,
        shade,
        hands=((-0.55, -3.0), grip),
        lean=0.19 * wave,
        step=0.3,
        hat=True,
        gaze=-0.12,
    )
    x, y = pose(*grip)
    p.line([(x - 0.22, y + 0.27), (x + 0.22, y - 0.27)], WOOD, 0.21, 1.3)
    p.oval(x + 0.16, y - 0.21, 0.22, 0.23, HONEY, 1.37)
    kx, ky = 4.5 + 1.6 * wave, -12.1 + 0.50 * wind
    p.line(
        [(x + 0.16, y - 0.21), ((x + kx) / 2 + 0.16, (y + ky) / 2 + 0.35), (kx, ky)],
        "#84765b",
        0.125,
        2,
    )
    top = (kx + 0.42 * wind, ky - 1.9)
    bottom = (kx - 0.44 * wind, ky + 2.35)
    left, right = (kx - 1.54, ky - 0.35 * wind), (kx + 1.54, ky + 0.35 * wind)
    p.poly([top, right, bottom, left], CORAL, 3.55)
    p.poly([top, left, (kx, ky)], GOLD, 3.63)
    p.poly([bottom, right, (kx, ky)], BLUE, 3.63)
    p.line([top, bottom], LINEN, 0.11, 3.66)
    p.line([left, right], LINEN, 0.11, 3.66)
    tail = [bottom, (kx + 0.66 * wave, ky + 3.45), (kx + 0.66 * wind, ky + 4.54)]
    p.line(tail, WOOD, 0.11, 3.1)
    for (x, y), tone in zip(tail[1:], (GOLD, CORAL), strict=True):
        p.poly(
            [
                (x - 0.47, y - 0.23),
                (x + 0.42, y + 0.24),
                (x + 0.39, y - 0.24),
                (x - 0.44, y + 0.21),
            ],
            tone,
            3.1,
        )


def bubbles(p, phase, shade):
    # The wand comes up to the lips, then rests while the bubbles drift away.
    blow = min(1.0, 1.9 * math.sin(math.pi * phase))
    grip = 1.21, -3.45 - 1.05 * blow
    tub = -0.75, -3.12
    pose = person(p, -1.5, 1.3, shade, size=0.84, hands=(tub, grip), gaze=-0.1 * blow)
    x, y = pose(*tub)
    p.line([(x, y - 0.33), (x, y + 0.42)], BLUE, 0.54, 0.86)
    p.oval(x, y - 0.33, 0.29, 0.13, GOLD, 0.94)
    x, y = pose(*grip)
    p.line([(x, y), (x + 0.16, y - 0.34)], GOLD, 0.16, 1.2)
    x += 0.19
    y -= 0.5
    p.oval(x, y, 0.32, 0.31, GOLD, 1.22)
    p.oval(x, y, 0.21, 0.19, (183, 220, 224, 114), 1.23)
    p.ground()  # soap film lets the sun through
    for i in range(5):
        t = (phase - (3 + 2 * i) / 16) % 1
        u, v = x + 0.33 + 5.25 * t, -3.04 - 5.3 * t + 0.81 * math.sin(5 * t + i) * t
        r = (0.25 + 0.54 * t) * min(1.0, (1 - t) * 6)
        p.oval(u, v, r, r, "#9cc3cd", 1.3 + t)
        p.oval(u, v, r * 0.83, r * 0.83, (223, 237, 221, 104), 1.3 + t)
        p.oval(u - r * 0.33, v - r * 0.46, r * 0.2, r * 0.14, "#fff9e1", 1.3 + t)


# Ground-plane offsets at the table ends and sides. The table measures
# roughly 2.75 x 1.5 metres in the atlas's 3.8 px/m oblique projection.
def tabletop(end, side):
    return 4.40 * end - 1.57 * side, 1.72 * end + 1.46 * side - 2.27


def rally(phase):
    # A strike at each end and a bounce three quarters of the way across.
    t = phase * 2 % 1
    direction = 1 if phase < 0.5 else -1
    end = direction * (2 * t - 1)
    if t < 0.75:
        h = (1 - t / 0.75) * (1.06 + 3.0 * t)
    else:
        rebound = (t - 0.75) * 4
        h = rebound * (1.06 + 0.23 * (1 - rebound))
    return end, h


def table_tennis(p, phase):
    end, h = rally(phase)

    def player(side, shade, tone):
        # The near edge of each bat follows the same contact point as the ball.
        x, y = tabletop(side, 0)
        swing = max(0, side * end)
        y += 0.46 * (1 - swing) - 1.06
        grip = 1.55 + 0.34 * swing, -3.05 - 0.22 * swing
        pose = person(
            p,
            side * 6.67,
            side * 1.72,
            shade,
            facing=-side,
            hands=((-0.95, -3.08), grip),
            step=0.52,
            gaze=0.11,
        )
        p.line([pose(*grip), (x + side * 0.22, y)], WOOD, 0.21, 1.06)
        p.oval(x + side * 0.22, y, 0.34, 0.49, INK, 1.13)
        p.oval(x + side * 0.22, y - 0.04, 0.29, 0.44, tone, 1.14)

    player(-1, 1, CORAL)
    corners = [tabletop(e, s) for e, s in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for e in (-0.8, 0.8):
        for s in (-0.82, 0.82):
            x, y = tabletop(e, s)
            p.ground(y + 2.27)
            p.line([(x, y), (x, y + 2.27)], "#42515a", 0.26, 0.35)
    p.ground(0, rise=2.27)
    p.poly([(x, y + 0.25) for x, y in corners], "#31575a", 0.66)
    p.poly(corners, "#487f79", 0.76)
    p.line(corners + corners[:1], LINEN, 0.13, 0.77)
    p.line([tabletop(-1, 0), tabletop(1, 0)], LINEN, 0.095, 0.77)
    left, right = tabletop(0, 1.09), tabletop(0, -1.09)
    upper = [(x, y - 0.55) for x, y in (left, right)]
    p.poly([left, right, *reversed(upper)], "#354957", 0.89)
    p.line(upper, LINEN, 0.11, 0.94)
    player(1, 0, "#468cb6")
    u, v = tabletop(end, 0)
    if abs(end) < 0.95:
        p.oval(u + 0.08, v, 0.26, 0.12, "#355e58", 0.77)
    p.ground(v + 2.27)
    p.oval(u, v - h - 0.17, 0.20, 0.20, "#fffbdd", 0.82 + h / 3)


def painter(p, shade, motion):
    p.ground(0.68)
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
    p.poly([(1.1, -2.81), (3.52, -3.42), (3.5, -2.55), (1.1, -2.18)], BLUE, 1.26)
    p.oval(2.77, -4.64, 0.26, 0.26, GOLD, 1.27)
    for x, y in [(1.33, -2.58), (1.73, -2.68)]:
        p.poly([(x - 0.21, y), (x, y - 0.96), (x + 0.22, y)], LEAF, 1.28)
    grip = 1.64, -3.97 + 0.39 * motion
    pose = person(p, -1.62, 1.15, shade, hands=((-0.57, -3.1), grip), hat=True)
    x, y = pose(*grip)
    tip = 1.48 + 0.22 * motion, y - 0.36
    p.line([(x - 0.15, y + 0.03), tip], WOOD, 0.15, 1.3)
    p.oval(*tip, 0.16, 0.10, LEAF, 1.32)
    x, y = pose(-0.57, -3.1)
    p.oval(x, y, 0.72, 0.37, HONEY, 1)
    for i, tone in enumerate((BLUE, GOLD, LEAF, CORAL)):
        p.oval(x - 0.41 + i * 0.28, y - 0.07 * math.sin(i), 0.11, 0.12, tone, 1.03)


def flower_roots(side):
    for row in (0, 1):
        for j in range(5):
            yield side * (0.36 + 0.73 * j + row * 0.85), 1.05 - 0.15 * j + row * 0.66


def watering(p, phase, shade, tilt, side, cue=None):
    # Stationary feet and a moving can. Rotate around the grip, so both the
    # handle and the water stream stay attached throughout the pour.
    soil = [(-0.2, 0.94), (3.02, 0.1), (4.65, 1.31), (1.15, 2.2)]
    p.poly([(side * x, y) for x, y in soil], "#816144", 0.05)
    for j, (x, y) in enumerate(flower_roots(side)):
        height = 1.21 + 0.24 * math.sin(j)
        p.line([(x, y), (x + 0.12, y - height)], LEAF, 0.15, 0.24)
        p.oval(x - 0.14, y - 0.42, 0.31, 0.15, MINT, 0.20)
        p.oval(x + 0.25, y - 0.71, 0.25, 0.13, LEAF, 0.29)
        p.oval(
            x + 0.12,
            y - height,
            0.33,
            0.29,
            [GOLD, CORAL, PINK][j % 3],
            0.46,
        )
        p.oval(x + 0.12, y - height, 0.105, 0.1, LINEN, 0.48)
    grip = 1.46, -3.04 - 0.31 * tilt
    pose = person(
        p,
        -1.55 * side,
        0.91,
        shade,
        facing=side,
        hat=True,
        # The free hand greets a passer-by. The can stays level in the other.
        **noticing(
            cue,
            ((-0.82, -2.62), grip),
            facing=side,
            free=(0,),
            lean=side * 0.48 * tilt,
            gaze=0.12,
        ),
    )
    x, y = pose(*grip)
    angle = tilt * 0.79
    c, s = math.cos(angle), math.sin(angle)

    def can(u, v):
        return x + side * (c * u - s * v), y + s * u + c * v

    p.line(
        [can(-0.4, 0.56), can(-0.2, 0), can(0.25, 0), can(0.52, 0.56)],
        "#41676a",
        0.18,
        0.8,
    )
    p.poly(
        [can(-0.58, 0.44), can(0.62, 0.44), can(0.54, 1.34), can(-0.52, 1.34)],
        "#508789",
        0.62,
    )
    p.line([can(-0.52, 0.57), can(0.56, 0.57)], "#8fc0b6", 0.14, 0.7)
    spout = can(1.82, -0.43)
    p.line([can(0.44, 1.09), spout], "#477d80", 0.24, 0.63)
    p.oval(*spout, 0.17, 0.24, "#a6bbaa", 0.64)
    if tilt > 0.34:
        p.ground()
        for i in range(5):
            t = (phase * 3 + i / 5) % 1
            p.oval(
                spout[0] + side * 0.72 * t,
                spout[1] + (0.77 - spout[1]) * t * t,
                0.10,
                0.14,
                "#a5daea",
                0.60 * (1 - t),
            )


def dog_trick(p, phase, shade, wave):
    # The biscuit leaves the fingertips, arcs into the muzzle and disappears.
    reach = math.sin(math.pi * min(1.0, phase * 1.6))
    grip = 0.48 + 1.24 * reach, -2.93 - 1.10 * reach
    pose = person(p, -1.6, 1.4, shade, hands=((-0.55, -2.6), grip), gaze=0.12)
    jump = max(0.0, 1 - (4 * (phase - 0.5)) ** 2)
    x, y = 2.8 - 0.52 * jump, 1.1 - 1.66 * jump
    p.ground(1.1)
    for dx in (-0.56, 0.48):
        p.line(
            [(x + dx, y - 0.57), (x + dx + 0.24 * jump, y + 0.08)],
            WOOD,
            0.28,
            0.24 + jump * 0.5,
        )
    p.line(
        [(x + 0.7, y - 1.08), (x + 1.18, y - 1.51 + 0.38 * wave)],
        WOOD,
        0.25,
        0.58 + jump * 0.5,
    )
    p.oval(x, y - 0.93, 0.86, 0.61, "#bd8753", 0.4 + jump * 0.5)
    p.line([(x - 0.63, y - 1.44), (x - 0.3, y - 1.12)], CORAL, 0.21, 0.5 + jump * 0.5)
    p.oval(x - 0.65, y - 1.55, 0.47, 0.5, HONEY, 0.6 + jump * 0.5)
    p.oval(x - 0.38, y - 1.41, 0.17, 0.35, WOOD, 0.62 + jump * 0.5)
    p.oval(x - 0.78, y - 1.75, 0.09, 0.09, INK, 0.61 + jump * 0.5)
    nose = x - 1.05, y - 1.56
    p.oval(*nose, 0.18, 0.13, INK, 0.62 + jump * 0.5)
    if phase <= 0.5:
        t = max(0, 4 * phase - 1)
        u, v = pose(*grip)
        p.oval(
            u + (nose[0] - u) * t,
            v + (nose[1] - v) * t - 4 * t * (1 - t),
            0.19,
            0.125,
            GOLD,
            1.1,
        )


def skipping(p, shade, angle):
    # The rope passes behind the body on its return from beneath the shoes.
    lift = 0.89 * max(0, math.cos(angle))
    y = 1 - lift
    wrist = -3.3 + 0.23 * math.cos(angle)
    radius = 2.97
    p.ground(1)

    def rope():
        pts = []
        for i in range(21):
            t = math.pi * i / 20
            pts.append(
                (
                    -0.84 * math.cos(t) - 0.58 * math.sin(2 * t),
                    y + 0.84 * wrist + radius * math.cos(angle) * math.sin(t),
                )
            )
        p.line(pts, CORAL, 0.18, 0.86)

    if math.sin(angle) >= 0:
        rope()
    person(
        p,
        0,
        y,
        shade,
        size=0.84,
        hands=((-1, wrist), (1, wrist)),
        step=0.12,
        airborne=lift,
    )
    if math.sin(angle) < 0:
        rope()


def paper_plane(p, phase, shade):
    # The children pass a single plane back and forth. Each catches it, turns
    # it in the hand for two frames, and launches it in the opposite direction.
    def player(x, y, shirt, size, facing):
        since_throw = (phase + (0.5 if facing < 0 else 0)) % 1
        follow = math.sin(math.pi * min(1.0, since_throw / 0.75))
        arm, release = 1.81, -4.24
        grip = arm - 0.43 * follow, release + 1.28 * follow
        person(
            p,
            x,
            y,
            shirt,
            size=size,
            facing=facing,
            hands=((-0.65, -2.6), grip),
            lean=0.18 * facing * follow,
            gaze=-0.08 * follow,
        )
        # Flight stays independent of the thrower's recovering arm.
        return x + facing * size * arm, y + size * release

    a = player(-4.85, 0.42, shade, 0.86, 1)
    b = player(4.85, 1.62, (shade + 2) % 6, 0.79, -1)
    if phase >= 0.5:
        a, b = b, a
    t = min(1.0, (phase * 2 % 1) * 4 / 3)
    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 6.4 * t * (1 - t)
    flip = (1 if phase < 0.5 else -1) * max(0, 1 - 8 * max(0, phase * 2 % 1 - 0.75))
    p.ground(1.13)
    tail = (x - 0.72 * flip, y - 0.4)
    tip = (x + 1.07 * flip, y - 0.55 + 0.52 * t)
    fold = (x - 0.26 * flip, y + 0.52)
    p.poly([tail, tip, fold, (x, y)], LINEN, 1.2)
    p.poly([(x, y), tip, fold], "#8fb0c1", 1.2)


def apples(p, phase, shade):
    p.ground(1.0)
    p.line([(2.5, 1.0), (2.15, -4.0), (3.05, -6.2)], WOOD, 0.55, 1.05)
    for dx, dy in [(-0.74, -4.55), (0.91, -5.65), (1.85, -4.2)]:
        p.oval(2.4 + dx, dy, 1.47, 1.20, LEAF, 1.5)
        p.oval(2.1 + dx, dy - 0.32, 1.0, 0.70, MINT, 1.7)
        p.oval(2.65 + dx, dy + 0.45, 0.24, 0.26, CORAL, 1.5)

    # Reach into the lower foliage and carry the fruit to a basket on one arm.
    lift = math.sin(math.pi * min(1.0, phase / 0.8)) ** 2
    grip = 0.16 + 1.15 * lift, -2.36 - 2.93 * lift
    pose = person(
        p,
        -0.5,
        1.7,
        shade,
        hands=((-0.57, -2.49), grip),
        lean=0.42 * lift,
        gaze=0.09 - 0.19 * lift,
    )
    x, y = pose(-0.57, -2.49)
    p.line(
        [(x - 0.75, y + 0.42), (x - 0.54, y), (x + 0.43, y), (x + 0.75, y + 0.42)],
        WOOD,
        0.16,
        0.68,
    )
    p.poly(
        [
            (x - 0.97, y + 0.36),
            (x + 0.98, y + 0.36),
            (x + 0.73, y + 1.06),
            (x - 0.74, y + 1.06),
        ],
        WOOD,
        0.51,
    )
    p.oval(x, y + 0.36, 0.98, 0.25, HONEY, 0.62)
    for dx in (-0.52, -0.1):
        p.oval(x + dx, y + 0.19, 0.23, 0.24, CORAL, 0.68)
    if 0.375 <= phase <= 0.8125:
        u, v = pose(*grip)
        p.oval(u, v + 0.07, 0.24, 0.24, CORAL, 0.67 + lift)


def guitar(p, shade, wave, beat):
    # Near hand strums over the sound hole, far hand changes chords.
    strum = 0.38, -2.96 + 0.39 * beat
    fret = 1.94 + 0.17 * wave, -3.95 - 0.14 * wave
    pose = person(p, -1.7, 0.4, shade, hands=(strum, fret))
    p.oval(-1.22, -2.27, 0.78, 0.90, "#ae7343", 1.01)
    p.oval(-1.18, -2.33, 0.72, 0.85, HONEY, 1.02)
    p.oval(-0.63, -2.82, 0.54, 0.61, HONEY, 1.04)
    p.oval(-0.88, -2.55, 0.25, 0.26, WOOD, 1.07)
    p.line([(-0.55, -2.87), (0.97, -4.15)], WOOD, 0.31, 1.13)
    p.line([(-1.43, -2.16), (0.98, -4.16)], LINEN, 0.095, 1.16)
    p.oval(1, -4.19, 0.21, 0.23, HONEY, 1.15)
    skin = SKINS[shade % 6][0]
    p.oval(*pose(*fret), 0.21, 0.20, skin, 1.16)
    p.line([pose(-0.40, -3.12), pose(*strum)], skin, 0.33, 1.17)
    p.oval(*pose(*strum), 0.21, 0.21, skin, 1.18)
    spread = abs(beat) * 0.82
    hop = 0.44 * max(0, beat)
    person(
        p,
        2.88 + 0.41 * wave,
        1.51 - hop,
        4,
        size=0.81,
        facing=-1,
        hands=((0.33 - spread, -3.81), (0.66 + spread, -3.81)),
        lean=-0.26 * wave,
        step=0.31,
        airborne=hop,
    )


def reading(p, shade, phase, cue=None):
    p.ground(0.7)
    for x in (-2.28, 1.93):
        y = -0.18 * x
        p.line(
            [(x - 0.27, y - 2.97), (x - 0.15, y - 1.42), (x + 0.14, y + 0.45)],
            WOOD,
            0.27,
            0.43,
        )
        p.line([(x + 0.48, y - 0.98), (x + 0.55, y + 0.76)], WOOD, 0.24, 0.32)
    for y in (-2.78, -2.16):
        p.line([(-2.87, y + 0.48), (2.21, y - 0.38)], HONEY, 0.48, 0.77)
    p.poly([(-2.73, -1.13), (2.13, -1.96), (2.87, -1.25), (-1.99, -0.44)], HONEY, 0.47)
    p.line([(-1.99, -0.44), (2.87, -1.25)], WOOD, 0.21, 0.44)

    # One page rolls over the spine, the right hand follows it then returns.
    t = min(1, max(0, phase * 2 - 0.38))
    turn = math.sin(math.pi * t)
    # Looking up from the book, either hand can leave it on the lap.
    notice = noticing(
        cue, ((-0.18, -3.37), (1.55 - 0.64 * turn, -3.29 - 0.38 * turn)), gaze=0.12
    )
    pose = person(p, 0, 0.45, shade, seated=True, **notice)
    p.poly(
        [
            (-0.20, -2.32),
            (0.76, -2.08),
            (1.75, -2.39),
            (1.72, -1.38),
            (0.76, -1.07),
            (-0.2, -1.29),
        ],
        BLUE,
        0.92,
    )
    p.line([(-0.14, -2.27), (0.76, -2.05), (1.67, -2.36)], LINEN, 0.14, 0.97)
    if 0 < t < 1:
        x = 0.76 + 0.83 * math.cos(math.pi * t)
        y = -2.36 - 0.77 * turn
        p.poly(
            [(0.76, -2.05), (x, y), (x, y + 0.87 * turn), (0.76, -2.05 + 0.86 * turn)],
            LINEN,
            1,
        )
    p.oval(*pose(*notice["hands"][0]), 0.18, 0.17, SKINS[shade % 6][0], 1.02)


def sweeping(p, shade, rise, cue=None):
    # Both hands lie on the shaft between the upper grip and the broom head.
    head = 0.89 + 1.13 * rise, 0.26 - 0.21 * rise
    grip = -0.02 - 0.28 * rise, -3.28 + 0.12 * rise

    def along(t):
        return tuple(a + (b - a) * t for a, b in zip(grip, head, strict=True))

    def hand(t):
        x, y = along(t)
        return x + 1.05, y - 0.7

    # The upper hand keeps the broom while the lower one lets go to greet.
    person(
        p,
        -1.05,
        0.7,
        shade,
        step=0.14,
        **noticing(cue, (hand(0), hand(0.39)), free=(1,), gaze=0.11),
    )
    x, y = head
    p.line([along(-0.18), head], WOOD, 0.20, 0.64)
    p.ground(y + 0.79)
    p.poly(
        [
            (x - 0.47, y + 0.02),
            (x + 0.37, y - 0.16),
            (x + 0.65, y + 0.71),
            (x - 0.64, y + 1.04),
        ],
        HONEY,
        0.14,
    )
    for dx in (-0.27, 0.0, 0.27):
        p.line(
            [(x + dx, y + 0.12), (x + 1.4 * dx, y + 0.80 - dx * 0.41)],
            "#ab7948",
            0.11,
            0.12,
        )
    p.line([(x - 0.5, y + 0.11), (x + 0.40, y - 0.11)], "#8b503b", 0.21, 0.23)


def artwork(kind, phase, shade, density, *, bed_side=1, cue=None):
    p = Paint(density)
    angle = math.tau * phase
    wave = math.sin(angle)
    # A short rest within each repeated gesture.
    a = math.tau * min(1.0, phase / 0.79)
    motion = math.sin(a)
    rise = (1 - math.cos(a)) / 2

    if kind == "gartenfest":
        garden_party(p, phase, wave)
    elif kind == "gartendrachen":
        kite(p, shade, wave, math.cos(angle))
    elif kind == "seifenblasen":
        bubbles(p, phase, shade)
    elif kind == "gartentischtennis":
        table_tennis(p, phase)
    elif kind == "gartenatelier":
        painter(p, shade, motion)
    elif kind in ("blumendusche", "blumenpflege"):
        watering(p, phase, shade, rise, bed_side, cue)
    elif kind == "hundetrick":
        dog_trick(p, phase, shade, wave)
    elif kind == "seilspringen":
        skipping(p, shade, angle)
    elif kind == "papierflieger":
        paper_plane(p, phase, shade)
    elif kind == "apfelernte":
        apples(p, phase, shade)
    elif kind == "gartenmusik":
        guitar(p, shade, wave, math.sin(2 * angle))
    elif kind == "lesestunde":
        reading(p, shade, phase, cue)
    elif kind == "hofkehren":
        sweeping(p, shade, rise, cue)
    else:
        raise ValueError(f"Unknown garden scene {kind}")
    return p
