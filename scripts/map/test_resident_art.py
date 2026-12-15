"""Visual and spatial regressions for the atlas-wide reusable figures."""

import json
import unittest
from unittest.mock import patch

import numpy as np
from atlas_resident_art import ART, published_reactions
from atlas_residents import fits_surface
from PIL import Image
from raster import SCALE, D
from resident_reactions import KINDS, REACTION_FRAMES
from shapely import STRtree, box
from sources import ROOT


def reaction_frames(info, style, density):
    """Alpha of every reaction pose, by window code, in the 12 px resident frame."""
    sheet_info = info["reactions"][str(style)]
    left, top, width, height = sheet_info[str(density)]
    with Image.open(ART / f"{style}r-{density}.rgba.webp") as image:
        sheet = np.asarray(image.convert("RGBA"))
    assert sheet.shape[:2] == (
        height * len(sheet_info["codes"]),
        width * info["reactionFrames"],
    )
    size = 12 * density
    rows = {}
    for j, code in enumerate(sheet_info["codes"]):
        frames = []
        for i in range(info["reactionFrames"]):
            canvas = np.zeros((size, size, 4), np.uint8)
            canvas[top : top + height, left : left + width] = sheet[
                j * height : (j + 1) * height, i * width : (i + 1) * width
            ]
            frames.append(canvas)
        rows[code] = frames
    return rows


