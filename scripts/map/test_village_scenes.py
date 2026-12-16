"""Verify the painted handoffs and their space on the surveyed ground."""

import gzip
import json
import unittest

import numpy as np
from cafe_dressing import TERRACE
from ground_surfaces import surfaces
from neighbourhood import CLOSE
from neighbourhood_art import AX, AY, Paint
from PIL import ImageColor
from region_sources import inverse
from roads import ROAD
from scene_dressing import metres
from shapely import LineString, MultiPoint, Polygon
from sources import ROOT
from village_scenes import (
    PAGE,
    PETAL,
    SCENES,
    SILK,
    STRAWBERRY,
    ice_cream,
    petal_shower,
    sheet_music,
)


def poses(draw):
    for frame in range(48):
        p = Paint(CLOSE)
        draw(p, frame / 48)
        yield p


def points(mask):
    return np.argwhere(mask)[:, ::-1] / CLOSE - (AX, AY)


def colour(p, tone):
    return points(
        (np.asarray(p.image)[:, :, :3] == ImageColor.getrgb(tone)).all(axis=2)
    )


def footprint(site, draw):
    # Include every shadow, shoe, chair leg and trailing petal near the ground.
    masks = [
        (np.asarray(p.image)[:, :, 3] > 0) & (np.asarray(p.height) <= 4)
        for p in poses(draw)
    ]
    offsets = points(np.logical_or.reduce(masks))
    xy = np.array([inverse(x, y, 0) for x, y in offsets]) - inverse(0, 0, 0)
    return MultiPoint(xy + site).convex_hull


class VillageScenes(unittest.TestCase):
    def test_sites_fit_the_paving_or_grass_and_leave_the_paths_open(self):
        with gzip.open(ROOT / "data/osm/region.json.gz") as source:
            roads = [
                (LineString(rings[0]), ROAD[tags["highway"]] / 2)
                for tags, rings in json.load(source)
                if tags.get("highway") in ROAD
            ]
        records, index = surfaces()
        for key, _, _, site, _, draw in SCENES:
            with self.subTest(scene=key):
                patch = footprint(site, draw)
                nearby = [
                    Polygon(rings[0], rings[1:])
                    for _, rings in (records[i] for i in index.query(patch))
                ]
                if draw == ice_cream:
                    patio = Polygon([np.add(site, metres(*xy)) for xy in TERRACE])
                    self.assertTrue(patio.covers(patch))
                elif draw == petal_shower:
                    self.assertFalse(any(area.intersects(patch) for area in nearby))
                else:
                    self.assertTrue(any(area.covers(patch) for area in nearby))
                self.assertGreater(
                    min(path.distance(patch) - r for path, r in roads), 0.6
                )

    def test_sheet_lifts_off_covers_the_tuba_player_then_slides_back(self):
        page = np.array([colour(p, PAGE).mean(axis=0) for p in poses(sheet_music)])
        self.assertLess(page[:, 1].min(), page[0, 1] - 3.8)
        over_face = np.linalg.norm(page - (3.3, -4.95), axis=1) < 0.12
        self.assertGreaterEqual(over_face.sum(), 6)
        self.assertLess(page[:, 1].argmin(), np.flatnonzero(over_face)[0])
        self.assertLess(np.linalg.norm(page[-1] - page[0]), 0.1)
        # In particular, the page must not teleport when the hand lets go.
        self.assertLess(np.linalg.norm(np.diff(page[27:], axis=0), axis=1).max(), 0.6)

    def test_petals_leave_the_child_settle_in_silver_hair_and_fall(self):
        crown = []
        heights = []
        for p in poses(petal_shower):
            petals = colour(p, PETAL)
            heights.append(petals[:, 1].min())
            hair = colour(p, "#ded8cd")
            top = hair[(hair[:, 1] < -5.6) & (hair[:, 0] < 2)]
            touching = np.linalg.norm(petals - top.mean(axis=0), axis=1) < 0.52
            if touching.sum() > 5:
                crown.append(petals[touching, 0].mean())
        self.assertGreater(min(heights[:7]), 0)
        self.assertLess(min(heights), -8)
        self.assertGreaterEqual(len(crown), 4)
        self.assertGreater(np.ptp(crown), 0.35)
        self.assertGreater(min(heights[-5:]), 0)

    def test_ice_cream_splits_at_contact_and_napkin_removes_only_the_dab(self):
        gaps = []
        wipes = []
        for p in poses(ice_cream):
            pink = colour(p, STRAWBERRY)
            self.assertGreater(len(pink), 45)
            gaps.append(np.diff(np.sort(pink[:, 0])).max())
            wipes.append(np.linalg.norm(colour(p, SILK) - (-0.78, -3.62), axis=1).min())
        separate = np.flatnonzero(np.array(gaps) > 0.6)
        self.assertGreaterEqual(len(separate), 10)
        self.assertTrue(np.all(np.diff(separate) == 1))
        self.assertLess(wipes[separate[-1] + 1], 0.15)
        self.assertGreater(wipes[-1], 1)
