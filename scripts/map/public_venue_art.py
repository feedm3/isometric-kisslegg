"""Small public-life scenes for the station, rehearsal room and two care homes."""

import math

from neighbourhood_art import BLUE, CORAL, GOLD, HONEY, INK, LINEN, WOOD, Paint, person
from resident_reactions import noticing


def passengers(p, lift, cue=None):
    # A ticket in one hand, a wheeled suitcase in the other. The ticket hand
    # greets an arriving train.
    ticket = (1.07, -3.1 - lift * 0.78)
    p.ground(0.24)
    notice = noticing(cue, ((-1.15, -2.62), ticket), free=(1,))
    pose = person(p, -1.65, 0.3, 3, **notice)
    x, y = pose(*notice["hands"][1])
    p.poly(
        [(x, y), (x + 0.72, y - 0.31), (x + 0.84, y + 0.10), (x + 0.12, y + 0.40)],
        LINEN,
    )
    p.line([(x + 0.18, y + 0.03), (x + 0.64, y - 0.16)], CORAL, 0.11)
    p.line(
        [(-3.43, -1.48), (-3.29, -2.19), pose(-1.15, -2.62), (-2.77, -1.59)], INK, 0.14
    )
    p.poly(
        [(-4.06, -1.48), (-3.43, -1.72), (-2.44, -1.45), (-2.57, 0.30), (-3.98, 0.12)],
        "#568d87",
    )
    p.line([(-3.72, -1.26), (-3.83, -0.02)], "#9bbab0", 0.16)
    p.oval(-3.78, 0.23, 0.15, 0.15, INK)
    p.oval(-2.78, 0.29, 0.15, 0.15, INK)
    # A rucksack behind the shoulder, one hand holding the shoulder strap.
    p.oval(3.43, -2.52, 0.54, 0.96, "#9d4c3f")
    p.line([(3.09, -3.11), (3.81, -3.01)], CORAL, 0.18)
    person(
        p,
        2.6,
        0.73,
        2,
        facing=-1,
        size=0.93,
        **noticing(
            cue.after(0.1) if cue else None,
            ((-0.59, -3.42), (0.98, -3.1 - 2.45 * lift)),
            facing=-1,
            free=(1,),
            lean=0.15 * lift,
        ),
    )
    p.line([(3.42, -3.33), (3.03, -3.35), (3.05, -2.66)], "#8d453d", 0.18)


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

    # Keep both feet planted. The free hand answers the greeting on the
    # second half of the cycle while the other carries the case.
    sway = 0.09 * wave
    person(
        p,
        2.45,
        0.71,
        0,
        facing=-1,
        lean=sway,
        hands=((-0.58, -2.72), (1.36, -3.45 - 1.42 * max(0, -wave))),
    )
    # Closed moulded brass-instrument case. Its handle meets the lowered hand.
    x, y = 3.03 + 0.54 * sway, -2.01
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
    p.ground(0.34)
    for x in (-2.32, 2.19):
        y = -0.07 * x
        p.line([(x - 0.26, y - 2.77), (x - 0.12, y + 0.19)], INK, 0.22)
        p.line([(x + 0.26, y - 1.05), (x + 0.31, y + 0.70)], INK, 0.26)
        p.line([(x - 0.18, y - 0.50), (x + 0.30, y - 0.20)], WOOD, 0.17)
    for y in (-2.68, -2.17):
        p.line([(-2.99, y + 0.21), (2.61, y - 0.18)], WOOD, 0.39)
    p.poly([(-2.97, -1.26), (2.63, -1.65), (3.17, -1.17), (-2.36, -0.78)], HONEY)
    p.line([(-2.36, -0.78), (3.17, -1.17)], WOOD, 0.21)
    pose = person(
        p,
        -0.77,
        0.19,
        1,
        seated=True,
        size=1.03,
        hands=((0.25, -3.36), (1.64, -3.31 - lift * 0.26)),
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
    grips = ((0.91, -2.79), (2.04, -2.65))
    p.ground(0.50)
    pose = person(p, -1.57, 0.45, 4, lean=0.34, size=0.98, hands=grips)
    silver_hair(p, pose)
    for x, y in ((-0.52, 0.37), (0.72, 0.71), (1.27, -0.02), (0.07, -0.32)):
        p.oval(x, y, 0.20, 0.24, INK)
        p.oval(x + 0.02, y, 0.07, 0.10, "#a6a2a3")
    for (x, y), grip in zip(((-0.52, 0.37), (0.72, 0.71)), grips):
        gx, gy = pose(*grip)
        pivot = x + 0.28, y - 1.65
        p.line([(x, y - 0.18), pivot, (gx, gy)], "#637d7e", 0.19)
        p.line([pivot, (x + 0.57, y - 0.78)], "#86a2a0", 0.16)
        p.line([(gx - 0.19, gy), (gx + 0.19, gy + 0.07)], INK, 0.15)
    p.line([(-0.13, -1.17), (0.94, -0.99), (1.27, -0.17)], "#86a2a0", 0.18)
    p.poly(
        [(-0.27, -1.32), (0.33, -1.54), (1.04, -1.32), (0.86, -0.70), (-0.18, -0.88)],
        "#895748",
    )


def public_venue_art(style, phase, density, cue=None):
    p = Paint(density)
    angle = math.tau * phase
    wave = math.sin(angle)
    lift = (1 - math.cos(angle)) / 2
    if style == 16:
        passengers(p, lift, cue)
    elif style == 17:
        musicians(p, wave)
    elif style == 18:
        reader(p, lift)
    elif style == 19:
        courtyard_chat(p, lift)
    else:
        raise ValueError(f"No public venue artwork for {style}")
    return p
