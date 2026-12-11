"""Check georeferencing and the treatment of empty spaces in the reed survey."""

import unittest
import xml.etree.ElementTree as ET

from reed_survey import clipped_beds, reed_beds, source_polygons
from shapely import LineString, Point, Polygon, box, coverage_is_valid, union_all
from wetlands import lakes, stands, stream_parts


class ReedSurveyTest(unittest.TestCase):
    def test_wetland_and_open_water_witnesses(self):
        beds = reed_beds()
        self.assertTrue(coverage_is_valid(beds))
        cover = union_all(beds)
        # LGL DOP20 colour-infrared cells 565-5292, 565-5293, 565-5294
        # and 566-5294. Bright vegetation at both shores and in the Ach
        # floodplain, dark open water in the middle of the two lakes.
        for xy in [(-408, 22), (-342, -352), (-348, 509), (-338, 1154), (84, 1259)]:
            self.assertTrue(cover.contains(Point(xy)), xy)
            self.assertTrue(stands().contains(Point(xy)), xy)
        for xy in [(-250, -190), (-100, 1350)]:
            self.assertGreater(cover.distance(Point(xy)), 50, xy)

    def test_infrared_removes_open_water_inside_southern_reed_outline(self):
        # The CIR image at this location shows no infrared excess over red.
        water = Point(-975, -3099)
        self.assertTrue(union_all(reed_beds()).contains(water))
        self.assertGreater(stands().distance(water), 20)

    def test_cross_lake_stream_keeps_both_approaches(self):
        start, end = (-600, -170), (0, -170)
        paths = [LineString(part) for part in stream_parts([start, end])]
        self.assertEqual(len(paths), 2)
        self.assertTrue(paths[0].covers(Point(start)))
        self.assertTrue(paths[1].covers(Point(end)))
        self.assertLess(union_all(paths).intersection(lakes()[0]).length, 0.01)

    def test_clip_preserves_hole_and_rejects_partial_response(self):
        collection = ET.fromstring("""
            <FeatureCollection numberMatched="2">
              <member><feature><klasse>Wald</klasse></feature></member>
              <member><feature><id>bed</id><klasse>Röhricht, Schilf</klasse>
                <geom><Polygon srsName="epsg.xml#25832" srsDimension="2">
                  <exterior><LinearRing><posList>
                    566000 5293000 566050 5293000 566050 5293050
                    566000 5293050 566000 5293000
                  </posList></LinearRing></exterior>
                  <interior><LinearRing><posList>
                    566010 5293010 566010 5293020 566020 5293020
                    566020 5293010 566010 5293010
                  </posList></LinearRing></interior>
                </Polygon></geom>
              </feature></member>
            </FeatureCollection>
        """)
        window = box(566000, 5293000, 566040, 5293050)
        (bed,) = clipped_beds(source_polygons(collection), window)
        shell, hole = bed["rings"]
        expected = box(0, 0, 40, 50).difference(box(10, 10, 20, 20))
        self.assertTrue(Polygon(shell, [hole]).equals(expected))

        collection.set("numberMatched", "3")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            source_polygons(collection)
