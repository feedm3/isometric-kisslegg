"""Dress the surroundings of an outdoor encounter.

A story scene fills one 40-pixel cell. Its dressing adds what belongs around
it: a painted ground layer under every actor (worn grass, markings, low
props) and companion cells with their own ground anchors (standing props,
onlookers, a herd). The ground layer and all cells share the scene's clock,
sun and survey masks. `encounters.py` bakes the entries registered there.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import sun
from neighbourhood import BASE, COLS, MIDDLE, sheet
from neighbourhood_art import AX, AY, SIZE, Paint
from PIL import Image, ImageDraw, ImageFilter
from raster import SCALE, WIDTH, A, B, C

FOLDER = "scene-dressing"
# The ground layer has a town-zoom image and one close-up, like the moor.
GROUND_BASE, GROUND_CLOSE = 4, 12
GROUND_BYTES = 15_000
GROUND_ALPHA = 5  # levels of opacity in the published ground layer


def flat(east, north):
    """Native-pixel offset of a ground point, in metres from the anchor."""
    return SCALE * (A * east - B * north), -SCALE * C * (B * east + A * north)


def metres(dx, dy):
    """East and north of the anchor, in metres, for a native-pixel offset."""
    north = -(dx * C * B + dy * A) / (SCALE * C)
    return (dx / SCALE + B * north) / A, north


@dataclass(frozen=True)
class Part:
    """A companion cell: a standing prop (one frame) or a looping group."""

    name: str
    offset: tuple[float, float]  # metres east and north of the scene's site
    paint: Callable
    frames: int = 48


@dataclass(frozen=True)
class Dressing:
    # Left, top, width and height of the ground layer, in native pixels
    # about the scene's ground anchor.
    area: tuple[int, int, int, int] | None = None
    ground: Callable | None = None
    parts: tuple[Part, ...] = ()


class Ground(Paint):
    """The flat painter on a work area of its own, about the scene's anchor."""

    def __init__(self, area, density):
        self.left, self.top, self.width, self.rows = area
        self.d = density
        self.scale = 1.0
        self.origin = (0, 0, 0)
        self.mirror = None
        size = self.width * density, self.rows * density
        self.image = Image.new("RGBA", size)
        self.height = Image.new("L", size)
        self.stand = Image.new("I", size)
        self.pen = ImageDraw.Draw(self.image)
        self.heights = ImageDraw.Draw(self.height)
        self.stands = ImageDraw.Draw(self.stand)
        self.footing = [0, False]
        self.cast = None

    def xy(self, x, y):
        if self.mirror is not None:
            x = 2 * self.mirror - x
        ox, oy, _ = self.origin
        return (
            round((ox + x * self.scale - self.left) * self.d),
            round((oy + y * self.scale - self.top) * self.d),
        )

    def shape(self, method, pts, fill, z, width=0):
        # A translucent stain must tint the marks beneath it. Drawing RGBA
        # directly would replace them.
        if isinstance(fill, str) or len(fill) < 4 or fill[3] == 255:
            return super().shape(method, pts, fill, z, width)
        layer = Image.new("RGBA", self.image.size)
        kwargs = (
            {"width": max(1, round(width * self.scale * self.d))}
            if method == "line"
            else {}
        )
        getattr(ImageDraw.Draw(layer), method)(
            [self.xy(x, y) for x, y in pts], fill=fill, **kwargs
        )
        self.image.alpha_composite(layer)

    def wash(self, pts, fill, blur):
        """A soft-edged stain: trodden earth, pale stubble, a scorch mark."""
        layer = Image.new("RGBA", self.image.size)
        ImageDraw.Draw(layer).polygon([self.xy(x, y) for x, y in pts], fill=fill)
        radius = blur * self.d
        alpha = layer.getchannel("A").filter(ImageFilter.GaussianBlur(radius))
        solid = Image.new("RGBA", self.image.size, fill[:3] + (255,))
        solid.putalpha(alpha)
        self.image.alpha_composite(solid)

    def band(self, outer, inner, fill):
        """The ground between two closed outlines, such as a trodden ring."""
        layer = Image.new("RGBA", self.image.size)
        pen = ImageDraw.Draw(layer)
        pen.polygon([self.xy(x, y) for x, y in outer], fill=fill)
        pen.polygon([self.xy(x, y) for x, y in inner], fill=(0, 0, 0, 0))
        self.image.alpha_composite(layer)

    def ring(self, x, y, rx, ry, steps=40):
        return [
            (
                x + rx * math.cos(math.tau * i / steps),
                y + ry * math.sin(math.tau * i / steps),
            )
            for i in range(steps)
        ]


