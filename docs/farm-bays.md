# Open storage and riding surfaces

The [register](../data/osm/farm-bays.json) covers 20 mapped silage sites,
two further paved storage areas and one riding arena. Eighteen generic
LoD2 solids at 16 of these sites obscured the ground. Sixteen of the
solids had a height of exactly nine metres. At OSM way 454012489 a solid
covered 96% of the sand surface even though the 90th percentile of
surface height above terrain was 0.2 m. The existing riding ground shows
through once that solid is removed.

## Evidence

1. Use the Geofabrik extract identified by [source.sha256](../data/osm/source.sha256)
   and find the listed OSM ways. Start with `man_made=bunker_silo`.
   Check nearby LoD2 function `51003_1201` against the ground. Some
   structures of this type really do have height. Keep the original when
   imagery, height or identity is ambiguous.
2. The rectangles in `image` use EPSG:25832. Each is paired with the
   SHA-256 digest of its JPEG. On 26 December 2026 we used the
   [LGL colour service](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C),
   WMS 1.1.1 GetMap, layer `IMAGES_DOP_20_RGB`, blank styles and
   `image/jpeg`. Use five pixels per metre for both dimensions. The
   review date does not establish a flight date. The service can change.
   Never ship the source imagery.
3. Measure the separate concrete edges, covered runs, open ends and
   changes of colour. Compare with the pinned nDOM1 grid. A sheet and
   its contents may move between surveys. The illustrations reflect
   the reviewed imagery and can differ from current farm operations.
4. Compare the exposed remainder of every old footprint with DOP20.
   The general paving survey masks out roofs, so it leaves gaps here.
   Keep tree centres off storage surfaces using the measured edges.
   At way 859345093 the entrance and middle wall gave false canopy peaks.
   At 653790696 trees beyond the actual lanes reach 21.5 m.

The following checks cover all 16 sites with a removed solid. Areas of
open ground can include grass within the larger survey outline. The two
rows without a corresponding OSM storage way use LoD2 identifiers.

| Way or solid | Ground visible beyond the lanes |
| --- | --- |
| 454012469 | Paved entrance and southern strip, grass to the west |
| 454047359 | Paved turning area up to the road, grass behind the shorter bays |
| 653584353, 653593398, 653729179 | Loading areas at open ends |
| 653790696 | Short paved approach and a line of trees |
| 881661067 | Large paved yard with five separate low covers |
| 1540076584 | Paving around the bale stack and outside ends |
| 3934422576 (LoD2) | Paved entrance, grass across most of the remaining footprint |
| 454012489 | Existing riding surface, narrow verge |
| 653789904, 881661062, 973529176, 1221593349, 1504248448, 3394622518 (LoD2) | Narrow margins, existing hardstanding or grass |

## Coordinates and geometry

`centre` is in metres relative to the atlas origin. `angle` turns the
local X axis anticlockwise from east. Each run lists the two X limits,
two Y limits and a wall height. The last three fields, where present,
give the two X limits of the filled part and one colour per panel.
Adjacent edges can describe the same divider. A bare slab has zero
wall height. `bales` records four limits, height and the count per row
from low to high Y, aligned at the right. Each entry in `poles` gives
two endpoints on the sand. The optional `apron` is a local paving polygon.
Each item in `mounds` gives two centreline endpoints, width, height and
colour. Their low profiles follow the local surface height samples.

[The generator](../scripts/map/farm_bays.py) draws 51 slab outlines,
69 retaining walls, 35 covered runs, five loose material heaps and
112 wrapped bales in two groups. Nine loading aprons and five freestanding
heaps fill the open ground. The ten training poles are painted
on the sand. The concrete joints, profiles, octagonal wraps and wall
thicknesses are drawn details. Heights follow the regional terrain.
The ground paths and projected shadows enter the existing layers.
The upright surfaces use the same triangles in the baked sprites,
depth masks and close regional packs. No additional client renderer,
network source or animation is needed.

## Scale and verification

At zoom 3 the scale on a horizontal screen axis is 3.8 px/m. A 1.80 m
standing adult projects to 5.39 px at the 38° camera elevation, or
43.1 CSS px at zoom 6. The third lane in increasing local Y at way
653584353 is 29 m long and 9 m across. Its two ground axes project
to 2.343 and 3.798 px/m respectively. The table uses flat ground for
comparison. Local relief changes the projected lengths slightly.

| Detail | Metres | Zoom 3 | Zoom 6 |
| --- | ---: | ---: | ---: |
| Lane length | 29 | 68.0 px | 543.6 px |
| Lane width | 9 | 34.2 px | 273.4 px |
| Wall height | 2.1 | 6.3 px | 50.3 px |
| Concrete rim across the lane | 0.26 | 0.99 px | 7.9 px |
| Tie along the lane | 0.14 | 0.33 px | 2.6 px |
| Wrapped bale height | 1.08 | 3.23 px | 25.9 px |
| Freestanding heap heights | 0.65–1.60 | 1.95–4.79 px | 15.6–38.3 px |

The 26 cm training-pole strokes and 14 cm tie bands are deliberately
wide to survive filtering. Fine joins can disappear at overview scale.
For a comparison open `?view=1392,-3662,3` and `?view=1392,-3662,6`.
Check the rows of bales at `?view=6895,-2900,4.88`, the steep double
bay at `?view=9731,3597,4.12`, the open yard at
`?view=4538,4577,4.61`, the foreground crown at
`?view=-445,11066,6` and the arena at `?view=8686,7003,5.55`.

Run the regional scenery and actor steps in the [renderer guide](rendering.md).
The [geometry tests](../scripts/map/test_farm_bays.py) exercise slope,
clearance, shared dividers, the survey tile corner and the riding ground.
The [browser tests](../tests/browser/regional-houses.spec.ts) sample the
actual canvas at the two visible sheets, a rim, a tie, a tree and the
arena poles. See [source credits](../ATTRIBUTION.md).
