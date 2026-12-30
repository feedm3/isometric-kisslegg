"""Shop details in parking-lot metres and absolute heights above 640 m.

The fixed camera sees the west and south elevations. Feneberg’s entrance
faces away from the camera. See ATTRIBUTION.md for the imagery.
"""

import numpy as np
from raster import project

DECOR_DENSITY = 8

# The glazed entrance is at the east end of the south arcade.
ALDI_DOOR = 14.45
ALDI_APPROACH = [(ALDI_DOOR, -4), (ALDI_DOOR, 0.5)]

# In the straight-on team photo, the south entrance is about 2.2 glazed
# bays from the west corner. The recessed bakery is to its left.
EDEKA_DOOR = -14.2


def edeka_approach(turn):
    """Keep the crossings separate until the turn towards the sliding leaves."""
    return [(EDEKA_DOOR, turn), (EDEKA_DOOR, 29)]


def strip_spacing(axes, along, across, pitch, width):
    """Snap repeated strips to whole detail pixels across their projected run."""

    def delta(x, y, z):
        return np.subtract(project(*([x, y] @ axes), z), project(0, 0, 0))

    # Measure horizontally for steep lines, vertically for shallow ones.
    dx, dy = delta(*along)
    sx, sy = delta(*across)
    pixels = abs(dx * sy - dy * sx) / max(abs(dx), abs(dy)) * DECOR_DENSITY
    return round(pitch * pixels) / pixels, max(1, round(width * pixels)) / pixels


class Wall:
    """A south or west elevation, with distances along the corresponding axis."""

    def __init__(self, faces, *, south=None, west=None):
        self.faces = faces
        self.south = south
        self.west = west

    def point(self, u, z):
        if self.south is not None:
            return u, self.south, z
        return self.west, u, z

    def panel(self, a, b, low, high, colour):
        self.faces.append(
            (
                [
                    self.point(a, low),
                    self.point(b, low),
                    self.point(b, high),
                    self.point(a, high),
                ],
                colour,
            )
        )

    def cladding(self, a, b, base, eave, colour):
        self.panel(a, b, base, eave, colour)
        self.panel(a, b, base, base + 0.44, "9e9c90")
        for u in np.arange(a + 3, b, 3):
            self.panel(u - 0.05, u, base + 0.44, eave, "b7b6ac")
        self.panel(a, b, eave - 0.22, eave, "848681")
        self.panel(a, b, eave - 0.08, eave, "babbb2")

    def gable(self, axes, a, ridge, b, low, peak, colour, *, left=None, right=None):
        left = low if left is None else left
        right = low if right is None else right
        edge = self.point(a, left), self.point(ridge, peak), self.point(b, right)
        self.faces.append(([self.point(a, low), *edge, self.point(b, low)], colour))
        across = (1, 0, 0) if self.south is not None else (0, 1, 0)
        pitch, width = strip_spacing(axes, (0, 0, 1), across, 0.24, 0.045)
        for u in np.arange(a + pitch, b, pitch):
            top = np.interp(u, [a, ridge, b], [left, peak, right])
            self.panel(u - width, u, low, top, "777d7c")
        self.panel(a, b, low - 0.16, low, "565d5d")
        return edge

    def glazing(self, a, b, sill, head, panes):
        self.panel(a, b, sill, head, "38494c")
        pitch = (b - a) / panes
        for i in range(panes):
            left = a + pitch * i + 0.045
            right = left + pitch - 0.09
            self.panel(
                left,
                right,
                sill + 0.09,
                head - 0.08,
                ("577279", "5b767b", "526c73")[i % 3],
            )
            self.panel(left, right, head - 0.44, head - 0.08, "8aa5a6")
            self.panel(left, right, head - 0.51, head - 0.44, "415255")
            self.panel(left, left + 0.04, sill + 0.09, head - 0.08, "a4b7b3")

    def doors(self, ground, centre=0):
        self.glazing(centre - 2.2, centre + 2.2, ground, ground + 2.9, 4)
        for left in (-2.15, -1.05, 0.05, 1.15):
            self.panel(
                centre + left, centre + left + 1, ground + 1.02, ground + 1.09, "d2d7c9"
            )
        self.panel(centre - 1.1, centre + 1.1, ground + 2.39, ground + 2.52, "293c42")


def rectangle(faces, x, y, w, h, height, colour):
    faces.append(
        (
            [
                (u, v, height(u, v))
                for u, v in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))
            ],
            colour,
        )
    )


def roof_light(faces, x, y, plane):
    for size, lift, colour in [
        (1.58, 0.06, "777971"),
        (1.36, 0.14, "b4b9b5"),
        (1.08, 0.21, "e5e6db"),
    ]:
        rectangle(
            faces,
            x - size / 2,
            y - size / 2,
            size,
            size,
            lambda u, v, lift=lift: plane(u, v) + lift,
            colour,
        )


