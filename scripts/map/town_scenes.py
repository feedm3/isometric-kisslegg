"""Small fictional moments on the station approach, park lawn and football pitch."""

import math

from neighbourhood_art import BLUE, CORAL, GOLD, HONEY, INK, LINEN, WOOD, person

STATION = (65.5, 705.5)
PARK = (100, 492)
PITCH = (-661, 905)


def progress(t, start, end):
    return min(1, max(0, (t - start) / (end - start)))


def ease(t, start, end):
    a = progress(t, start, end)
    return a * a * (3 - 2 * a)


def homecoming(p, phase):
    # The hands follow the child's rib cage on the way up and back down.
    # A second, much smaller bounce becomes a cuddle.
    t = phase * 48
    lift = ease(t, 6, 14) - ease(t, 34, 43)
    bounce = (
        ease(t, 9, 14) - ease(t, 14, 21) + 0.4 * (ease(t, 21, 25) - ease(t, 25, 30))
    )
    high = 2.45 * lift + 1.37 * bounce
    lean = 0.56 * (1 - lift) - 0.25 * bounce
    x = 1.36 - 0.97 * lift + 0.33 * bounce
    y = 0.36 - high
    child_size = 0.63
    shoulder = y - 4.2 * child_size
    parent_x = -1.32

    def grip(dx):
        return (x + dx - parent_x + shoulder * lean / 5, shoulder)

    # A ridged suitcase with a leather tag, two wheels and a mountain sticker.
    p.shadow(-3.88, 0.28, 1.64)
    for dx in (-4.65, -3.49):
        p.oval(dx, 0.22, 0.16, 0.16, INK)
    p.line([(-4.33, -2), (-4.33, -3.49), (-3.56, -3.66), (-3.56, -2.14)], INK, 0.16)
    p.poly(
        [
            (-4.93, -2.04),
            (-3.51, -2.46),
            (-2.87, -2.12),
            (-2.87, -0.25),
            (-4.28, 0.27),
            (-4.93, -0.13),
        ],
        "#16465c",
    )
    p.poly([(-4.28, -1.73), (-2.88, -2.12), (-2.88, -0.25), (-4.28, 0.19)], "#158596")
    for dx in range(4):
        x0 = -4.14 + dx * 0.33
        p.line([(x0, -1.66 - dx * 0.09), (x0, 0.01 - dx * 0.09)], "#4eacaf", 0.11)
    p.poly([(-4.93, -2.04), (-3.51, -2.46), (-2.87, -2.12), (-4.28, -1.73)], "#72c2c2")
    p.oval(-3.58, -0.91, 0.43, 0.43, LINEN)
    p.poly([(-3.93, -0.74), (-3.61, -1.19), (-3.3, -0.74)], BLUE)
    p.line([(-3.56, -2.34), (-3.29, -1.85)], WOOD, 0.09)
    p.line([(-3.32, -1.86), (-3.19, -1.5)], GOLD, 0.31)
    person(
        p,
        parent_x,
        0,
        3,
        lean=lean,
        step=0.52,
        gaze=0.12 - 0.24 * lift,
        hands=(None, grip(0.32)),
    )
    wave = math.sin(t * math.pi / 4) * bounce
    person(
        p,
        x,
        y,
        0,
        facing=-1,
        size=child_size,
        airborne=high,
        step=0.78 * bounce,
        lean=-0.22 * lift,
        gaze=-0.12 + 0.18 * bounce,
        hands=(
            (-1.42 - 0.7 * bounce, -3.53 - 1.6 * bounce + wave),
            (1.54, -5.75 + 0.99 * bounce),
        ),
    )
    # Draw the near arm last so it wraps around the little red coat.
    elbow = (parent_x + 0.34 + lean * 0.8, -2.57 - 1.49 * lift - 0.84 * bounce)
    p.line([elbow, (x - 0.28, shoulder)], "#ae7757", 0.38, 1.15)
    p.line([(parent_x - 0.42 + 0.85 * lean, -4.24), elbow], "#4b5c82", 0.55, 1.17)
    p.oval(x - 0.28, shoulder, 0.24, 0.21, "#ae7757", 1.17)
    # A loose balloon string bends in the breeze. The knot stays with the string.
    wrist = (
        x + child_size * (1.42 + 0.7 * bounce - 0.22 * lift),
        y + child_size * (-3.53 - 1.6 * bounce + wave),
    )
    swing = math.sin(math.tau * phase)
    bx = wrist[0] + 1.13 + 0.84 * swing
    by = wrist[1] - 4.85 + 0.22 * swing
    p.line(
        [
            wrist,
            (wrist[0] + 0.14, wrist[1] - 1.46),
            (bx - 0.22, by + 2.32),
            (bx, by + 1.29),
        ],
        "#775355",
        0.092,
        2,
    )
    p.poly(
        [(bx, by + 1.15), (bx - 0.21, by + 1.51), (bx + 0.21, by + 1.51)],
        "#a72d42",
        2.4,
    )
    for side in (-1, 1):
        p.oval(bx + side * 0.54, by - 0.46, 0.75, 0.8, "#db314f", 2.7)
    p.poly(
        [
            (bx - 1.24, by - 0.16),
            (bx, by + 1.28),
            (bx + 1.24, by - 0.16),
            (bx, by - 0.51),
        ],
        "#db314f",
        2.7,
    )
    p.oval(bx - 0.86, by - 0.73, 0.13, 0.21, "#ffdfbb", 2.8)


