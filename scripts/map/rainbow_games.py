"""A plush fox on a play parachute and a garden race at the Kinderhaus."""

import math

from cosmic_scenes import racing_snail
from dressing_models import Mesh, heading, wheels
from keeper_dressing import window
from neighbourhood_art import INK, LINEN, person
from raster import A, B, C

RAINBOW = ("#ef4436", "#ff9439", "#ffe23b", "#5dbc5e", "#24aaca", "#8460bd")


def plush(p, x, y, spin):
    """Rotate a stuffed fox about its belly. The white brush tip trails the turn."""
    c, s = math.cos(spin), math.sin(spin)
    z = -y / 3

    def at(a, b):
        return x + c * a - s * b, y + s * a + c * b

    def patch(points, tint):
        p.poly([at(a, b) for a, b in points], tint, z)

    orange, rust = "#ff751b", "#af3f17"
    p.ground(0)
    patch(
        [
            (-0.15, 0.68),
            (-1.27, 0.94),
            (-1.98, 0.34),
            (-2.01, -0.36),
            (-1.35, -0.14),
            (-0.96, 0.19),
            (-0.06, 0.15),
        ],
        rust,
    )
    patch(
        [(-1.95, 0.23), (-2.12, -0.72), (-1.41, -0.09), (-1.52, 0.22), (-1.72, 0.08)],
        LINEN,
    )
    p.oval(x, y, 0.69, 0.65, orange, z)
    for sign in (-1, 1):
        for a, b in ((1.04, -0.28), (0.56, 0.83)):
            p.line([at(0, 0), at(a * sign, b)], orange, 0.33, z)
            p.oval(*at(a * sign, b), 0.19, 0.19, INK, z)
        patch([(0.51 * sign, -1.23), (1.05 * sign, -2.14), (1.02 * sign, -0.80)], rust)
        patch([(0.64 * sign, -1.27), (0.96 * sign, -1.89), (0.89 * sign, -1.14)], LINEN)
    p.oval(*at(0.10, 0.08), 0.38, 0.43, LINEN, z)
    patch(
        [
            (-1.16, -0.97),
            (-0.63, -1.56),
            (0.51, -1.56),
            (1.13, -1.02),
            (0.79, -0.46),
            (0.05, -0.09),
            (-0.88, -0.56),
        ],
        orange,
    )
    patch(
        [
            (-1.14, -0.97),
            (-0.59, -0.94),
            (0.04, -0.47),
            (0.62, -0.94),
            (1.14, -1.02),
            (0.84, -0.47),
            (0.05, -0.09),
            (-0.88, -0.5),
        ],
        "#fff5da",
    )
    for a in (-0.48, 0.48):
        p.oval(*at(a, -1.06), 0.118, 0.118, INK, z)
    p.oval(*at(0.04, -0.39), 0.16, 0.16, "#1e2133", z)


def wheelchair(p, x, y):
    # The seated player holds the western handle, feet on the footplate.
    p.ground(y)
    p.line(
        [
            (x - 0.92, y - 2.37),
            (x - 0.72, y - 0.73),
            (x + 0.59, y - 0.76),
            (x + 1.05, y - 0.08),
        ],
        "#257e99",
        0.26,
        0.41,
    )
    p.line([(x + 0.37, y - 0.1), (x + 1.23, y - 0.13)], INK, 0.19, 0.06)
    p.oval(x + 0.84, y - 0.07, 0.19, 0.19, INK, 0.07)
    p.oval(x - 0.45, y - 0.64, 0.83, 0.84, "#25364a", 0.22)
    p.oval(x - 0.45, y - 0.64, 0.69, 0.7, "#ffcc2d", 0.23)
    p.oval(x - 0.45, y - 0.64, 0.54, 0.54, "#466785", 0.24)
    p.oval(x - 0.45, y - 0.64, 0.23, 0.23, "#d4d7d4", 0.25)


