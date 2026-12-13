"""Four fictional western discoveries. Survey and staging notes in docs/moor-scenes.md."""

from math import atan, cos, pi, sin, tau

from neighbourhood_art import GOLD, HONEY, INK, LINEN, WOOD, person
from raster import SCALE, C, D
from village_scenes import ease

CART = "#c54d35"
GINGER = "#ef8038"
DUCK = "#ffda39"
SOCK = "#dc4264"


def sod(p, x, y, z, *, turf=False):
    """Cut face, damp end grain and sunlit top of a peat brick."""
    p.poly(
        [
            (x - 0.7, y - 0.18),
            (x + 0.36, y - 0.08),
            (x + 0.36, y + 0.35),
            (x - 0.7, y + 0.22),
        ],
        "#714432",
        z,
    )
    p.poly(
        [
            (x + 0.36, y - 0.08),
            (x + 0.73, y - 0.27),
            (x + 0.73, y + 0.15),
            (x + 0.36, y + 0.35),
        ],
        "#432f2b",
        z,
    )
    p.poly(
        [
            (x - 0.7, y - 0.18),
            (x - 0.32, y - 0.39),
            (x + 0.73, y - 0.27),
            (x + 0.36, y - 0.08),
        ],
        "#809949" if turf else "#a16c47",
        z + 0.08,
    )
    p.line([(x - 0.53, y - 0.06), (x - 0.2, y + 0.01)], "#be7a4f", 0.09, z)
    if turf:
        p.line(
            [(x - 0.53, y - 0.65), (x - 0.28, y - 0.27), (x - 0.21, y - 0.62)],
            "#bac955",
            0.13,
            z + 0.13,
        )


# The longitudinal axis follows the original loading straight. Orthographic
# foreshortening acts on the ground plane *after* offsetting both rails.
GAUGE = 0.60  # Clear distance between the inner faces of the railheads.
RAIL_HEAD_WIDTH = 0.055
RAIL_OFFSET = (GAUGE + RAIL_HEAD_WIDTH) / 2
BEARING = atan(0.12 / C)
BEND_START = 6.0
RADIUS = 13.2
BEND_END = BEND_START + RADIUS * (1.38 - BEARING)
TRACK_END = BEND_END + 7.6


def track_point(s, across=0, height=0):
    """Metres along and across the track to native camera pixels."""
    a = BEARING + max(0, min(s, BEND_END) - BEND_START) / RADIUS
    straight = min(s, BEND_START)
    tail = max(0, s - BEND_END)
    x = straight * cos(BEARING) + RADIUS * (sin(a) - sin(BEARING)) + tail * cos(a)
    y = straight * sin(BEARING) + RADIUS * (cos(BEARING) - cos(a)) + tail * sin(a)
    return SCALE * (x + across * sin(a)), SCALE * (
        C * (across * cos(a) - y) - D * height
    )


