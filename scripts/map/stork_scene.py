"""A white stork and two chicks on the surveyed ridge of Neues Schloss."""

import math

from neighbourhood_art import Paint

# Western junction of the roof ridges, LGL LoD2, building CRC32 845990012.
# The historical nest is documented at building level. Its exact spot is artistic.
RIDGE = (40.705, 177.871, 30.978)
WHITE, SHADE, BLACK = "#fffdf1", "#d7dcd5", "#29313a"
VERMILION = "#ff7337"
# The biplane passes in front of the ridge at 696.87 s. Both ends of
# this strip coincide with a sample of the usual six-second nest cycle.
OVERFLIGHT = {"start": 695.25, "duration": 3.875}
OVERFLIGHT_FRAMES = 32
PERIOD = 6


def overflight(_kind, phase, _shade, density):
    # Include the matching ordinary pose at both ends of the strip.
    sample = round(phase * OVERFLIGHT_FRAMES) / (OVERFLIGHT_FRAMES - 1)
    elapsed = OVERFLIGHT["start"] + sample * OVERFLIGHT["duration"]
    p = Paint(density)
    nest(p, (elapsed % PERIOD) / PERIOD, sample)
    return p


def stretch(phase, start, end):
    return math.sin(math.pi * max(0, min(1, (phase - start) / (end - start)))) ** 2


def ease(t):
    a = min(1.0, max(0.0, t))
    return a * a * (3 - 2 * a)


def wings(p, spread, beat):
    # 9.6 drawing units tip to tip at full extension. With the 0.79 nest
    # scale this gives an adult wingspan just under two metres.
    for sign in (-1, 1):
        x, y = -1.7 + sign * 0.37, -2.96
        span = spread * (4.43 - 0.72 * beat)
        lift = spread * (0.50 + 2.15 * beat)

        def at(along, down, x=x, across=sign * span, y=y, lift=lift):
            return x + across * along, y - lift * along + down * spread

        # Five separated dark primaries open beyond the white coverts.
        for i in range(5):
            a = 0.49 - 0.10 * i
            tip = 1 - 0.045 * i
            p.poly(
                [
                    at(a, -0.22),
                    at(tip, -0.27 + 0.35 * i),
                    at(tip - 0.07, -0.04 + 0.34 * i),
                    at(a, 0.72),
                ],
                BLACK,
                1.15,
            )
        p.poly(
            [
                at(0, 0.52),
                at(0.53, 0.32),
                at(0.78, -0.32),
                at(0.4, -0.67),
                at(0, -0.32),
            ],
            SHADE,
            1.16,
        )
        p.poly(
            [at(0, 0.24), at(0.44, 0.15), at(0.76, -0.40), at(0.4, -0.75), at(0, -0.4)],
            WHITE,
            1.17,
        )


def adult(p, t, flyby):
    # The head folds back for a bill clatter, then dips to the chicks.
    arch = min(1, 1.65 * stretch(t, 0.02, 0.53))
    dip = stretch(t, 0.55, 0.98)
    jaw = arch * (0.5 - 0.5 * math.cos(2 * math.tau * 6 * t))
    watch = ease(flyby / 0.22) * ease((1 - flyby) / 0.26)
    follow = ease((flyby - 0.20) / 0.47)
    spread = ease((flyby - 0.1) / 0.22) * ease((0.86 - flyby) / 0.18)
    dip *= 1 - watch
    arch += (follow - arch) * watch
    if spread:
        wings(p, spread, 0.5 - 0.5 * math.cos(math.tau * (flyby - 0.20) * 4))
    for side in (-1, 1):
        x = -1.7 + side * 0.30
        p.line(
            [(x, -2.63), (x - 0.13, -1.9), (x, -1.17), (x + 0.27, -1.15)],
            "#bd4730",
            0.14,
            0.5,
        )
    p.poly([(-2.01, -3.04), (-3.23, -2.62), (-3.03, -2.35), (-1.85, -2.44)], BLACK, 0.8)
    p.oval(-1.72, -2.87, 1.08, 0.68, SHADE, 0.9)
    p.oval(-1.69, -3.02, 1.07, 0.62, WHITE, 0.95)
    hx, hy = -0.96 - arch * 0.86 + dip * 0.82, -4.51 - arch * 0.36 + dip * 1.75
    neck = [
        (-1.15, -3.04),
        (-0.89, -3.51 + 0.58 * dip),
        (-1.05 + dip * 0.72, -3.94 + dip * 0.79),
        (hx, hy),
    ]
    p.line(neck, SHADE, 0.49, 1.17)
    p.line([(x + 0.06, y - 0.03) for x, y in neck], WHITE, 0.39, 1.22)
    p.poly(
        [
            (-2.92, -2.48),
            (-2.52, -3.14),
            (-1.78, -3.33),
            (-1.28, -2.94),
            (-1.98, -2.45),
        ],
        BLACK,
        0.9,
    )
    p.oval(-1.83, -3.11, 0.6, 0.32, WHITE, 1)
    angle = 0.23 - 2.15 * arch + dip * 0.51
    angle -= 0.79 * watch
    for side in (-1, 1):
        a = angle + side * (0.02 + 0.18 * jaw)
        tip = (hx + math.cos(a) * 1.44, hy + math.sin(a) * 1.44)
        p.poly(
            [
                (hx - math.sin(angle) * 0.15, hy + math.cos(angle) * 0.15),
                (hx + math.sin(angle) * 0.15, hy - math.cos(angle) * 0.15),
                tip,
            ],
            VERMILION if side < 0 else "#9c3527",
            1.4,
        )
    p.oval(hx, hy, 0.41, 0.39, WHITE, 1.38)
    p.oval(
        hx + 0.17 * math.cos(angle) + 0.1 * math.sin(angle),
        hy + 0.17 * math.sin(angle) - 0.1 * math.cos(angle),
        0.103,
        0.094,
        BLACK,
        1.44,
    )