def aldi(faces, axes):
    # LoD2 2747187910 and 1724624355. The covered arcade follows the
    # pitch of the main roof across the entire south end.
    front = Wall(faces, south=-0.52)
    # The paved forecourt meets the doors above the LoD2 foundation.
    paving = 14.22

    # The west corner sits 15 cm lower. Continue the paving around the
    # corner so the underlying survey facade cannot show below the sill.
    def pavement(x, y):
        return (
            14.07
            + max(0, x + 8.36) * (paving - 14.07) / 8.15
            - max(0, y + 0.52) * 0.028
        )

    rectangle(faces, -8.96, -2.02, 8.75, 1.5, pavement, "c9c3b5")
    rectangle(faces, -8.96, -0.52, 0.6, 28.35, pavement, "c9c3b5")
    front.cladding(-8.36, -0.21, 14.07, 17.96, "edeadc")
    front.cladding(-0.21, 17.05, paving, 17.96, "edeadc")
    front.gable(axes, -8.33, 4.38, 17.05, 17.96, 22.06, "c4c6bf")
    front.panel(-0.21, 17.05, paving, 17.83, "aba699")
    front.glazing(-0.15, 12.22, 14.56, 17.15, 10)
    front.doors(paving, ALDI_DOOR)
    for x in (-0.21, 3.9, 8, 12.1, 16.65):
        front.panel(x, x + 0.18, paving, 17.86, "485456")
        front.panel(x, x + 0.05, paving, 17.86, "88908c")
    side = Wall(faces, west=-8.36)
    side.cladding(-0.53, 27.83, 12.95, 17.96, "d1cebf")
    side.cladding(41.61, 58.55, 12.95, 17.96, "d1cebf")
    wing = Wall(faces, west=-15.51)
    wing.cladding(27.82, 41.61, 12.95, 17.96, "d1cebf")
    wing.gable(axes, 27.82, 34.68, 41.61, 17.96, 20.21, "939b9b")
    Wall(faces, south=27.82).cladding(-15.51, -8.36, 12.95, 17.96, "dedbcc")
    Wall(faces, south=6.7).cladding(17.04, 21.13, 12.95, 17.90, "dedbcc")

    def roof(x, _y):
        return 17.96 + (x + 8.33) * 0.324

    # Two stepped fields. Leave the observed breaks for the roof fittings
    # and the junction with the transverse gable.
    for y, rows, columns in [
        (0.8, 5, 11),
        (9.05, 3, 7),
        (14, 5, 12),
        (26.1, 3, 7),
        (31.05, 5, 4),
        (39.3, 2, 6),
        (42.6, 9, 11),
    ]:
        for i in range(columns):
            for j in range(rows):
                rectangle(
                    faces,
                    3.92 - (i + 1) * 0.96,
                    y + j * 1.65,
                    0.89,
                    1.56,
                    lambda x, y: roof(x, y) + 0.16,
                    "425668" if i % 2 else "3e5061",
                )
    roof_light(faces, 3, 23.8, roof)
    roof_light(faces, -5.2, 10.7, roof)


def netto(faces, axes):
    # LoD2 782989347 and 3907799883. November 2026 colours.
    front = Wall(faces, west=0.07)
    paving = 12.69
    front.panel(-21.65, -5.42, paving, 15.92, "c89732")
    left, peak, right = front.gable(
        axes, -21.65, -14.76, -5.42, 15.62, 19.0, "858b89", left=16.41, right=16.24
    )
    front.doors(paving, -19)
    front.glazing(-10, -5.5, paving, 15.59, 4)
    for y in (-21.6, -5.72):
        front.panel(y, y + 0.28, paving, 15.92, "e6b939")
        front.panel(y, y + 0.06, paving, 15.92, "ffde70")
        front.panel(y, y + 0.28, paving, 13.01, "acafa7")
    front.cladding(-5.42, 5.55, paving, 16.2, "dfb440")
    front.glazing(-5.28, -2.22, paving, 15.59, 2)
    front.doors(paving)
    pitch, width = strip_spacing(axes, (0, 1, 0), (0, 0, 1), 0.12, 0.052)
    for low in (2.24, 3.9):
        front.panel(low, low + 1.57, paving, 15.70, "606c70")
        for z in np.arange(12.8, 15.7 - width, pitch):
            front.panel(low, low + 1.57, z, z + width, "919a98")
    side = Wall(faces, south=-21.64)
    side.cladding(0.08, 5, 12.61, 16.38, "d9d4c7")
    side.cladding(5, 26.31, 12.11, 16.47, "e7e3d8")
    side.gable(axes, 5, 16.65, 26.31, 16.47, 20.2, "737d7d", left=17.4)
    for x in (4.9, 9.3, 13.7, 18.1):
        side.glazing(x, x + 3.68, 13.19, 15.84, 3)
    wing = Wall(faces, west=4.96)
    wing.cladding(5.55, 24.74, 12.11, 17.4, "dad7cb")
    wing.panel(5.55, 24.74, 12.6, 15.95, "ddb146")
    # The aerial shows a continuous cross-gable reaching the main roof.
    # Bridge the step between the two separate LoD2 solids.
    ridge = [peak, (11.6, *peak[1:])]
    faces.append(([*ridge, (4.97, -7.04, 17.41), right], "888781"))
    faces.append(([*ridge, (4.98, -21.64, 17.43), left], "9b9990"))
    for x, y in [(12.4, 17.9), (13.1, -14.2), (13.1, -15.85)]:
        roof_light(faces, x, y, lambda x, y: 16.2 + 0.241 * x)
    roof_light(faces, 19.4, 21.7, lambda x, y: 20.2 - 0.386 * (x - 16.6))


