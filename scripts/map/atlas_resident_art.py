"""Bake shared household and wildlife poses for every atlas cell."""

import json
import math

from countryside_art import butterfly, countryside_art
from lossless_webp import save_lossless_webp
from neighbourhood_art import (
    AX,
    AY,
    BLUE,
    CORAL,
    GOLD,
    HONEY,
    INK,
    LEAF,
    LINEN,
    MINT,
    SKINS,
    WOOD,
    Paint,
    artwork,
    person,
    table,
)
from PIL import Image
from public_venue_art import public_venue_art
from resident_reactions import KINDS, PERIODS, REACTION_FRAMES, Cue, noticing
from sources import ROOT
from world_events import actor_key, residents

ART = ROOT / "public/map/atlas-residents/art"
BASE_FRAMES = 8
DETAIL_FRAMES = 16
# Every surveyed garden clears this whole native-pixel rectangle at ground height.
LEFT, TOP, RIGHT, BOTTOM = -5, -8, 7, 4
HIGH = 12
STYLE_COUNT = 20


def bloom(p, x, y, colour):
    for i in range(5):
        a = i * math.tau / 5
        p.oval(x + 0.19 * math.cos(a), y + 0.17 * math.sin(a), 0.14, 0.13, colour)
    p.oval(x, y, 0.105, 0.105, GOLD)


def neighbours(p, phase, cue=None):
    # The gardener waves first. Her visitor returns the greeting two poses later.
    # Rest both hands between exchanges instead of waving continuously.
    for x, y, shade, facing, lag in ((-1.95, -0.3, 0, 1, 0), (3.3, 0.62, 3, -1, 2)):
        t = (phase - lag / BASE_FRAMES) % 1
        raised = math.sin(math.pi * min(1, t * 1.6)) ** 2
        hx = 1.04 + raised * (0.67 + 0.38 * math.sin(2 * math.tau * t))
        hy = -2.72 - 2.92 * raised
        # Both turn to a passer-by, the visitor a moment after the gardener.
        # Her basket hand stays down.
        at = person(
            p,
            x,
            y,
            shade,
            facing=facing,
            hat=not lag,
            **noticing(
                cue.after(0.08) if cue and lag else cue,
                ((-0.93, -2.55), (hx, hy)),
                facing=facing,
                free=(1,) if lag else (0, 1),
                lean=0.16 * raised,
            ),
        )
        if lag:
            # Small willow market basket suspended from the visitor's far hand.
            bx, by = at(-0.93, -2.55)
            p.line(
                [
                    (bx - 0.8, by + 0.98),
                    (bx - 0.44, by + 0.12),
                    (bx, by),
                    (bx + 0.48, by + 0.15),
                    (bx + 0.8, by + 0.98),
                ],
                WOOD,
                0.15,
            )
            p.oval(bx, by + 1, 1.1, 0.28, WOOD)
            for dx, tone in ((-0.44, LEAF), (0.03, GOLD), (0.46, CORAL)):
                p.oval(bx + dx, by + 0.95, 0.29, 0.26, tone)
            p.poly(
                [
                    (bx - 1.1, by + 1),
                    (bx, by + 1.21),
                    (bx + 1.1, by + 1),
                    (bx + 0.76, by + 1.84),
                    (bx - 0.73, by + 1.8),
                ],
                HONEY,
            )
            p.line(
                [(bx - 0.93, by + 1.35), (bx, by + 1.5), (bx + 0.95, by + 1.36)],
                WOOD,
                0.12,
            )

    # A self-contained, planked raised bed. Long side runs into the picture.
    p.ground(1.7)
    p.poly([(-2.1, 0.31), (1.66, -0.65), (3.1, -0.05), (-0.75, 0.98)], WOOD)
    p.poly([(-2.1, 0.31), (-0.75, 0.98), (-0.75, 2.7), (-2.1, 1.96)], "#975637")
    p.poly([(-0.75, 0.98), (3.1, -0.05), (3.1, 1.62), (-0.75, 2.7)], "#bd794a")
    for d in (0, 0.55, 1.1):
        p.line(
            [(-2.1, 0.31 + d), (-0.75, 0.98 + d), (3.1, -0.05 + d)],
            HONEY if not d else WOOD,
            0.14 if not d else 0.08,
        )
    for x, y in ((-0.63, 1), (2.91, 0.1)):
        p.line([(x, y), (x, y + 1.53)], HONEY, 0.2)
    for i, colour in enumerate((GOLD, CORAL, LINEN, "#bd6494", GOLD, CORAL)):
        x = -1.32 + 0.69 * i
        y = 0.42 - 0.14 * i
        top = y - 0.94 - 0.53 * (i % 2)
        p.line([(x, y), (x + 0.15, top)], LEAF, 0.12)
        p.oval(x, y - 0.16, 0.53, 0.27, LEAF)
        p.oval(x - 0.16, y - 0.45, 0.29, 0.15, MINT)
        bloom(p, x + 0.15, top, colour)