def trolley(p, s, rise, cap):
    """Planked peat wagon on a steel chassis, coordinates in metres."""

    def at(x, y, z):
        return track_point(s + x, y, z)

    def plank(x0, x1, across, lo, hi, color):
        p.poly(
            [
                at(x0, across, lo),
                at(x1, across, lo),
                at(x1, across, hi),
                at(x0, across, hi),
            ],
            color,
            hi,
        )

    x, y = at(0, 0, 0)
    p.shadow(x, y, 5.25, 1.18)
    for side in (-1, 1):
        for axle in (-0.71, 0.71):
            u, v = at(axle, side * RAIL_OFFSET, 0.166 + 0.20)
            p.oval(u, v, 0.7, 0.60, INK, 0.36)
            p.oval(u, v, 0.56, 0.49, "#877f70", 0.36)
            for i in range(5):
                a = i * tau / 5 + s / 0.20
                p.line(
                    [(u, v), (u + 0.53 * cos(a), v + 0.46 * sin(a))], INK, 0.13, 0.36
                )
            p.oval(u, v, 0.20, 0.17, GOLD, 0.36)
    plank(-1.48, 1.48, 0.42, 0.51, 0.67, "#363539")
    plank(-1.40, 1.40, 0.42, 0.61, 0.67, "#776052")
    # Far side and load. Leave the centre clear for the passenger.
    p.poly(
        [
            at(a, b, 1.5)
            for a, b in [(-1.24, -0.6), (1.24, -0.6), (1.24, 0.6), (-1.24, 0.6)]
        ],
        "#54312a",
        1.5,
    )
    p.line([at(-1.24, -0.6, 1.5), at(1.24, -0.6, 1.5)], "#d68850", 0.22, 1.5)
    for i in range(3):
        for dx in (-0.92, -0.56, 0.53, 0.89):
            sod(p, *at(dx, 0.29 * i - 0.31, 1.5 + 0.13 * (i == 1)), 1.54)
    # A pink nose and two paws appear over the lip under the new load.
    if rise > 0:
        v = y - 3.10 - 2.60 * rise
        p.oval(x, v + 0.42, 0.92, 1.18, "#35323e", 1.82)
        p.oval(x - 0.11, v + 0.32, 0.70, 0.47, "#675459", 1.9)
        for side in (-1, 1):
            p.oval(x + side * 0.38 - 0.08, v, 0.17, 0.20, LINEN, 1.9)
            p.oval(x + side * 0.38 - 0.12, v - 0.03, 0.095, 0.12, INK, 1.9)
        p.oval(x - 0.18, v + 0.29, 0.29, 0.20, "#fb9181", 1.92)
    if cap:
        sod(p, x, y - 3.95 - 2.60 * rise, 2.1, turf=True)
    for i in range(4):
        z = 0.67 + i * 0.2075
        p.poly(
            [
                at(-1.24, a, b)
                for a, b in [(-0.6, z), (0.6, z), (0.6, z + 0.21), (-0.6, z + 0.21)]
            ],
            "#803c2e" if i % 2 else "#914930",
            z,
        )
        plank(-1.24, 1.24, 0.6, z, z + 0.21, CART if i % 2 else "#b74b32")
        plank(-1.24, 1.24, 0.6, z, z + 0.035, "#8a392c")
    for dx in (-1.18, -0.7, 0.7, 1.18):
        plank(dx - 0.045, dx + 0.045, 0.61, 0.62, 1.51, "#553d36")
        for z in (0.82, 1.32):
            p.oval(*at(dx, 0.61, z), 0.076, 0.067, "#e1ba86", z)
    p.line(
        [at(-1.24, -0.6, 1.5), at(-1.24, 0.6, 1.5), at(1.24, 0.6, 1.5)],
        "#ffa761",
        0.18,
        1.5,
    )
    if rise > 0.39:
        for side in (-1, 1):
            p.oval(*at(0.17 * side, 0.60, 1.51), 0.21, 0.17, "#fb9181", 1.52)


def peat(p, t):
    f = t * 48
    distance = 0.045 + 2.84 * (ease(f, 22, 33) - ease(f, 34, 47))
    x, y = track_point(distance)
    plant = ease(f, 1, 7)
    lift = ease(f, 7, 15)
    swing = lift - ease(f, 18, 33)
    recoil = ease(f, 22, 26) - ease(f, 33, 44)
    # Two hands and the wide blade all rotate around the same grip.
    a = 0.43 + 1.19 * swing
    u = -8.62 + 0.19 * swing - 0.13 * recoil
    v = -2.12 + 0.65 * (plant - lift) - 0.36 * swing

    def spade(r, s=0):
        return u + r * sin(a) + s * cos(a), v + r * cos(a) - s * sin(a)

    pose = person(
        p,
        -9.74,
        0.25,
        1,
        hands=(None, None),
        step=0.47,
        gaze=0.11 * (plant - lift) - 0.1 * recoil,
        lean=0.64 * (plant - lift) - 0.42 * recoil,
        hat=True,
    )
    p.poly([pose(-0.49, -4.58), pose(0.52, -4.52), pose(0.24, -3.93)], "#a9362b", 1.14)
    p.line([pose(-0.36, -4.54), pose(0.48, -4.46)], "#ff8c56", 0.15, 1.18)
    p.line([pose(-0.5, -2.62), pose(0.55, -2.66)], WOOD, 0.2, 0.89)
    p.line([spade(-0.9), spade(2.07)], HONEY, 0.21, 0.76)
    p.poly(
        [spade(1.75, -0.18), spade(1.95, 0.19), spade(2.88, 0.19), spade(2.91, -0.22)],
        "#566065",
        0.59 * swing + 0.13,
    )
    p.line([spade(1.95, 0.17), spade(2.89, 0.17)], "#d2ddd7", 0.11, 0.6 * swing + 0.14)
    for s, r in [(-1, -0.61), (1, 0.48)]:
        elbow = pose(-0.59 if s < 0 else 1.09, -2.97 + 0.39 * (plant - lift))
        p.line(
            [pose(0.58 * s, -4.32), elbow],
            "#43776d" if s < 0 else "#78a69b",
            0.45,
            0.95,
        )
        p.line([elbow, spade(r)], "#bc815d", 0.31, 0.86)
        p.oval(*spade(r), 0.22, 0.22, "#db9869", 0.91)

    rise = ease(f, 22, 27) - ease(f, 36, 42)
    if 6 <= f < 22:
        bx, by = spade(2.45, 0.47)
        air = max(0, (f - 15) / 7)
        bx += (x - bx) * air
        by += (y - 3.95 - by) * air - 13.0 * air * (1 - air)
        sod(p, bx, by, max(0.12, -by / 3.5), turf=True)
    trolley(p, distance, rise, 22 <= f < 42)


