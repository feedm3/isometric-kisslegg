"""A fictional press call at the ditch above the railway near Hahnensteig."""

import math

from lakeside_scene import smooth as ease
from neighbourhood_art import HONEY, INK, LINEN, WOOD, person
from waterside_scenes import beaver, spray

PERIOD = 36
FRAMES = 6 * PERIOD
RED = "#ed193c"
STEEL = "#263c48"
PAW = "#583724"


def window(t, a, b, c, d):
    return ease(t, a, b) - ease(t, c, d)


def mix(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b, strict=True))


def brook(p, t):
    # The stream runs diagonally down the map towards the culvert.
    p.ground()
    for width, colour in [(1.1, "#598c85"), (1, "#76aca3")]:
        for i in range(24):
            u = i / 23
            x, y = -8.5 + 15.5 * u, -5.8 + 10.6 * u
            size = math.sin(math.pi * u) ** 0.48 * width
            p.oval(x, y, 3.25 * size, 1.4 * size, colour)
    for x, y in [(-7.3, -3.1), (-5.9, -2.5), (3.4, 4.4), (5.6, 3.6), (-2.4, -3.6)]:
        for i in range(-2, 3):
            p.line(
                [(x, y), (x + 0.44 * i, y - 1.4 + 0.27 * abs(i))],
                "#58723d" if i % 2 else "#94ac4c",
                0.18,
            )
        p.line([(x, y - 1.42), (x, y - 1.95)], WOOD, 0.24)
    for i in range(2, 11):
        f = (i + 0.3 * math.sin(i + t * math.pi)) / 13
        x, y = -7.5 + 14 * f + 1.2 * math.sin(7 * i), -5.2 + 10 * f
        p.line([(x, y), (x + math.sin(f * math.pi), y - 0.07)], "#b9ded0", 0.1, 0)
    for x, y in [(-3, 0.7), (-2.4, 1.25), (2, 0), (1.55, -0.5), (1, 3.4), (5, 2)]:
        p.oval(x, y, 0.64, 0.34, "#666c57")
        p.oval(x, y - 0.14, 0.51, 0.25, "#aaa68c")


def shrub(p, x, y):
    p.ground(y)
    for i in range(12):
        a = i * 2.4
        u, v = x + 1.7 * math.cos(a), y - 1.1 + math.sin(a)
        p.oval(u, v, 1.55, 1.19, "#426245", 0.4)
        p.oval(u, v - 0.35, 1.36, 0.96, "#638344", 0.6)
        p.oval(u - 0.4, v - 0.68, 0.77, 0.45, "#86a74d", 0.75)


def branch(p, x, y, tilt, length=2.2):
    a, b = math.cos(tilt), math.sin(tilt)
    start, end = (x - length * a, y - length * b), (x + length * a, y + length * b)
    p.line([(x, y), (x + a * 0.5, y - 0.68), (x + 1, y - 0.84)], WOOD, 0.21, 0.4)
    p.line([start, end], "#533a29", 0.48, 0.4)
    p.line([start, end], "#a56636", 0.31, 0.45)
    p.line([start, (x, y)], HONEY, 0.11, 0.49)
    for u, v in (start, end):
        p.oval(u, v, 0.19, 0.19, "#ffda8b", 0.45)


def mayor(p, t):
    # The wrist drives the lifted timber until it leaves the hand.
    work = next((t - a for a in (2, 11, 31) if a <= t < a + 4), -1)
    bend = window(work, 0, 1, 1.35, 2.2)
    swing = window(work, 1.4, 2.6, 2.75, 3.9)
    despair = window(t, 18.7, 19.6, 22.1, 23.1) + window(t, 27, 27.5, 30, 30.8)
    wipe = window(t, 15, 15.5, 16, 16.5)
    x = -4.6 + 1.05 * bend
    wrist = mix((1.1, -2.65), (1.9, -2.3), bend)
    wrist = mix(wrist, (-1.6, -5.5), swing)
    wrist = mix(wrist, (0.75, -5.83), despair + wipe)
    other = mix((-0.92, -2.8), (-0.63, -5.88), despair)
    lean = 0.7 * bend - 0.52 * swing + 0.09 * math.sin(t * math.pi)
    at = person(
        p,
        x,
        1,
        3,
        lean=lean,
        hands=(other, wrist),
        step=0.32 * bend,
        seated=bend,
        gaze=0.12 - 0.24 * despair,
    )
    p.poly([at(-0.49, -4.5), at(0.6, -4.49), at(0.32, -3.2)], LINEN, 1.2)
    p.line([at(0.12, -4.4), at(0.23, -3.29)], "#923735", 0.22, 1.25)
    for side in (-1, 1):
        foot = side * (0.42 + 0.176 * bend) + 0.65 * bend
        p.line([at(foot, -0.95), at(foot, -0.23)], STEEL, 0.6, 0.2)
        p.oval(*at(foot + 0.14, -0.16), 0.5, 0.21, STEEL, 0.1)
    return at(*wrist)


