"""Measure contacts and clearances on the exported school scenes."""

import json
import unittest

import numpy as np
import school_grounds
from keeper_dressing import BALL
from neighbourhood_art import AY, INK, SKINS, Paint, person
from PIL import Image
from pose_stream import read_poses
from realschule import LEMON, PAPER, ROPE
from region_sources import inverse
from shapely import LineString, Point, Polygon, union_all
from sources import OSM, ROOT
from test_encounter_art import LOOPS, frames, painted, sheet_frames
from venue_survey import SPAN, cell, elevation, world


def pixels(key, frame, colour=None, *, base=False):
    """Native coordinates relative to the feet, independent of sheet cropping."""
    loop = LOOPS[key]
    detail = loop["details"][-1]
    crop = loop["frame"] if base else detail["groups"][0]["frame"]
    scale = 1 if base else detail["scale"]
    y, x = np.where(frame[..., 3] > 160 if colour is None else painted(frame, colour))
    return tuple(
        ((coords + crop[edge]) / scale - loop[anchor]) / loop["density"]
        for coords, edge, anchor in ((x, "left", "anchorX"), (y, "top", "anchorY"))
    )


def patch(zoom, x, y):
    u, v = (int(p * 2 ** (zoom - 2)) for p in (x, y))
    path = ROOT / f"public/map/region/{zoom}/{u // 512}/{v // 512}.webp"
    with Image.open(path) as tile:
        i, j = u % 512, v % 512
        return np.asarray(tile.crop((i - 2, j - 2, i + 3, j + 3)), float)