def teddy(p):
    for side in (-1, 1):
        p.oval(0.66 * side, -2.16, 0.33, 0.32, WOOD, 0.68)
        p.oval(0.66 * side, -2.16, 0.21, 0.2, HONEY, 0.7)
        p.line([(0.4 * side, -1.16), (0.92 * side, -0.78)], WOOD, 0.41, 0.3)
    p.oval(0, -0.8, 0.74, 0.77, "#b27641", 0.28)
    p.oval(0, -0.78, 0.51, 0.63, "#e8b977", 0.3)
    for side in (-1, 1):
        p.oval(0.63 * side, -0.31, 0.37, 0.45, WOOD, 0.13)
        p.oval(0.63 * side, -0.26, 0.24, 0.31, HONEY, 0.14)
    p.line([(-0.72, -1.29), (0.61, -1.27), (0.84, -0.64)], CORAL, 0.26, 0.4)
    p.oval(0, -1.79, 0.81, 0.69, "#be8042", 0.51)
    for side in (-1, 1):
        p.oval(0.37 * side, -1.94, 0.09, 0.11, INK, 0.65)
    p.oval(0, -1.61, 0.39, 0.29, "#ffdb98", 0.51)
    p.oval(0, -1.73, 0.14, 0.12, INK, 0.55)


def flea_market(p, phase):
    # A toy train on an oval of wooden track. Draw the teddy between the
    # far and near halves of the train even as the last carriage rounds a bend.
    p.poly([(-10, -1.7), (1, -4.24), (10, 1.58), (-1, 4.27)], "#a6503e", 0.02)
    p.poly([(-9.57, -1.65), (1, -4.05), (9.59, 1.54), (-1, 4.03)], "#f1c782", 0.03)
    for i in range(-4, 5):
        x = i * 1.04
        p.line(
            [(x - 4.25, -2.68 - 0.24 * x), (x + 3.99, 2.77 - 0.24 * x)],
            "#e69d62",
            0.33,
            0.034,
        )
    for x, y, a in (
        (-6, -1.1, CORAL),
        (-5.41, -1.6, "#337f92"),
        (-5.3, -0.93, "#527448"),
        (-5.74, -1.73, GOLD),
    ):
        p.poly(
            [
                (x - 0.33, y - 0.41),
                (x + 0.31, y - 0.57),
                (x + 0.31, y + 0.04),
                (x - 0.33, y + 0.2),
            ],
            a,
            0.16,
        )
        p.line([(x - 0.31, y - 0.42), (x + 0.3, y - 0.56)], LINEN, 0.13, 0.17)
    # The child with the signal paddle gives the all clear before the engine passes.
    wave = ease(phase, 0.32, 0.49) - ease(phase, 0.62, 0.79)
    hand = (1.74, -3.15 - 1.56 * wave)
    pose = person(
        p,
        6.38,
        -1.22,
        5,
        facing=-1,
        size=0.72,
        lean=-0.31,
        gaze=0.11,
        hands=((-1.03, -2.38), hand),
    )
    a, b = pose(*hand)
    p.line([(a, b + 0.23), (a - 0.27, b - 1)], WOOD, 0.17, 1.22)
    p.oval(a - 0.27, b - 1, 0.54, 0.56, LINEN, 1.34)
    p.oval(a - 0.27, b - 1, 0.39, 0.41, "#0e9167", 1.35)
    look = math.cos(phase * math.tau)
    hat = person(
        p,
        -6.69,
        0.67,
        3,
        size=0.75,
        lean=0.22 + 0.29 * look,
        gaze=0.1,
        seated=True,
        hands=((0.37, -2.64), (1.6, -2.08)),
    )
    p.oval(*hat(0, -5.95), 0.63, 0.32, "#264361", 1.24)
    p.line([hat(-0.76, -5.79), hat(1.09, -5.72)], "#374658", 0.22, 1.26)
    p.line([hat(-0.69, -5.96), hat(0.67, -5.87)], GOLD, 0.095, 1.28)

    def track(angle, r=1):
        return 4.26 * r * math.cos(angle), 2.13 * r * math.sin(angle)

    for i in range(32):
        angle = i * math.tau / 32
        p.line([track(angle, 0.88), track(angle, 1.12)], WOOD, 0.21, 0.05)
    for r in (0.93, 1.07):
        p.line([track(i * math.tau / 72, r) for i in range(73)], "#76584a", 0.12, 0.06)
    train = []
    for i, colour in enumerate(("#c82f29", "#186fa0", "#59824f")):
        angle = phase * math.tau - 0.42 * i
        x, y = track(angle)
        train.append((y, x, angle, i, colour))
    for y, x, angle, i, colour in sorted(train + [(0, 0, 0, -1, "")]):
        if i == -1:
            teddy(p)
            continue

        def at(distance, z, angle=angle):
            a, b = track(angle + distance)
            return a, b - z

        for offset in (-0.11, 0.11):
            p.oval(*at(offset, 0.12), 0.19, 0.18, INK, 0.09)
        p.line([at(-0.18, 0.39), at(0.18, 0.39)], INK, 0.42, 0.13)
        p.line([at(-0.16, 0.59), at(0.16, 0.59)], colour, 0.56, 0.18)
        if i == 0:
            p.line([at(0.12, 0.77), at(0.12, 1.32)], INK, 0.24, 0.32)
            p.oval(*at(0.12, 1.29), 0.23, 0.09, INK, 0.39)
            p.oval(*at(0.18, 0.68), 0.15, 0.16, "#ffdd72", 0.25)
            p.line([at(-0.16, 0.92), at(-0.03, 0.92)], colour, 0.55, 0.3)
            p.oval(*at(-0.1, 0.98), 0.16, 0.15, LINEN, 0.31)
            p.line([at(-0.19, 1.22), at(0, 1.22)], INK, 0.21, 0.39)
        else:
            p.line([at(-0.16, 0.91), at(0.16, 0.91)], LINEN, 0.22, 0.28)
            for offset in (-0.09, 0.09):
                p.oval(*at(offset, 0.64), 0.106, 0.108, LINEN, 0.23)


