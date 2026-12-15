"""The station's beer garden next to the reunion of `endlich-da`.

OpenStreetMap maps the paved yard east of the station building as a beer
garden. Furniture and guests are fictional and follow the story's clock: the
child is up in the air from pose 14 to 34 of 48 (`town_scenes.homecoming`).
Offsets are native pixels about the anchor of `town_scenes.STATION`.
Furniture is laid out in metres along the garden's front edge.
"""

import math

from cafe_dressing import menu_board, tub, window
from kickabout_dressing import sitting_dog
from market_dressing import parasol, pretzel
from neighbourhood_art import CORAL, GOLD, LEAF, LINEN, MINT, PINK, WOOD, person
from scene_dressing import Dressing, Part, metres

# Ground anchors of the companion cells.
CELLS = {
    "stammtisch": (26.0, -12.5),
    "familie": (47.0, -21.0),
    "bedienung": (13.0, -13.0),
    "lichter": (30.0, -29.0),
}
UP, HELD, DOWN, OVER = 7 / 48, 14 / 48, 33 / 48, 40 / 48
BOARD, BOARD_EDGE, STEEL = "#d08b45", "#a5672d", "#6d7271"
BEER, FOAM, GLASS = "#e9a52f", "#fffaf0", "#f6cf74"
BULB = "#ffe7a0"
HEDGE, HEDGE_DARK = "#6f9a55", "#527b43"
TABLE, BENCH = 0.77, 0.45  # metres, a folding beer table and its benches


def spot(u, v, h=0.0):
    """Pixels of a point u metres along the garden's front, v behind it, h up."""
    return 3.54 * u - 1.43 * v, -0.87 * u - 2.17 * v - 2.99 * h


def cheer(t):
    """How far the guests join in while the child is up."""
    return window(t, UP, HELD, DOWN, OVER)


def board(p, v, width, height, half=1.1):
    """One folding board of 2.2 m on two trestles."""
    near, far = v - width / 2, v + width / 2
    for u in (-half + 0.3, half - 0.3):
        for edge in (far, near):
            p.ground(spot(u, edge)[1])
            p.line([spot(u, edge), spot(u, edge, height)], STEEL, 0.17, 0.2)
    p.ground(spot(0, v)[1], rise=2.99 * height)
    top = [spot(-half, near, height), spot(half, near, height)]
    p.poly([*top, spot(half, far, height), spot(-half, far, height)], BOARD, height)
    p.line(top, BOARD_EDGE, 0.2, height + 0.01)
    p.line([spot(-half, v, height), spot(half, v, height)], "#e0a362", 0.1, height + 0.01)


def mug(p, x, y, z=1.1):
    """A half-litre mug with its head of foam, standing on (x, y)."""
    p.line([(x + 0.32, y - 0.2), (x + 0.5, y - 0.42), (x + 0.32, y - 0.62)], GLASS, 0.1, z)
    p.poly([(x - 0.3, y - 0.75), (x + 0.3, y - 0.75), (x + 0.27, y), (x - 0.27, y)], BEER, z)
    p.line([(x - 0.13, y - 0.6), (x - 0.12, y - 0.12)], GLASS, 0.1, z + 0.01)
    p.oval(x, y - 0.82, 0.36, 0.2, FOAM, z + 0.02)


def guest(p, u, v, shade, hands, **pose):
    """A seated guest on the bench row v."""
    x, y = spot(u, v)
    return person(p, x, y, shade, seated=True, hands=hands, **pose)


