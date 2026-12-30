# Gardens, fields and roof detail

The atlas shares one set of survey measurements between the town images
and regional geometry. A fresh web build reads the published artwork.
All geodata processing happens offline. See [credits](../ATTRIBUTION.md)
and [regeneration](rendering.md).

## What the sources support

* The [garden survey](../scripts/map/garden_cover.py) combines colour,
  the RGBI vegetation mask and nDOM1 on a one-metre grid. Low green
  samples within 23 m of buildings supply 2,131 lawns with 666 darker
  and 384 lighter patches. Neutral, low, non-green clusters within 12 m
  supply 849 smaller paved areas. The masks exclude roads, rail, roofs,
  protected uses, known hardstanding and fitted hedges. Contours follow
  sample centres to leave half a metre of clearance along straight edges.
  Small irregularities are generalised. The outlines imply no ownership.
* Vegetation between 0.85 and 2.85 m above local ground near buildings
  supports 2,550 beds and 7,471 small crown candidates. A buffer around
  high returns keeps the edges of taller trees out. The painter projects
  crowns at their surveyed ground height and omits 314 near household
  gestures, leaving 7,157 visible candidates. Planted groups and individual
  blossoms are illustrative. Away from roofs, density over nine metres
  separates 1,189 wood margins from 752 darker interiors. On fields
  with continuous tall vegetation, the woodland mask keeps the areas
  around trees reaching 3.6 m or more. After clipping, isolated remnants
  under 5 m² are omitted.