def parachute(p, t):
    # Keep both hands on the edge. Move the fabric centre separately so it
    # scoops the falling toy and snaps upwards a beat after the rim.
    lift = window(t, 0.105, 0.27, 0.4, 0.64) + 0.23 * window(t, 0.8, 0.91, 0.92, 1)
    snap = window(t, 0.17, 0.295, 0.48, 0.71) + 0.28 * window(t, 0.79, 0.91, 0.93, 1)
    rise = 1.57 + round(14 * lift) / 8
    centre = -0.94 - round(23 * snap) / 8
    air = max(0, (t - 0.29) * (0.76 - t)) * 151

    def edge(angle):
        return (
            5.82 * math.cos(angle),
            3.29 * math.sin(angle) - rise + 0.13 * math.cos(angle * 6),
        )

    def player(i):
        angle = i * math.tau / 6
        facing = 1 if math.cos(angle) < 0 else -1
        chair = i == 3
        size = 0.70 if chair else 0.65
        x, y = 7.07 * math.cos(angle), 3.93 * math.sin(angle)
        targets = [edge(angle + da) for da in (-0.115, 0.115)]
        targets.sort(key=lambda point: point[0] * facing)
        hands = [
            ((a - x) * facing / size, (b - y) / size - 1.15 * chair) for a, b in targets
        ]
        at = person(
            p,
            x,
            y,
            i,
            size=size,
            gaze=-0.13 * lift,
            hands=hands,
            facing=facing,
            seated=chair,
        )
        if chair:
            wheelchair(p, x, y)
        if i in (1, 2):
            # Two players seen from behind. Pigtails on the left, cap on the right.
            p.oval(*at(0, -5.24), 0.49, 0.54, "#d94939" if i == 1 else "#8a492b", 1.01)
            if i == 2:
                for s in (-1, 1):
                    p.oval(*at(s * 0.68, -5.09), 0.21, 0.31, "#763622", 1.06)
                    p.oval(*at(s * 0.54, -5.14), 0.105, 0.11, "#ef6d91", 1.06)
            else:
                p.line([at(-0.54, -5.75), at(0.81, -5.71)], "#ff8961", 0.19, 1.08)
        return targets

    grips = []
    for i in (4, 5, 0, 3):
        grips.extend(player(i))
    p.ground(0, rise=rise)
    for i in range(12):
        rim = [edge((i + j / 6) * math.tau / 12) for j in range(7)]
        p.poly([(0, centre), *rim], RAINBOW[i % 6], rise / 3)
        p.line([(0, centre), rim[0]], "#ffe6b4", 0.12, rise / 3)
        p.line(rim, "#fff4d5", 0.17, rise / 3)
    p.oval(0, centre, 0.71, 0.43, "#fff1c1", -centre / 3)
    for i in (1, 2):
        grips.extend(player(i))
    for a, b in grips:
        p.oval(a, b, 0.16, 0.16, "#da935a", rise / 3)
    u = min(1, max(0, (t - 0.29) / 0.38))
    plush(p, 0.96 * math.sin(2 * math.pi * u), centre - 0.88 - air, math.tau * u)


def lane(angle):
    """Project an oval aligned with the narrow north-south gravel bed."""
    s, c = math.sin(angle), math.cos(angle)
    east, north = 0.69 * (A * s - B * c), -1.14 * (B * s + A * c)
    return A * east - B * north, -C * (B * east + A * north)


