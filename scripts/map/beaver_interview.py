"""A twelve-second press conference on the lawn by the Neues Schloss."""

import math
from functools import lru_cache

from lakeside_scene import smooth as ease
from neighbourhood_art import INK, WOOD, person
from PIL import Image, ImageDraw, ImageFont

PERIOD = 12
FRAMES = PERIOD * 8
RED = "#ed193c"
STEEL = "#263c48"
GOLD = "#ffbc21"
PAPER = "#fffdf1"
CHESTNUT = "#904a23"
OAK = "#ba672f"
LIGHT = "#f5b960"
HI_VIS = "#ff770e"


def window(t, a, b, c, d):
    return ease(t, a, b) - ease(t, c, d)


def mix(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b, strict=True))


@lru_cache
def legend(text, width, height):
    """Fit the bundled typeface to the face of the van or banner."""
    font = ImageFont.load_default(size=48)
    # Pillow's built-in Latin subset has no ö. Place the two dots over its o.
    umlaut = text.find("ö")
    text = text.replace("ö", "o")
    l, t, r, b = font.getbbox(text, stroke_width=1)
    ink = Image.new("L", (r - l, b - t))
    ImageDraw.Draw(ink).text((-l, -t), text, fill=255, font=font, stroke_width=1)
    if umlaut >= 0:
        center = font.getlength(text[:umlaut]) + font.getlength("o") / 2 - l
        for offset in (-5, 5):
            ImageDraw.Draw(ink).circle((center + offset, 4), 3.2, fill=255)
    return ink.resize((width, height), Image.Resampling.LANCZOS)


def label(p, text, x, y, width, height, ink):
    shape = legend(text, round(width * p.d), round(height * p.d))
    p.image.paste(ink, p.xy(x, y), shape)


def press_van(p):
    """Broadside to the reader. Both inscriptions stay in the static crop."""
    p.ground(-0.2)
    for x in (-15.3, -8.67):
        for size, colour in ((1.05, "#21242a"), (0.63, "#959da1"), (0.32, STEEL)):
            p.oval(x, -1.26, size, size, colour, 0.3)
    p.poly(
        [
            (-17.8, -1.7),
            (-17.8, -3.6),
            (-16.4, -5.9),
            (-14, -7.7),
            (-6.3, -7.7),
            (-3.65, -6.22),
            (-3.65, -1.7),
        ],
        "#d9d8c9",
        1.2,
    )
    p.poly(
        [(-17.8, -3.6), (-16.4, -5.9), (-14, -7.7), (-11.8, -6.22), (-13.4, -3.6)],
        STEEL,
        1.4,
    )
    p.poly(
        [(-17.5, -3.68), (-16.2, -5.75), (-13.1, -5.75), (-14.35, -3.68)],
        "#5d8596",
        1.4,
    )
    p.poly(
        [
            (-17.8, -3.55),
            (-14.34, -3.55),
            (-12.63, -6.22),
            (-3.65, -6.22),
            (-3.65, -1.7),
            (-14.15, -1.7),
        ],
        PAPER,
        1,
    )
    p.poly(
        [(-13.9, -3.78), (-12.56, -5.88), (-12.39, -5.88), (-12.39, -3.78)], STEEL, 1.35
    )
    p.poly([(-11.8, -6.22), (-14, -7.7), (-6.3, -7.7), (-3.65, -6.22)], "#fffef9", 2.1)
    p.line([(-17.8, -1.72), (-3.7, -1.72)], STEEL, 0.27, 0.4)
    p.line([(-17.75, -2.62), (-3.73, -2.62)], "#c22732", 0.48, 0.65)
    p.line([(-17.68, -3), (-16.42, -3)], "#ffd467", 0.33, 0.85)
    p.line([(-13.78, -3.51), (-13.78, -2.92)], STEEL, 0.33, 0.8)
    p.line([(-3.93, -3.45), (-3.93, -2.82)], RED, 0.3, 0.86)
    label(p, "Bildschirmzeitung", -12.14, -5.28, 8.29, 1.36, "#aa0f20")
    p.line([(-8.0, -7.1), (-8.0, -10.65)], STEEL, 0.14, 2.4)
    p.oval(-8.0, -10.68, 0.17, 0.17, RED, 3)
    p.line([(-10.2, -6.9), (-10.2, -8.4)], STEEL, 0.48, 2.25)
    p.line([(-11.35, -6.91), (-9.13, -6.91)], STEEL, 0.33, 2)
    p.oval(-10.2, -9.27, 1.84, 1.47, "#7c8794", 2.65)
    p.poly(
        [
            (-11.56, -8.24),
            (-8.67, -10.28),
            (-8.44, -9.56),
            (-8.9, -8.5),
            (-10.19, -7.76),
        ],
        "#e5e9e9",
        2.68,
    )
    p.line([(-10.35, -9.25), (-11.74, -10.91)], STEEL, 0.18, 2.7)
    p.oval(-11.74, -10.91, 0.34, 0.34, RED, 3)