def garden_chair(p):
    p.ground(0.34)
    for x, y in ((-1.34, 0.28), (0.68, 0.04), (-0.53, 0.8), (1.42, 0.58)):
        p.line([(x, y), (x, y - 1.45)], WOOD, 0.23)
    for x in (-1.34, 0.68):
        p.line([(x, -1.2), (x - 0.21, -3.22)], WOOD, 0.24)
    for y in (-2.94, -2.36):
        p.line([(-1.63, y), (0.5, y - 0.23)], HONEY, 0.44)
    p.poly([(-1.59, -1.3), (0.78, -1.64), (1.6, -1.1), (-0.62, -0.75)], HONEY)


def knitting(p, wave, lift, cue=None):
    garden_chair(p)
    hands = (
        (0.05 + 0.2 * wave, -3.48 - 0.28 * lift),
        (1.38 - 0.17 * wave, -3.64 + 0.18 * lift),
    )
    at = person(p, 0, 0.28, 4, seated=True, **noticing(cue, hands, gaze=0.13))
    # The needles rest where both hands held them while one hand greets.
    (x, y), (u, v) = (at(*hand) for hand in hands)
    p.ground(0.65)
    p.oval(2.48, 0.47, 0.62, 0.5, CORAL)
    for i in (-0.21, 0.18):
        p.line([(2.12 + i, 0.16), (2.4 + i, 0.49), (2.75 + i, 0.74)], "#ab4640", 0.13)
    p.line([(2.14, 0.56), (1.84, 0.42), (u, v)], CORAL, 0.1)
    p.line([(0.86, y + 0.13), (1.29, -1.36), (1.08, -0.54), (1.46, 0.11)], CORAL, 0.72)
    for sx, sy in ((1.24, -1.32), (1.1, -0.71), (1.36, -0.07)):
        p.line([(sx - 0.31, sy + 0.1), (sx + 0.28, sy - 0.1)], GOLD, 0.16)
    p.line([(x - 0.33, y + 0.28), (x, y), (1.12, -2.63 + wave * 0.16)], "#c4d2d6", 0.13)
    p.line([(u + 0.33, v + 0.24), (u, v), (0.42, -2.62 - wave * 0.16)], "#667578", 0.13)


def tea(p, lift, cue=None):
    p.ground(1.98)
    hand = (1.6, -3.08 - 0.67 * lift)
    at = person(
        p,
        -1.13,
        0.37,
        1,
        **noticing(cue, ((-1, -2.7), hand), free=(0,), gaze=0.13, lean=0.29 * lift),
    )
    table(p, 2.3, 1.8, "#c77e74")
    for x, y in ((1.06, -0.32), (3.8, -0.42)):
        p.oval(x, y + 0.1, 0.6, 0.21, LINEN)
        p.oval(x + 0.18, y, 0.21, 0.19, HONEY)
    cx, cy = 2.66, -0.49
    p.oval(cx, cy + 0.51, 0.62, 0.22, LINEN)
    p.oval(cx + 0.39, cy + 0.23, 0.23, 0.19, LINEN)
    p.oval(cx + 0.39, cy + 0.23, 0.11, 0.08, "#c77e74")
    p.oval(cx, cy + 0.22, 0.39, 0.36, "#91aaa8")
    p.oval(cx, cy, 0.4, 0.14, LINEN)
    p.oval(cx, cy, 0.3, 0.08, WOOD)
    # Rotate pot, spout and lid around the same grip. The stream always
    # starts at the moving lip and ends inside the stationary cup.
    hx, hy = at(*hand)
    angle = 0.82 * lift
    c, s = math.cos(angle), math.sin(angle)

    def rotate(x, y):
        return hx + c * x - s * y, hy + s * x + c * y

    tip = rotate(1.95, -0.51)
    if lift > 0.45:
        p.line([tip, (cx, -1.67), (cx, cy)], "#ad723c", 0.135)
    p.line(
        [rotate(0.63, -0.33), (hx, hy), rotate(0.06, 0.32), rotate(0.65, 0.37)],
        BLUE,
        0.21,
    )
    p.line([rotate(1.22, 0.17), rotate(1.72, -0.14), tip], BLUE, 0.28)
    p.oval(*rotate(0.95, 0), 0.7, 0.61, BLUE)
    p.line([rotate(0.56, -0.53), rotate(1.3, -0.53)], LINEN, 0.15)
    p.oval(*rotate(0.95, -0.68), 0.14, 0.13, BLUE)
    p.oval(hx, hy, 0.18, 0.17, SKINS[1][0])