* The [field survey](../scripts/map/countryside_survey.py) compares a
  thirteen-metre neighbourhood with the interior of its FIONA field.
  Filtering bare soil, strong shadows and tiny variations leaves 521
  patches in 247 fields. The [row survey](countryside.md#mowing-patterns-and-taller-vegetation)
  adds 8,703 light and dark runs in 351 fields. Another 53 keep the
  original illustrated swaths and wheel marks in the observed direction.
* The [water painter](../scripts/map/countryside.py) follows fifteen
  smaller OSM water rings checked in DOP20, keeping overhanging vegetation
  near the shore. Five basins have distinct edges and service walks.
  The colours convey reflection and planting. They do not measure depth.
* [Courts and yards](../scripts/map/site_surfaces.py) use OSM pitch
  outlines checked against DOP20. The thirteen sites include eight sand
  arenas, a training surface, an outdoor loop, one tennis court and two
  beach courts. Dedicated school and football artwork stays separate.
  The [Zaisenhofen yards](ground-checks.md) retain observed bay ends
  and wide, unmarked loading areas. The number of parked cars alone
  tells us little about the paint. At Feneberg six concrete rows use the shopping
  scene's 2.85 m spacing. The scene supplies their stripes, including
  the bays that visitors enter during the loop. Keep paved yards continuous
  under the existing grade and shadows. Reserve joints for identified
  concrete surfaces such as the fire-station apron and farm storage lanes.
* The [street details](side-streets.md) follow turning heads and planted
  islands. Farther out, paired [wheel paths](field-tracks.md) leave existing
  field colours visible. Eleven [farm basins](farm-basins.md) retain their
  surveyed outlines with lower rims and recessed or covered centres.
* The [roof field register](../data/roof-inlays.json) covers 242 faces of
  213 buildings, outside the two earlier array catalogues. Each entry
  records the LoD2 identifier, roof index, EPSG:25832 crop bounds and
  SHA-256 of the native 20 cm LGL DOP20 JPEG. The 385 blue-grey and 142
  pale shapes describe visible contrasts. Their purpose and construction
  are uncertain. The three consecutive corners define a parallelogram
  in local survey metres. The painter derives the fourth corner and
  uses the surveyed plane for all four heights.

## Scale and visibility

At zoom 3 one metre projects to 3.80 CSS pixels across the screen, 2.34
along the ground away from the viewer and 2.99 vertically. Zoom 6
multiplies these sizes by eight. A standing 1.80 m adult measures 5.39
and 43.1 pixels at those zooms. Compare the same camera and zoom when
checking an object against another one.

| Detail | Scale and intentional simplification |
| --- | --- |
| Homes | A 3 m storey is about 9 or 72 px high. A 0.11 m handle is 0.33 or 2.64 px high. The glazing, sill and handle share the wall surface. |
| Roofs | Paired tile marks span 0.64 m with courses about 0.58 m apart on the slope. Metal ribs repeat every 0.84 m and flat roof seams every 1.54 m. The repeats are enlarged to read at street zoom. |
| Contrasting areas | Approximate 1.15 × 1.65 m divisions fit the full blue-grey rectangle. Pale strips use roughly 2.6 m divisions. An inscribed rim fits the 57 circular, level tank tops. |
| Shrubs | Radii of 0.9–1.9 m give widths of about 7–14 or 55–116 px. The rise is compressed into the ground painting. A 0.32 m flower mark groups several blossoms. |
| Farm tracks | Two 0.58 m worn lines centred 0.75 m either side of the axis leave 0.92 m of grass. The lines stop at decks. |
| Parking and sport | The existing car rows use a 2.55 m pitch and 4.9 m deep bays. A tennis doubles rectangle measures 23.77 × 10.97 m. Its 0.14 m boundary and 0.11 m inside lines are widened for readability. |

The rasterizer only inks a field within 2 cm of the surface at that pixel
and leaves the depth buffer untouched. WebGL gives it the same 2 cm
priority over the centimetre-rounded plane, with equal depth accepted.
For the fitted faces, the largest measured departure from the plane is
under 0.8 mm. Allowing a centimetre in both projected coordinates and in
height gives a worst-case difference below 1.65 cm. Recheck after a survey
change. The tank tops are level. Foreground masks and mist clearings use
the solid faces only, so the transparent corners of a round lid cannot
obscure a passing actor. No detail adds a moving part or a new
clock. Once painted, the tile costs nothing per animation frame beyond
the existing map compositing.

At village zoom a panel divider may be thinner than a single screen
sample. The shader estimates its coverage from the projected pitch,
tile span and backing resolution. The town baker filters a higher
resolution render. The shared close-up encoding uses WebP quality 80
and method 6. In 72 sample tiles at zooms 4–6 this reduced bytes by
28% against quality 87, with a mean absolute channel error of 0.93
out of 255 at zoom 6 against the uncompressed image.

## Regeneration and review

1. Use the [pinned sources](rendering.md#ground-surfaces-from-the-orthophoto).
   Refresh OSM extracts, vegetation, building supplements, hardstanding
   and garden borders before a new garden extraction. Keep the two OSM
   editions aligned at the town seam.
2. Run `.venv/bin/python scripts/map/countryside_survey.py` and
   then `.venv/bin/python scripts/map/garden_cover.py`. The latter uses
   the field survey to separate tall vegetation from woods and stores
   source hashes, rings and crowns in `data/garden-cover.json.gz`.
   The reader rejects changed inputs. Orthophoto crops stay out of Git.
   The survey records which planting positions remain clear for residents.
   If a move changes this selection, run
   `.venv/bin/python scripts/map/garden_cover.py --refresh-residents`
   and repaint all tiers. The underlying garden survey remains valid.
3. If the LoD2 digest changes, recheck native crops, roof index, plane,
   clearance from the outer edge and holes, and any earlier roof fields
   before updating the register. Compare the blue-grey and pale shapes
   in the original WMS bounds at five pixels per metre.
4. Use a fresh Numba cache after painter changes. Run the scenery commands
   in [the renderer guide](rendering.md), including close zooms, both
   inspection layers, regional geometry and the footprint. A material
   change alone uses `--scenery-only` for `build.py` and `region.py`.
5. Inspect zooms 3 and 6 around the halls at `?view=7132,3442,6`, the
   farm at `?view=-5519,6397,6` and the homes at `?view=3919,1283,6`.
   Check building edges and the same foreground actors with the clock
   paused and running. Recheck the [reference samples](rendering.md)
   when intentional material changes affect them.
