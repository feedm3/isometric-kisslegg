"""Generate the atlas's venue activities using only the committed map survey."""

import json
import math
import sys
from types import SimpleNamespace

import numpy as np
from authored_traffic import overlaps, reserve, write_reservations
from driver_journeys import write_journeys
from resident_drives import TRIPS, plan_drives
from shop_buildings import ALDI_APPROACH, edeka_approach
from shopping import SITES, check_bay_clearance, parking_bay, rounded
from sources import ROOT
from venue_bake import Scene
from venue_fixtures import basin_bridges, swimming_pool
from venue_survey import pixel, world
from venue_tours import back_out, tour
from world_time import WORLD_LOOP_SECONDS


# Ground anchors are native survey pixels, fitted to the visible lawns, basin
# edges, parking aprons and shoreline. Model lengths and heights are in metres.
def stationary(scene, name, xy, role, shade, heading, period=1, phases=(0,)):
    scene.track(name, period, [(*xy, role, shade, heading, p, 0) for p in phases])


def there_and_back(scene, name, xy, end, role, shade, period, start=0):
    poses = []
    delta = world(end) - world(xy)
    heading = round(math.atan2(delta[1], delta[0]) * 32 / math.tau)
    length = np.linalg.norm(delta)
    swimming = role in ("swim", "breaststroke")
    stride = 1.04 if role == "child" else 1.40
    for i in range(120):
        step = (i + start) % 120
        t = step / 120
        # A gentle turn at each end of the lane.
        along = (1 - math.cos(math.tau * t)) * 0.5
        u, v = np.array(xy) + (np.array(end) - xy) * along
        # Slow feet together with the body at each turn, without stalling
        # a swimmer's stroke. A return leg always moves face first.
        walk = along if t < 0.5 else 1 - along
        phase = step if swimming else round(walk * length * 12 / stride)
        poses.append(
            (u, v, role, shade, heading + (16 if t >= 0.5 else 0), phase % 12, 0)
        )
    scene.track(name, period, poses)


def atlas_point(x, y):
    return [round(v, 2) for v in pixel((x, y))]


HOTEL_PARKING = [
    (2215, 2683, 2, 7),
    (2227, 2679, 5, 7),
    (2241, 2675, 0, 7),
    (2385, 2598, 4, 8),
    (2372, 2599, 1, 8),
]

WORKS_PARKING = [(5146, 3064, 5, 8), (5159, 3061, 2, 8), (5172, 3058, 0, 8)]

BEACH_PARKING = [
    (-251, -451, 2, 9),
    (-239, -443, 5, 9),
    (-215, -428, 3, 9),
    (-189, -413, 1, 9),
    (-153, -390, 0, 9),
    (-139, -383, 5, 9),
    (-223, -383, 4, 9),
    (-201, -370, 2, 9),
    (-176, -353, 0, 9),
]

PARK_PARKING = [(2158, 426, 2, 8), (2171, 441, 5, 8), (2184, 456, 0, 8)]

PIZZA_PARKING = [
    (*atlas_point(x, y), shade, 6)
    for x, y, shade in [
        (963.4, -1548.7, 5),
        (966.9, -1549.6, 1),
        (952, -1589, 2),
    ]
]


def venue_parking():
    # Off-street rows fitted to parked vehicles, painted bays and paved aprons
    # in DOP20. The airfield cars stand on the grass beside the hangar.
    rows = [
        (8, [(11.3, 708.9), (19.1, 708.6), (26.9, 708.3)]),  # Bahnhof
        (0, [(399.1, 53.8), (399.4, 47.7), (399.4, 41.1)]),  # school car park
        (10, [(-64, 712.1), (-60.9, 712.1), (-52.8, 711.6)]),  # western station bays
        (
            8,
            [(-8.7, -513.1), (-5.4, -513.1), (-2.2, -513.1)],
        ),  # Fürst-Maximilian-Straße
        (2, [(-1092.1, -4017.5), (-1097.9, -4019.1)]),  # Wallmusried
        (7, [(-6.6, 787.8), (0.8, 787.6), (5.6, 787.6)]),  # concrete works apron
        (
            10,
            [(-37.6, 202.4), (-33, 204.2), (-30.6, 198.8)],
        ),  # lot west of Schloßstraße
    ]
    return [
        (*atlas_point(*point), (row + i * 2) % 6, heading)
        for row, (heading, points) in enumerate(rows)
        for i, point in enumerate(points)
    ]


