"""Pack deduplicated base poses and on-demand close models for an activity."""

import json
import math
import struct

import numpy as np
from cast_frames import arrange, reorder
from lossless_webp import save_lossless_webp
from PIL import Image
from pose_stream import write_poses
from raster import SCALE, D
from sources import ROOT
from venue_models import BASE, DETAIL, SIZE, artwork, base_art, cast
from venue_survey import check_parked_spaces, elevation, foreground
from world_time import WORLD_LOOP_SECONDS

COLUMNS = 8


class Scene:
    def __init__(self, key):
        self.key = key
        self.folder = ROOT / "public/map" / key
        self.folder.mkdir(exist_ok=True)
        self.frames, self.models = {}, {}
        self.codes, self.records, self.routes = [], bytearray(), []
        self.bounds = []
        self.fixtures = {}

    def track(self, name, period, poses, *, sample_period=None):
        start = len(self.records) // 6
        points = []
        axis = (np.arange(SIZE * BASE) + 0.5) / BASE - SIZE / 2
        for u, v, role, shade, heading, phase, lift in poses:
            # A quarter pixel still fits Zaisenhofen in signed 16-bit. Airfield
            # parking uses half pixels, as its native y exceeds 8191.
            scale = self.position_scale
            h = elevation(u, v) + lift
            v -= SCALE * D * lift
            x, y = round(u * scale), round(v * scale)
            points.append((u, v) if role else (np.nan, np.nan))
            mask_code = 0
            sprite = np.zeros((SIZE * BASE, SIZE * BASE, 4), np.uint8)
            if role:
                model = (role, shade, heading % 32, phase)
                rgba, z = base_art(*model)
                front = foreground(x / scale, y / scale, axis)
                clipped = (rgba[:, :, 3] > 0) & (z + h + 0.13 < front)
                sprite = rgba
                if clipped.any():
                    sprite = rgba.copy()
                    sprite[clipped] = 0
                if (sprite[:, :, 3] == 255).any():
                    code = self.models.setdefault(model, len(self.models)) + 1
                    mask_code = -code if clipped.any() else code
                else:
                    # Never leave a few shadow samples of a hidden figure.
                    sprite = np.zeros_like(sprite)
            frame = (sprite.tobytes(), mask_code)
            if frame not in self.frames:
                self.frames[frame] = len(self.frames)
                self.codes.append(mask_code)
            self.records.extend(struct.pack("<hhH", x, y, self.frames[frame]))
        self.routes.append(
            {
                "id": name,
                "offset": start,
                "length": len(points),
                "phase": 0,
                "period": period,
            }
        )
        if sample_period is not None:
            self.routes[-1]["samplePeriod"] = sample_period
        # Keep bounds along roads narrow instead of enabling a layer inside
        # the entire rectangle between the two stops.
        for group in range(0, len(points), 32):
            a = np.array(points[group : group + 33])
            a = a[np.isfinite(a[:, 0])]
            if not len(a):
                continue
            self.bounds.append(
                [
                    *np.floor(a.min(axis=0) - 17).astype(int).tolist(),
                    *np.ceil(a.max(axis=0) + 17).astype(int).tolist(),
                ]
            )

    @property
    def position_scale(self):
        return 2 if self.key == "venue-parking" else 4

    def save(self, focus, *, manifest=None, sheet_name="actors.webp"):
        def write(path, data):
            path.write_text(
                json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n"
            )

        n = BASE * SIZE
        # A vehicle hidden at every pose still needs its whole silhouette:
        # the browser cuts the shadow with the samples a clipped frame lacks.
        casts = {}
        for model, index in self.models.items():
            if solid := cast(*model):
                casts[index + 1] = solid
                frame = (base_art(*model)[0].tobytes(), index + 1)
                if frame not in self.frames:
                    self.frames[frame] = len(self.frames)
                    self.codes.append(index + 1)
        order, runs = arrange(self.codes, casts)
        sheets = list(self.frames)
        frames = [Image.frombytes("RGBA", (n, n), sheets[i][0]) for i in order]
        codes = [self.codes[i] for i in order]
        boxes = [f.getbbox() for f in frames if f.getbbox()]
        crop = (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        )
        w, h = crop[2] - crop[0], crop[3] - crop[1]
        sheet = Image.new("RGBA", (COLUMNS * w, math.ceil(len(frames) / COLUMNS) * h))
        for i, img in enumerate(frames):
            sheet.paste(img.crop(crop), (i % COLUMNS * w, i // COLUMNS * h))
        if sheet_name.endswith(".rgba.webp"):
            save_lossless_webp(sheet, self.folder / sheet_name)
        else:
            sheet.save(self.folder / sheet_name, lossless=True)
        write_poses(self.folder / "actors.bin", reorder(self.records, order))
        details = self.folder / "models"
        details.mkdir(exist_ok=True)
        (details / "frames.bin").write_bytes(
            np.array(codes, dtype="<i2").tobytes()
        )
        models = list(self.models)
        for i in range(0, len(models), COLUMNS):
            images = [
                Image.fromarray(artwork(*m, DETAIL)[0]) for m in models[i : i + COLUMNS]
            ]
            boxes = [im.getbbox() for im in images]
            n = SIZE * DETAIL
            l = min(min(b[0], n - b[2]) for b in boxes)
            t = min(min(b[1], n - b[3]) for b in boxes)
            strip = Image.new("RGBA", ((n - 2 * l) * COLUMNS, n - 2 * t))
            for j, im in enumerate(images):
                strip.paste(im.crop((l, t, n - l, n - t)), (j * (n - 2 * l), 0))
            save_lossless_webp(strip, details / f"{i // COLUMNS}.rgba.webp")
        write(
            manifest or ROOT / f"src/data/venues/{self.key}.json",
            {
                **self.fixtures,
                "cell": SIZE * BASE,
                "columns": COLUMNS,
                "density": BASE,
                "anchorX": SIZE * BASE // 2,
                "anchorY": SIZE * BASE // 2,
                "positionScale": self.position_scale,
                "sheetPath": f"{self.key}/{sheet_name}",
                "routes": self.routes,
                "frame": {"left": crop[0], "top": crop[1], "width": w, "height": h},
                "models": {
                    "folder": f"{self.key}/models",
                    "columns": COLUMNS,
                    "density": DETAIL,
                },
                **({"casts": runs} if runs else {}),
            },
        )
        merged = []
        for box in self.bounds:
            # Merge only adjacent/nearby extents. Long routes retain culling gaps.
            for other in merged:
                union = [
                    min(box[0], other[0]),
                    min(box[1], other[1]),
                    max(box[2], other[2]),
                    max(box[3], other[3]),
                ]
                if union[2] - union[0] < 230 and union[3] - union[1] < 180:
                    other[:] = union
                    break
            else:
                merged.append(box)
        print(
            self.key,
            len(self.records) // 6,
            "poses,",
            len(self.frames),
            "base frames,",
            len(models),
            "models",
            flush=True,
        )
        return {"point": focus, "bounds": merged}

    def parked(self, sites):
        check_parked_spaces(self.key, sites)
        for i, (u, v, shade, angle) in enumerate(sites):
            self.track(
                f"{self.key}-parked-{i}",
                WORLD_LOOP_SECONDS,
                [(u, v, "parked", shade, angle, 0, 0)],
            )
