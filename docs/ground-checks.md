# Work yards and open ground in Zaisenhofen

## What changed

The [yard register](../data/zaisenhofen-ground.json) groups 53 outlines in
15 locations. Coordinates are metres east and north of (566000, 5293000)
in EPSG:25832. The [surface generator](../scripts/map/zaisenhofen_ground.py)
joins the individual stretches of driveway and loading space into broad
aprons along Friedrich-List-Straße, Raiffeisenstraße, Wangener Straße and
Steinbeisstraße. Different muted colours distinguish the recycling area,
the haulier's yard and the surrounding paving. Aerial colour alone cannot
reliably separate tarmac, concrete and compacted stone.

The former yard treatment repeated joints every 7.5 m and regularly
alternated slab colours on large areas of hardstanding. Removing that
pattern across the atlas retains the measured relief and the shadows of
trees, buildings and equipment. Specific concrete joints in the farm
storage lanes and at the fire station remain. Twenty-two internal OSM service
ways share their surrounding yard surface. The road graph still contains
the ways. The [ground tests](../scripts/map/test_zaisenhofen_ground.py)
check the entire drive width, the green islands and the footprints of
351 [parked vehicles and other objects](zaisenhofen-yards.md), including
the two older vehicle lots. At the petrol station, the axis of
[way 32628421](https://www.openstreetmap.org/way/32628421) passes through
a small tree. The clearance check follows the visible drive around the
east of the island there. Farther north, two narrow planted strips
separate the rows of cars. Only the [shopping scene](../scripts/map/shopping.py)
supplies the cars in that northern lot. Its four parking rows, the shopping
trips and the footpaths pass between the planted strips. The ground survey
and the [roof checks](roof-trees.md) keep the trees on the islands and
remove false crowns on the halls.

Parking rows on aerial photographs often consist of cars on bare asphalt.
The new ground paint follows 46 short T marks in seven runs near the
eastern works and two runs of full bays farther west. We fitted each run
separately to the light patches in the 20 cm imagery. The two southern
runs have different pitches, about 2.72 and 2.88 m. Comparing the paint
with the immediately surrounding paving reveals eight faint ends in
building shade. In the short run farther north, only a fragment of the
last mark shows through tree shade. Individual stroke lengths, angles and
the crossbars at the ends are estimates. The open drive in front of the
white trailers and the space between the skips stay clear.

## Dates and reference material

The [LGL flight index](https://owsproxy.lgl-bw.de/owsproxy/wfs/WFS_LGL-BW_ATKIS_DOP_20_Bildflugkacheln_Aktualitaet?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=verm:v_dop_20_bildflugkacheln&SRSNAME=EPSG:25832&BBOX=560001,5286001,572999,5297999,EPSG:25832)
lists 9 August 2025 for the 58 kilometre squares in the [colour](../data/orthophoto-sources.json)
and [infrared](../data/orthophoto-cir-sources.json) survey. The native
20 cm colour files at the two works sites also identify flight 800.
The archive digests below identify the images used for this review.

| DOP20 RGB archive | SHA-256 |
| --- | --- |
| [565–5290](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_565_5290_2_bw.zip) | `73fada4080cf019a785b52cddb51f024c9a5637758f437294c6396f945f0303f` |
| [567–5290](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_567_5290_2_bw.zip) | `54cec0ac7dc5dfc6a46c10cbc3a9d3ec19555ffde8602fa3d9ae236931aee0f9` |

The [regional survey](../data/region-survey.json) supplies terrain, height
and roof data. The [ALKIS building outlines](../scripts/map/cadastre.py)
match the October 2026 archive. Road positions and identifiers use the
[30 November 2026 OSM extract](../data/osm/source.sha256). Imagery stays
outside the repository. See [sources and reuse](../ATTRIBUTION.md#service-yards-side-streets-and-farm-sites).

On 29–30 December 2026 we also compared [Apple Maps](https://maps.apple.com/?ll=47.76908,9.8931077&t=k&z=17)
and [Google Maps](https://www.google.com/maps/@47.76908,9.8931077,304m/data=!3m1!1e3)
visually. The available satellite views did not establish exact capture
dates. The completed roof and extensive parking south of the haulage hall
indicate a later construction stage on Google in parts of Zaisenhofen.
At the new supermarket both views lagged behind the separately documented
building. We used the two services only to spot discrepancies. The
coordinates and dimensions come from the open surveys.

Outside the estate, checks included the [turning loop at Stolzenseeweg
and school approach](side-streets.md), [wheel paths](field-tracks.md)
around Bremberg, Emmelhofen and Berghof and [round farm structures](farm-basins.md)
at Au, Unterriedgarten, Unterhorgen, Ried, Waffenried and Feld. In the
[Siemensstraße lot](https://www.openstreetmap.org/way/356318558) both
views show the same parallel tree rows despite different vehicle counts.
The [Feld](https://www.openstreetmap.org/node/6126178463) farm has a dark
circle enclosed by a loop of paving. The two pale covers at
[Ried](https://www.openstreetmap.org/node/925070179) are particularly clear
in the Google view. We could not date the farm views relative to one
another. The ground review keeps individually modelled buildings and
the placement of their entrances separate.

## Where a flat surface replaced a volume

* **[Helipad](https://www.openstreetmap.org/way/356319314).** A 6 m cylinder
  in the survey coincided with the pale circle and H in the meadow near
  (843.2, −1998.6). All 181 nDOM1 sample centres in the illustrated disc
  are within 21 cm of the ground. The ring and H are part of the ground
  colour, so they cannot occlude passing objects.
* **Parking south of the roastery.** The October ALKIS archive still
  contains the 7 × 10.5 m footprint `DEBWL001000dhiYa` near (916.8, −2057.8).
  The matching LoD2 object has a 6 m [standard height, code 3000](https://sgx.geodatenzentrum.de/web_public/gdz/dokumentation/deu/lod2-de_produktstandard_fuer_3d-gebaeudemodelle.pdf#page=11).
  DOP20 shows open pavement. The median of 72 nDOM1 samples is zero
  and their 90th percentile is 10.4 cm. The few high returns follow the
  eastern hedge. At least 1.5 m inside the outline every sample is within
  4 cm of ground level. The renderer omits this volume. Both cadastral
  outlines stay in the original survey.

## Covers and scale

The elevation steps down south of the roastery. A 14 × 14 m dark array
slopes south, then two lower covers follow the western hedge. DGM1 and
nDOM1 put their centres around 4.4, 3.0 and 2.5 m above local ground.
The repeated light edges on the array are about 0.86 and 1.15 m apart.
The exact framing, enclosure and materials are uncertain. Slender posts,
colours and trim are illustrative. No sign or access opening is inferred.

The camera projects a 1.80 m upright person to 5.39 CSS pixels at zoom 3
and 43.1 at zoom 6. The nearby 4.6 m van spans about 18.6 and 149 CSS
pixels horizontally. Ground extents below use the projected vertices on
the local grade. The three covers were rendered in isolation at two and
sixteen samples per native pixel, excluding cast shadows.

| Detail | Zoom 3, CSS px | Zoom 6, CSS px |
| --- | ---: | ---: |
| Outer ring, 15.2 m diameter | 57.7 × 36.4 | 461.6 × 290.9 |
| H, 6.4 × 3.2 m | 27.0 × 12.2 | 215.6 × 97.7 |
| First parking T, 1.18 m wide | 4.4 × 2.3 | 35.0 × 18.6 |
| Three stepped covers together | 85 × 103.5 | 679 × 830 |

Check `?view=8704,4699,3.05` for the whole apron,
`?view=8786,4801,4.5` for the lorries, `?view=8162,4894,5.2` for the H
and `?view=8420,4922,6` for the roof edges and parked vans. The same
[survey visitor](../scripts/map/region_scene.py) feeds base, inspection
and regional geometry exports. No vehicle timer or extra layer is needed.
