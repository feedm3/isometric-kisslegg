"""Restaurants and cafés fitted to the original LoD2 elevations."""

from inn_butcher import SEED as BUTCHER
from inn_butcher import schlossmetzgerei
from inn_cafes import dolomiti, linde, waaghaus
from inn_courtyards import (
    dolce_vita,
    heimat_roof,
    heimat_terrace,
    kaffeehaus,
    lieblings_cafe,
    swagat,
)
from inn_ochsen import LEFT, RIGHT, ochsen
from inn_ochsen import SEED as OCHSEN
from inn_park import schlossgarten, sontags
from inn_station import gleis_neun
from inn_streets import herrenstrasse_7, lotus, sontag_deli, zappa
from inn_villages import burgermoos, kegelstueble, salvatore
from shapely import LineString, Point, Polygon

__all__ = ["BUILDINGS", "REPLACEMENTS", "surfaces"]

REPLACEMENTS = {OCHSEN: ochsen, BUTCHER: schlossmetzgerei}


def surfaces():
    # The hotel forecourt joins the raised pavement on Herrenstraße.
    # Streets and their pedestrian strips render above these aprons.
    yield "hall-apron", Polygon([LEFT, (88.71, 84.28), (122.97, 88.08), RIGHT])
    yield (
        "club-path",
        Polygon(
            [
                (96.78, -341.16),
                (93.19, -341.14),
                (86.89, -342.25),
                (86.89, -345.46),
                (93.19, -346.58),
                (96.79, -346.62),
            ]
        ),
    )
    # Garden path around the planted island, east of the café terrace.
    yield (
        "club-path",
        LineString(
            [
                (117.63, -347.14),
                (119.83, -346.81),
                (120.85, -345.52),
                (120.85, -338.67),
                (121.45, -337.03),
                (122.98, -335.97),
                (124.48, -335.98),
                (126.02, -337.04),
                (126.63, -338.61),
                (126.77, -354.91),
            ]
        ).buffer(0.94, quad_segs=4),
    )
    # Continue the station paving to the recessed entrance between gables.
    yield (
        "hall-apron",
        Polygon(
            [
                (41.21, 707.02),
                (40.99, 703.59),
                (63.68, 702.19),
                (63.85, 705.63),
                (58.01, 705.99),
                (58.05, 706.61),
                (47.07, 707.29),
                (47.04, 706.66),
            ]
        ),
    )
    yield (
        "hall-apron",
        Polygon(
            [(-32.37, 393.2), (-35.67, 392.61), (-32.69, 375.42), (-29.55, 376.58)]
        ),
    )
    yield (
        "hall-apron",
        Polygon(
            [
                (-65.15, 445.42),
                (-64.98, 443.05),
                (-58.88, 440.61),
                (-51.12, 444.22),
                (-53.32, 454.12),
                (-57.53, 453.4),
                (-56.16, 446.58),
            ]
        ),
    )
    # Continue the narrow footway to both sides of Zappa's angled door.
    yield (
        "hall-apron",
        Polygon(
            [
                (63.51, 103.91),
                (61.01, 102.91),
                (63.78, 85.12),
                (68.81, 83.06),
                (75.9, 83.91),
                (75.64, 86.72),
                (67.98, 85.82),
                (66.36, 86.96),
            ]
        ),
    )
    # Leave soil around the surveyed tree on the joint café forecourt.
    courtyard = Polygon(
        [
            (11.85, 142.36),
            (9.21, 136.23),
            (22.92, 130.46),
            (32.17, 134.07),
            (33.0, 136.71),
            (27.07, 138.9),
            (22.11, 137.18),
        ]
    )
    yield (
        "club-path",
        courtyard.buffer(-0.74)
        .buffer(0.74, quad_segs=4)
        .difference(Point(15.5, 134.5).buffer(0.81, quad_segs=4)),
    )
    # Paving beneath the tables at Swagat and the bakery on Herrenstraße.
    yield (
        "club-path",
        Polygon(
            [
                (-4.12, 191.38),
                (5.01, 194.77),
                (6.81, 189.94),
                (6.2, 187.84),
                (-0.16, 185.48),
                (-2.31, 186.51),
            ]
        ),
    )
    yield (
        "club-path",
        Polygon(
            [
                (92.38, 75.11),
                (88.1, 74.71),
                (88.5, 70.33),
                (90.54, 66.7),
                (93.38, 64.36),
            ]
        ),
    )
    # Tone down the forecourt under the existing pizza-delivery parasols.
    yield (
        "club-path",
        Polygon(
            [
                (936.6, -1576.34),
                (947.52, -1580.53),
                (944.83, -1586.82),
                (943.17, -1587.69),
                (934.77, -1584.47),
                (933.94, -1582.22),
            ]
        ),
    )


BUILDINGS = {
    3256114184: dolomiti,
    1931457836: linde,
    1838086233: waaghaus,
    1289598145: sontags,
    3799767483: zappa,
    1122075870: lotus,
    229558673: herrenstrasse_7,
    502119066: sontag_deli,
    2129726615: gleis_neun,
    2068164642: lieblings_cafe,
    1843340889: salvatore,
    1784474657: kegelstueble,
    984863059: burgermoos,
    3752021100: swagat,
    2392015415: kaffeehaus,
    1743841026: dolce_vita,
    3380921156: heimat_terrace,
    1949447991: heimat_roof,
    # Keep the freestanding garden furniture in the cell of the small
    # building at the garden approach. Its original faces remain intact.
    2082425880: schlossgarten,
}