def reporter(p, t, reach):
    photo = sum(window(t, s - 0.6, s, s + 0.32, s + 0.95) for s in (1, 9.5, 19.5))
    hand = mix((0.82, -2.48), (2.24, -2.82), reach)
    camera = mix((-0.22, -3.08), (0.9, -5.17), photo)
    at = person(
        p,
        5.65 - 1.99 * reach,
        1.25,
        1,
        facing=-1,
        seated=reach,
        lean=-0.65 * reach,
        hands=(camera, hand),
        hat=True,
        gaze=0.12,
    )
    p.line([at(-0.55, -4.38), at(*camera), at(0.34, -4.35)], INK, 0.13, 1)
    p.poly(
        [at(-0.7, -4.04), at(-0.08, -4.04), at(-0.08, -3.52), at(-0.7, -3.52)],
        LINEN,
        1.1,
    )
    p.line([at(-0.65, -3.95), at(-0.12, -3.95)], "#bf3444", 0.15, 1.12)
    x, y = at(*camera)
    p.line([(x - 0.65, y), (x + 0.57, y)], "#222933", 0.92, 1.3)
    p.oval(x - 0.28, y, 0.43, 0.43, "#a9bfbb", 1.4)
    p.oval(x - 0.28, y, 0.29, 0.29, STEEL, 1.41)
    if any(abs(t - s) < 0.1 for s in (1, 9.5, 19.5)):
        p.ground()
        for i in range(4):
            a = i * math.pi / 4
            dx, dy = 1.28 * math.cos(a), 1.28 * math.sin(a)
            p.line([(x - 1 - dx, y - dy), (x - 1 + dx, y + dy)], "#fff9ce", 0.22, 1.5)
    return at(*hand)


def builder(p, x, y, facing, stride, paw, slap):
    """The upright beaver in a hard hat, anchored at its boots."""
    p.ground(y)
    g = p.moved(x, y)
    if facing < 0:
        g = g.mirrored(0)
    g.line([(-0.5, -0.62), (-2.4, -0.42 - slap)], "#4d3832", 0.62, 0.22)
    for i in range(3):
        g.line(
            [(-1.6 - i * 0.26, -0.66 - slap), (-1.8 - i * 0.26, -0.31 - slap)],
            WOOD,
            0.12,
            0.23,
        )
    for side in (-1, 1):
        g.oval(side * (0.38 + stride * 0.26), -0.17, 0.45, 0.21, INK)
    g.oval(-0.1, -1.32, 0.97, 1.28, "#75472f", 0.45)
    g.oval(0.27, -1.29, 0.53, 0.88, "#b97340", 0.5)
    g.oval(0.14, -2.51, 0.99, 0.87, "#814928", 0.8)
    g.oval(0.84, -2.29, 0.52, 0.34, "#d69864", 0.77)
    g.oval(1.23, -2.44, 0.22, 0.19, INK, 0.8)
    for i in (0.86, 1.09):
        g.line([(i, -2.2), (i, -1.86)], "#fff5db", 0.16, 0.7)
    g.oval(0.59, -2.73, 0.17, 0.17, "#201d20", 0.9)
    g.oval(0.64, -2.79, 0.06, 0.06, LINEN, 0.92)
    g.oval(0, -3.22, 0.97, 0.65, "#fbb318", 1)
    g.line([(-0.97, -3.16), (1.3, -3.1)], "#ffdb37", 0.23, 1.08)
    g.line([(-0.22, -3.82), (0.31, -3.81)], LINEN, 0.15, 1.12)
    if paw is not None:
        g.line([(-0.4, -1.76), paw], PAW, 0.44, 0.55)


def wheelbarrow(p, t):
    travel = window(t, 15, 18.5, 31, 34.8)
    x = 10.1 - 10.35 * travel
    y = -3.15
    tip = window(t, 18.5, 19.6, 20, 21)
    walk = math.sin(travel * math.pi * 8)
    leave = window(t, 21, 23.8, 29, 31)
    bx, by = mix((x + 3.4, y), (-0.74, -0.15), leave)
    if 15 < t < 34.8:
        # Pivot around the axle. The beaver follows the handles up.
        p.ground(y)
        angle = -tip * 0.76

        def cart(u, v):
            return x + u * math.cos(angle) - v * math.sin(
                angle
            ), y - 0.51 + u * math.sin(angle) + v * math.cos(angle)

        p.oval(x, y - 0.51, 0.57, 0.57, STEEL, 0.2)
        p.oval(x, y - 0.51, 0.28, 0.28, LINEN, 0.22)
        p.line([cart(0, 0), cart(0.92, -0.68), cart(2.83, -0.81)], STEEL, 0.22, 0.4)
        p.poly(
            [cart(-0.9, -1.64), cart(2, -1.64), cart(1.42, -0.49), cart(0, -0.49)],
            "#e5991e",
            0.52,
        )
        p.line([cart(-0.95, -1.65), cart(2.08, -1.65)], "#ffda36", 0.32, 0.6)
        handle = cart(2.83, -0.81)
        paw = mix((bx - handle[0], handle[1] - by), (0.89, -1.67), leave)
        builder(
            p,
            bx,
            by,
            1 if leave > 0.78 else -1,
            walk + math.sin(leave * 16),
            None if 24 <= t <= 27.5 else paw,
            window(t, 27.8, 28.5, 28.6, 29),
        )
    return x, y