def feneberg(faces, _axes):
    # LoD2 2718177684 / 1275754680. Preserve the existing rooftop arrays.
    west = Wall(faces, west=-17.85)
    west.panel(-59.3, -3.1, 11.5, 18.99, "494d51")
    west.panel(-3.1, 0.88, 11.5, 19.53, "3d464d")
    west.panel(-59.3, -3.1, 18.84, 18.99, "88918e")
    Wall(faces, south=-3.1).panel(-17.88, 14.73, 18.99, 19.53, "42494d")
    # Six courses taper towards the service end. Individual colours
    # and panel divisions are illustrated.
    shades = {"g": "83ac4f", "l": "b0c95e", "y": "e2d763"}
    for i, row in enumerate(
        (
            "glgygl...l..g",
            "ygylygg..l",
            "gygl..gl...y",
            "llglyg...l",
            "glgy.....g",
            "ggggggg",
        )
    ):
        for j, tile in enumerate(row):
            if tile in shades:
                y = -3.14 - j * 2.18
                z = 12.82 + i * 0.75
                west.panel(y - 2.14, y, z, z + 0.73, shades[tile])
    back = Wall(faces, south=-59.3)
    back.panel(-17.8, 14.76, 11.5, 18.99, "585b5d")
    back.panel(-17.8, 14.76, 18.84, 18.99, "939995")
    Wall(faces, west=-23.53).cladding(-59.3, -50.94, 11.5, 16.12, "90928b")
    Wall(faces, south=-59.3).cladding(-23.53, -17.8, 11.5, 16.12, "a5a69c")


def pv_field(faces, x, y, columns, rows, roof):
    # The pale joints separate modules on the two white flat roofs.
    def glass(_x, _y):
        return roof + 0.21

    for i in range(columns):
        for j in range(rows):
            rectangle(
                faces,
                x + 1.1 * i,
                y + 1.78 * j,
                1.02,
                1.69,
                glass,
                "425668" if i % 2 else "3e5061",
            )


def rossmann(faces):
    # The north-facing entrance and its sign are on the far side. There
    # is no evidence for a loading gate or coloured bands on the rear.
    roof = 18.4
    side = Wall(faces, west=-56)
    side.cladding(-62, -36, 11.6, roof, "cbc6bb")
    side.glazing(-44, -36.5, 12.5, 16.25, 6)
    rear = Wall(faces, south=-62)
    rear.cladding(-56, -26, 11.6, roof, "ddd9cd")
    rectangle(faces, -56, -62, 30, 26, lambda x, y: roof, "e3dfd1")
    for x in (-54, -39.5):
        for y in (-60, -49):
            pv_field(faces, x, y, 12, 5, roof)
    for x in (-48, -34):
        roof_light(faces, x, -50, lambda u, v: roof)


def beverage_market(faces):
    # LoD2 2745398742 and 26209918. Retain the pitched canopy to the west
    # and south. Two narrow light strips interrupt the darker flat roof.
    rectangle(faces, 0.75, -63.5, 25.55, 34, lambda x, y: 18.86, "656669")
    for y in (-57, -44):
        rectangle(faces, 0.75, y, 25.55, 0.72, lambda x, y: 18.93, "d6d4c9")
    front = Wall(faces, west=-2.32)
    # The west gable overlooks the parking aisle. Its photograph shows
    # a single dark pair of doors between plain walls, with solid kick plates.
    front.panel(-63.5, -29.45, 12.4, 16.92, "dedbd1")
    front.panel(-63.5, -29.45, 12.4, 13.03, "838180")
    front.glazing(-47.5, -44.1, 12.65, 15.58, 4)
    front.panel(-47.5, -44.1, 12.65, 13.42, "475258")
    front.panel(-45.83, -45.77, 12.65, 14.96, "293c42")
    front.panel(-63.5, -29.45, 16.30, 16.92, "737d82")