def banner(p):
    p.ground(-3.55)
    for x in (-3.1, 13.55):
        p.line([(x, -3.55), (x, -11.9)], WOOD, 0.28, 1.4)
        p.oval(x, -11.98, 0.29, 0.29, GOLD, 2.7)
    p.poly(
        [
            (-3.1, -11.51),
            (5, -11.21),
            (13.55, -11.51),
            (13.55, -7.51),
            (5, -7.29),
            (-3.1, -7.51),
        ],
        "#ffe5a7",
        2.25,
    )
    p.poly(
        [
            (-2.87, -11.42),
            (5, -11.16),
            (13.32, -11.42),
            (13.32, -7.72),
            (5, -7.51),
            (-2.87, -7.72),
        ],
        PAPER,
        2.25,
    )
    label(p, "Biberproblem gelöst!", -2.28, -10.46, 15, 2.01, "#134629")


def portrait(p, center, surprise, speaking, slip):
    """The contributor's portrait, facing the press, then looking down at the bite."""
    # Snap the face as one unit so the pupils don't change shape as he walks.
    x0, y0 = (round(value * p.d) / p.d for value in center)

    def at(x, y):
        return x0 + x, y0 + y

    skin, cheek, rim = "#f3b280", "#d6815e", "#161c29"
    for side in (-1, 1):
        p.oval(*at(0.94 * side, -5.17), 0.16, 0.29, cheek, 1.53)
        p.oval(*at(0.78 * side, -5.54), 0.19, 0.49, "#85817c", 1.65)
    p.oval(*at(0, -5.35), 0.88, 1.06, cheek, 1.7)
    p.oval(*at(-0.06, -5.42), 0.82, 1.01, skin, 1.72)
    p.oval(*at(-0.24, -6.08), 0.36, 0.14, "#ffcb98", 1.86)

    # Keep both rims and their bridge legible on a 20-pixel face.
    y = round((-5.37 + 0.32 * slip) * p.d) / p.d
    p.line([at(-0.93, y - 0.1), at(0.93, y - 0.1)], rim, 0.15, 1.62)
    for x in (-0.50, 0.33):
        p.oval(*at(x, y), 0.4, 0.34, rim, 1.63)
        p.oval(*at(x, y), 0.24, 0.21, "#ffd2a0", 1.64)
        p.oval(*at(x - 0.04, y + 0.04), 0.06, 0.06, rim, 1.65)
    p.oval(*at(-0.1, -5.10), 0.16, 0.12, "#db7850", 1.56)
    if surprise > 0.5:
        p.oval(*at(-0.08, -4.69), 0.13, 0.15, "#823d32", 1.44)
    elif speaking:
        p.oval(*at(-0.1, -4.76), 0.3, 0.23, "#823d32", 1.44)
        p.line([at(-0.3, -4.88), at(0.1, -4.88)], PAPER, 0.1, 1.45)
    else:
        p.oval(*at(-0.1, -4.79), 0.42, 0.17, "#993e30", 1.44)
        p.line([at(-0.42, -4.84), at(-0.1, -4.77), at(0.22, -4.84)], PAPER, 0.13, 1.45)


