"""The paddock at Unterhorgen around the horse that steals the straw hat.

The fence, the pony and the two at the gate are as fictional as the theft.
Everyone follows the story's own clock: see `farm_scenes.hat_thief`.
"""

import math

import farm_scenes
from farm_props import (
    EARTH,
    Repaint,
    bathtub,
    droppings,
    hoofprints,
    pulse,
    rail_fence,
    tube_gate,
    wheelbarrow,
)
from neighbourhood_art import LEAF, MINT, person
from scene_dressing import Dressing, Part, flat, metres

# The paddock follows the mown stripes of the meadow and the farm track
# north of it: its long side bears 20 degrees north of east.
BEARING = math.radians(20)
# West, east, south and north fence in metres along and across that bearing.
# Each run is short enough for one companion cell.
WEST, EAST, SOUTH, NORTH = -6.2, 5.8, -3.9, 7.6
GATE = (2.2, 5.2)  # along the south fence
PONY = (-23.0, -4.0)  # native pixels about the story's anchor
GUESTS = (8.5, 10.5)
# A trodden path in the baked ground (`ground_marks.sites`) leads from the
# gate round the west corner to the farm track.
TO_LANE = ((20.5, 3.5), (17, 13), (6, 19.5), (-20, 21), (-46, 8), (-63, -20), (-82, -56))
TUB, HAY, BARROW = (0.5, 6.5), (4.4, 5.8), (-4.6, 0.4)
FLAXEN, DUN = "#f1e2b6", "#cf9455"
COAT = {
    farm_scenes.SORREL: DUN,
    "#894127": "#a56f3c",
    "#855043": "#d9c48f",
    "#845045": "#d9c48f",
    "#da8351": "#e0aa6c",
    "#b35b34": "#b9803f",
    "#ce7040": "#d9a060",
    "#dc8955": "#e4b47a",
    farm_scenes.HALTER: "#b4483c",
    "#704640": "#6b4a3c",
}


def spot(u, v):
    """Native-pixel offset of a point `u` metres along and `v` across."""
    east = u * math.cos(BEARING) - v * math.sin(BEARING)
    north = u * math.sin(BEARING) + v * math.cos(BEARING)
    return flat(east, north)


def haflinger(fill, z):
    # The far legs share the mane's tone on the story's horse.
    if fill == farm_scenes.MANE:
        return "#8f5f35" if z < 0.6 else FLAXEN
    return COAT.get(fill, fill)


CORNERS = {
    "nw": (WEST, NORTH),
    "ne": (EAST, NORTH),
    "se": (EAST, SOUTH),
    "sw": (WEST, SOUTH),
}
# Each run of the fence and what stands against it.
RUNS = {
    "nord": ("nw", "ne"),
    "ost": ("ne", "se"),
    "sued": ("sw", "se"),
    "west": ("nw", "sw"),
}


def middle(run):
    """Where a run's cell is anchored: halfway along it, in native pixels."""
    (x0, y0), (x1, y1) = (spot(*CORNERS[end]) for end in RUNS[run])
    return (x0 + x1) / 2, (y0 + y1) / 2


def run(name):
    """The painter of one fence run, in native pixels about its middle."""
    cx, cy = middle(name)

    def local(u, v):
        x, y = spot(u, v)
        return x - cx, y - cy

    def paint(p, _phase):
        start, end = (local(*CORNERS[corner]) for corner in RUNS[name])
        if name == "sued":
            hinge, latch = local(GATE[0], SOUTH), local(GATE[1], SOUTH)
            rail_fence(p, start, hinge, bay=7.4)
            rail_fence(p, latch, end, bay=3.0)
            tube_gate(p, hinge, latch)
        else:
            rail_fence(p, start, end, bay=7.4)
        if name == "nord":
            bathtub(p, *local(*TUB))
        if name == "ost":
            # A heap of hay in the east corner.
            hx, hy = local(*HAY)
            p.ground(hy + 0.6)
            p.oval(hx, hy - 0.5, 2.6, 1.15, "#c9a24c", 0.2)
            p.oval(hx - 0.3, hy - 0.95, 1.8, 0.8, "#e6c566", 0.3)
            p.ground()
            for dx, dy in ((-2.2, 0.3), (1.9, 0.5), (0.6, 0.9), (-1, 0.8)):
                p.line(
                    [(hx + dx, hy + dy), (hx + dx + 0.7, hy + dy - 0.3)],
                    "#e6c566",
                    0.14,
                    0.03,
                )

    return paint