def chick(p, x, up, flap):
    y = -1.24 - up * 0.99
    p.oval(x, -1.27, 0.58, 0.5, SHADE, 0.48)
    if flap:
        tip = (x + 0.58 + flap * 0.48, -1.4 - flap * 1.03)
        p.poly([(x, -1.11), (x + 0.59, -1.34), tip, (x, -1.62)], BLACK, 0.6)
        p.line([(x, -1.48), (x + 0.35, -1.58), tip], WHITE, 0.28, 0.66)
    p.line([(x, -1.26), (x - 0.15, y)], WHITE, 0.35, 0.64)
    p.oval(x - 0.17, y, 0.36, 0.34, WHITE, 0.78)
    p.oval(x - 0.3, y - 0.075, 0.076, 0.076, BLACK, 0.87)
    p.poly(
        [(x - 0.47, y - 0.1), (x - 0.46, y + 0.11), (x - 1.03, y + 0.15 - up * 0.39)],
        "#574943",
        0.79,
    )


def nest(p, phase, flyby=0):
    # Keep the nest on the surveyed ridge and the standing bird near 1.1 m.
    p.afloat()  # the roof ridge carries the nest's own painted shade
    p = p.scaled(0.79)
    # A shallow support and crossed, staggered twigs wrap around the birds.
    p.oval(0.27, 0.15, 3.55, 1.06, (59, 33, 28, 90), 0.02)
    p.oval(0, -0.45, 3.02, 1.12, "#54392b", 0.16)
    p.oval(0, -1.12, 3.43, 1.18, "#845133", 0.32)
    p.oval(0, -1.14, 2.77, 0.84, "#b58a54", 0.37)
    for i in range(32):
        if i == 16:
            adult(p, phase, flyby)
            # Duck in succession. The second chick copies the last wingbeat.
            peek = ease((flyby - 0.18) / 0.15) * ease((0.7 - flyby) / 0.12)
            chick(p, 0.87, (0.3 + 0.69 * stretch(phase, 0.08, 0.62)) * (1 - peek), 0)
            up = min(1, 1.4 * stretch(phase, 0.34, 0.95))
            echo = stretch(flyby, 0.66, 0.93)
            up += (1 - up) * echo
            chick(p, 2.07, up, up * (0.6 + 0.4 * math.sin(phase * math.tau * 6)))
        a = math.pi * (i + 0.5) / 16 + math.pi
        x, y = 3.12 * math.cos(a), -1.1 + math.sin(a)
        for j, c in enumerate(("#7c4c31", "#ae7248", "#d09c61")):
            dy = 0.25 * math.sin(i * 7 + j)
            p.line(
                [
                    (x - 0.64, y + dy - 0.16 * j),
                    (x + 0.09, y - 0.11 * j),
                    (x + 0.58, y - dy - 0.16 * j),
                ],
                c,
                0.16,
                0.39,
            )


SCENES = [
    (
        "schlossstoerche",
        "Klappern auf dem Schlossdach",
        "Neues Schloss",
        RIDGE,
        PERIOD,
        nest,
    )
]
