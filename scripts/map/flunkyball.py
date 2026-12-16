"""Six adult friends at the Jugendhaus. Each side gets a six-second turn."""

import math

from neighbourhood_art import GOLD, INK, LINEN, person
from town_scenes import ease

SITE = (119.76, 702.67)
BALL, BOTTLE = "#ff6723", "#22755c"
CAN = "#f4ce53"
LINE = 13
ROWS = (-6.7, 0, 6.7)


def can(p, x, y, ground):
    p.ground(ground)
    p.oval(x, y, 0.21, 0.08, INK)
    p.line([(x, y), (x, y - 0.68)], CAN, 0.43)
    p.line([(x - 0.21, y - 0.23), (x + 0.19, y - 0.49)], "#ac3a25", 0.17)
    p.oval(x, y - 0.7, 0.22, 0.09, LINEN)


def target(p, tilt):
    p.ground(0)

    def at(h):
        return h * math.sin(tilt), -h * math.cos(tilt) - 0.19

    p.line([at(0), at(0.8)], BOTTLE, 0.54)
    p.line([at(0.6), at(1.19)], BOTTLE, 0.27)
    p.oval(*at(1.19), 0.17, 0.12, GOLD)
    p.line([at(0.24), at(0.51)], LINEN, 0.51)


def match(p, phase):
    # Mirror the action at half-time, keeping shirt colours and cans in place.
    reverse = phase >= 0.5
    if reverse:
        p = p.mirrored(0)
    t = (phase * 2) % 1
    attack, defence = (3, 0) if reverse else (0, 3)
    hit = 0.25
    down = ease(t, hit, 0.30) - ease(t, 0.51, 0.59)
    drink = ease(t, 0.32, 0.42) - ease(t, 0.59, 0.7)
    run = ease(t, 0.30, 0.48) - ease(t, 0.61, 0.82)
    reach = ease(t, 0.45, 0.51) - ease(t, 0.56, 0.63)
    lift = ease(t, 0.78, 0.87) - ease(t, 0.88, 0.98)
    p.ground()
    for x in (-LINE + 1, LINE - 1):
        p.line([(x, -6.8), (x, 6.8)], "#eee7cd", 0.14)
    # The middle player sets up the bottle, the far player retrieves the ball.
    for row, y in enumerate(ROWS):
        if row == 1:
            target(p, down * math.pi / 2)
        arm = (1, -3.15)
        if row == 1:
            wind = ease(t, 0.01, 0.09)
            throw = ease(t, 0.09, 0.145)
            arm = (1 - 1.98 * wind + 2.94 * throw, -3.15 - 2.45 * wind + 0.89 * throw)
        wrist = arm
        if t >= 0.25:
            # Reach down for the can, take a sip and replace it.
            bend = ease(t, 0.25, 0.32) - ease(t, 0.7, 0.8)
            wrist = (
                arm[0] + (1.88 - arm[0]) * bend - 1.13 * drink,
                arm[1] - (arm[1] + 0.23) * bend - 4.73 * drink,
            )
            if t > 0.7:
                up = ease(t, 0.7, 0.8)
                wrist = (1.88 - 0.88 * up, -0.23 - 2.92 * up)
        pose = person(
            p,
            -LINE,
            y,
            attack + row,
            shirt_colour=attack,
            hat=row == attack // 3 * 2,
            hands=((-1, -2.61), wrist),
            lean=0.28 * drink,
        )
        if row == 1:
            hand = pose(*wrist)
        if 0.32 < t < 0.7:
            x, h = pose(*wrist)
            can(p, x, h + 0.34, y + 0.29)
        else:
            can(p, -LINE + 1.88, y + 0.29, y + 0.29)
        x = LINE - (11.4 if row == 1 else 7.6 if row == 0 else 0) * run
        depth = y if row else y + 4.75 * run
        stride = math.sin(math.tau * 9 * t) * run if row < 2 else 0
        if row == 1:
            grip = (1 + 0.25 * reach, -3.15 + 2.2 * reach)
        elif row == 0:
            grip = (1, -3.15 + 2.32 * reach - 1.2 * lift)
        else:
            grip = (1, -3.15 - 3.48 * run)
        defender = person(
            p,
            x,
            depth,
            defence + row,
            shirt_colour=defence,
            hat=row == defence // 3 * 2,
            facing=-1,
            step=stride,
            hands=((-1, -2.61), grip),
            lean=-0.46 * reach if row < 2 else 0,
        )
        if row == 0:
            pickup = defender(*grip)
        if row == 1:
            receiver = defender(*grip)
        can(p, LINE - 1.88, y + 0.29, y + 0.29)
    if t < 0.145:
        x, y = hand
    elif t < hit:
        f = (t - 0.145) / (hit - 0.145)
        x, y = -11.04 * (1 - f), -4.71 + 3.98 * f - 1.9 * 4 * f * (1 - f)
    elif t < 0.50:
        f = ease(t, hit, 0.42)
        x, y = 4.05 * f, -0.73 - 1.82 * f - 0.82 * abs(math.sin(2 * math.pi * f))
    else:
        f = ease(t, 0.85, 0.96)
        x, y = (
            (1 - f) * pickup[0] + f * receiver[0],
            (1 - f) * pickup[1] + f * receiver[1] - 1.5 * 4 * f * (1 - f),
        )
    ground = -1.95 * ease(t, 0.25, 0.42) if t < 0.50 else (-6.7 + 4.75 * run) * (1 - f)
    p.ground(ground)
    p.oval(x, y, 0.49, 0.48, BALL, 1.3)
    p.oval(x - 0.13, y - 0.16, 0.16, 0.12, LINEN, 1.38)
