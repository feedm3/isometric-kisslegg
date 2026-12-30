"""Architectural features measured against the public approaches in local metres."""

import unittest

import band_hall
import numpy as np
import sports_club
import town_hall
from shapely import MultiPoint, box
from venue_survey import elevation, pixel


def local_faces(model):
    for coordinates, *_ in model.faces:
        yield (coordinates - model.origin) @ model.axes.T


class PublicApproaches(unittest.TestCase):
    def test_town_hall_west_wall_and_street_side_of_sportheim_have_no_portal(self):
        # The town hall entrance faces Schlossstraße. Both team entrances
        # face the pitch in SG Kißlegg's site plan. A secondary staircase
        # or canopy here would project into the opposite approach.
        for model, approach in (
            (town_hall.town_hall(), box(-1.6, 6, -0.25, 11)),
            (sports_club.sports_club(), box(-7, -3.2, -3.8, -1.35)),
        ):
            for face in local_faces(model):
                if face[:, 2].min() < 4:
                    self.assertFalse(
                        approach.intersects(MultiPoint(face[:, :2]).convex_hull)
                    )

    def test_rehearsal_hall_stairs_rise_from_the_eastern_drive(self):
        model = band_hall.hall()
        steps = []
        for face in local_faces(model):
            x, y, z = face.T
            if z.max() > 3 or np.ptp(z) > 0.001 or np.ptp(y) < 1.4:
                continue
            self.assertGreater(x.min(), 11.6)
            steps.append((x.max(), y.mean(), z.mean()))
        steps.sort(reverse=True)
        self.assertGreaterEqual(len(steps), 5)
        heights = np.array(steps)[:, 2]
        self.assertTrue(np.all((np.diff(heights) > 0.12) & (np.diff(heights) < 0.2)))
        foot = model.origin + steps[0] @ model.axes
        self.assertAlmostEqual(foot[2], elevation(*pixel(foot[:2])), delta=0.21)
        self.assertGreater(heights[-1] - heights[0], 0.7)
