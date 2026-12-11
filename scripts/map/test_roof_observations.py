"""Roof fields must remain inside their reviewed outlines in the survey."""

import unittest
from itertools import combinations

import numpy as np
from roof_arrays import array_meshes
from roof_observations import observed_meshes, rectangles
from shapely import Point, Polygon


class RoofObservationTest(unittest.TestCase):
    def test_native_image_witnesses(self):
        # 20 cm DOP20. The tiled house, long farm roof and industrial
        # rooflight each have a visible rectangular insert at this point.
        meshes = observed_meshes()
        for seed, face, point in [
            (965416121, 1, (482, -132)),
            (3341942208, 5, (-338, 2348)),
            (83382355, 11, (414, 614)),
        ]:
            backs = meshes[seed][face][0][0].reshape(-1, 4, 2)
            self.assertTrue(any(Polygon(b).contains(Point(point)) for b in backs))
        # Tree shadow on a pale roof, EPSG:25832 566065/5293813–566094/5293843.
        self.assertNotIn(2780276664, meshes)
        self.assertFalse(meshes.keys() & array_meshes().keys())

    def test_shadows_and_gaps_are_not_merged_into_a_field(self):
        image = np.full((32, 90, 3), [180, 118, 90], np.int16)
        image[6:26, 5:25] = [60, 67, 83]
        image[6:26, 35:55] = [102, 110, 125]
        image[6:26, 65:85] = [102, 110, 125]
        fields = list(rectangles(image, np.ones(image.shape[:2], bool)))
        self.assertEqual(len(fields), 2)
        self.assertTrue(all(corners[:, 0].min() > 8 for _, corners in fields))

    def test_no_overlapping_rectangles_or_detached_dividers(self):
        for faces in observed_meshes().values():
            for layers in faces.values():
                panels = [Polygon(p) for p in layers[0][0].reshape(-1, 4, 2)]
                for a, b in combinations(panels, 2):
                    self.assertFalse(a.overlaps(b))
                for xy, triangles, _, _ in layers[1:]:
                    for tri in xy[triangles]:
                        self.assertTrue(
                            any(p.buffer(0.001).covers(Polygon(tri)) for p in panels)
                        )
