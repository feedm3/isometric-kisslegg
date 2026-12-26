# Street details

The [Geofabrik extract](../ATTRIBUTION.md) locates street furniture in
local survey metres. The [extractor](../scripts/map/street_survey.py)
selects public nodes within the visible outline. It skips uncertain
locations, existing Burgermoos trail furniture and footprints obstructed
by roads, moving traffic, buildings, water or other props. Bus stops use
boarding platforms. A vehicle stop position would put the pole in the lane.

The final selection includes 48 guideposts, 29 seats and benches,
30 wayside crosses, 21 bus stop poles, one lamp, one bin, four
information panels, two letterboxes and two picnic tables. The fixed
camera hides nearly all of 38 further candidates. The visibility review
compared the projected meshes with the previous town depth and regional
building and tree triangles. Recheck the exclusion list if the survey
or camera changes. The outer cloud fringe can hide furniture beyond
the camera's travel limit. Positions stay fixed. Materials follow the available
tags, with illustrated colours, sizes and headings. Signs follow nearby
paths, turning up to 22.5° to keep the panel visible. The arrows and map
symbols are decorative.

## What the imagery supports

On 26 December 2026 the LGL DOP20 colour service showed stripes at the
ten [OSM crossing nodes](../scripts/map/road_details.py). Inspect a
36 m square centred on each node rounded to whole metres, EPSG:25832,
five samples per metre. The painter fits the stripe count to the rendered
road width and breaks the bars at two refuges. Check the station and
Zaisenhofen circles in the 64 m squares starting at (566154, 5293654)
and (566667, 5291268). The flat kerbs, approaches and planted islands
follow these observations. The road graph and vehicle lanes stay fixed.

The 76 parked cars use the same [measured bays](../scripts/map/site_surfaces.py)
as the stripes. DOP20 guides the distribution and light and dark colours.
The arrangements illustrate a typical moment, with gaps for obstructed
spaces and service roads. The larger lot south of town remains empty.
The four animated shopping sites and the existing Zaisenhofen vehicles
keep their own layouts.

## Scale

Compare upright dimensions with a 1.80 m walker at 5.39 and 43.1 CSS
pixels at zooms 3 and 6. The projections below use `raster.project`
without the shadow or the support embedded in the ground.

| Model | Metres | Zoom 3 | Zoom 6 |
| --- | --- | --- | --- |
| Bench seat / back height | 0.46 / 0.90 | 1.38 / 2.69 | 11.0 / 21.6 |
| Picnic table height | 0.78 | 2.34 | 18.7 |
| Guidepost / noticeboard height | 2.37 / 1.99 | 7.10 / 5.96 | 56.8 / 47.7 |
| Stop sign / cross height | 2.725 / 2.24 | 8.16 / 6.71 | 65.3 / 53.7 |
| Lamp height | 5.01 | 15.00 | 120.0 |
| Letterbox / bin height | 1.47 / 0.87 | 4.40 / 2.61 | 35.2 / 20.8 |
| Estate car height | 1.54 | 4.61 | 36.9 |
| Car length in the two station row directions | 4.40 | 16.08 / 11.51 | 128.6 / 92.1 |

Cars use the moving 4.4 × 1.8 m model with a fixed heading. The benches
are 1.80 m long and picnic tabletops are 1.85 m long. Pole widths of
9–11.5 cm and the 67 cm yellow disc keep thin silhouettes legible.
At overview zoom the sign lettering naturally reduces to a spot of colour.

## Regeneration

1. Reuse the pinned OSM PBF, LoD2 and DGM. Select furniture after the
   resident cells, walker poses, road reservations and scene bounds are
   final. Rerun `.venv/bin/python scripts/map/street_survey.py` when
   these inputs change. It checks the full projected silhouettes against
   walkers, encounters, neighbourhoods, shopping sites and venue dressing.
   The clearance includes both ground samplers and standalone scenes like
   the park stage. Rows in `data/osm/street-furniture.json` hold the OSM node,
   model, east and north in local metres, and degrees from east. Check
   newly unobstructed positions against the unadorned survey.
2. Follow the [scenery build](rendering.md). Rebuild town and region
   with `--scenery-only`, both close-up tiers, inspection tiles, regional
   geometry and footprint. Run the full regional packer whenever the
   furniture changes. If only inspection coverage changes, republish
   the complete cached geometry with `vector_region.py --publish`.
   The town depth buffer for animated actors is saved before furniture.
   The regional packer omits faces fully covered by town or inspection imagery.
   Material −1 uses solid colour on the GPU and is excluded from the
   building mask used by offline actor and mist generation. For the 1× and 2×
   regional rasters, the offline renderer samples the occupied 64-unit
   squares at 4× against the survey depth. Averaging the pixels keeps
   narrow supports visible at overview zoom.
3. Check the station at `?view=1815,-219,4.4`, the marked road at
   `?view=2392,1195,5.8`, the stop at `?view=6996,2957,6`, the
   guidepost at `?view=6824,-2893,6` and the sports hall at
   `?view=4697,1088,5`. Pan away and back. The normal tile requests,
   mesh culling and caching serve all details, including while paused.