def regulars(p, t):
    """Four regulars lift their mugs to a reunion that is none of theirs."""
    up = cheer(t)
    clink = up * math.sin(math.tau * 4 * t)
    board(p, 0.72, 0.27, BENCH)
    raised = []
    for i, (u, shade) in enumerate(((-0.72, 2), (0.02, 5), (0.76, 1))):
        late = cheer(t - 0.02 * i)
        hand = (1.35 - 0.25 * late, -2.95 - 2.95 * late + 0.14 * clink * (-1) ** i)
        pose = guest(
            p,
            u,
            0.72,
            shade,
            ((-0.5, -2.7), hand),
            facing=-1,
            lean=0.1 * late,
            gaze=-0.12 * late,
        )
        raised.append((pose(*hand), late))
    board(p, 0, 0.5, TABLE)
    x, y = spot(0.42, -0.08, TABLE)
    p.oval(x, y, 0.75, 0.33, LINEN, 0.9)
    pretzel(p, x, y - 0.2, 1.0)
    mug(p, *spot(-0.1, -0.12, TABLE))
    for (x, y), late in raised:
        mug(p, x - 0.12, y + 0.35, 1.2 + late)
    board(p, -0.72, 0.27, BENCH)
    # The fourth has his back to it all and only turns round at the cheer.
    looks = UP + 0.06 < t < DOWN + 0.08
    guest(
        p,
        0.35,
        -0.72,
        3,
        ((-0.9, -2.8), (1.2, -3.0)),
        facing=-1 if looks else 1,
        lean=0.12 * up,
        gaze=-0.1 * up,
    )
    wag = math.sin(math.tau * (6 + 6 * (up > 0.5)) * t)
    sitting_dog(p, -8.3, 3.4, -1, wag, lift=0.9 * up * abs(math.sin(math.tau * 3 * t)))


def family(p, t):
    """Grandmother claps, the boy wants a balloon like that one as well."""
    up = cheer(t)
    board(p, 0.72, 0.27, BENCH)
    clap = 0.55 * up * (0.5 + 0.5 * math.sin(math.tau * 12 * t))
    guest(
        p,
        -0.45,
        0.72,
        4,
        ((0.35 + 0.5 * up - clap / 2, -2.9 - 0.9 * up), (1.25 + clap / 2, -2.9 - 0.9 * up)),
        facing=-1,
        gaze=-0.08 * up,
    )
    board(p, 0, 0.5, TABLE)
    for u, tone in ((-0.5, CORAL), (0.1, GOLD)):
        x, y = spot(u, -0.05, TABLE)
        p.poly([(x - 0.22, y - 0.65), (x + 0.22, y - 0.65), (x + 0.16, y), (x - 0.16, y)], tone, 1)
        p.line([(x + 0.05, y - 0.5), (x + 0.28, y - 1.15)], LINEN, 0.09, 1.1)
    parasol(p, *spot(0.25, 0), 10.2, (CORAL, LINEN))
    board(p, -0.72, 0.27, BENCH)
    # He hops and points at the heart above the other child.
    hop = 1.15 * up * abs(math.sin(math.tau * 4 * t))
    tug = math.sin(math.tau * 2 * t)
    person(
        p,
        -8.6,
        2.6 - hop,
        0,
        size=0.66,
        facing=-1,
        airborne=hop,
        step=0.25 * up,
        gaze=-0.12 * up,
        hands=((-0.9, -2.4 - 0.5 * up), (1.35 + 0.6 * up, -2.6 - 2.6 * up + 0.2 * tug * up)),
    )


def waitress(p, t):
    """She stops with four full mugs and looks back over her shoulder."""
    up = cheer(t)
    tray = (1.35, -3.75 + 0.2 * up * math.sin(math.tau * 2 * t))
    pose = person(
        p,
        0,
        0,
        3,
        size=0.97,
        turn=-1 if UP + 0.04 < t < DOWN + 0.05 else 1,
        lean=0.06,
        hands=((-0.9 - 0.5 * up, -2.7 - 2.7 * up), tray),
    )
    p.poly([pose(-0.5, -3.5), pose(0.62, -3.45), pose(0.8, -1.3), pose(-0.7, -1.3)], LINEN, 0.6)
    x, y = pose(*tray)
    p.oval(x + 0.35, y - 0.15, 1.35, 0.42, "#8d9696", 1.1)
    p.oval(x + 0.35, y - 0.22, 1.2, 0.34, "#b3bab7", 1.12)
    for dx, dy in ((-0.35, -0.35), (0.75, -0.38), (0.0, -0.1), (0.95, -0.08)):
        mug(p, x + dx, y + dy, 1.2)