def bale(p, x, y):
    # The orientation of each straw follows the drum's actual travel.
    p.shadow(x, y, 3.54, 0.72)
    u, v = x + 1.02, y - 2.49

    def rim(r, a):
        return u + 0.75 * r * cos(a + x / 2.39), v + r * sin(a + x / 2.39)

    for dx, tone in [
        (-2.41, "#a66431"),
        (-2.22, "#d18a34"),
        (-1.92, "#737342"),
        (-1.76, "#ce8733"),
        (-0.67, "#737342"),
        (-0.51, "#d59538"),
        (0, "#985728"),
    ]:
        p.oval(u + dx, v + dx * 0.17, 1.82, 2.46, tone, 0.74)
    p.oval(u, v, 1.73, 2.32, "#efbb50", 0.75)
    p.line(
        [rim(0.09 + i * 0.021, i * tau / 32) for i in range(101)], "#d88c32", 0.12, 0.76
    )
    for i in range(20):
        a = tau * i / 20
        p.line(
            [rim(2.36, a), rim(2.54 + 0.14 * sin(i * 8), a + 0.12)],
            "#af6d29" if i % 2 else "#ffe284",
            0.11,
            0.76,
        )
        for r in (1.33 + 0.53 * cos(i * 5), 1.85 + 0.29 * sin(i * 7)):
            p.line([rim(r, a), rim(r - 0.19, a + 0.24)], "#ffe48a", 0.11, 0.77)