def speaker(p, t):
    surprise = window(t, 6.24, 6.62, 10.3, 11.1)
    wave = window(t, 3.2, 4, 5.38, 6.24)
    hand = mix((-1.15, -3.13), (-2.46, -5.98 + 0.29 * math.sin(5 * t)), wave)
    startle = window(t, 6.24, 6.62, 8.75, 9.62)
    hand = mix(hand, (-1.72, -5.36), startle)
    # Two distinct downstrokes onto the right corner, clear of the mic.
    knock = window(t, 0.75, 1, 1, 1.25) + window(t, 1.25, 1.5, 1.5, 1.75)
    fist = mix((1.32, -4.43), (0.50, -2.66), knock)
    other = mix((1.09, -2.8), fist, window(t, 0.25, 0.75, 1.75, 2.25))
    other = mix(other, (1.6, -5.08), startle)
    # Only straighten the slipped glasses once the spare is in place.
    slip = window(t, 6.24, 6.62, 10.25, 10.625)
    adjust = window(t, 9.75, 10.25, 10.75, 11.25)
    other = mix(other, (1.23, -5.4 + 0.32 * slip), adjust)
    step_aside = window(t, 6.7, 8.56, 10.75, 11.91)
    at = person(
        p,
        0.62 - 2.32 * step_aside,
        1.77 - 2.15 * step_aside,
        3,
        hands=(None, None),
        lean=0.36 * surprise - 0.18 * wave + 0.22 * knock,
        step=0.46 * math.sin(step_aside * 3 * math.pi),
    )
    navy = "#203963"
    for side, (x, y) in zip((-1, 1), (hand, other), strict=True):
        shoulder = at(side * 0.66, -4.24)
        elbow = at((x + side * 0.66) / 2 + side * 0.23, (y - 4.24) / 2 + 0.27)
        if side == 1:
            elbow = mix(elbow, at(1.94, -3.84), adjust)
        palm = at(x, y)
        p.line([shoulder, elbow, palm], navy, 0.54, 1.13)
        p.oval(*mix(elbow, palm, 0.68), 0.23, 0.22, PAPER, 1.14)
        p.oval(*palm, 0.27, 0.27, "#f3b280", 1.16)

    p.poly(
        [at(-0.84, -4.48), at(0.76, -4.5), at(0.8, -2.35), at(-0.76, -2.33)],
        navy,
        1.05,
    )
    p.poly([at(-0.52, -4.5), at(0.48, -4.5), at(0, -3.27)], PAPER, 1.2)
    p.poly([at(-0.29, -4.48), at(0.22, -4.48), at(-0.05, -4.01)], "#e59a70", 1.25)
    chain = [
        at(-0.64, -4.48),
        at(-0.49, -3.72),
        at(0.04, -3.35),
        at(0.59, -3.77),
        at(0.65, -4.42),
    ]
    p.line(chain, GOLD, 0.22, 1.16)
    for bead in chain:
        p.oval(*bead, 0.13, 0.13, "#fff191", 1.2)
    p.oval(*chain[2], 0.35, 0.35, GOLD, 1.12)
    p.oval(*chain[2], 0.19, 0.19, "#a7660b", 1.14)
    speaking = 0.1 < t < 0.86 and math.sin(13 * t) > 0
    portrait(p, (at(0, -5)[0], at(0, 0)[1]), surprise, speaking, slip)
    if adjust:
        p.line(
            [at(*other), at(other[0] - 0.34 * adjust, other[1] - 0.12 * adjust)],
            "#f3b280",
            0.23,
            1.66,
        )
    if knock:
        # The knuckles pass in front of the jacket on the way down.
        p.oval(*at(*other), 0.36, 0.34, "#f3b280", 1.15)
    if 1 <= t < 1.25 or 1.5 <= t < 1.75:
        # Keep the accent at the point of impact while the fist rebounds.
        p.ground()
        for dx, dy in ((0.36, -0.75), (0.78, -0.34), (0.72, 0.22)):
            p.line(
                [(1.24 + dx * k, -0.89 + dy * k) for k in (0.7, 1.45)],
                INK,
                0.18,
                1.14,
            )


