"""Small public-life scenes for the station, rehearsal room and two care homes."""

import math

from neighbourhood_art import BLUE, CORAL, GOLD, HONEY, INK, LINEN, WOOD, Paint, person


def passengers(p, lift):
    # A ticket in one hand, a wheeled suitcase in the other.
    person(p, -1.65, 0.3, 3, hands=((-0.81, -2.22), (1.07, -3.1 - lift * 0.45)))
    y = -2.99 - lift * 0.45
    p.poly([(-0.74, y), (0.25, y - 0.32), (0.19, y + 0.39), (-0.65, y + 0.53)], LINEN)
    p.line([(-0.47, y + 0.10), (0.08, y - 0.08)], CORAL, 0.12)
    p.line([(-3.43, -1.48), (-3.29, -2.19), (-2.61, -2.24), (-2.57, -1.59)], INK, 0.14)
    p.poly(
        [(-4.06, -1.48), (-3.43, -1.72), (-2.44, -1.45), (-2.57, 0.30), (-3.98, 0.12)],
        "#568d87",
    )
    p.line([(-3.72, -1.26), (-3.83, -0.02)], "#9bbab0", 0.16)
    p.oval(-3.78, 0.23, 0.15, 0.15, INK)
    p.oval(-2.78, 0.29, 0.15, 0.15, INK)
    # The second passenger looks up from the timetable and shades their eyes.
    person(
        p,
        2.6,
        0.73,
        2,
        facing=-1,
        size=0.93,
        lean=0.15 * lift,
        hands=((-0.72, -2.8), (0.94, -4.25 - 1.20 * lift)),
    )
    p.oval(3.43, -2.52, 0.54, 0.96, "#9d4c3f")
    p.line([(3.09, -3.11), (3.61, -3.01)], CORAL, 0.18)


def musicians(p, wave):
    # The member at the clubhouse holds the music and waves to the arriving player.
    person(
        p, -1.6, 0.45, 4, hands=((-0.57, -3.1), (1.1 + 0.22 * wave, -5.2 + 0.22 * wave))
    )
    p.poly(
        [
            (-2.87, -3.17),
            (-2.32, -3.32),
            (-1.72, -3.18),
            (-1.77, -2.02),
            (-2.39, -2.20),
            (-2.94, -2.05),
        ],
        LINEN,
    )
    p.line([(-2.32, -3.22), (-2.39, -2.28)], HONEY, 0.11)
    for y in (-2.95, -2.73):
        p.line([(-2.82, y), (-2.49, y - 0.09)], INK, 0.10)
        p.line([(-2.19, y - 0.10), (-1.84, y - 0.01)], INK, 0.10)

    sway = 0.14 * wave
    person(
        p,
        2.45 + sway,
        0.71,
        0,
        facing=-1,
        step=0.25 + 0.18 * wave,
        hands=((-0.58, -2.72), (1.05, -3.4 - 0.21 * wave)),
    )
    # Closed moulded brass-instrument case. Its handle meets the lowered hand.
    x, y = 2.98 + sway, -1.98
    p.line(
        [(x - 0.28, y + 0.42), (x - 0.18, y), (x + 0.28, y), (x + 0.37, y + 0.42)],
        INK,
        0.17,
    )
    p.poly(
        [
            (x - 2.10, y + 0.46),
            (x - 1.65, y + 0.36),
            (x - 0.57, y + 0.49),
            (x + 1.84, y + 0.48),
            (x + 2.19, y + 0.70),
            (x + 2.20, y + 1.28),
            (x + 1.91, y + 1.51),
            (x - 0.66, y + 1.38),
            (x - 1.41, y + 1.62),
            (x - 2.09, y + 1.58),
            (x - 2.24, y + 1.27),
        ],
        "#354755",
    )
    p.line(
        [
            (x - 2.02, y + 0.76),
            (x - 1.42, y + 0.70),
            (x - 0.53, y + 0.81),
            (x + 1.83, y + 0.80),
            (x + 2.06, y + 0.95),
        ],
        "#75838a",
        0.12,
    )
    for latch in (-1.11, 1.10):
        p.line([(x + latch, y + 0.61), (x + latch, y + 0.92)], GOLD, 0.16)