def tabby(p, t):
    # The bale rolls under the cat's feet. It jumps at the reversal,
    # freezes with its paws spread and catches up in a flurry of steps.
    f = t * 48
    a = tau * t
    x = -2.95 * cos(a)
    y = 0.12 * x
    bale(p, x, y)
    air = max(0, 1 - ((f - 24) / 5) ** 2)
    u = x + 0.64 * air
    v = y - 5.22 - 2.8 * air
    # Leave the bale at farm scale and keep the smaller cat on its crest.
    p = p.scaled(0.56, u, v, 1.52)
    for side in (-1, 1):
        for limb in (-1, 1):
            hip = u + limb * 0.62 + 0.12 * side
            cycle = 4 * a + pi * (limb + side) / 2
            paw = hip - 0.31 * sin(cycle) + 0.64 * air * limb
            # The two paw pairs meet the curved upper edge.
            h = (
                v
                + 0.17 * (paw - x) ** 2
                - 0.31 * max(0, sin(cycle + pi / 2))
                - 0.44 * air
            )
            tone = GINGER if side > 0 else "#b54228"
            p.line([(hip, v - 0.86), (paw, h - 0.08)], tone, 0.31, 1.6)
            p.oval(paw + 0.06, h - 0.08, 0.21, 0.14, LINEN, 1.52)
    flick = 0.31 * cos(3 * a) - 0.44 * air
    tail = [
        (u - 1, v - 0.91),
        (u - 1.6, v - 1.16),
        (u - 2.02, v - 1.86),
        (u - 2.1 + flick, v - 2.45),
        (u - 1.86 + flick, v - 2.7),
        (u - 1.59 + flick, v - 2.59),
    ]
    p.line(tail, GINGER, 0.39, 1.87)
    for i in [1, 3]:
        p.line(tail[i : i + 2], "#ba4527", 0.38, 1.92)
    p.oval(*tail[-1], 0.21, 0.2, LINEN, 2.16)
    p.oval(u, v - 1, 1.27, 0.73, "#b54228", 1.77)
    p.oval(u, v - 1.1, 1.26, 0.68, GINGER, 1.8)
    for dx in (-0.68, -0.29, 0.1):
        p.poly(
            [
                (u + dx - 0.09, v - 1.68),
                (u + dx + 0.14, v - 1.7),
                (u + dx + 0.08, v - 1.13),
            ],
            "#ac3f20",
            1.86,
        )
    u += 1 - 0.31 * air
    v -= 1.59 + 0.14 * sin(a * 4)
    for s in (-1, 1):
        tip = (u + s * (0.82 + 0.16 * air), v - 1.25 + 0.41 * air)
        p.poly(
            [tip, (u + s * 0.79, v - 0.22), (u + s * 0.05, v - 0.46)], "#bf4825", 2.4
        )
        p.poly(
            [
                (tip[0] - 0.09 * s, tip[1] + 0.25),
                (u + s * 0.64, v - 0.37),
                (u + s * 0.34, v - 0.43),
            ],
            "#ffb084",
            2.41,
        )
    p.oval(u, v, 0.89, 0.76, GINGER, 2.04)
    p.oval(u + 0.16, v + 0.3, 0.56, 0.4, LINEN, 2.06)
    for s in (-1, 1):
        ex = u + 0.14 + s * 0.35
        p.oval(ex, v - 0.08, 0.18, 0.16 + 0.06 * air, "#fff4cf", 2.11)
        p.oval(ex + 0.05, v - 0.07, 0.095, 0.135, INK, 2.12)
        for q in (-1, 1):
            p.line(
                [
                    (u + 0.13 + 0.4 * s, v + 0.28),
                    (u + 0.13 + 1.01 * s, v + 0.28 + q * 0.17),
                ],
                INK,
                0.08,
                2.14,
            )
    p.poly([(u, v + 0.11), (u + 0.34, v + 0.11), (u + 0.18, v + 0.27)], "#79392d", 2.1)
    p.line([(u + 0.08, v + 0.63), (u - 0.36, v + 0.93)], "#147c84", 0.2, 1.94)
    p.oval(u - 0.19, v + 0.91, 0.21, 0.22, GOLD, 1.95)


def duckling(p, x, y):
    # A rubber duck, with the moulded wing and telltale ring around its base.
    z = max(0.28, -y / 3.5)
    p.poly(
        [
            (x - 1.42, y - 1.29),
            (x - 0.64, y - 0.85),
            (x - 0.54, y - 0.19),
            (x - 1.19, y - 0.56),
        ],
        "#e59229",
        z,
    )
    p.oval(x, y - 0.59, 1.18, 0.59, "#ec9321", z)
    p.oval(x, y - 0.71, 1.16, 0.54, DUCK, z + 0.05)
    p.oval(x - 0.3, y - 0.65, 0.58, 0.32, "#f7ad28", z + 0.08)
    p.oval(x - 0.38, y - 0.73, 0.43, 0.16, "#ffe98c", z + 0.08)
    p.oval(x + 0.61, y - 1.48, 0.71, 0.67, DUCK, z + 0.27)
    p.oval(x + 0.76, y - 1.53, 0.14, 0.16, INK, z + 0.29)
    p.oval(x + 0.8, y - 1.59, 0.05, 0.06, "white", z + 0.31)
    p.oval(x + 1.35, y - 1.24, 0.36, 0.15, "#c64a21", z + 0.26)
    p.oval(x + 1.41, y - 1.31, 0.39, 0.11, "#ff6c29", z + 0.29)
    p.oval(x + 0.39, y - 1.91, 0.24, 0.085, "#fff4bf", z + 0.31)