def laundry(p, wave, lift, cue=None):
    # Two towels hang from the line. The third stays pinned on the left
    # as the resident straightens its loose corner in the breeze.
    def line_y(x):
        return -5.48 + 0.1 * x - 0.034 * x * x

    # The right post leaves room for its shadow inside the surveyed garden.
    for x in (-3.82, 3.87):
        p.ground(line_y(x) + 5.9)
        p.line([(x, line_y(x) + 5.9), (x, line_y(x) - 0.25)], WOOD, 0.26)
    p.line([(x, line_y(x)) for x in (-3.82, -2, -1, 0, 1, 2, 3, 3.87)], INK, 0.12)
    hand = (1.57 - 0.42 * lift, -5.34 - 0.73 * lift)
    at = person(
        p,
        2.27,
        0.65,
        5,
        facing=-1,
        # The right post already stands at the edge of the surveyed garden.
        **noticing(
            cue, ((-0.7, -2.48), hand), facing=-1, free=(0,), gaze=-0.09, reach=0.6
        ),
    )
    hx, hy = at(*hand)
    for x, y, tone in (
        (-3.46, line_y(-3.46), LINEN),
        (-1.75, line_y(-1.75), BLUE),
        (-0.22, line_y(-0.22), CORAL),
    ):
        edge = 0.33 * wave
        end, right = (hx, hy) if tone == CORAL else (x + 1.34, line_y(x + 1.34))
        p.poly(
            [
                (x, y),
                (end, right),
                (end + edge, right + 1.93),
                (x + edge, y + 2.01),
            ],
            tone,
        )
        p.line(
            [(x + edge, y + 1.6), (end + edge, right + 1.51)],
            CORAL if tone == LINEN else LINEN,
            0.18,
        )
        for dx, dy in ((0.12, y), (1.18, right)):
            if tone != CORAL or dx < 1:
                p.line([(x + dx, dy - 0.13), (x + dx - 0.07, dy + 0.25)], HONEY, 0.17)
    p.oval(hx, hy, 0.2, 0.2, SKINS[5][0])


def feeder(p, lift, cue=None):
    p.ground(0.55)
    p.line([(2.36, 0.55), (2.36, -3.39)], WOOD, 0.32)
    for x in (1.67, 3.04):
        p.line([(x, -3.29), (x, -4.46)], WOOD, 0.16)
    p.poly([(1.12, -4.25), (1.92, -5.22), (3.65, -4.58), (2.9, -4.05)], LEAF)
    p.poly([(1.12, -4.25), (1.92, -5.22), (2.78, -4.27)], HONEY)
    p.line([(1.35, -3.2), (3.49, -3.31)], HONEY, 0.32)
    hand = (1.34 + 0.71 * lift, -3.6 - 0.46 * lift)
    at = person(
        p,
        -0.94,
        0.52,
        2,
        hat=True,
        **noticing(cue, ((-0.65, -2.5), hand), free=(0,), lean=0.52 * lift, gaze=0.1),
    )
    hx, hy = at(*hand)
    p.line([(hx, hy), (hx + 0.54, hy - 0.11)], WOOD, 0.15)
    p.oval(hx + 0.62, hy - 0.08, 0.31, 0.15, GOLD)
    for i in range(4):
        p.oval(1.74 + 0.32 * i, -3.46 - 0.04 * (i % 2), 0.09, 0.07, GOLD)
    # Keep the contact shadow on the lawn through the robin's hop.
    x = 4.11 - 0.89 * lift
    y = 0.43 - 0.75 * 4 * lift * (1 - lift)
    # The 14 cm bird hops independently of the shadow at its take-off point.
    p.scaled(0.36, x, 0.88).ground(0.88)
    p = p.scaled(0.36, x, y + 0.46)
    for dx in (-0.14, 0.14):
        p.line([(x + dx, y + 0.15), (x + dx, y + 0.46)], INK, 0.08)
    p.oval(x, y, 0.46, 0.31, WOOD)
    p.oval(x - 0.18, y + 0.03, 0.27, 0.21, CORAL)
    p.oval(x - 0.22, y - 0.22, 0.24, 0.24, WOOD)
    p.oval(x - 0.31, y - 0.26, 0.065, 0.065, INK)
    p.poly([(x - 0.42, y - 0.27), (x - 0.7, y - 0.21), (x - 0.42, y - 0.12)], GOLD)
    p.line([(x + 0.24, y - 0.05), (x + 0.75, y - 0.29)], INK, 0.16)