def parasols(scene, centres):
    for i, xy in enumerate(centres):
        stationary(scene, f"{scene.key}-parasol-{i}", atlas_point(*xy), "parasol", 0, 0)


def hotel(scene):
    parasols(
        scene, [(-151, -519), (-146, -519), (-152, -523), (-147, -523), (-156, -526)]
    )
    cx, cy = atlas_point(-151, -547)
    for i, (dx, dy) in enumerate(
        [(0, -10), (-13, 0), (0, 3), (13, 6), (-16, 11), (-3, 14), (10, 17)]
    ):
        stationary(
            scene,
            f"yoga-{i}",
            (cx + dx, cy + dy),
            "yoga",
            i % 6,
            22 if i == 0 else 6,
            10,
            [(p - (i % 3)) % 12 for p in range(12)],
        )
    scene.parked(HOTEL_PARKING)
    return [cx, cy + 4]


def works(scene):
    scene.fixtures = basin_bridges().save(scene)
    there_and_back(scene, "inspection", (5178, 3091), (5210, 3090), "worker", 1, 23)
    stationary(scene, "sample-bottle", (5232, 3132), "sample", 2, 27, 6, range(12))
    there_and_back(scene, "basin-round", (5240, 3193), (5286, 3217), "worker", 3, 32)
    scene.parked(WORKS_PARKING)
    return [5215, 3130]


def beach(scene):
    scene.fixtures = swimming_pool().save(scene)
    there_and_back(
        scene,
        "pool-swimmer",
        atlas_point(-276.4, 1029.8),
        atlas_point(-271.3, 1014.7),
        "swim",
        1,
        22,
    )
    # Separate strokes and departure phases keep the lake bathers independent.
    for i, (xy, end, stroke, period, start) in enumerate(
        [
            ((-243.3, 1106.2), (-236.2, 1108.0), "breaststroke", 23, 16),
            ((-231.1, 1116.3), (-225.2, 1121.2), "swim", 19, 70),
            ((-234.1, 1117.5), (-238.8, 1123.8), "swim", 25, 44),
            ((-223.5, 1115.4), (-217.8, 1112.0), "breaststroke", 28, 93),
        ]
    ):
        there_and_back(
            scene,
            f"swimmer-{i}",
            atlas_point(*xy),
            atlas_point(*end),
            stroke,
            i,
            period,
            start,
        )
    for i, (x, y, role) in enumerate(
        [
            (-230.0, 1043.0, "beach-reader"),
            (-230.0, 1054.0, "sunbathe"),
            (-228.8, 1049.9, "beach-sitter"),
            (-225.4, 1056.6, "sunbathe"),
            (-217.1, 1055.6, "beach-sitter"),
            (-215.4, 1063.1, "sunbathe"),
        ]
    ):
        stationary(scene, f"towel-{i}", atlas_point(x, y), role, i, (3 + i * 5) % 32)
    for i, (x, y) in enumerate([(-438, -427), (-431, -436)]):
        # Take opposite sides of the two tables, both 0.67 m from the centre.
        side = -1 if i == 0 else 1
        stationary(
            scene,
            f"pommes-{i}",
            (x + side * 2.4, y + side * 0.5),
            "fries",
            3 + i,
            28 if i == 0 else 12,
            5 + i,
            [(phase + 5 * i) % 12 for phase in range(12)],
        )
    scene.parked(BEACH_PARKING)
    return [-445, -508]


def park(scene):
    x, y = atlas_point(179.9, 403.8)
    stationary(
        scene, "swing", atlas_point(174.5, 414), "swing-set", 2, 19, 3.8, range(12)
    )
    stationary(scene, "decks", atlas_point(174.75, 403.8), "play-decks", 0, 0)
    stationary(scene, "tower", (x, y), "slide-tower", 0, 0, 10, range(60))
    there_and_back(scene, "tag", (x - 5, y + 14), (x + 14, y + 18), "child", 1, 6)
    # Visitors park along Parkstraße, outside the park paths.
    scene.parked(PARK_PARKING)
    return [x - 8, y + 1]