def wheel(p, t):
    # A metre-wide wash tub. Keep the toy, paddles and splashes together.
    p = p.scaled(0.35)
    # Galvanised wash tub, rolled lip, two wire handles and a toy waterwheel.
    p.shadow(0, 0.68, 5.25, 1.11)
    p.poly([(-5.4, -1.23), (5.4, -1.23), (4.84, 0.49), (-4.84, 0.49)], "#52727f", 0.21)
    p.oval(0, 0.4, 4.87, 1.04, "#52727f", 0.15)
    p.oval(0.66, 0.27, 4.13, 0.95, "#7499a1", 0.19)
    for i in range(-3, 4):
        x, y = i * 1.1, 0.39 - 0.025 * i * i
        p.oval(x, y, 0.11, 0.11, "#334859", 0.28)
        p.oval(x + 0.03, y - 0.04, 0.075, 0.08, "#dde8d9", 0.29)
    for s in (-1, 1):
        p.line(
            [
                (s * 4.68, -1.26),
                (s * 5.79, -1.54),
                (s * 5.55, -0.67),
                (s * 4.86, -0.47),
            ],
            "#394754",
            0.2,
            0.37,
        )
        p.oval(s * 4.76, -0.28, 0.13, 0.13, LINEN, 0.27)
    p.oval(0, -1.26, 5.4, 1.21, "#dce2db", 0.42)
    p.oval(0, -1.26, 5.17, 1.04, "#347891", 0.39)
    p.oval(0.24, -1.16, 4.73, 0.8, "#49b6c0", 0.4)
    for dx in (-3.82, 1.05, 2.7):
        p.line([(dx, -1.21), (dx + 0.83, -1.29)], "#b6ebe4", 0.12, 0.41)
    u, v = -1.42, -3.47
    a = tau * t + pi / 2
    for s in (-1, 1):
        p.line([(u + s * 1.6, -1.44), (u, v)], WOOD, 0.36, 0.71)

    def at(angle, r):
        return u + r * cos(angle), v + r * sin(angle)

    for i in range(8):
        b = a + i * pi / 4
        p.line([at(b, 0), at(b, 2.32)], WOOD, 0.24, 0.95)
        p.line([at(b, 1.94), at(b + pi / 4, 1.94)], "#ab6835", 0.24, 0.98)
        p.line([at(b, 2.06), at(b, 2.52)], "#ed9c52", 0.53, 0.99)
        edge = at(b, 2.52)
        p.line([at(b, 2.52), (edge[0] - 0.37, edge[1] - 0.12)], "#ffd380", 0.16, 1)
    p.oval(u, v, 0.53, 0.53, "#854330", 1)
    p.oval(u, v, 0.32, 0.32, GOLD, 1.03)
    p.oval(u, v, 0.15, 0.15, INK, 1.05)

    # One scoop picks it up, flings it into the air and starts a little
    # circulation in the bath. The duck bobs back into the same scoop.
    f = t * 48
    if f < 24:
        x, y = at(a, 2.42)
    elif f < 34:
        s = (f - 24) / 10
        x, y = u + 4.39 * s, v - 2.42 + 4.86 * s * s
    else:
        s = (f - 34) / 14
        x, y = (
            u + 4.39 * (1 - ease(s, 0, 1)),
            v + 2.42 + 0.4 * sin(4 * pi * s) * (1 - s) ** 2,
        )
    duckling(p, x, y)
    if 34 < f < 41:
        s = (f - 34) / 7
        for i in (-2, -1, 1, 2):
            h = (2.17 - 0.38 * abs(i)) * 4 * s * (1 - s)
            p.oval(
                u + 4.39 + i * (0.29 + 0.76 * s),
                -1.01 - h,
                0.13,
                0.22,
                "#cefff6",
                0.39 + h / 3.5,
            )