def training_goal(p):
    # The pitch is long enough for a separate, portable three-metre goal.
    def net(u, v):
        return 2.45 + 10.74 * u + 1.33 * v, -6.48 + 2.74 * u + 3.27 * v

    for side in (0, 1):
        x, y = net(side, 0)
        p.line(
            [(x, y + 5.25), (x + 2.41, y + 3.99), (x + 1.33, y + 3.27)],
            "#a1a391",
            0.19,
            0.12,
        )
        p.line([(x, y + 5.25), (x + 3.4, y + 2.98)], (70, 62, 47, 50), 0.37, 0.01)
    for i in range(13):
        u = i / 12
        x, y = net(u, 0)
        p.line([net(u, 0), net(u, 1), (x + 2.41, y + 3.99)], "#d1dbb9", 0.08, 0.72)
        p.line([(x, y + 5.25), (x + 3.4, y + 2.98)], (62, 66, 47, 38), 0.09, 0.01)
    p.line([(4.86, -2.49), (15.6, 0.25)], "#b4b99e", 0.18, 0.05)
    p.line([(5.85, -3.5), (16.59, -0.76)], (62, 66, 47, 52), 0.31, 0.01)
    # A red practice bib hanging from the back corner.
    p.poly(
        [(3.78, -3.26), (4.2, -3.4), (4.85, -3.2), (5.16, -2.2), (4.17, -2.21)],
        "#a74344",
        0.25,
    )
    p.line([(3.88, -3.38), (4.61, -3.22), (4.88, -2.25)], "#f58b57", 0.24, 0.27)
    for x, y in [(15.08, 1.71), (15.86, 1.56)]:
        p.shadow(x, y, 0.49, 0.21)
        p.line([(x, y), (x, y - 0.88)], "#1f728e", 0.47, 0.16)
        p.line([(x, y - 0.2), (x, y - 0.49)], "#82c8c0", 0.39, 0.19)
        p.oval(x, y - 0.88, 0.22, 0.11, LINEN, 0.27)
        p.oval(x, y - 1.03, 0.095, 0.1, INK, 0.33)
    for i in range(6):
        p.line([net(0, i / 5), net(1, i / 5)], "#d1dbb9", 0.08, 0.77)
    for side in (0, 1):
        x, y = net(side, 0)
        p.line([(x, y), (x, y + 5.25)], "#d7cfb6", 0.39, 0.83)
        p.line([(x - 0.09, y), (x - 0.09, y + 5.25)], "#fff6e2", 0.21, 0.86)
    p.line([net(0, 0), net(1, 0)], "#fff9e7", 0.35, 1.75)