def lectern(p, x, y, tip=0, notch=0, mic=False, *, rise=0):
    """The stem pivots about the cut, leaving the foot on the lawn."""
    p.ground(y)
    y -= rise
    p.poly(
        [
            (x - 1.42, y - 0.17),
            (x - 0.69, y - 0.72),
            (x + 1.4, y - 0.44),
            (x + 0.99, y + 0.22),
            (x - 1.42, y + 0.02),
        ],
        "#7e421f",
        0.08,
    )
    p.line([(x - 1.26, y - 0.25), (x + 1.12, y - 0.1)], LIGHT, 0.22, 0.12)
    p.line([(x, y - 0.23), (x, y - 1.21)], OAK, 0.86, 0.25)
    c, s = math.cos(tip), math.sin(tip)

    def pt(u, v):
        return x + c * u + s * (v + 1.15), y - 1.15 - s * u + c * (v + 1.15)

    p.poly(
        [
            pt(-0.49, -1.09),
            pt(-0.49, -3.05),
            pt(0.49, -3.05),
            pt(0.49, -1.64),
            pt(0.46 - 0.8 * notch, -1.25),
            pt(0.43, -1),
        ],
        OAK,
        0.6,
    )
    p.line([pt(-0.36, -1.27), pt(-0.36, -2.44)], LIGHT, 0.14, 0.55)
    if notch:
        p.poly(
            [
                (x + 0.5, y - 1.58),
                (x + 0.48 - 0.8 * notch, y - 1.19),
                (x + 0.5, y - 0.86),
            ],
            "#ffdb89",
            0.46,
        )
    p.poly(
        [pt(-1.3, -3.73), pt(1.42, -3.42), pt(1, -2.14), pt(-0.97, -2.35)],
        "#894823",
        0.95,
    )
    p.poly(
        [pt(-1.27, -3.65), pt(1.03, -3.35), pt(0.7, -2.26), pt(-0.94, -2.48)],
        "#c77d3d",
        1,
    )
    p.line([pt(-1.55, -3.75), pt(1.5, -3.36)], WOOD, 0.42, 1.18)
    p.line([pt(-1.56, -3.89), pt(1.53, -3.51)], LIGHT, 0.23, 1.22)
    p.poly(
        [
            pt(-0.61, -3.42),
            pt(0.37, -3.3),
            pt(0.33, -2.73),
            pt(-0.08, -2.46),
            pt(-0.58, -2.83),
        ],
        PAPER,
        1.08,
    )
    p.poly(
        [pt(-0.58, -2.83), pt(0.37, -3.3), pt(0.33, -2.73), pt(-0.08, -2.46)],
        "#12783e",
        1.09,
    )
    p.line([pt(-0.31, -3.26), pt(0.04, -2.89), pt(-0.17, -2.72)], "#232523", 0.18, 1.1)
    if mic:
        p.line([pt(-0.9, -3.87), pt(-0.89, -4.72), pt(-0.23, -5.14)], STEEL, 0.14, 1.42)
        p.oval(*pt(-0.22, -5.14), 0.32, 0.24, "#171f27", 1.56)