def carrot_kart(p, x, y, theta):
    """A tapered orange pedal kart with a fan of green leaves at the back."""
    dx, dy = lane(theta + math.pi / 2)
    m = Mesh(p, x, y, heading(dx, dy))
    carrot, gold = (255, 126, 16), (255, 215, 72)
    m.box(-0.48, 0.46, -0.24, 0.24, 0.12, 0.32, carrot)
    m.lathe([(-0.58, 0.15), (-0.46, 0.27), (-0.24, 0.27)], 0.36, carrot, sides=10)
    m.lathe(
        [(0.16, 0.23), (0.31, 0.20), (0.38, 0.18), (0.65, 0.08), (0.69, 0.03)],
        0.32,
        carrot,
        sides=10,
        bands={1: gold},
    )
    for sign in (-1, 0, 1):
        # A folded blade of foliage, with two differently lit halves.
        root = (-0.51, 0, 0.47)
        tip = (-0.82, 0.3 * sign, 0.90 - 0.17 * abs(sign))
        for side, green in ((-1, (52, 155, 73)), (1, (143, 213, 53))):
            m.face([root, (-0.76, 0.18 * sign + side * 0.12, 0.66), tip], green)
    wheels(m, [(-0.37, 0.33), (0.4, 0.33)], 0.151, 0.09, sides=10, hub=gold)
    # Share near-identical sunlit face colours across all 48 headings.
    m.rgb[:] = ((m.rgb + 4) // 8) * 8
    m.paint()
    facing = 1 if dx >= 0 else -1
    # Keep the wheels and footwell in front of the driver's legs, even when
    # viewed end-on. The upper body rises above the far side of the car.
    footwell = (*p.xy(x - 1.8, y - 1.18), *p.xy(x + 1.8, y + 0.51))
    layers = (p.image, p.height, p.stand)
    below = [image.crop(footwell) for image in layers]
    at = person(
        p,
        x - 0.22 * dx,
        y - 0.37,
        1,
        seated=True,
        size=0.64,
        airborne=0.37,
        facing=facing,
        hands=((-0.56 + dx * facing, -3.78), (0.73 + dx * facing, -3.62)),
    )
    # The driver's headband has floppy ears that stream back on the bends.
    p.line([at(-0.57, -5.70), at(0.58, -5.90)], "#fff9ec", 0.19, 1.15)
    flutter = 0.19 * math.sin(6 * theta)
    for side in (-1, 1):
        base = at(0.32 * side, -5.77)
        middle = at(0.58 * side - 0.21, -6.73)
        tip = at(0.81 * side - 0.57 + flutter, -7.52 - side * flutter)
        p.line([base, middle, tip], "#fff9ec", 0.35, 1.31)
        p.oval(*tip, 0.16, 0.17, "#fff9ec", 1.35)
        p.line([base, middle, tip], "#f27fa3", 0.14, 1.32)
    for image, lower in zip(layers, below, strict=True):
        image.paste(lower, footwell)
    p.ground(y)
    p.line(
        [at(-0.56 + dx * facing, -3.78), at(0.73 + dx * facing, -3.62)], INK, 0.17, 0.61
    )


def race(p, t):
    """Two chalk lanes. The snail from the Wuhrmühle pit stop takes the lead."""
    p.ground()
    # Allow for the outside front tyre sweeping wide on the tight bends.
    inner, divider, outer = 3.92, 8.0, 10.35
    for radius in (inner, divider, outer):
        points = [tuple(q * radius for q in lane(i * math.tau / 64)) for i in range(65)]
        p.line(points, LINEN, 0.13, 0.02)

    def finish(i, j):
        radius = inner + i * (outer - inner) / 8
        x, y = lane(0)
        dx, dy = lane(math.pi / 2)
        return x * radius + j * 0.62 * dx, y * radius + j * 0.62 * dy

    for i in range(8):
        for j in range(2):
            p.poly(
                [
                    finish(i, j),
                    finish(i, j + 1),
                    finish(i + 1, j + 1),
                    finish(i + 1, j),
                ],
                INK if (i + j) % 2 else LINEN,
                0.03,
            )
    # A friend waves a chequered flag from the centre of the roundabout.
    boost = window(t, 0.34, 0.57, 0.64, 1)
    wave = boost * math.sin(t * math.tau * 4)

    def marshal():
        hand = (1.61, -4.75 - 1.6 * boost)
        x, y = person(
            p, -0.96, 0.48, 2, size=0.66, hands=((-1.07, -2.62 - 2.27 * boost), hand)
        )(*hand)
        tx, ty = x + 0.43 + 0.65 * wave, y - 2.02
        p.line([(x, y + 0.29), (tx, ty)], INK, 0.18, 1.15)
        for i in range(4):
            for j in range(3):
                a, b = tx + i * 0.49, ty + j * 0.43
                p.poly(
                    [(a, b), (a + 0.49, b), (a + 0.49, b + 0.43), (a, b + 0.43)],
                    "#fff9e8" if (i + j) % 2 else "#253443",
                    1.56,
                )

    theta = math.tau * (t - 0.54)
    a = theta + math.tau * (0.1875 * boost - 0.072)
    car_x, car_y = (5.85 * q for q in lane(theta))
    shell_x, shell_y = (9.2 * q for q in lane(a))

    def snail():
        toy = p.moved(shell_x, shell_y).scaled(0.37)
        if lane(a + math.pi / 2)[0] < 0:
            toy = toy.mirrored(0)
        toy.ground(0.24)
        racing_snail(toy, 0, 1.86, boost)

    # Paint the far lane first, passing behind the marshal on the back straight.
    for _, paint in sorted(
        [
            (shell_y, snail),
            (car_y, lambda: carrot_kart(p, car_x, car_y, theta)),
            (0.0, marshal),
        ],
        key=lambda item: item[0],
    ):
        paint()


SCENES = [
    (
        "regenbogen",
        "Ein Fuchs auf Höhenflug",
        "Kinderhaus Regenbogen",
        (330.5, 360.7),
        4,
        parachute,
    ),
    (
        "karottenflitzer",
        "Rennschnecke gegen Karottenflitzer",
        "Kinderhaus Regenbogen",
        (295.85, 361.92),
        6,
        race,
    ),
]