def timber(p, take, wrist, index, source=None, progress=1, tossed=False):
    """From mouth or cart to the dam, then over the bank with the Schultes."""
    angle = -0.46 + index * 0.19
    log = (-0.83, -0.44 - index * 0.19, angle)
    if source:
        log = mix(source, log, progress)
        if tossed:
            log = (log[0], log[1] - math.sin(math.pi * progress), log[2])
    if take >= 1:
        log = mix(log, (*wrist, angle), ease(take, 1, 1.42))
    if take > 2.6:
        flight = ease(take, 2.6, 3.88)
        log = mix((-6.68, -4.5, angle), (-10, 0, angle - 2.6), flight)
        log = (log[0], log[1] - 2.0 * math.sin(math.pi * flight), log[2])
    branch(p, *log, 1.65 if tossed and index else 2.05)


def interview(p, phase):
    t = phase * PERIOD
    brook(p, t)
    # First repair. Surface upstream, bring two sticks, duck out again.
    swim = ease(t, 5.2, 8.5)
    if 5 < t < 10:
        p.ground()
        beaver(
            p,
            -5.6 + 4.65 * swim,
            -4.15 + 2.92 * swim,
            1,
            0.86,
            6 * t,
            depth=2 * (1 - window(t, 5, 5.7, 9, 10)),
        )
    spray(p, -5.6, -4.1, t - 5)
    spray(p, -2, -1.2, t - 9)
    if 5.3 <= t < 9:
        p.ground()
        for i in range(2):
            muzzle = (-5.6 + 4.65 * swim, -4.15 + swim * 2.92, 0.14 + i * 0.19)
            timber(p, -1, None, i, muzzle, ease(t, 8.5, 9))
    x, y = wheelbarrow(p, t)
    p.ground()
    spray(p, -3.1, -0.57, t - 28.9, 0.72)
    wrist = mayor(p, t)
    offered = window(t, 22, 24.5, 26.6, 27.5) + window(t, 30, 31.5, 32, 33.5)
    grip = reporter(p, t, offered)
    p.ground(1.6)
    for i in range(6):
        branch(
            p, -0.65 + 0.3 * math.sin(i), 1.34 - i * 0.31, -0.39 + 0.13 * (i % 3), 2.5
        )
    # The bottom stick of the last delivery stays until the next lap.
    if t < 6:
        timber(p, t - 2, wrist, 0)
    if 9 <= t < 15:
        for i in range(2):
            timber(p, t - 11, wrist, i)
    if t > 15:
        for i in range(5):
            if t >= 35 and i:
                continue
            spill = ease(t, 18.7 + 0.11 * i, 19.8 + 0.11 * i)
            load = (x + 0.38, y - 2.33 - i * 0.17, -0.16 + 0.19 * i)
            timber(p, t - 31 if i else -1, wrist, i, load, spill, tossed=True)
    # The reporter retrieves the very same microphone after the silent beat.
    p.ground(1.6)
    grab = window(t, 25.4, 26.6, 31.5, 32)
    base = mix(grip, (-0.75, 0.64), grab)
    head = mix(
        (grip[0] - 0.45 - 0.12 * offered, grip[1] - 1.43 - 0.46 * offered),
        (0.62, -0.65),
        grab,
    )
    # Reach across the sticks, grip the shaft and let go only once planted.
    if 24 <= t <= 27.5:
        hold = window(t, 24, 25.25, 26.7, 27.5)
        paw = mix((0.15, -1.82), mix(base, head, 0.63), hold)
        p.line([(-1.14, -1.91), paw], PAW, 0.44, 0.55)
        p.oval(*paw, 0.34, 0.34, PAW, 0.59)
    p.line([base, head], "#192934", 0.32, 0.61)
    p.oval(*head, 0.52, 0.54, RED, 0.88)
    p.oval(head[0] - 0.13, head[1] - 0.18, 0.23, 0.14, "#ff8590", 0.94)
    shrub(p, -10.14, 1.59)
    shrub(p, -10.54, -0.75)
    shrub(p, 10.3, -4.7)
    shrub(p, 13.95, -4.6)
    shrub(p, 10.4, -2.35)
    shrub(p, 13.95, -2.1)


SCENES = [
    (
        "der-biber-sitzt-am-laengeren-hebel",
        "Der Biber sitzt am längeren Hebel",
        "Am Bahndamm bei Hahnensteig",
        (-1688, 869),
        PERIOD,
        interview,
    )
]