class School(unittest.TestCase):
    def test_south_wing_west_end_has_terrace_glazing_and_external_stairs(self):
        # The school's drone view shows a flat glazed frontage above the deck.
        # The projection to its south is a flight of stairs to the first floor.
        panes, treads = [], []
        for points, _ in school_grounds.details():
            u, v, z, _ = points.T
            x, y = inverse(u, v, z)
            # West of the surveyed wall from (820.98, -34.42) to (819.65, -5.5).
            west = 820.98 - (y + 34.42) * 1.33 / 28.92 - x
            if not (0 < west.mean() < 4 and z.max() < 20):
                continue
            if -23 < y.mean() < -12:
                self.assertLess(west.max(), 0.5)
                if 13.9 < z.min() < 14.3 and 16.3 < z.max() < 17.2:
                    panes.extend(y)
            if (
                -32 < y.mean() < -24
                and np.ptp(west) > 1
                and np.ptp(y) < 0.5
                and np.ptp(z) < 0.01
            ):
                treads.append((y.mean(), z.mean()))
        self.assertGreater(len(panes), 4)
        self.assertAlmostEqual(np.ptp(panes), 11.6, delta=0.6)
        self.assertGreater(len(treads), 12)
        heights = np.array(sorted(treads))[:, 1]
        self.assertTrue(np.all(np.diff(heights) > 0))
        self.assertAlmostEqual(heights[0], 13.8, delta=0.2)
        self.assertAlmostEqual(heights[-1], 17, delta=0.2)

    def test_albert_schweitzer_green_roof_and_five_skylights(self):
        for zoom in (2, 3):
            with self.subTest(zoom=zoom):
                _, green, blue = patch(zoom, 5193, 730).mean((0, 1))
                self.assertGreater(green - blue, 30)
                for x, y in (
                    (5209, 742),
                    (5207, 730),
                    (5220, 734),
                    (5230, 734),
                    (5247, 732),
                ):
                    self.assertGreater(patch(zoom, x, y)[:, :, 2].max() - blue, 90)

    def test_south_windows_do_not_cover_their_own_transoms_at_close_zoom(self):
        # Flatten the published panes on the 27 m south wall into wall coordinates.
        # Overlapping panes at equal depth flicker even if the raster looks fine.
        wall = LineString([(919.9, -114.7), (946.7, -110.1)])
        glass, transoms = [], []
        for points, _, colour, *_ in cell(10, 1)[0]:
            if colour not in ([80, 107, 118], [147, 181, 188]):
                continue
            u, v, z, _ = np.reshape(points, (-1, 4)).T
            x, y = inverse(u + 10 * SPAN, v + SPAN, z)
            if wall.distance(Point(x.mean(), y.mean())) < 0.4:
                panes = glass if colour == [80, 107, 118] else transoms
                panes.append(Polygon(np.column_stack((x, z))))
        lower, upper = union_all(glass), union_all(transoms)
        self.assertGreater(lower.area, 20)
        self.assertGreater(upper.area, 7)
        self.assertLess(lower.intersection(upper).area, 0.01)

    def test_overview_keeps_the_track_courts_and_solar_roof(self):
        # Sample fixed native landmarks in the published raster pyramid, including
        # the level used as fallback when the close-up geometry cannot load.
        for zoom in range(-1, 4):
            with self.subTest(zoom=zoom):
                for x, y in ((4384, 764), (4683, 926)):
                    red, green, _ = patch(zoom, x, y).mean((0, 1))
                    self.assertGreater(red - green, 15)
                red, green, blue = patch(zoom, 4793, 873).mean((0, 1))
                self.assertGreater(red, 200)
                self.assertGreater(green - blue, 25)
                red, _, blue = patch(zoom, 4849, 584).mean((0, 1))
                self.assertGreater(blue - red, 25)
                if zoom >= 2:
                    # Pale chalk over the grass near the centre circle.
                    self.assertGreater(patch(zoom, 4473, 836)[:, :, 2].max(), 145)

    def test_loading_backdrop_matches_the_school_in_the_regional_tiles(self):
        # The backdrop is a second, lossy encoding of the zoom -3 tiles.
        # At this scale the campus spans about 30 by 15 pixels.
        left, top, *_ = json.loads((ROOT / "src/data/footprint.json").read_text())[
            "bounds"
        ]
        folder = ROOT / "public/map"
        with Image.open(folder / "region/-3/0/0.webp") as tile:
            campus = np.asarray(tile.crop((131, 16, 161, 31)), float)
        # A stale tile and stale backdrop would also agree with each other.
        red, green, _ = campus[12, 15]  # red court
        self.assertGreater(red - green, 15)
        self.assertLess(campus[2, 20].mean(), 110)  # dark solar roof
        with Image.open(folder / "region-overview.webp") as backdrop:
            x, y = 131 - left // 32, 16 - top // 32
            area = backdrop.crop((x, y, x + 30, y + 15)).convert("RGB")
            self.assertLess(np.abs(campus - np.asarray(area)).mean(), 8)

    def test_paper_lands_on_hair_before_flying_back(self):
        poses = list(frames("realschule"))
        x, y = pixels("realschule", poses[21], PAPER)
        hx, hy = pixels("realschule", poses[21], SKINS[3][1])
        self.assertAlmostEqual(x.mean(), hx.mean(), delta=0.55)
        self.assertAlmostEqual(y.max(), hy.min(), delta=0.35)
        self.assertLess(y.min(), -6.2)
        for i in (0, -1):
            self.assertLess(pixels("realschule", poses[i], PAPER)[0].max(), -4)
        for i in (12, 36):
            self.assertLess(pixels("realschule", poses[i], PAPER)[1].mean(), -7)

        # After release the plane climbs immediately, without dipping first.
        x, y = np.array(
            [
                [axis.mean() for axis in pixels("realschule", pose, PAPER)]
                for pose in poses[33:38]
            ]
        ).T
        self.assertTrue(np.all(np.diff(y) < 0))
        self.assertLess(np.abs(np.diff(x)).max(), 1.05)

    def test_runner_masks_cover_both_passes_behind_the_west_net(self):
        folder = ROOT / "public/map/sportplatzrunde"
        poses = read_poses(folder / "actors.bin")
        codes = np.fromfile(folder / "models/frames.bin", dtype="<i2")
        for lap in np.split(poses, 2):
            # Negative model codes apply the clipped base silhouette at close zoom.
            masked = lap[codes[lap[:, 2]] < 0]
            west = [world(pt[:2] / 4) for pt in masked]
            self.assertGreater(sum(644 < x < 649 and -23 < y < -8 for x, y in west), 40)

    def test_glazing_above_the_sloping_schoolyard(self):
        panes = 0
        for coords, _, colour, *_ in cell(9, 1)[0]:
            if colour != [97, 123, 133]:
                continue
            panes += 1
            for u, v, z, _ in np.array(coords).reshape(-1, 4):
                self.assertGreater(z, elevation(9 * 512 + u, 512 + v))
        self.assertGreater(panes, 40)

    def test_rope_clears_the_shoes_on_three_jumps(self):
        poses = list(frames("pausenaufsicht"))
        heights = []
        for i in (0, 16, 32):
            x, y = pixels("pausenaufsicht", poses[i], ROPE)
            sx, sy = pixels("pausenaufsicht", poses[i], INK)
            sole = sy[abs(sx) < 2].max()
            heights.append(-sole)
            self.assertGreater(y[abs(x) < 0.3].mean(), sole)
            self.assertLess(pixels("pausenaufsicht", poses[i + 8], ROPE)[1].min(), -6.5)
        self.assertGreater(heights[-1], 2 * max(heights[:2]))

    def test_return_pass_clears_the_teachers_head(self):
        poses = list(frames("beinschuss"))
        x, y = pixels("beinschuss", poses[12], BALL)
        sx, sy = pixels("beinschuss", poses[12], INK)
        shoes = sx[(abs(sx) < 2) & (sy > -0.5)]
        self.assertLess(shoes.min(), x.min())
        self.assertGreater(shoes.max(), x.max())
        self.assertGreater(y.mean(), -0.8)
        x, y = pixels("beinschuss", poses[36], BALL)
        self.assertAlmostEqual(x.mean(), 0, delta=0.12)
        self.assertLess(y.max(), pixels("beinschuss", poses[36], SKINS[3][1])[1].min())

    def test_volleyball_touches_the_middle_pupil_twice(self):
        poses = list(frames("sandkoepfe"))
        for i in (12, 36):
            x, y = pixels("sandkoepfe", poses[i], LEMON)
            hx, hy = pixels("sandkoepfe", poses[i], SKINS[2][1])
            self.assertAlmostEqual(x.mean(), hx.mean(), delta=0.3)
            self.assertAlmostEqual(y.max(), hy.min(), delta=0.25)
            for neighbour in (i - 6, i + 6):
                self.assertLess(
                    pixels("sandkoepfe", poses[neighbour], LEMON)[1].max(), -9
                )

    def test_sports_groups_fit_inside_their_own_pitches(self):
        for key, surface in (("beinschuss", "grass"), ("sandkoepfe", "sand")):
            centre = Point(world(LOOPS[key]["routes"][0]["point"]))
            self.assertTrue(
                any(
                    Polygon(points).contains(centre.buffer(3.0))
                    for tags, points, _ in json.loads(OSM.read_text())
                    if tags.get("leisure") == "pitch" and tags.get("surface") == surface
                )
            )

    def test_child_and_teacher_match_the_shared_figure_at_both_densities(self):
        for density in (2, 12):
            reference = Paint(density)
            person(reference, 0, 0, 3)
            _, top, _, _ = reference.image.getbbox()
            adult = AY - top / density
            for key, scale in (("beinschuss", 1), ("sandkoepfe", 0.80)):
                base = density == LOOPS[key]["density"]
                detail = None if base else LOOPS[key]["details"][-1]
                frame = next(sheet_frames(key, detail))
                x, y = pixels(key, frame, base=base)
                self.assertAlmostEqual(-y[abs(x) < 1].min(), adult * scale, delta=0.5)