def press(p, t):
    # The reporter and the lens turn from the speech to the culprit.
    pan = window(t, 4.9, 6.6, 9.3, 11.23)
    hand = mix((1.18, -3.45), (2.28, -4.44), 1 - pan)
    at = person(
        p,
        -5.92,
        4.14,
        0,
        hands=((-0.86, -2.36), hand),
        lean=0.51 + 0.32 * pan,
        step=0.59,
        gaze=0.1 * pan,
    )
    p.oval(*at(-0.49, -5.7), 0.52, 0.5, "#78452c", 1.77)
    p.line([at(*hand), at(hand[0] + 0.75, hand[1] - 0.87)], STEEL, 0.23, 1.27)
    p.oval(*at(hand[0] + 0.75, hand[1] - 0.87), 0.46, 0.5, RED, 1.53)
    p.oval(*at(hand[0] + 0.58, hand[1] - 1.04), 0.14, 0.12, "#ff9194", 1.55)
    person(
        p,
        -9.41,
        7.27,
        5,
        hands=((0.62, -3.7), (1.72, -4.41)),
        lean=0.27,
        shirt_colour=3,
        step=0.56,
    )
    p.oval(-9.45, 2.1, 0.42, 0.55, STEEL, 1.6)
    p.ground(7.5)
    for dx in (-1.35, 0, 1.26):
        p.line(
            [(-7.04, 3.54), (-7.04 + dx, 7.35 - 0.21 * abs(dx))], "#29333a", 0.19, 0.56
        )
    p.line([(-8.57, 2.22), (-7.48, 2.26)], INK, 0.46, 1.56)
    p.poly([(-8.04, 1.7), (-6.07, 1.7), (-5.92, 3.51), (-8.04, 3.51)], "#212c37", 1.5)
    p.line([(-7.97, 1.77), (-6.15, 1.77)], "#6a7c8e", 0.32, 1.75)
    p.oval(-6.92, 1.47, 0.2, 0.18, RED, 1.85)
    lens = (-5.27, 2.18 + 0.94 * pan)
    p.line([(-6.44, 2.55), lens], STEEL, 0.81, 1.51)
    p.oval(*lens, 0.35, 0.62, "#101a23", 1.55)
    p.oval(*lens, 0.19, 0.41, "#7da8ba", 1.58)
    if any(abs(t - s) < 0.12 for s in (6.5, 7.33)):
        for i in range(4):
            a = math.pi * i / 4
            dx, dy = math.cos(a), math.sin(a)
            p.line(
                [(lens[0] - dx, lens[1] - dy), (lens[0] + dx, lens[1] + dy)],
                PAPER,
                0.15,
                1.6,
            )


def thicket(p):
    """The low hedge in front of the spare lecterns hides even the paddle."""
    p.ground(4.9)
    for x, y, r in ((10.8, 3.2, 1.9), (13, 2.8, 2.35), (15.36, 3.1, 1.88)):
        p.oval(x, y, r + 0.25, r, "#354f32", 0.45)
        p.oval(x - 0.1, y - 0.45, r, r * 0.85, "#527439", 0.69)
        for i in range(7):
            a = i * 2.4
            dx, dy = math.cos(a) * r * 0.68, math.sin(a) * r * 0.63
            p.oval(x + dx, y + dy - 0.46, 0.65, 0.51, "#658643", 0.76)
            p.oval(x + dx - 0.18, y + dy - 0.71, 0.31, 0.16, "#9fae51", 0.84)


