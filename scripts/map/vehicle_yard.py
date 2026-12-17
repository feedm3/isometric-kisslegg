"""Parked vehicles along Wangener Straße at the Zaisenhofen roundabout."""

import json
import math
from functools import cache

import numpy as np
import sun
from PIL import Image
from raster import draw_face, stamp_surface
from regional_scenery import DENSITY, TILE, foot
from roof_arrays import TRIANGLES
from scene_tiles import save_tile
from shop_buildings import pv_field
from sources import ROOT
from traffic import car
from venue_survey import check_parked_spaces, foreground

# LGL DOP20, 566-5291. Row starts in local metres. The heading faces out
# of the row and its right-hand perpendicular follows the bays. Digits are
# paint colours, dots leave a gap, e.g. for the delivery apron or a gate.
PAINT = ("eee8d8", "bfc2bd", "727984", "4b555e", "425e75", "a65343")
ROWS = (
    # Both sides of the PV hall west of the roundabout and its rear yard.
    (624.5, -1766.8, 3, "112.11.211112"),
    (635.8, -1778.6, 3, "3.12"),
    (684.2, -1745.3, 3, "12.1....23154.132243116213452"),
    (688.3, -1825.4, 3, "14341.231.4.3"),
    (626, -1846.5, 3, "21214"),
    (633.5, -1849.4, 3, "4.23"),
    (667, -1856.3, -87, "52114.31"),
    # East of the L 265 the first row bends around the corner.
    (722.1, -1712.6, -42, "4123"),
    (717.1, -1721.6, -15, "434.11.21"),
    (712.2, -1745, -2, "321"),
    (711.45, -1770.4, 4, "143.253341"),
    # Paired rows around the driveways to the two halls further south.
    (722, -1872.5, 3, "11243251141"),
    (733.4, -1872.9, 3, "43213241253"),
    (738.7, -1871.8, 3, "21243134315"),
    (723.5, -1906.1, 7, "13.46.1425"),
    (733.3, -1905.1, 3, "4125532116"),
    (739, -1906.6, 3, "2314215413"),
)
PITCH = 2.55


def places():
    for row, (x, y, angle, bays) in enumerate(ROWS):
        a = math.radians(angle)
        for i, colour in enumerate(bays):
            if colour == ".":
                continue
            # A few cars are backed into their spaces. Bumpers do not all
            # stop exactly on a line. Keep the two opposing aisles open.
            stop = ((i * 3 + row) % 5 - 2) * 0.10
            east = x + PITCH * i * math.sin(a) + stop * math.cos(a)
            north = y - PITCH * i * math.cos(a) + stop * math.sin(a)
            heading = angle + (180 if (i + row) % 4 else 0)
            yield (east, north), heading, PAINT[int(colour) - 1], (row + i) % 3 == 1


def panels():
    # The survey already paints three fields. Fill in the intervening
    # arrays on the two flat roof planes at 24.15 and 24.23 m above datum.
    a = math.radians(2.9)
    axes = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    faces = []
    for x, y, cols, rows in (
        (12.7, -15.9, 9, 8),
        (6.6, -23.1, 4, 3),
        (13.7, -27.8, 8, 5),
        (2, -38.8, 9, 4),
        (13.7, -38.8, 8, 5),
        (1.3, -51.1, 10, 6),
        (13.7, -51.1, 8, 6),
        (1.3, -62.1, 8, 5),
    ):
        pv_field(faces, x, y, cols, rows, 24.15 if y > -17 else 24.23)
    for points, colour in faces:
        quad = np.array(points)
        quad[:, :2] = quad[:, :2] @ axes + (647.92, -1747.95)
        yield quad, np.array(tuple(bytes.fromhex(colour)), float)


@cache
def model(heading, colour, wagon):
    rgb, z = car(math.radians(heading), tuple(bytes.fromhex(colour)), wagon, DENSITY)
    # The long side of the shadow can extend beyond the road sprite.
    rgb = np.pad(rgb, ((DENSITY, DENSITY), (DENSITY, DENSITY), (0, 0)))
    z = np.pad(z, DENSITY, constant_values=-100)
    body = z > -99
    shadow = sun.ground_shadow(body * 255, -np.rint(z * sun.RISE * DENSITY), DENSITY)
    ink = np.asarray(sun.feather(shadow, DENSITY))
    alpha = np.where(body, 255, np.rint(ink * (sun.TONE[3] / 255))).astype(np.uint8)
    return np.dstack((rgb, alpha)), np.where(body, z, np.where(alpha, 0, -100))


def build():
    cars = [
        (foot(*xy), heading, paint, wagon) for xy, heading, paint, wagon in places()
    ]
    check_parked_spaces(
        "Zaisenhofen", [(u, v, paint, a * 32 / 360) for (u, v, _), a, paint, _ in cars]
    )
    fields = list(panels())
    targets = np.array([anchor[:2] for anchor, *_ in cars])
    left, top = np.floor(targets.min(axis=0) - 10).astype(int).tolist()
    right, bottom = np.ceil(targets.max(axis=0) + 10).astype(int).tolist()
    out = ROOT / "public/map/vehicle-yard"
    base = Image.new("RGBA", (2 * (right - left), 2 * (bottom - top)))
    tiles = []
    axis = (np.arange(TILE * DENSITY) + 0.5) / DENSITY
    for u in range(left, right, TILE):
        for v in range(top, bottom, TILE):
            # Draw panels and parked cars into the same depth buffer as
            # the facades and trees, including across detail tile seams.
            depth = np.maximum(foreground(u, v, axis, density=DENSITY), -50)
            image = np.zeros((*depth.shape, 4), dtype=np.uint8)
            for quad, colour in fields:
                draw_face(
                    image[:, :, :3],
                    depth,
                    quad,
                    TRIANGLES,
                    colour,
                    offset=(u, v),
                    density=DENSITY,
                )
            image[:, :, 3] = (image[:, :, 0] > 0) * 255
            for (x, y, z), angle, colour, wagon in cars:
                if not (-10 <= x - u <= TILE + 10 and -10 <= y - v <= TILE + 10):
                    continue
                rgba, heights = model(angle, colour, wagon)
                half = len(rgba) // 2
                stamp_surface(
                    image,
                    depth,
                    round((x - u) * DENSITY) - half,
                    round((y - v) * DENSITY) - half,
                    rgba,
                    heights,
                    z,
                )
            patch = Image.fromarray(image)
            if tile := save_tile(patch, out, u, v, DENSITY):
                tiles.append(tile)
                base.paste(
                    patch.resize((TILE * 2, TILE * 2), Image.Resampling.LANCZOS),
                    ((u - left) * 2, (v - top) * 2),
                )
    # Keep the shared overview cheap without losing the translucent shadows.
    base = base.quantize(224, method=Image.Quantize.FASTOCTREE).convert("RGBA")
    base.putalpha(base.getchannel("A").point(lambda a: 0 if a < 4 else a))
    base.save(out / "base.webp", lossless=True)
    data = {"bounds": [left, top, right, bottom], "tiles": tiles}
    (ROOT / "src/data/vehicle-yard.json").write_text(
        json.dumps(data, separators=(",", ":")) + "\n"
    )
    print(len(cars), "cars in", len(tiles), "tiles", data["bounds"])


if __name__ == "__main__":
    build()