def photograph(p, wave, lift, cue=None):
    # The camera rises to the eye as the butterfly settles on a flower.
    focus = min(1, 1.4 * lift)
    x = -0.08 - 0.21 * focus
    y = -3.27 - 1.6 * focus
    # It hangs from its strap and one hand while the other greets.
    person(
        p,
        -0.87,
        0.42,
        3,
        **noticing(cue, ((x + 0.63, y - 0.18), (x + 1.48, y - 0.21)), free=(1,)),
    )
    p.line([(-1.3, -4.04), (-0.74, -2.62), (x, y)], INK, 0.1)
    p.poly(
        [
            (x - 0.39, y - 0.32),
            (x + 0.56, y - 0.38),
            (x + 0.57, y + 0.39),
            (x - 0.4, y + 0.42),
        ],
        "#35454c",
    )
    p.line([(x - 0.21, y - 0.37), (x + 0.21, y - 0.39)], INK, 0.16)
    p.oval(x + 0.6, y, 0.27, 0.37, INK)
    p.oval(x + 0.71, y, 0.2, 0.29, "#8cb3c4")
    p.oval(x + 0.75, y - 0.1, 0.07, 0.09, LINEN)
    p.ground(0.32)
    for sx, sy in ((3.62, -2.69), (4.31, -1.34)):
        p.line([(sx, 0.27), (sx - 0.14, sy * 0.52), (sx, sy)], LEAF, 0.13)
        p.oval(sx - 0.31, sy * 0.35, 0.36, 0.17, MINT)
        p.oval(sx + 0.13, sy * 0.54, 0.31, 0.14, LEAF)
        bloom(p, sx, sy, LINEN)
    x, y = 3.62 + 0.92 * wave, -4.72 + 1.60 * lift
    butterfly(p, x, y, (1 + math.cos(3 * wave)) / 2, CORAL, GOLD)


def ukulele(p, wave, cue=None):
    # Feet stay planted. Shoulder strap, fretting hand and strumming hand
    # move with the instrument as the player sways.
    lean = 0.24 * wave
    hands = ((-0.03, -3.04 + 0.39 * wave), (1.54, -4.04))
    # The strumming hand greets. The other keeps the neck.
    notice = noticing(cue, hands, free=(0,), lean=lean, gaze=0.1)
    at = person(p, -0.15, 0.55, 1, **notice)
    x, y = at(*hands[1])
    p.line([at(-0.46, -4.54), at(-0.42, -3.07)], WOOD, 0.15)
    p.oval(x - 1.31, y + 1.32, 0.73, 0.81, "#ac683b")
    p.oval(x - 1.31, y + 1.22, 0.69, 0.74, HONEY)
    p.oval(x - 0.89, y + 0.83, 0.52, 0.56, HONEY)
    p.line([(x - 0.85, y + 0.81), (x + 0.54, y - 0.53)], WOOD, 0.29)
    p.oval(x + 0.58, y - 0.55, 0.24, 0.32, HONEY)
    p.oval(x - 1.06, y + 1.02, 0.25, 0.25, INK)
    p.line([(x - 1.42, y + 1.41), (x + 0.55, y - 0.53)], LINEN, 0.07)
    p.line([(x - 1.59, y + 1.27), (x - 1.24, y + 1.61)], WOOD, 0.16)
    p.oval(x, y, 0.24, 0.21, SKINS[1][0])
    if notice["hands"][0] == hands[0]:  # forearm across the sound box
        p.line([at(-0.74, -3.32), at(*hands[0])], SKINS[1][0], 0.27)
        p.oval(*at(*hands[0]), 0.23, 0.2, SKINS[1][0])