def paddock(p):
    p.ground()
    worn, bare = (*EARTH, 90), (*EARTH, 140)

    # Horses pace the fence: a trodden lane inside all four runs.
    def lane(inset):
        return [
            spot(u, v)
            for u, v in (
                (WEST + inset, SOUTH + inset),
                (EAST - inset, SOUTH + inset),
                (EAST - inset, NORTH - inset),
                (WEST + inset, NORTH - inset),
            )
        ]

    p.band(lane(0.35), lane(1.5), worn)
    # Bare earth at the gate, by the water and where the groom works.
    gate = spot(sum(GATE) / 2, SOUTH)
    p.wash(p.ring(gate[0], gate[1], 5.6, 2.5), bare, 0.35)
    tub = spot(*TUB)
    p.wash(p.ring(tub[0], tub[1] + 0.9, 5.0, 1.8), bare, 0.35)
    p.wash(p.ring(-0.5, 0.4, 11.0, 3.0), worn, 0.35)
    # Prints from the gate to the grooming place, on to the water and
    # along the east fence.
    hoofprints(p, [gate, (12, 2.9), (4, 2.6), (-3, 2.2)])
    hoofprints(p, [(-6, -1.5), (-9, -8), (tub[0] - 1, tub[1] + 2.4)])
    hoofprints(p, [spot(EAST - 0.9, 6), spot(EAST - 0.9, 1), spot(EAST - 0.9, -3)])
    for x, y in ((-30, -0.5), (7.5, -11.5), (-9.5, 9.5)):
        droppings(p, x, y)
    # Mucking out waits until the hat is back.
    wheelbarrow(p, *spot(*BARROW))
    for x, y in ((-41, 6.5), (-22, 14.5), (16, 12.5), (29, 2.5), (-8, -27)):
        p.ground(y)
        p.line([(x - 0.4, y - 0.4), (x, y), (x + 0.3, y - 0.7)], LEAF, 0.16, 0.07)
        p.line([(x, y), (x - 0.1, y - 0.75)], MINT, 0.12, 0.1)


def notice(t):
    """How far the pony has raised its head from the grass."""
    return pulse(t, 0.2, 0.3, 0.76, 0.92)


def pony(p, t):
    """Grazes until the hat goes up, then watches and nods at the thief."""
    up = notice(t)
    nod = math.sin(math.tau * 5 * (t - 0.34)) * pulse(t, 0.34, 0.4, 0.6, 0.7)
    nibble = 0.12 * math.sin(math.tau * 6 * t) * (1 - up)
    nose = (
        2.7 - 0.7 * up,
        -0.75 + nibble - (3.75 + 0.45 * nod) * up,
    )
    grass = Repaint(p, haflinger).scaled(0.85, -3.8, 0)
    farm_scenes.horse(grass, 48 * t + 10, nose, 0.4 * up)


def hold_on(t):
    """The onlooker's hands on his own hat while the groom's is gone."""
    return pulse(t, 0.22, 0.29, 0.74, 0.84)


def guests(p, t):
    """A child points and hops at the fence. Grandfather holds on to his hat."""
    fun = pulse(t, 0.27, 0.34, 0.6, 0.72)
    hop = abs(math.sin(math.tau * 4 * (t - 0.3))) * fun
    grip = hold_on(t)
    chuckle = 0.1 * math.sin(math.tau * 6 * t) * grip
    person(
        p,
        2.4,
        -0.9,
        5,
        facing=-1,
        hat=True,
        lean=0.12 * grip + chuckle,
        gaze=-0.05 * grip,
        hands=(
            (-1.15 + 0.2 * grip, -3.05 - 2.7 * grip),
            (1.2 - 0.15 * grip, -3.0 - 2.7 * grip),
        ),
    )
    lift = 1.1 * hop
    person(
        p,
        -1.9,
        0.7 - lift,
        0,
        facing=-1,
        size=0.72,
        airborne=lift,
        lean=-0.1 * fun,
        hands=(
            (-0.9, -2.6 - 1.2 * hop),
            (1.1 + 0.7 * fun, -2.7 - 1.5 * fun),
        ),
    )


DRESSING = {
    "strohhutdieb": Dressing(
        area=(-44, -30, 78, 54),
        ground=paddock,
        parts=(
            *(
                Part(f"zaun-{name}", metres(*middle(name)), run(name), 1)
                for name in RUNS
            ),
            Part("pony", metres(*PONY), pony),
            Part("zaungaeste", metres(*GUESTS), guests),
        ),
    )
}
