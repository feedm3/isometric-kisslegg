# Freight and yards in Zaisenhofen

[The yard generator](../scripts/map/zaisenhofen_yards.py) places 175 static
objects in survey metres. These comprise 90 cars, 41 commercial vehicles,
trailers and separate bodies, 30 containers and 14 stacks of material.
The [stepped shelter](ground-checks.md) is counted separately. East and north
below are relative to (566000, 5293000) in EPSG:25832. The vehicles illustrate
a single survey day. Fleet composition, loads and parking occupancy can change.

## Evidence and limits

The [western](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_565_5290_2_bw.zip)
and [eastern](https://opengeodata.lgl-bw.de/data/dop20/dop20rgb_32_567_5290_2_bw.zip)
LGL DOP20 archives record 9 August 2025, flight 800. The 20 cm RGB tiles
566–5290, 566–5291, 567–5290 and 567–5291 resolve roofs, cab ends, parked
rows and open ground. The [regional survey](../data/region-survey.json)
supplies LoD2 outlines, nDOM1 heights and DGM1 grades. Access checks use
the [pinned OSM extract](../data/osm/source.sha256). Imagery and photographs
remain with their publishers.

- **Friedrich-List-Straße 20.** [Tiger-Trans](https://tiger-trans.de/getraenketransporte.html)
  gives the address of [the hall](https://www.openstreetmap.org/way/356321435)
  and shows [an articulated lorry](https://tiger-trans.de/home_html_files/1712.webp),
  [a rigid delivery truck](https://tiger-trans.de/home_html_files/1716.webp)
  and [a turquoise cab](https://tiger-trans.de/home_html_files/1718.webp).
  DOP20 shows two split bodies and one continuous trailer north of the
  hall. Thirteen combinations stand cab-first towards the open apron
  to the south. The roof breaks and two blue cabs follow the image.
  Three detached trailers stand along the eastern edge of this row.
  The last three centres move by up to 1.1 m to clear the crown at
  (1027.9, −2078.4). The central turning space stays open.
  At the trailer row in cell `17/9`, the [mesh loader](../src/lib/regional-geometry.ts)
  expands some colour groups on both sides of the block boundary, with
  202,272 and 208,128 bytes in the vertex buffers for the 128 px blocks
  starting at local (0, 128) and (0, 256) respectively.
- **South of the [mbk works](https://www.mbk-kisslegg.de/unternehmen/mbk/).**
  The seven diagonal stands near (1138, −2037) alternate four tall white
  bodies with three lower decks. The nDOM1 centreline samples give
  3.9–4.0 m for the bodies and 1.1–1.7 m for the decks. Their axles,
  support legs and trim are illustrative. West of this row, a rigid lorry
  about 10 m long faces east at (1116.2, −2024.4). DOP20 shows red behind
  the white cab roof. nDOM1 falls from 3.9 m on the box at (1114.5, −2024.5)
  to 2.7 m at (1120.5, −2023.5), so this cab has no raised fairing.
  Two cars occupy adjacent bays to its south. Two smaller light rectangles
  by the works measure about 6 × 2.5 m. The 2.67 m high one by the
  [western hall](https://www.openstreetmap.org/way/438141787) is drawn as a
  pale closed container with a 1.24 m gap to the wall. The 3.5 m high
  one by [number 28](https://www.openstreetmap.org/way/438177269) is
  drawn as a body on supports. The images establish neither their use
  nor their owners. No business name, gate or doorway was inferred.
- **[Kißlegger Wertstoffhof](https://www.kisslegger-wertstoffhof.de/).**
  The [site](https://www.openstreetmap.org/way/1126984221) and
  [service loop](https://www.openstreetmap.org/way/1126984222) locate
  the long row of red skips south of number 18. [Stark](https://www.stark-lindau.de/containerdienst-kisslegg)
  describes open and covered bins. At the west end of the long row
  nDOM1 gives median lid heights of 2.75 and 2.48 m. At the east end
  15 samples place the low load at 0.95 m (upper quartile 0.99 m).
  The separate lid at (944.2, −2048.3) measures 2.67 m. In contrast,
  the dark interiors at (943, −2028), (951, −2029) and (949, −2056)
  stay open as seen in DOP20 even where the height grid spans the rims.
  In the southern bank, DOP20 resolves
  four adjoining skips between (943.1, −2055.8) and (952.2, −2056.5).
  The third from the west is open. The three closed lids measure about
  2.7 m above grade in nDOM1. The model leaves 0.55–0.95 m between
  these skips. Two shallower open bins east of the row contain pale
  material in DOP20. The median heights of the 17 and 15 nDOM1 samples
  under them give fill levels of 0.73 and 0.58 m from west to east.
  The rims stand an estimated 0.20 m above the fill. The individual
  contents and small heaps are illustrative.
  Additional short bins flank [a separate works drive](https://www.openstreetmap.org/way/365550089).
  At (725.9, −1831.5) the photograph shows pale material across the
  interior. Eleven nDOM1 samples have a median of 2.17 m with quartiles
  of 1.99 and 2.20 m. Several central cells reach 2.17–2.24 m. The
  rim height follows the median. The 0.10 m gap above the fill is an estimate.
- **Stored material.**
  The pale stacks behind [Raiffeisenstraße 6](https://www.openstreetmap.org/way/105809354)
  span two parts of the yard. DOP20 places the western bundles near
  (867.7, −1839.3) and (902.6, −1857.9). The white wrapping in the
  northern group ends at about x = 895.3 m. Each of the 14 top surfaces
  takes the median nDOM1 height inside its footprint, rounded to the
  nearest centimetre. This rounding describes the model precision.
  The one-metre survey grid blends edges and nearby objects. Grouping,
  material and strapping are estimates.
- **Parking.** Ninety cars occupy part of the observed rows, including
  those on either side of [way 438292123](https://www.openstreetmap.org/way/438292123).
  The [northern car park](https://www.openstreetmap.org/way/356318558)
  belongs to the [ALDI shopping scene](../scripts/map/shopping.py).
  Its parked and moving cars share the aisles with shoppers. A regression
  test keeps the entire block of bays free of additional yard objects.
  The survey test samples all 90 footprints at the centres of the 1 m
  nDOM1 cells inside each body. Median heights range from 0.53 to
  2.16 m. A 0.30 m threshold rejects bare pavement, including the empty
  bay at (1118.1, −2033.2) with a median of 0.04 m.
  Eight cars and one skip from the initial layout had less than 1% of their
  projected area visible at 16×. The fixed camera lets us omit those meshes.
  The nearest new footprint is over 16 m from the existing vehicle yard
  and APEG car centres. The new objects clear each other by at least 0.51 m,
  mapped kerbs and pavements by 0.78 m, and LoD2 roofs by 1.05 m.
- **South of the [roastery](https://cafesito.de/kontakt/).** Tile 566–5290
  shows a white body nearly 14 m long, with no tractor, at (903, −2035).
  nDOM1 gives 4.0–4.1 m down its centre. Three more white roofs end in
  windscreens facing the open aisle to the east. From north to south,
  the vehicles are about 4.6, 4.6 and 5.6 m long and 1.7, 1.8 and 2.1 m
  high. The models use short panel van bodies. The images leave the
  vehicle types, owners and cargo uncertain.

## Scale and delivery

The 16.4 m tractor combination and 18.5 m drawbar set fit the dimensions
in [Directive 96/53/EC, Annex I](https://eur-lex.europa.eu/legal-content/DE/TXT/PDF/?uri=CELEX%3A01996L0053-20190710#page=15).
A full trailer is 13.55 m long, close to the [13.6 m three-axle reference](https://www.cargobull.com/de/-/media/project/scb-sites/scb-global-site/media-center-de/kurzinformation-sko-cool-smart-executive-plus.pdf#page=1).
Each rigid section rests on a plane fitted at its supports. Wheel contact
follows the local terrain. The body reaches 3.96 m at its roof rails.
Cab mirrors project slightly beyond the 2.55 m body width.

[Painted extents](../scripts/map/test_zaisenhofen_yards.py) exclude cast
shadows. The test isolates one model at its observed heading on level
ground. Zoom 3 uses two samples per native pixel and zoom 6 uses sixteen.
An upright 1.80 m reference spans 5.39 and 43.1 CSS pixels respectively.
The viewing direction shortens north-facing vehicles.

| Object and local centre | Zoom 3, CSS px | Zoom 6, CSS px |
| --- | ---: | ---: |
| Drawbar set (1014, −1989) | 70.5 × 27 | 561.5 × 216.5 |
| Articulated lorry (1008, −1996) | 62.5 × 25 | 502 × 197.5 |
| Detached trailer (1136, −2025) | 36.5 × 39 | 291.5 × 312.5 |
| Open deck (1136, −2029) | 36.5 × 31.5 | 290.5 × 249.5 |
| Rigid truck (1143, −2001) | 28.5 × 32 | 227 × 257.5 |
| Low-cab truck (1116, −2024.5) | 35.5 × 24 | 285.5 × 196 |
| Panel van (1031, −2056) | 15.5 × 20.5 | 125.5 × 165 |
| North–south trailer (903, −2035) | 28 × 41 | 223 × 328.5 |
| Short van (892, −2045) | 18.5 × 11.5 | 148.5 × 92 |
| Medium van (893, −2051) | 22.5 × 13 | 177 × 108 |
| Body on supports (1102, −1962) | 25 × 21.5 | 198 × 175 |
| Western lid (928, −2027.5) | 18 × 25 | 143.5 × 203 |
| Adjacent lid (932, −2027.5) | 18 × 24.5 | 143.5 × 196.5 |
| Open skip (943, −2028) | 18 × 24 | 146 × 190.5 |
| Low eastern load (962, −2029.5) | 18 × 21 | 146 × 165.5 |
| Separate lid (944, −2048.5) | 16.5 × 23.5 | 133.5 × 189.5 |
| Taller open skip (949, −2056) | 18 × 25 | 143 × 202.5 |
| Shallow skip (955.5, −2052.5) | 16.5 × 18.5 | 133.5 × 146 |
| Shallow skip (958.5, −2052.5) | 16.5 × 18 | 134 × 142.5 |
| Full western bin (726, −1831.5) | 16 × 21.5 | 129 × 172 |
| Existing 4.4 m estate car body (792, −1876) | 11.5 × 13.5 | 91.5 × 106 |

The survey test samples every one-metre cell whose centre lies inside
the convex footprint of each stack. The silhouette includes the straps.

| Stack centre | Samples | Median, m | Zoom 3, CSS px | Zoom 6, CSS px |
| --- | ---: | ---: | ---: | ---: |
| 867.68, −1839.3 | 9 | 2.01 | 14 × 19 | 112 × 152 |
| 871.7, −1835.8 | 9 | 1.99 | 19.5 × 16.5 | 157 × 132.5 |
| 875.7, −1835.9 | 11 | 2.06 | 13.5 × 19 | 109.5 × 153 |
| 871.4, −1843.4 | 7 | 2.23 | 22 × 15.5 | 173 × 123 |
| 876.3, −1840.1 | 12 | 2.17 | 24.5 × 16 | 195.5 × 125.5 |
| 883.5, −1840.4 | 10 | 2.43 | 25.5 × 17 | 201 × 135 |
| 883.2, −1843.1 | 12 | 2.58 | 25 × 17 | 198.5 × 137.5 |
| 889.6, −1843.05 | 13 | 2.66 | 16.5 × 25 | 131 × 202 |
| 892, −1843.2 | 14 | 2.61 | 16 × 24 | 126.5 × 194 |
| 894.42, −1843.15 | 9 | 1.95 | 15 × 20.5 | 121.5 × 165 |
| 902.6, −1857.9 | 8 | 1.39 | 13.5 × 17 | 110.5 × 135 |
| 905.75, −1857.3 | 10 | 2.22 | 14 × 20.5 | 113 × 162.5 |
| 908.31, −1857.5 | 10 | 2.57 | 14.5 × 20.5 | 114.5 × 163.5 |
| 910.63, −1857.1 | 8 | 2.68 | 13 × 19 | 106 × 154 |

The regional survey supplies the same geometry to the raster, inspection
and vector painters. Shadows use the atlas sun. This adds no runtime
layer, model requests or independent output files. To check a fresh bake,
visit `?view=8730,4705,6`, `?view=8803,4855,5`, `?view=9235,4667,5`,
`?view=9150,4665,6`, `?view=8565,4848,5`, `?view=8420,4922,6`,
`?view=8640,4890,6`, `?view=7490,4650,6` and `?view=8080,4520,5`.
The regression suite checks 27 depth samples in the published vector cells,
including all seven diagonal stands, the lower cab and the floor of the
open skip.