def lap_cat(p, wave, lift, cue=None):
    garden_chair(p)
    hand = (1.34 - 1.08 * lift, -3.77 + 0.55 * lift)
    notice = noticing(cue, (hand, (1.47, -2.8)), gaze=0.12)
    at = person(p, -0.28, 0.32, 0, seated=True, **notice)
    p.oval(0.64, -1.42, 0.91, 0.48, "#767575")
    p.oval(1.26, -1.89, 0.47, 0.46, "#8a8886")
    for x in (0.98, 1.44):
        p.poly([(x - 0.15, -2.17), (x - 0.08, -2.58), (x + 0.19, -2.17)], "#777473")
    p.oval(1.48, -1.82, 0.23, 0.14, LINEN)
    p.oval(1.63, -1.92, 0.08, 0.07, INK)
    p.line([(1.28, -2.05), (1.46, -2.01)], INK, 0.09)
    p.line(
        [
            (-0.12, -1.52),
            (-0.58, -1.45),
            (-0.91, -1.9 + 0.26 * wave),
            (-0.74, -2.31 + 0.32 * wave),
        ],
        "#747372",
        0.26,
    )
    if notice["hands"][0] == hand:  # the stroking arm in front of the cat
        p.line([at(-0.74, -3.33), at(*hand)], SKINS[0][0], 0.29)
        p.oval(*at(*hand), 0.28, 0.18, SKINS[0][0])


def potting(p, lift, cue=None):
    # Firm the soil around the stem. The roots stay in the pot for the
    # entire loop, while pressure from the hand bends the top leaves.
    hands = ((0.94, -2.37), (1.69, -2.79 + 0.64 * lift))
    p.ground(1.98)
    at = person(
        p,
        -1.11,
        0.39,
        4,
        hat=True,
        **noticing(cue, hands, free=(0,), lean=0.52 + 0.34 * lift, gaze=0.13),
    )
    table(p, 2.3, 1.85, HONEY)
    for x, y in ((1.24, -0.34), (3.75, -0.16)):
        p.poly(
            [(x - 0.64, y - 0.84), (x + 0.64, y - 0.84), (x + 0.45, y), (x - 0.45, y)],
            "#ac5237",
        )
        p.oval(x, y - 0.79, 0.68, 0.24, "#dc9470")
        p.oval(x, y - 0.84, 0.52, 0.16, WOOD)
    p.line([(1.24, -1.22), (1.26, -2.04), (1.19 + 0.2 * lift, -2.93)], LEAF, 0.15)
    for x, y, tone in ((0.93, -2.5, MINT), (1.49, -2.81, LEAF), (1.61, -2.29, MINT)):
        p.oval(x + 0.17 * lift, y, 0.39, 0.18, tone)
    p.line([at(0.85, -3.68), at(*hands[1])], SKINS[4][0], 0.29)
    p.oval(*at(*hands[1]), 0.22, 0.19, SKINS[4][0])
    hx, hy = at(*hands[1])
    p.line([(hx, hy), (hx + 0.15, hy + 0.44)], WOOD, 0.18)
    p.oval(hx + 0.21, hy + 0.62, 0.21, 0.32, "#68777a")


def gesture(style, phase, cue=None):
    """One pose of a style's own gesture, or of its reaction to a cue.

    A reaction holds the gesture at its first pose and lets the figure notice
    the event, so the two strips share that pose.
    """
    if style >= 16:
        return public_venue_art(style, phase, HIGH, cue)
    if style >= 12:
        return countryside_art(style, phase, 0, HIGH, cue)
    if style < 3:
        kind = ("lesestunde", "blumenpflege", "hofkehren")[style]
        return artwork(kind, phase, (3, 5, 2)[style], HIGH, cue=cue)
    p = Paint(HIGH)
    a = phase * math.tau
    wave, lift = math.sin(a), (1 - math.cos(a)) / 2
    if style == 3:
        neighbours(p, phase, cue)
    elif style == 4:
        knitting(p, wave, lift, cue)
    elif style == 5:
        tea(p, lift, cue)
    elif style == 6:
        laundry(p, wave, lift, cue)
    elif style == 7:
        feeder(p, lift, cue)
    elif style == 8:
        photograph(p, wave, lift, cue)
    elif style == 9:
        ukulele(p, wave, cue)
    elif style == 10:
        lap_cat(p, wave, lift, cue)
    else:
        potting(p, lift, cue)
    return p


