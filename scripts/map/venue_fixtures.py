"""Static DOP20-fitted surfaces in local east/north metres for two venue scenes."""

import numpy as np
from PIL import Image
from raster import SCALE, D, triangle
from shopping import DECOR_DENSITY, save_decor_tiles
from venue_survey import elevation, foreground, pixel


class Fixtures:
    def __init__(self):
        self.faces = []

    def face(self, xy, colour, lift=0.1):
        uv = np.array([pixel(p) for p in xy])
        z = np.array([elevation(u, v) for u, v in uv]) + lift
        uv[:, 1] -= lift * D * SCALE
        self.faces.append((np.column_stack([uv, z, np.zeros(len(z))]), colour))

    def strip(self, a, b, width, colour, lift=0.1):
        a, b = np.array(a), np.array(b)
        dx, dy = b - a
        across = np.array([-dy, dx]) * (width / (2 * np.hypot(dx, dy)))
        self.face([a - across, b - across, b + across, a + across], colour, lift)

    def save(self, scene):
        vertices = np.vstack([v for v, _ in self.faces])
        left, top = np.floor(vertices[:, :2].min(axis=0) - 2).astype(int).tolist()
        right, bottom = np.ceil(vertices[:, :2].max(axis=0) + 2).astype(int).tolist()
        width, height = right - left, bottom - top
        density = DECOR_DENSITY
        x = (np.arange(width * density) + 0.5) / density
        y = (np.arange(height * density) + 0.5) / density
        depth = foreground(left, top, x, y)
        rgb = np.zeros((*depth.shape, 3), np.uint8)
        for points, colour in self.faces:
            p = points.copy()
            p[:, :2] = (p[:, :2] - [left, top]) * density
            for i in range(1, len(p) - 1):
                triangle(
                    rgb,
                    depth,
                    p[[0, i, i + 1]],
                    np.array(tuple(bytes.fromhex(colour)), float),
                )
        rgba = Image.fromarray(np.dstack((rgb, np.uint8(rgb.any(axis=2)) * 255)))
        scene.bounds.append([left, top, right, bottom])
        return {
            "decor": {"left": left, "top": top, "width": width, "height": height},
            "decorTiles": save_decor_tiles(
                scene.folder, rgba, left, top, width, height
            ),
            "decorDensity": 2,
        }


def swimming_pool():
    fixtures = Fixtures()
    along = np.array([0.324, -0.946])
    across = np.array([0.946, 0.324])
    centre = np.array([-273.6, 1022.5])

    def at(lane, metres):
        return centre + across * lane + along * metres

    for w, h, colour, lift in [
        (16, 28, "d0c8b3", 0.08),
        (13.1, 25.6, "e5e2ce", 0.1),
        (12.5, 25, "91cacc", 0.12),
    ]:
        fixtures.face(
            [
                at(-w / 2, -h / 2),
                at(w / 2, -h / 2),
                at(w / 2, h / 2),
                at(-w / 2, h / 2),
            ],
            colour,
            lift,
        )
    for lane in (-4.65, -1.55, 1.55, 4.65):
        fixtures.strip(at(lane, -11), at(lane, 11), 0.18, "628e9b", 0.14)
        for end in (-11, 11):
            fixtures.strip(
                at(lane - 0.48, end), at(lane + 0.48, end), 0.15, "628e9b", 0.14
            )
    return fixtures


def basin_bridges():
    fixtures = Fixtures()
    # The long axis of each arm follows its visible orientation in DOP20;
    # short crosspieces suggest the handrails at the two-density base tier.
    for a, b, w in [
        ((442, -1010), (453, -1004), 0.98),
        ((442, -1010), (439, -1020), 0.62),
        ((474, -1006), (475, -1014), 0.84),
        ((461, -984), (458, -998), 1.05),
        ((456, -970), (489, -976), 1.2),
    ]:
        fixtures.strip(a, b, w + 0.27, "858980", 0.39)
        fixtures.strip(a, b, w, "c6c6b7", 0.45)
        vec = np.array(b) - a
        rail = np.array([-vec[1], vec[0]]) * (w * 0.48 / np.linalg.norm(vec))
        for sign in (-1, 1):
            fixtures.strip(a + sign * rail, b + sign * rail, 0.09, "929b94", 1.24)
    return fixtures