def beaver(p, t):
    if t <= 1.5 or t >= 8.5:
        return
    # Peek out, hold the pose, then scurry to the stem.
    peek = ease(t, 1.5, 2.12)
    approach = ease(t, 2.5, 3.75)
    recoil = ease(t, 6, 6.62)
    escape = ease(t, 7.25, 8.75)
    bite = window(t, 3.62, 3.88, 5.95, 6.25)
    gnaw = math.sin(5 * math.pi * t) * bite
    stride = math.sin(math.tau * (2 * approach + 3 * escape))
    x = 12.1 - 3.14 * peek - 6.41 * approach + 1.7 * recoil + 9 * escape
    y = 3.64 + 0.5 * peek - 1.14 * approach + 1.14 * recoil - 0.5 * escape
    p.ground(y)

    # Pivot around the planted hind feet. The paddle sweeps behind the body
    # while the face turns through a front view towards the hedge.
    turn = math.pi * ease(t, 6.88, 7.5)
    side, front = math.cos(turn), math.sin(turn)

    def tail(u, v):
        return x + u * side, y + v - u * 0.59 * front + 0.05 * u * stride

    p.poly(
        [
            tail(0.64, -0.85),
            tail(2.7, -0.64),
            tail(3.87, -0.12),
            tail(3.76, 0.28),
            tail(2.7, 0.45),
            tail(0.56, -0.24),
        ],
        "#4e302a",
        0.14,
    )
    for i in range(3):
        u = 2.05 + i * 0.52
        p.line([tail(u, -0.55), tail(u + 0.46, 0.18)], "#997056", 0.1, 0.16)
    bounce = 0.19 * abs(stride)
    p.oval(x, y - 1.11 - bounce, 1.52 - 0.36 * front, 1.16, "#763818", 0.38)
    p.oval(x - 0.17 * side, y - 1.27 - bounce, 1.23, 1, "#a45b2a", 0.49)
    for foot in (-1, 1):
        p.oval(
            x + foot * (0.65 + 0.36 * stride),
            y - 0.14 - 0.14 * max(0, foot * stride),
            0.48,
            0.22,
            WOOD,
            0.14,
        )
    lift = window(t, 1.8, 2.12, 2.5, 2.88) + recoil - escape
    head = y - 1.9 + 0.31 * bite + 0.11 * gnaw - 0.39 * lift - bounce
    hx = x - 0.98 * side + 0.11 * gnaw
    p.oval(hx, head, 1.05, 0.91, CHESTNUT, 0.67)
    for eye in (-1, 1):
        if eye * side < -0.6:
            continue
        ear = hx + eye * (0.57 + 0.12 * front)
        p.oval(ear, head - 0.68, 0.34, 0.34, WOOD, 0.72)
        p.oval(ear, head - 0.68, 0.17, 0.17, "#d98d51", 0.74)
        pupil = hx - 0.49 * side + eye * 0.46 * front
        if 2.25 <= t < 2.375:
            p.line(
                [(pupil - 0.24, head - 0.25), (pupil + 0.21, head - 0.25)],
                "#191417",
                0.13,
                0.81,
            )
            continue
        p.oval(pupil, head - 0.25, 0.19, 0.19, "#191417", 0.81)
        p.oval(pupil - 0.05, head - 0.31, 0.055, 0.055, PAPER, 0.85)
    p.oval(hx - 0.75 * side, head + 0.21, 0.53, 0.41, "#d78d52", 0.71)
    p.oval(hx - 1.14 * side, head + 0.02, 0.22, 0.17, "#201914", 0.75)
    mouth = hx - side
    for dx in (-0.12, 0.12):
        p.line(
            [(mouth + dx, head + 0.42), (mouth + dx - 0.08 * side, head + 0.86)],
            "#fff8d7",
            0.19,
            0.61,
        )
    if t >= 6:
        p.line(
            [(mouth - 0.67, head + 0.99), (mouth + 0.63, head + 0.54)], OAK, 0.38, 0.6
        )
        p.line(
            [(mouth - 0.72, head + 0.88), (mouth + 0.57, head + 0.43)],
            LIGHT,
            0.16,
            0.66,
        )
    p.line(
        [(x - 0.34 * side, y - 1.22), (x - (1.65 + 0.25 * stride) * side, y - 0.65)],
        "#61371f",
        0.35,
        0.35,
    )