def silver_hair(p, pose, facing=1):
    for x, y, radius in (
        (-0.42, -5.49, 0.28),
        (-0.22, -5.77, 0.34),
        (0.10, -5.80, 0.32),
        (0.36, -5.70, 0.24),
    ):
        p.oval(*pose(x, y), radius, 0.28, "#d4c9b8")
    eye, ear = pose(0.44, -5.24), pose(-0.22, -5.29)
    p.line([ear, eye], "#604f42", 0.10)
    p.line([eye, (eye[0] + facing * 0.12, eye[1] + 0.15)], INK, 0.11)


def reader(p, lift):
    # Slatted seat and a folded newspaper with a photo and turning cream page.
    for x in (-1.95, 2.1):
        p.line([(x, -1.37), (x + 0.19, 0.66)], INK, 0.26)
    p.line([(-2.25, -2.46), (2.49, -2.60)], WOOD, 0.48)
    p.line([(-2.35, -1.16), (2.53, -1.33)], HONEY, 0.54)
    pose = person(
        p,
        -0.77,
        0.19,
        1,
        seated=True,
        size=1.03,
        hands=((0.25, -3.36), (1.47, -3.31 + lift * 0.23)),
    )
    silver_hair(p, pose)
    y = -2.12 - lift * 0.22
    p.poly([(-0.48, -2.30), (0.43, -2.71), (0.67, -1.65), (-0.35, -1.30)], "#e2d5ba")
    p.poly(
        [
            (0.43, -2.71),
            (1.67 - lift * 0.35, y - 0.35),
            (1.64 - lift * 0.45, y + 0.63),
            (0.67, -1.65),
        ],
        LINEN,
    )
    p.line([(-0.28, -2.14), (0.36, -2.42)], "#51646b", 0.18)
    p.poly([(0.75, -2.44), (1.13, -2.38), (1.12, -2.03), (0.78, -2.10)], BLUE)
    p.line([(-0.20, -1.88), (0.42, -2.14)], "#969284", 0.11)
    p.line([(-0.15, -1.68), (0.46, -1.94)], "#969284", 0.11)


def courtyard_chat(p, lift):
    # Two distinct neighbours pause face to face.  The rollator stays planted.
    person(
        p,
        3.34,
        0.23,
        0,
        facing=-1,
        size=0.96,
        hands=((-0.71, -2.73), (1.12 + lift * 0.38, -3.42 - lift * 0.56)),
    )
    pose = person(
        p, -1.57, 0.45, 4, lean=0.34, size=0.98, hands=((1.24, -2.57), (1.56, -2.49))
    )
    silver_hair(p, pose)
    for x, y in ((-0.52, 0.37), (0.72, 0.71), (1.27, -0.02)):
        p.oval(x, y, 0.20, 0.24, INK)
        p.oval(x + 0.02, y, 0.07, 0.10, "#a6a2a3")
    for x, y in ((-0.52, 0.37), (0.72, 0.71)):
        p.line([(x, y - 0.18), (x + 0.35, -1.18), (x - 0.05, -2.09)], "#637d7e", 0.19)
        p.line([(x - 0.20, -2.17), (x + 0.13, -2.10)], INK, 0.19)
    p.line([(-0.13, -1.17), (0.94, -0.99), (1.27, -0.17)], "#86a2a0", 0.18)
    p.poly(
        [(-0.27, -1.32), (0.33, -1.54), (1.04, -1.32), (0.86, -0.70), (-0.18, -0.88)],
        "#895748",
    )


def public_venue_art(style, phase, density):
    p = Paint(density)
    angle = math.tau * phase
    wave = math.sin(angle)
    lift = (1 - math.cos(angle)) / 2
    if style == 16:
        passengers(p, lift)
    elif style == 17:
        musicians(p, wave)
    elif style == 18:
        reader(p, lift)
    elif style == 19:
        courtyard_chat(p, lift)
    else:
        raise ValueError(f"No public venue artwork for {style}")
    return p