def lights(p, _t):
    """A free table under a string of lights, 3 m up between three posts."""
    posts = [spot(u, 1.3) for u in (-3.6, 0.2, 4.0)]
    for x, y in posts:
        p.ground(y)
        p.line([(x, y), (x, y - 9.2)], WOOD, 0.34, 1.5)
        p.oval(x, y, 0.5, 0.22, STEEL, 0.05)
    for (x0, y0), (x1, y1) in zip(posts, posts[1:], strict=False):
        wire = [
            (
                x0 + (x1 - x0) * s / 10,
                y0 - 9 + (y1 - y0) * s / 10 + 1.5 * math.sin(math.pi * s / 10),
            )
            for s in range(11)
        ]
        p.ground((y0 + y1) / 2)
        p.line(wire, "#4c5350", 0.11, 2.4)
        for i, (x, y) in enumerate(wire[1:-1]):
            p.oval(x, y + 0.36, 0.25, 0.3, (BULB, CORAL, BULB, MINT)[i % 4], 2.4)
    board(p, 0.72, 0.27, BENCH)
    board(p, 0, 0.5, TABLE)
    board(p, -0.72, 0.27, BENCH)


def planter(p, x, y, half=0.75):
    """A wooden trough with a clipped hedge, 1.5 m long and 0.95 m tall."""
    p.ground(y)

    def at(u, v, h):
        a, b = spot(u, v, h)
        return x + a, y + b

    for low, high, front, side, top in (
        (0.0, 0.45, "#96683f", "#7c5433", "#ad7c4e"),
        (0.45, 0.95, HEDGE, HEDGE_DARK, "#8db56b"),
    ):
        p.poly([at(-half, 0, low), at(half, 0, low), at(half, 0, high), at(-half, 0, high)], front, high)
        p.poly([at(half, 0, low), at(half, 0.4, low), at(half, 0.4, high), at(half, 0, high)], side, high)
        p.poly([at(-half, 0, high), at(half, 0, high), at(half, 0.4, high), at(-half, 0.4, high)], top, high)
    for i in range(5):
        u = -half + 0.2 + 0.28 * i
        p.oval(*at(u, 0, 0.62 + 0.12 * (i % 2)), 0.16, 0.14, "#8db56b", 1)


def yard(p):
    """The garden's front: troughs with gaps to walk through, and its board."""
    # The mapped front edge runs from the footpath to the corner at 13 m.
    for u in (2.9, 5.0, 8.6, 10.7):
        planter(p, 5.4 + 3.54 * u, -0.3 - 0.87 * u)
    menu_board(p, 11.6, -2.6)
    tub(p, 30.3, -7.0, (PINK, CORAL, GOLD))
    tub(p, 47.5, -12.0, (GOLD, LINEN, CORAL))
    p.ground()
    for x, y, tone in ((34.0, -12.4, LINEN), (21.0, -19.5, LEAF), (36.5, -20.5, LEAF)):
        p.poly([(x, y), (x + 0.5, y - 0.15), (x + 0.65, y + 0.12), (x + 0.12, y + 0.25)], tone, 0.02)


ACTS = {"stammtisch": regulars, "familie": family, "bedienung": waitress}
DRESSING = {
    "endlich-da": Dressing(
        area=(9, -22, 43, 21),
        ground=yard,
        parts=(
            *(Part(name, metres(*CELLS[name]), act) for name, act in ACTS.items()),
            Part("lichter", metres(*CELLS["lichter"]), lights, frames=1),
        ),
    )
}