def repairs(p, t):
    # Carry the front spare in from the right. The next one slides out
    # from behind the stack as the worker walks back.
    deliver = ease(t, 7.66, 9.58)
    leave = ease(t, 9.87, 11.95)
    travel = deliver - leave
    # The worker recognises the visitor and has the spare ready before
    # the first bite. Wait for the escape before crossing the lawn.
    lift = 0.85 * window(t, 2.5, 3.12, 9.3, 9.8)
    x, y = 8.71 - 6.64 * travel, 0.58 + 1.84 * travel
    walk = math.sin(5 * math.pi * travel)
    reach = window(t, 1.875, 2.5, 9.7, 10.05)
    hand = mix((0.65, -3.58), (1.71, -1.65 - lift), reach)
    at = person(
        p,
        x,
        y,
        2,
        facing=-1,
        hands=((0.48, -3.37), hand),
        lean=-0.26 * reach,
        gaze=0.16 * window(t, 1.625, 1.875, 2.25, 2.625),
        step=0.7 * walk,
    )
    p.poly(
        [at(-0.67, -4.47), at(0.61, -4.52), at(0.68, -2.22), at(-0.61, -2.25)],
        HI_VIS,
        1.08,
    )
    for k in (-3.81, -2.79):
        p.line([at(-0.64, k), at(0.65, k)], PAPER, 0.24, 1.12)
    p.line([at(-0.46, -4.23), at(*hand)], HI_VIS, 0.46, 1.13)
    p.oval(*at(0, -5.81), 0.86, 0.61, HI_VIS, 1.97)
    p.line([at(-0.86, -5.63), at(1.13, -5.63)], "#ffab34", 0.25, 1.95)
    px, py = mix((6.41, 1.03), (0, 3), deliver)
    if t < 9.83:
        lectern(p, px, py, mic=True, rise=lift - 0.09 * walk)
    else:
        stock = ease(t, 9.83, 11.96)
        lectern(p, *mix((11.28, -0.81), (6.41, 1.03), stock), mic=True)
    p.ground(y)
    p.oval(*at(*hand), 0.3, 0.28, STEEL, 0.92)


def speech_notes(p, t):
    p.ground()
    for i in range(2):
        u = ease(t, 5.48 + i * 0.23, 8.35 + i * 0.42)
        if 0 < u < 1:
            x, y = -0.21 - (3.87 + i) * u, -0.75 + 5 * u - 4.9 * math.sin(math.pi * u)
            angle = 4.5 * u + 0.63 * i
            c, s = math.cos(angle), math.sin(angle)

            def page(a, b, x=x, y=y, c=c, s=s):
                return x + a * c - b * s, y + a * s + b * c

            p.poly(
                [
                    page(-0.52, -0.73),
                    page(0.52, -0.73),
                    page(0.52, 0.73),
                    page(-0.52, 0.73),
                ],
                PAPER,
                1.23,
            )
            for k in (-0.38, -0.08, 0.22):
                p.line([page(-0.35, k), page(0.32, k)], "#949a9d", 0.09, 1.24)


def interview(p, phase):
    t = phase * PERIOD
    press_van(p.moved(0.75, -1.68))
    banner(p.moved(0.94, 0))
    lectern(p, 14.44, 0.57)
    lectern(p, 11.28, -0.81, mic=True)
    speaker(p, t)
    press(p, t)
    cut = ease(t, 3.75, 5.91)
    tip = 0.46 * ease(t, 4.75, 5.83) + 1.08 * ease(t, 5.9, 6.73)
    if t < 9.83:
        # The splintered top falls left and breaks up on the grass.
        left = 1 - ease(t, 7.04, 8.35)
        if left:
            lectern(p.scaled(left, 0, 3), 0, 3, tip, cut, True)
    else:
        lectern(p, 0, 3, mic=True)
    repairs(p, t)
    beaver(p, t)
    thicket(p)
    p.ground()
    for i in range(12):
        start = 3.88 + i * 0.19
        if start <= t < 9.1 + i * 0.13:
            u = ease(t, start, start + 0.82)
            x = 0.25 - (0.76 + i % 5 * 0.58) * u
            y = 1.84 + (1.15 + (i % 7) * 0.34) * u - 2.21 * math.sin(u * math.pi)
            p.line(
                [(x, y), (x + 0.28, y + 0.19 * math.cos(i))],
                "#ffe091" if i % 2 else LIGHT,
                0.18,
                0.14,
            )
    speech_notes(p, t)


SCENES = [
    (
        "der-biber-sitzt-am-laengeren-hebel",
        "Biberproblem gelöst!",
        "Am Neuen Schloss",
        (43.3, 160.1),
        PERIOD,
        interview,
    ),
]