def garment(p, a, style):
    # Local horizontal is tangent to the circular sweep. The free ends
    # stream outwards and trail the pegs as the arms turn.
    def cloth(u, v):
        lag = 0.24 * v + 0.14 * sin(3 * a + v) * v
        return (
            (2.91 + 0.26 * v) * sin(a) + (u - lag) * cos(a),
            -6.5 + 0.34 * ((2.91 + 0.26 * v) * cos(a) - (u - lag) * sin(a)) + v,
        )

    def cut(points, c):
        p.poly([cloth(u, v) for u, v in points], c, 1.51)

    p.line([cloth(-2.91, 0), cloth(2.91, 0)], "#47453c", 0.095, 1.87)
    if style == 0:
        # A sock wearer of a different sort.
        x, y = cloth(0, 0)
        # Keep the sock and its passenger attached to the full-size line.
        p = p.scaled(0.43, x, y, 1.87)
        y -= 0.16 + 0.78 * ease(cos(a), -0.88, 0)
        p.line(
            [
                cloth(0.61, 0.33),
                cloth(1.47, 0.66),
                cloth(1.65, 1.25),
                cloth(1.31, 1.55),
                cloth(1.17, 1.31),
            ],
            "#ed947d",
            0.16,
            1.74,
        )
        p.oval(x, y + 0.39, 0.51, 0.73, "#786367", 1.82)
        for s in (-1, 1):
            p.oval(x + s * 0.63, y - 0.53, 0.38, 0.43, "#624a50", 2.01)
            p.oval(x + s * 0.63, y - 0.53, 0.25, 0.3, "#f99e99", 2.03)
        p.oval(x, y, 0.76, 0.64, "#9d8781", 2.05)
        p.oval(x, y + 0.22, 0.45, 0.32, "#fff0d4", 2.07)
        for s in (-1, 1):
            p.oval(x + s * 0.29, y - 0.07, 0.095, 0.13, INK, 2.1)
            p.line(
                [(x + s * 0.26, y + 0.24), (x + s * 0.86, y + 0.12)],
                "#503f3c",
                0.08,
                2.09,
            )
        p.oval(x, y + 0.18, 0.19, 0.14, "#602d3d", 2.1)
        cut(
            [
                (-0.84, 0),
                (0.84, 0),
                (0.81, 3.01),
                (0.49, 3.37),
                (-1.83, 3.37),
                (-2.26, 3.05),
                (-2.18, 2.54),
                (-1.82, 2.29),
                (-0.78, 2.23),
            ],
            SOCK,
        )
        cut(
            [
                (-1.79, 3.37),
                (-2.26, 3.05),
                (-2.18, 2.54),
                (-1.82, 2.29),
                (-1.57, 2.3),
                (-1.51, 3.37),
            ],
            "#ffba80",
        )
        for v in (0.23, 0.69):
            cut([(-0.82, v), (0.82, v), (0.82, v + 0.2), (-0.82, v + 0.2)], LINEN)
        width = 0.68
    else:
        width = 1.41
        c, hem = [
            (None, None),
            ("#37a899", "#24696f"),
            ("#fff3d4", "#f1744c"),
            ("#4793c2", "#2b5b95"),
        ][style]
        cut([(-1.64, 0), (1.64, 0), (1.61, 2.76), (0, 2.97), (-1.67, 2.79)], c)
        for v in (0.24, 2.29):
            cut([(-1.64, v), (1.64, v), (1.64, v + 0.19), (-1.64, v + 0.19)], hem)
        if style == 2:
            cut(
                [
                    (0, 0.99),
                    (0.33, 0.74),
                    (0.79, 1.17),
                    (0, 1.97),
                    (-0.79, 1.17),
                    (-0.33, 0.74),
                ],
                hem,
            )
        else:
            for i in (-1, 0, 1):
                cut([(i, 1.12), (i + 0.28, 1.41), (i, 1.74), (i - 0.28, 1.41)], LINEN)
    for s in (-1, 1):
        p.line([cloth(s * width, -0.12), cloth(s * width, 0.27)], "#894b29", 0.22, 1.87)


def laundry(p, t):
    p.shadow(0, 0, 3.7, 1.13)
    p.line([(0, 0), (0, -6.27)], "#384853", 0.38, 0.95)
    p.line([(0.09, 0), (0.09, -6.28)], "#9ebcc0", 0.14, 0.95)
    angles = [(tau * t + i * pi / 2, i) for i in range(4)]
    for a, i in angles:
        if cos(a) < 0:
            garment(p, a, i)
    for a, _ in angles:
        x, y = 4.115 * sin(a + pi / 4), -6.5 + 1.4 * cos(a + pi / 4)
        p.line([(0, -5.51), (x, y)], "#4e656a", 0.21, 1.64)
        p.line([(0, -6.41), (x, y)], "#bbc7be", 0.16, 1.85)
    p.oval(0, -6.54, 0.29, 0.26, "#b3322a", 1.89)
    for a, i in angles:
        if cos(a) >= 0:
            garment(p, a, i)


SCENES = [
    (
        "torflore",
        "Ein Maulwurf fährt mit",
        "Torfabbau im Burgermoos · Wie früher",
        (-1559.5, -65.5),
        6,
        peat,
    ),
    (
        "heuballett",
        "Kater auf der Rolle",
        "Heuwiese bei Wallmusried",
        (-969, -4086),
        5,
        tabby,
    ),
    (
        "entenlift",
        "Die Badeente fährt Riesenrad",
        "Im Hof von Bachmühle",
        (-1613, -3124),
        5,
        wheel,
    ),
    (
        "sockenkarussell",
        "Eine Maus im Schleudergang",
        "Wäscheplatz in Unterriedgarten",
        (-2910, -806),
        6,
        laundry,
    ),
]