def anchor(site, terrain):
    """The ground anchor of a site in metres, as `encounters.bake` places it."""
    from raster import ground, project
    from venue_survey import pixel

    if all(-999.5 <= c < 999.5 for c in site):
        point = project(*site, ground(terrain, *site))
    else:
        point = pixel(site)
    return [round(float(c) * 8) / 8 for c in point]


def survey(point, site, terrain, depth, xs, ys):
    """Support height and the surveyed foreground over native columns and rows."""
    from raster import ground

    density = depth.shape[1] / WIDTH
    xx = np.floor(xs * density).astype(int)
    yy = np.floor(ys * density).astype(int)
    if (
        xx[0] >= 0
        and yy[0] >= 0
        and xx[-1] < depth.shape[1]
        and yy[-1] < depth.shape[0]
    ):
        return ground(terrain, *site), depth[np.ix_(yy, xx)]
    from venue_survey import elevation, foreground

    u, v = point
    return elevation(u, v), foreground(u, v, xs - u, ys - v)


def ground_art(dressing, point, site, terrain, depth):
    """The lit ground layer at close density, clipped by roofs and crowns."""
    fine = 2 * GROUND_CLOSE
    p = Ground(dressing.area, fine)
    dressing.ground(p)
    axis = lambda start, count: start + (np.arange(count * fine) + 0.5) / fine
    z, foreground = survey(
        point,
        site,
        terrain,
        depth,
        axis(point[0] + p.left, p.width),
        axis(point[1] + p.top, p.rows),
    )
    rgba = np.array(p.image)
    rgba[foreground > z + np.asarray(p.height) / 32.0 + 0.20] = 0
    art = sun.graded(Image.fromarray(rgba), p.stand, fine)
    lit = sun.shaded(art, *p.shade(), foreground <= z + 0.20)
    size = p.width * GROUND_CLOSE, p.rows * GROUND_CLOSE
    return lit.resize(size, Image.Resampling.LANCZOS)


def save_ground(folder, key, image, point, area):
    """Write both tiers and return the scene's decor entries."""
    left, top, width, rows = area
    # Soft stains dominate the file through their alpha plane. A few steps
    # of opacity read as poster contours, like the actors' sun shadows.
    step = 255 / (GROUND_ALPHA - 1)

    def stepped(picture):
        alpha = picture.getchannel("A").point(lambda v: round(round(v / step) * step))
        picture.putalpha(alpha)
        return picture

    base = image.resize(
        (width * GROUND_BASE, rows * GROUND_BASE), Image.Resampling.LANCZOS
    )
    stepped(base).save(folder / "ground.webp", quality=76, method=6)
    stepped(image)
    path = folder / "ground-close.webp"
    for quality in range(84, 34, -6):
        image.save(path, quality=quality, alpha_quality=70, method=6)
        if path.stat().st_size <= GROUND_BYTES:
            break
    else:
        raise ValueError(f"{key}: the close ground layer exceeds {GROUND_BYTES} bytes")
    box = {
        "left": point[0] + left,
        "top": point[1] + top,
        "width": width,
        "height": rows,
    }
    return {
        "decor": box,
        "decorDensity": GROUND_BASE,
        "translucentDecor": True,
        "decorTiles": [{"path": f"{FOLDER}/{key}/{path.name}", **box}],
    }


def art_bounds(point, art):
    return [
        math.floor(point[0] - AX + art[0]) - 1,
        math.floor(point[1] - AY + art[1]) - 1,
        math.ceil(point[0] - AX + art[2]) + 1,
        math.ceil(point[1] - AY + art[3]) + 1,
    ]