class ResidentArtTests(unittest.TestCase):
    def test_wildlife_sizes_in_the_delivered_close_sheet(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())

        def silhouette(style):
            # First pose at 12×. Restore the crop to the resident's native
            # frame and ignore translucent shadows beneath the feet.
            left, top, width, height = info["crops"]["12"][style]
            with Image.open(ART / f"{style}-12.rgba.webp") as image:
                alpha = np.asarray(image.crop((0, 0, width, height)))[:, :, 3]
            y, x = np.where(alpha > 127)
            return (x + left) / 12 - 5, (y + top) / 12 - 8

        def span(samples, low, high):
            metres = np.ptp(samples) / SCALE
            self.assertGreater(metres, low)
            self.assertLess(metres, high)

        # Side-on lengths, with room for rounding at 12 samples/native px.
        fox, _ = silhouette(15)
        span(fox, 0.9, 1.4)
        hare, upright = silhouette(12)
        span(hare, 0.43, 0.70)
        self.assertLess(np.ptp(upright) / (SCALE * D), 0.65)  # includes ears
        x, y = silhouette(14)
        span(x[(x < 0) & (y <= 0.35)], 0.39, 0.56)  # left grebe above its wake
        x, y = silhouette(7)
        span(x[(x > 2.6) & (y > -0.75)], 0.09, 0.18)  # robin beside feeder
        for style, above in ((8, -3.6), (13, -2)):
            x, y = silhouette(style)
            span(x[(x > 1.8) & (y < above)], 0.04, 0.12)  # open butterfly

    def test_paved_anchor_is_not_enough_for_a_sweeping_scene(self):
        # The broom reaches east and south of the anchor in this projection.
        with patch(
            "atlas_residents.hardstanding", return_value=STRtree([box(0, 0, 5, 5)])
        ):
            self.assertTrue(fits_surface(np.array([2, 2]), 2))
            self.assertFalse(fits_surface(np.array([4.75, 2]), 2))
            self.assertFalse(fits_surface(np.array([2, 0.3]), 2))
            # The gardener can stand in grass with the bed crossing the drive.
            self.assertFalse(fits_surface(np.array([-0.25, 2]), 1))
            self.assertTrue(fits_surface(np.array([-2, 2]), 1))

    def test_detail_and_overview_keep_the_same_subject_at_the_same_anchor(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())
        count = info["baseFrames"]
        with Image.open(ART / "base.rgba.webp") as image:
            base = np.asarray(image)[:, :, 3]
        n = base.shape[1] // count
        for density, crops in info["crops"].items():
            for style, (x, y, w, h) in enumerate(crops):
                with self.subTest(density=density, style=style):
                    with Image.open(ART / f"{style}-{density}.rgba.webp") as image:
                        detail = np.asarray(image)[:, :, 3]
                    self.assertEqual(detail.shape, (h, w * info["detailFrames"]))
                    for i, pose in enumerate(
                        np.split(detail, info["detailFrames"], axis=1)
                    ):
                        self.assertGreater(pose.max(), 200)
                        if i % (info["detailFrames"] // count):
                            continue
                        j = i * count // info["detailFrames"]
                        overview = base[
                            style * n : (style + 1) * n, j * n : (j + 1) * n
                        ]

                        def centre(alpha):
                            return np.average(
                                np.indices(alpha.shape)[::-1].reshape(2, -1) + 0.5,
                                axis=1,
                                weights=alpha.ravel(),
                            )

                        delta = (centre(pose) + [x, y]) / int(density) - centre(
                            overview
                        ) / 2
                        self.assertLess(np.linalg.norm(delta), 0.18)

    def test_a_reaction_opens_on_the_first_pose_of_the_gesture_it_interrupts(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())
        self.assertEqual(info["reactionFrames"], REACTION_FRAMES)
        for style in info["reactions"]:
            for density in (6, 12):
                left, top, width, height = info["crops"][str(density)][int(style)]
                with Image.open(ART / f"{style}-{density}.rgba.webp") as image:
                    strip = np.asarray(image.convert("RGBA"))
                rest = np.zeros((12 * density, 12 * density, 4), np.uint8)
                rest[top : top + height, left : left + width] = strip[:, :width]
                for code, frames in reaction_frames(info, style, density).items():
                    with self.subTest(style=style, density=density, code=code):
                        visible = rest[:, :, 3] > 0
                        self.assertTrue(
                            (frames[0][:, :, 3] > 0).tolist() == visible.tolist()
                        )
                        self.assertTrue((frames[0][visible] == rest[visible]).all())
                        # The last pose has all but returned: a small step remains.
                        moved = (frames[-1][:, :, 3] > 127) != (rest[:, :, 3] > 127)
                        self.assertLess(moved.mean(), 0.02)
                        held = frames[len(frames) // 2]
                        changed = (held[:, :, 3] > 127) != (rest[:, :, 3] > 127)
                        self.assertGreater(changed.sum(), 0.4 * density * density)

    def test_every_published_window_has_its_row_of_artwork(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())
        published = published_reactions()
        self.assertEqual(
            {int(style): sheet["codes"] for style, sheet in info["reactions"].items()},
            published,
        )
        self.assertGreater(len(published), 10)

    def test_greeting_arm_rises_on_the_side_of_the_event(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())
        wave = KINDS.index("wave")
        # Single figures whose arm on either side is free to greet.
        for style in (0, 4, 10):
            rows = reaction_frames(info, style, 12)
            rest = rows[2 * wave][0][:, :, 3] > 127
            head = np.flatnonzero(rest.any(axis=1))[0]
            reach = {}
            for side, code in ((-1, 2 * wave), (1, 2 * wave + 1)):
                held = rows[code][REACTION_FRAMES // 2][:, :, 3] > 127
                new = held & ~rest
                xs = np.nonzero(new[: head + 18])[1]  # arm and hand beside the head
                self.assertGreater(len(xs), 30, (style, side))
                reach[side] = xs.mean()
            self.assertLess(reach[-1] + 12, reach[1], style)

    def test_startled_animals_keep_their_size_and_turn_to_the_noise(self):
        info = json.loads((ROOT / "src/data/resident-art.json").read_text())
        startle = 2 * KINDS.index("startle")
        fox = reaction_frames(info, 15, 12)
        for code in (startle, startle + 1):
            for frame in fox[code]:
                _, x = np.nonzero(frame[:, :, 3] > 127)
                self.assertGreater(np.ptp(x) / 12 / SCALE, 0.85)
                self.assertLess(np.ptp(x) / 12 / SCALE, 1.4)

        # The dark nose leads: left of the body when the noise comes from the left.
        def nose(frame):
            dark = (frame[:, :, :3].sum(axis=2) < 260) & (frame[:, :, 3] > 200)
            body = frame[:, :, 3] > 200
            head_rows = np.flatnonzero(body.any(axis=1))[:14]
            return np.nonzero(dark[head_rows])[1].mean() - np.nonzero(body)[1].mean()

        held = REACTION_FRAMES // 2
        self.assertLess(nose(fox[startle][held]), -6)
        self.assertGreater(nose(fox[startle + 1][held]), 6)
        hare = reaction_frames(info, 12, 12)
        for code in (startle, startle + 1):
            heights = [
                np.ptp(np.nonzero(frame[:, :, 3] > 127)[0]) / 12 / (SCALE * D)
                for frame in hare[code]
            ]
            # Sitting up on its haunches, ears included.
            self.assertGreater(max(heights), min(heights) + 0.08)
            self.assertLess(max(heights), 0.80)