def pizza(scene, reservations, *, reservations_only=False):
    # ALKIS labels the eastern hall 7/1. Its southern terrace and adjoining
    # parking apron are both visible in the orthophoto.
    if not reservations_only:
        parasols(scene, [(936.3, -1583.7), (939.4, -1585), (942.2, -1585.5)])
        scene.parked(PIZZA_PARKING)
    home = [
        atlas_point(*p)
        for p in [(947.6, -1587.5), (948.6, -1583.3), (956, -1584.4), (968, -1586)]
    ]
    apron = [
        atlas_point(*p) for p in [(943, -1579.8), (946.8, -1581.3), (947, -1585.5)]
    ]
    # Fictional handovers on the paved frontages of Herrenstraße and
    # Löhleweg in Kißlegg. Each pair is a bay-to-road path and a walk.
    deliveries = [
        (
            [(186.2, 103), (189.5, 102.2), (190.5, 99.5), (190.5, 96)],
            [(185.9, 101.5), (183, 102.5), (181.5, 104.4)],
        ),
        (
            [(259, 29), (263, 30.5), (267, 29.3), (274.7, 28.6)],
            [(258.6, 30.6), (255.5, 31.8), (254.2, 35)],
        ),
    ]
    tour(
        scene,
        "punto",
        6,
        home,
        apron,
        [
            ([atlas_point(*p) for p in bay], [atlas_point(*p) for p in walk])
            for bay, walk in deliveries
        ],
        speed=7.1,
        reservations=reservations,
        reservations_only=reservations_only,
    )
    return home[0]


def groceries(scene, reservations, *, reservations_only=False):
    # One vacant bay in the existing Feneberg west row. Other customers use
    # their own bays and the previously baked in-store stop.
    site = SITES["feneberg"]

    def lot(x, y):
        return tuple(pixel(np.array(site["origin"]) + [x, y]))

    home = [(2237, 2644), (2224, 2644), (2213, 2616), (2214, 2593)]
    bay_x, bay_y = parking_bay(site, "hotel")
    shop = [lot(bay_x, bay_y), lot(-9.6, bay_y), lot(-9.6, 39.5), lot(-31, 39.5)]
    tour(
        scene,
        "tour-car",
        4,
        home,
        [(2251, 2650), (2246, 2650), (2239, 2646)],
        [
            (
                shop,
                [
                    # Walk along the ends of the west bays and cross at the entrance.
                    lot(bay_x, bay_y - 1.45),
                    lot(-11.9, bay_y - 1.45),
                    lot(-11.9, 7.3),
                    lot(0, 3),
                    lot(0, -0.5),
                ],
            )
        ],
        speed=5.8,
        period=240,
        reservations=reservations,
        reservations_only=reservations_only,
    )
    return home[0]


# Origins are native survey east/north metres. Inside each supermarket the
# paths use its rotated forecourt coordinates and the shared bay reservations.
ERRANDS = {
    "aldi": {
        "origin": [(493, -931), (497, -931), (500, -923), (504, -923.4)],
        "door": [(488.8, -934.5), (491.5, -933.1), (493, -932.2)],
        "aisle": [(4.75, -24.1), (4.75, -11.6), (28, -11.6)],
        "foot": [(0.25, -22.75), (3.2, -22.75), (3.2, -10.5), *ALDI_APPROACH],
        "colour": 5,
        "phase": 63,
        "speed": 5.85,
    },
    "netto": {
        "origin": [(-29, 216), (-30.3, 210), (-38, 206.6), (-48.3, 202.7)],
        "door": [(-24.4, 213.7), (-26, 215.1), (-27.8, 216)],
        "aisle": [(-27.4, 9.35), (-27.4, 20.8), (-56, 20.8)],
        "foot": [
            (-20.9, 10.7),
            (-17.9, 10.7),
            (-17.9, 17.8),
            (-6.6, 17.8),
            (-5, 2),
            (0.7, 0),
        ],
        "colour": 1,
        "phase": 110,
        "speed": 5.1,
    },
    "edeka": {
        "origin": [(399.4, 34.2), (395, 34.2), (394.9, 29), (394.9, 23)],
        "door": [(403, 37.4), (401.4, 35.6), (399.5, 35.5)],
        "aisle": [(-45.2, 8.65), (-45.2, 20.8)],
        "foot": [
            (-39.5, 10),
            (-37, 10),
            (-37, 17),
            (-30, 22),
            *edeka_approach(24.5),
        ],
        "colour": 3,
        "phase": 12,
        "speed": 8.7,
    },
}