def tiers(folder, prefix, key, point, high, art, seconds):
    """Publish a baked cycle at three densities and return its bounds and loop."""
    details = []
    count = len(high)
    bounds = art_bounds(point, art)
    close = high[0].width // SIZE
    for density, suffix in ((close, "close"), (MIDDLE, "mid"), (BASE, "actors")):
        frames = (
            high
            if density == close
            else [
                frame.resize((SIZE * density,) * 2, Image.Resampling.LANCZOS)
                for frame in high
            ]
        )
        path = folder / f"{suffix}.rgba.webp"
        rect = sheet(
            frames,
            path,
            compact=count > 1,
            palette=density == BASE,
            share_frames=count > 1,
        )
        if density != BASE:
            details.append(
                {
                    "scale": density // BASE,
                    "columns": COLS,
                    "groups": [
                        {
                            "first": 0,
                            "count": 1,
                            "bounds": bounds,
                            "art": f"{prefix}/{path.name}",
                            "frame": rect,
                        }
                    ],
                }
            )
    return bounds, {
        "fixed": True,
        "cell": SIZE * BASE,
        "columns": COLS,
        "density": BASE,
        "anchorX": AX * BASE,
        "anchorY": AY * BASE,
        "positionScale": 8,
        "frame": rect,
        "routes": [
            {
                "id": key,
                "point": point,
                "offset": 0,
                "length": count,
                "period": seconds,
                "phase": 0,
            }
        ],
        "details": details[::-1],
    }


def pack(folder, key, loops):
    """Join the sheets of all cells into one file per tier.

    The cells of a scene always load together. One request per tier instead
    of one per cell keeps the opening view of the town cheap to host.
    """
    for suffix in ("actors", "mid", "close"):
        data = bytearray()
        for name, loop in loops.items():
            path = folder / name / f"{suffix}.rgba.webp"
            art = path.read_bytes()
            part = f"{FOLDER}/{key}/{suffix}.pack#{len(data)},{len(art)}.rgba.webp"
            data += art
            path.unlink()
            if suffix == "actors":
                loop["sheetPath"] = part
                continue
            for detail in loop["details"]:
                group = detail["groups"][0]
                if group["art"].endswith(f"/{name}/{path.name}"):
                    group["art"] = part
        if data:
            (folder / f"{suffix}.pack").write_bytes(data)
    for name in loops:
        (folder / name).rmdir()


def union(boxes):
    return [
        pick(edge) for pick, edge in zip((min, min, max, max), zip(*boxes), strict=True)
    ]


def bake(destination, key, dressing, point, site, seconds, terrain, depth):
    """Bake one scene's ground layer and companion cells.

    Returns the decor entries for the scene's own loop, the loops of the
    companion cells by name, and the bounds that load the whole dressing.
    """
    from neighbourhood import baked_frames

    folder = destination / FOLDER / key
    folder.mkdir(parents=True, exist_ok=True)
    decor, boxes, loops = {}, [], {}
    if dressing.ground:
        image = ground_art(dressing, point, site, terrain, depth)
        decor = save_ground(folder, key, image, point, dressing.area)
        box = decor["decor"]
        boxes.append(
            [
                box["left"],
                box["top"],
                box["left"] + box["width"],
                box["top"] + box["height"],
            ]
        )
    for part in dressing.parts:
        place = tuple(c + d for c, d in zip(site, part.offset))
        spot = anchor(place, terrain)

        def paint(_kind, phase, _shade, density, artist=part.paint):
            p = Paint(density)
            artist(p, phase)
            return p

        name = f"{key}-{part.name}"
        high, visible, art = baked_frames(
            name, spot, place, 0, terrain, depth, paint=paint, frames=part.frames
        )
        if visible < 0.99:
            raise ValueError(f"{name} lost its open site")
        cell = folder / part.name
        cell.mkdir(exist_ok=True)
        bounds, loop = tiers(
            cell, f"{FOLDER}/{key}/{part.name}", name, spot, high, art, seconds
        )
        loops[part.name] = loop
        boxes.append(bounds)
        print(" ", name, spot, bounds, visible)
    pack(folder, key, loops)
    return decor, loops, union(boxes) if boxes else None