def sound_barrier(faces):
    # Only the Buchenweg end is closed. Leave the north approach open.
    west, east, y = -26, -2.3, -62
    screen = Wall(faces, south=y)
    screen.panel(west, east, 12.12, 15.54, "4c5357")
    screen.panel(west, east, 12.12, 12.92, "9e9c90")
    for z in np.arange(13.24, 15.5, 0.38):
        screen.panel(west, east, z, z + 0.04, "656f72")
    for x in np.linspace(west, east - 0.14, 9):
        screen.panel(x, x + 0.14, 12.78, 15.54, "838988")
    Wall(faces, west=west).panel(y, y + 0.32, 12.12, 15.54, "454a4e")
    rectangle(faces, west, y, east - west, 0.32, lambda x, y: 15.54, "979b99")


def edeka(faces, _axes):
    # Erlenweg 1, north of Netto. DOP20 shows the construction site.
    # The completed roof tapers along Gebrazhofer Straße.
    roof = 19.5
    west = Wall(faces, west=-24)
    west.cladding(31, 67, 11.8, roof, "c1b399")
    west.glazing(47, 60, 13.25, 15.65, 8)
    Wall(faces, west=-29).cladding(34, 45, 11.6, 17.1, "b9ac92")
    Wall(faces, south=34).cladding(-29, -24, 11.6, 17.1, "d7c8ab")
    rectangle(faces, -29, 34, 5, 11, lambda x, y: 17.1, "dedbd1")
    # Erlenweg 1. The bakery glazing turns onto the west side of the
    # projecting vestibule. Only this end of the wall has a dark canopy.
    pale = "e1ded1"
    bakery = Wall(faces, south=31)
    bakery.panel(-24, -16.8, 12.25, roof, pale)
    bakery.panel(-21.9, -21.0, 12.35, 14.5, "41494c")
    bakery.glazing(-19.8, -16.8, 12.41, 16.33, 5)
    corner = Wall(faces, west=-16.8)
    corner.panel(28.7, 31, 12.25, roof, pale)
    corner.glazing(28.9, 31, 12.41, 16.33, 3)
    front = Wall(faces, south=28.7)
    front.panel(-16.8, 5, 12.25, roof, pale)
    front.doors(12.37, EDEKA_DOOR)
    front.glazing(EDEKA_DOOR - 2.2, EDEKA_DOOR + 2.2, 15.27, 16.4, 3)
    front.panel(-11.6, 5, 12.25, 12.75, "929089")
    for x in (-25.7, -20.9, -16.9, -11.7):
        Wall(faces, south=27.4).panel(x, x + 0.15, 12.25, 16.65, "919697")
        Wall(faces, west=x).panel(27.4, 27.55, 12.25, 16.65, "707b7e")
    rectangle(faces, -26, 26.9, 14.8, 4.1, lambda x, y: 17.53, "565d60")
    Wall(faces, south=26.9).panel(-26, -11.2, 16.55, 17.53, "41484a")
    Wall(faces, west=-26).panel(26.9, 31, 16.55, 17.53, "394143")
    Wall(faces, south=31).panel(5, 23, 12.32, roof, pale)
    Wall(faces, west=5).panel(28.7, 31, 12.25, roof, "bfbdb4")
    faces.append(
        (
            [(-24, 31, roof), (23, 31, roof), (23, 51, roof), (-24, 67, roof)],
            "eae6d9",
        )
    )
    rectangle(faces, -16.8, 28.7, 21.8, 2.3, lambda x, y: roof, "eae6d9")
    # Stagger the northern rows, leaving service lanes and openings clear.
    for x, y, cols, rows in (
        (-22, 32, 10, 4),
        (-10, 32, 9, 4),
        (1, 32, 8, 4),
        (12, 33, 8, 3),
        (-22, 40, 10, 4),
        (-10, 40, 9, 4),
        (1, 40, 8, 4),
        (12, 42, 8, 5),
        (-22, 48, 4, 4),
        (-16, 52, 5, 2),
        (-9, 52, 8, 2),
        (1, 49, 8, 2),
        (-22, 56, 10, 3),
        (-10, 56, 5, 1),
    ):
        pv_field(faces, x, y, cols, rows, roof)
    for x in (-14, -5, 4):
        roof_light(faces, x, 48.1, lambda u, v: roof)
    rossmann(faces)
    beverage_market(faces)
    sound_barrier(faces)


def building_mesh(key, axes):
    faces = []
    {"aldi": aldi, "netto": netto, "edeka": edeka, "feneberg": feneberg}[key](
        faces, axes
    )
    return faces