def reaction(style, row, frame):
    """A frame of the reaction strip for a published window code."""
    cue = Cue(KINDS[row // 2], 1 if row % 2 else -1, frame / REACTION_FRAMES)
    return gesture(style, 0, cue)


def published_reactions():
    """Window codes per style in the cue manifest: the rows worth painting."""
    manifest = json.loads((ART.parent / "cues.json").read_text())
    styles = {actor_key(*row[:2]): row[2] for row in residents()}
    rows = {}
    for key, flat in manifest["actors"].items():
        rows.setdefault(styles[key], set()).update(flat[2::3])
    return {style: sorted(codes) for style, codes in sorted(rows.items())}


def detail_sheet(rows):
    """Trim shared transparent margins, keeping the anchor fixed across all poses."""
    boxes = [frame.getbbox() for frames in rows for frame in frames]
    left = min(b[0] for b in boxes) - 1
    top = min(b[1] for b in boxes) - 1
    right = max(b[2] for b in boxes) + 1
    bottom = max(b[3] for b in boxes) + 1
    width, height = right - left, bottom - top
    sheet = Image.new("RGBA", (width * len(rows[0]), height * len(rows)))
    for j, frames in enumerate(rows):
        for i, frame in enumerate(frames):
            sheet.paste(frame.crop((left, top, right, bottom)), (i * width, j * height))
    return sheet, [left, top, width, height]


def posed(paint, label):
    """Lit artwork cut to the rectangle that every surveyed garden keeps clear."""
    crop = tuple(v * HIGH for v in (AX + LEFT, AY + TOP, AX + RIGHT, AY + BOTTOM))
    full = paint.lit()
    bounds = full.getbbox()
    if (
        not bounds
        or bounds[0] < crop[0]
        or bounds[1] < crop[1]
        or bounds[2] > crop[2]
        or bounds[3] > crop[3]
    ):
        raise ValueError(f"{label} leaves its surveyed garden footprint: {bounds}")
    return full.crop(crop)


def save_sheets(rows, name):
    """Write both detail densities of a sheet and return their crops."""
    size = RIGHT - LEFT
    rects = {}
    for density in (6, HIGH):
        n = size * density
        # Exact 2:1 area averaging keeps thin strokes without halo colours.
        scaled = [
            [frame.resize((n, n), Image.Resampling.BOX) for frame in frames]
            for frames in rows
        ]
        sheet, rects[density] = detail_sheet(scaled)
        save_lossless_webp(sheet, ART / f"{name}-{density}.rgba.webp")
    return rects


def main():
    ART.mkdir(parents=True, exist_ok=True)
    size = RIGHT - LEFT
    base = Image.new("RGBA", (size * 2 * BASE_FRAMES, size * 2 * STYLE_COUNT))
    crops = {6: [], HIGH: []}
    for style in range(STYLE_COUNT):
        poses = [
            posed(gesture(style, i / DETAIL_FRAMES), f"Style {style}, frame {i}")
            for i in range(DETAIL_FRAMES)
        ]
        n = size * 2
        for i, frame in enumerate(poses[:: DETAIL_FRAMES // BASE_FRAMES]):
            base.paste(
                frame.resize((n, n), Image.Resampling.LANCZOS), (i * n, style * n)
            )
        for density, rect in save_sheets([poses], style).items():
            crops[density].append(rect)
    save_lossless_webp(base, ART / "base.rgba.webp")
    # One sheet per reacting style: a row for each published kind and side.
    for stale in ART.glob("*r-*.rgba.webp"):
        stale.unlink()
    reactions = {}
    for style, codes in published_reactions().items():
        rows = [
            [
                posed(reaction(style, code, i), f"Style {style}, reaction {code}/{i}")
                for i in range(REACTION_FRAMES)
            ]
            for code in codes
        ]
        reactions[style] = {"codes": codes, **save_sheets(rows, f"{style}r")}
    (ROOT / "src/data/resident-art.json").write_text(
        json.dumps(
            {
                "baseFrames": BASE_FRAMES,
                "detailFrames": DETAIL_FRAMES,
                "reactionFrames": REACTION_FRAMES,
                "periods": PERIODS,
                "crops": crops,
                "reactions": reactions,
            },
            separators=(",", ":"),
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