def shop_stop(key):
    site, plan = SITES[key], ERRANDS[key]
    angle = math.radians(site["angle"])
    cs, sn = math.cos(angle), math.sin(angle)

    def lot(x, y):
        return atlas_point(
            site["origin"][0] + cs * x - sn * y, site["origin"][1] + sn * x + cs * y
        )

    local_bay = parking_bay(site, "errand")
    arrival = [local_bay, *plan["aisle"]]
    reverse = back_out(arrival)
    check_bay_clearance(
        site,
        [
            (rounded(arrival, 2.4), 0.95),
            (reverse, 0.95),
            (rounded([reverse.coords[-1], *plan["aisle"]], 2.4), 0.95),
            (rounded(plan["foot"], 0.4), 0.35),
        ],
    )
    return [lot(*p) for p in arrival], [lot(*p) for p in plan["foot"]]


def errand(scene, key, reservations, *, reservations_only=False):
    plan = ERRANDS[key]
    first = shop_stop(key)
    stops = [first]
    if key == "netto":
        # Pick up the rest of the groceries next door before driving home.
        stops.append(shop_stop("edeka"))
    tour(
        scene,
        "tour-car",
        plan["colour"],
        [atlas_point(*p) for p in plan["origin"]],
        [atlas_point(*p) for p in plan["door"]],
        stops,
        speed=plan["speed"],
        period=240 if key == "edeka" else WORLD_LOOP_SECONDS,
        reservations=reservations,
        start_seconds=plan["phase"],
        reservations_only=reservations_only,
    )
    approach, _ = first
    return approach[0]


def resident_and_parked_reservations():
    _, drives = plan_drives()
    fixed = []
    for spaces in (
        HOTEL_PARKING,
        WORKS_PARKING,
        BEACH_PARKING,
        PARK_PARKING,
        PIZZA_PARKING,
        venue_parking(),
    ):
        for u, v, _, heading in spaces:
            parked = reserve(np.array([(*world((u, v)), heading * math.tau / 32)]), 0)
            if any(overlaps(parked, other) for other in drives):
                raise ValueError(f"Venue parking at {u},{v} touches a road reservation")
            fixed.append(parked)
    return [*drives, *fixed]


def plan_venue_reservations():
    reservations = resident_and_parked_reservations()
    pizza(SimpleNamespace(key="pizza-express"), reservations, reservations_only=True)
    groceries(
        SimpleNamespace(key="einkaufsfahrt"), reservations, reservations_only=True
    )
    for key in ERRANDS:
        errand(
            SimpleNamespace(key=f"besorgung-{key}"),
            key,
            reservations,
            reservations_only=True,
        )
    return reservations


def main():
    if "--reservations-only" in sys.argv:
        reservations = plan_venue_reservations()
        write_reservations("venues", reservations[len(TRIPS) :])
        return
    catalog = {}
    reservations = resident_and_parked_reservations()
    first_venue = len(TRIPS)
    for key, build in [
        ("hotel-yoga", hotel),
        ("klaeranlage", works),
        ("strandbad", beach),
        ("schlosspark-spielplatz", park),
        ("pizza-express", pizza),
        ("einkaufsfahrt", groceries),
    ]:
        scene = Scene(key)
        if build in (pizza, groceries):
            catalog[key] = scene.save(build(scene, reservations))
        else:
            catalog[key] = scene.save(build(scene))
    for key in ERRANDS:
        scene = Scene(f"besorgung-{key}")
        catalog[scene.key] = scene.save(errand(scene, key, reservations))
    write_reservations("venues", reservations[first_venue:])
    parking = Scene("venue-parking")
    spaces = venue_parking()
    parking.parked(spaces)
    catalog[parking.key] = parking.save(list(spaces[0][:2]))
    (ROOT / "src/data/venues/venue-views.json").write_text(
        json.dumps(catalog, separators=(",", ":")) + "\n"
    )
    write_journeys()


if __name__ == "__main__":
    main()