def keeper(p, phase):
    t = phase * 48
    training_goal(p)
    # The shooter takes two steps, follows through and waits for the return.
    run = ease(t, 1, 8) - ease(t, 39, 47)
    strike = ease(t, 6, 9) - ease(t, 9, 13)
    x = -12.74 + 2.9 * run
    y = 6.9 - 0.94 * run
    stride = math.sin(4 * math.pi * run)
    jersey = person(
        p,
        x,
        y,
        0,
        size=0.84,
        lean=0.25 * run - 0.52 * strike,
        step=stride * 0.68 + 1.49 * strike,
        hands=((-1.15 - 0.87 * strike, -3.23 - 0.67 * strike), (1.41, -3.09 - strike)),
        gaze=0.12 - 0.24 * strike,
    )

    p.line(
        [jersey(-0.27, -3.91), jersey(0.28, -3.91), jersey(-0.12, -2.91)],
        LINEN,
        0.15,
        0.96,
    )
    p.line([jersey(-0.58, -2.62), jersey(0.58, -2.7)], LINEN, 0.11, 0.73)
    # Keeper pushes off from the left foot. Hold the ball between both gloves
    # until the arm swings down for an underhand return.
    side = ease(t, 11, 21) - ease(t, 27, 42)
    jump = 4 * progress(t, 12, 22) * (1 - progress(t, 12, 22))
    lean = 0.79 * jump - 0.42 * (ease(t, 26, 30) - ease(t, 30, 34))
    reach = ease(t, 10, 17) - ease(t, 17, 25)
    gather = ease(t, 10, 17) - ease(t, 30, 35)
    roll = ease(t, 25, 30) - ease(t, 30, 35)
    home = ease(t, 25, 30) - ease(t, 30, 37)
    gx = 5.75 + 3.56 * side
    gy = 1.23 + 0.82 * side
    high = 1.59 * jump
    # Coordinates in the player's local frame, facing the shooter.
    cx = 1.03 - 1.21 * reach + 1.07 * roll
    cy = -3.48 - 2.95 * reach + 0.98 * roll
    hands = (
        (
            -1.46 + (cx + 0.85) * gather + 0.48 * home,
            -3.16 + (cy + 3.16) * gather - 0.55 * home,
        ),
        (1.43 + (cx - 0.86) * gather + 0.91 * roll, -3.33 + (cy + 3.33) * gather),
    )
    palm = person(
        p,
        gx,
        gy - high,
        1,
        facing=-1,
        size=0.87,
        hands=hands,
        airborne=high,
        lean=lean,
        step=0.46 - 0.58 * jump + 0.36 * math.sin(4 * math.pi * side),
        gaze=0.07 - 0.21 * reach,
    )
    for hand in hands:
        p.oval(*palm(*hand), 0.31, 0.34, "#145059", 1.33)
        p.oval(*palm(hand[0], hand[1] - 0.08), 0.24, 0.23, "#fcea59", 1.38)
    start = (-8.46, 5.51)
    if t < 9 or t >= 42:
        bx, by = start
        lift = 0
    elif t < 17:
        flight = progress(t, 9, 17)
        bx = start[0] + (9.26 - start[0]) * flight
        by = start[1] + (2 - start[1]) * flight
        lift = 6.74 * flight + 2.2 * 4 * flight * (1 - flight)
    elif t <= 30:
        bx, sy = palm(cx, cy)
        by = gy
        lift = by - 0.47 - sy
    else:
        f = progress(t, 30, 42)
        roll_out = 1 - (1 - f) ** 1.39
        bx = 6.92 + (start[0] - 6.92) * roll_out
        by = 1.96 + (start[1] - 1.96) * roll_out
        lift = (
            1.7 * max(0, 1 - (f / 0.27) ** 2)
            + 0.55 * abs(math.sin(math.pi * max(0, f - 0.27) * 4)) * (1 - f) ** 2
        )
    p.shadow(bx, by, 0.54 - 0.019 * lift, 0.16)
    by -= lift + 0.47
    z = 0.17 + lift / 3
    p.oval(bx, by, 0.52, 0.52, "#354963", z)
    p.oval(bx, by, 0.46, 0.46, "#fffdf9", z + 0.02)
    for i in range(3):
        a = bx * 0.87 + i * math.tau / 3
        p.oval(
            bx + 0.31 * math.sin(a),
            by + 0.31 * math.cos(a),
            0.114,
            0.114,
            "#324961",
            z + 0.04,
        )
    p.oval(bx, by, 0.13, 0.13, "#324961", z + 0.04)


SCENES = [
    ("endlich-da", "Da bist du ja!", "Bahnhof Kißlegg", STATION, 6, homecoming),
    (
        "baerenexpress",
        "Einmal um den Bären, bitte!",
        "Kinderflohmarkt im Schlosspark",
        PARK,
        6,
        flea_market,
    ),
    (
        "glanzparade",
        "Den hält doch keiner!",
        "Fußballplatz an der Rötenbacher Straße",
        PITCH,
        5,
        keeper,
    ),
]
