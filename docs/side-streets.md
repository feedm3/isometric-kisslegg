# Side streets in Kißlegg

[The measured outlines](../data/side-streets.json) cover 23 locations on
21 named streets. [The generator](../scripts/map/side_streets.py) paints them
in local metres east and north of (566000, 5293000) in EPSG:25832. The road
graph, traffic, building models and public file layout stay unchanged.

## Evidence

Street names and connecting ways follow the [Geofabrik Tübingen extract](https://download.geofabrik.de/europe/germany/baden-wuerttemberg/tuebingen-regbez.html)
of 30 November 2026. Each record lists its OpenStreetMap ways. The optional
`node` identifies a `highway=turning_circle` in the [pinned PBF](../data/osm/source.sha256).
The image determines the shape, which is often angular or one-sided.

- [Achweg](https://www.openstreetmap.org/node/881166580),
  [Stifterweg](https://www.openstreetmap.org/node/1132335177),
  [Buchenweg](https://www.openstreetmap.org/node/4508846713) and
  [Sperberweg](https://www.openstreetmap.org/node/773236270) have different
  offsets and widths. The path at Buchenweg meets the western edge of the head.
- [Felix-Uhl-Weg](https://www.openstreetmap.org/node/529029253),
  [Säntisweg](https://www.openstreetmap.org/node/513792188),
  [Max-Planck-Weg](https://www.openstreetmap.org/node/1126574937) and the
  [Emmelhofer Straße spur](https://www.openstreetmap.org/node/4498545301)
  end in paved areas that extend beyond the road strokes.
- At [Stolzenseeweg](https://www.openstreetmap.org/node/537019439) the
  centreline ends at a tree. The broad paved loop encloses its planted bed.
  A muted strip represents the light material around it. The imagery does
  not establish which items beside the tree are permanent.
- The [school approach](https://www.openstreetmap.org/way/993479000) off
  Gebrazhofer Straße widens north of the skate plaza. Four green strips
  divide the [parking area](https://www.openstreetmap.org/way/342128072).
  The boarding edge bends about 3 m farther south than the photographed
  stripe at the [mapped stop](https://www.openstreetmap.org/node/926443765)
  to keep the pole on the platform. This is a local compromise between surveys.
  At the shelter (LoD2 4161013619), DOP20 shows one overhanging crown.
  Along east 819.5 m, [nDOM1](https://opengeodata.lgl-bw.de/data/ndom1/ndom1_32_565_5292_2_bw.zip)
  rises from 3.7 to 10.3 m between north −74.5 and −69.5 m. The roof
  exclusion cuts that slope at 4.39 m. A 0.4 m [exclusion](../data/tree-anchors.json)
  at (819.5, −73.5) removes only that inferred peak. The larger surveyed
  crown ([HeiGIT](https://doi.org/10.11588/DATA/MKZPUY) 15766289) behind
  the shelter remains.
- The [Emmelhofer Straße loop](https://www.openstreetmap.org/way/365552780)
  has a separate curved line. The narrow paved edges by
  [Wangener Straße](https://www.openstreetmap.org/node/389498448)
  carry no inferred parking or bus markings. The bends along Alpenstraße,
  Im Schönblick and Fürst-Erich-Straße and the tree strips along
  Franz-Erler-Straße and Zeppelinstraße follow visible changes of surface.
  On [Alpenstraße](https://www.openstreetmap.org/way/35172590) the southern
  apron meets the kerb beside the two parked cars. DOP20 shows continuous
  paving here. Two vertices close a 0.2–0.4 m gap along the bend.

The LGL-BW DOP20 RGB archives for [Kißlegg](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_565_5292_2_bw.zip)
and [the southern approach](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_565_5290_2_bw.zip)
give 20 cm samples from 9 August 2025. Buchenweg lies in WMS cell
`567-5292.jpg`, sampled at 50 cm with the [recorded checksum](../data/orthophoto-sources.json).
The [RGBI vegetation mask](../data/tree-vegetation-sources.json) supports the
planted strips. The LoD2 survey and [supplementary footprints](../data/building-supplement.json)
were checked for overlaps. Exact kerb types and boundaries under foliage
remain uncertain. No image is shipped. See [credits and licences](../ATTRIBUTION.md).

## Scale and checks

Across the Stolzenseeweg centre at north 809 m the planted width is 8.05 m
and the apron spans 12.47 m. On level ground those east–west distances
project to 28.9 and 44.7 CSS pixels at zoom 3, or 231 and 357 at zoom 6.
A 5.3 m residential lane in the same orientation spans 19 and 152 pixels.
The flat 20 cm kerb follows the existing road style. The 16 cm stripe is
illustrative. No vertical geometry or extra scene layer is involved.

Check `?view=2695,-769,3` and `?view=2695,-769,6` at Stolzenseeweg,
`?view=5030,889,4` at the school and `?view=5902,932,5` at Buchenweg.
At `?view=4988,844,6` the platform in front of the school shelter should
have no trunk. At `?view=80,1667,6` check that the Alpenstraße apron reaches
the kerb.
The town paints road details last. The regional layers sort them by material.
Clipping the new kerbs at existing road mouths and keeping the through lanes
clear avoids seams in both passes.

Run `PYTHONPATH=scripts/map .venv/bin/python -m unittest test_side_streets test_tree_scene`
offline to check paving limits, open lanes, the school stop, tree beds and
reserved vehicle paths. For new outlines follow the [renderer guide](rendering.md)
with `--scenery-only` for the two base maps, then rebuild the detail tiers,
regional geometry and footprint.
