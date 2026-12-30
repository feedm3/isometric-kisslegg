# Regenerating the atlas

The web app ships a complete generated map. Only contributors changing the
cartography need the Python toolchain. Use Python 3.13 for the pinned native
wheels. Run these commands from the repository root.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r scripts/map/requirements.txt
.venv/bin/python scripts/map/build.py
.venv/bin/python scripts/map/region.py
.venv/bin/python scripts/map/detail_zoom.py
.venv/bin/python scripts/map/inspection_tiles.py
.venv/bin/python scripts/map/inspection_region.py
.venv/bin/python scripts/map/vector_region.py
```

After rebuilding the affected actors and discoveries described below, refresh
the mist and camera contour with `.venv/bin/python scripts/map/footprint.py`.

On first use the town generator downloads three LGL ZIP files into
`.cache/sources/`. The regional generator covers 41 survey tiles (123 archives,
about 1 GB including the central tile) and verifies each against
`data/region-survey.json`. Both renderers use the same camera. The filenames at the
provider can be replaced when a survey changes. If a digest changes, inspect
the release, verify town coverage and landmarks, update the source record and
rebuild. Keep the verified archives to reproduce an older survey.

The versioned OSM extract contains just the geometry and tags the renderer
uses. To refresh it, place the new OSM map response in
`.cache/sources/osm.xml` and run `.venv/bin/python scripts/map/sources.py`.
With an empty source cache, the script requests the bounding box itself.
Review route connectivity, one-way access, water rings and the retrieval date
before committing. The regional land cover and ways in `data/osm/region.json.gz` and the named
settlement nodes in `data/osm/settlements.json` come from the dated Geofabrik
Regierungsbezirk Tübingen extract. To regenerate them, run `.venv/bin/python scripts/map/region_osm.py`.
The importer checks the PBF against `data/osm/source.sha256`. Keep a local
copy of the dated PBF if the upstream archive rotates. See [the data licences](../ATTRIBUTION.md).

Keep the path finish and track grade in both extracts. For the December
edition the regional extract supplied 52 grades to the existing town ways
with the same highway class, ordered points and surface. Only 26 of these
change the drawn material. An explicit surface takes precedence over a
grade. Check the [seam and bridge tests](../scripts/map/test_roads.py)
when refreshing either extract.

## Illustrated footprint

The convex survey curve in `scripts/map/footprint.py` anchors destinations,
geolocation, moving vehicles and train turnbacks. The visible edge follows
the landscape. The renderer extends the terrain by 768 native camera pixels
around the survey so the mist can recede beyond farms. The browser and export
use this larger terrain polygon for tile coverage and clipping.

Run `.venv/bin/python scripts/map/footprint.py` to rebuild the manifest, overview
and mist from the committed geometry cells, regional imagery, settlement
positions, wildlife and garden discoveries, OSM water rings and traffic paths. No new download is needed.
`moor_mist.py` samples the terrain and projected building faces on a 32-pixel
grid. It reserves clearings for hamlets and farmyards, pulls the edge inward
over open land and adjusts the enclosed area to match the survey. Low ground
takes denser mist. The tile cut and road and rail exits stay opaque. The
simplified inland contour limits the camera while the mist texture stays
anchored to the map. Only close views load the small repeating detail layer.

The Krumbach bottling hall uses the existing terrain apron. The projected
yard extends the navigable contour westwards. Keep the two-texel fade to
the tanks narrow and feather the mist three times as far along the road.
Widen the fade towards the fields so the opaque five-by-five texel area
around each L 330 exit blends into the bank of mist.
Keep the survey outline, journey handoffs and terrain polygon in place.
The [yard checks](../scripts/map/test_industry_details.py) and
[edge checks](../scripts/map/test_footprint.py) cover both sides of the fade.

After changing the curve, run `.venv/bin/python scripts/map/vector_region.py --publish`
to select the covered geometry cells, then `.venv/bin/python scripts/map/railway.py`
and `.venv/bin/python scripts/map/rail_masks.py` to trim the tracks and rebuild
their visibility masks at the new boundary. Run `.venv/bin/python scripts/map/network_tracks.py`
to clip the track artwork to the same outline. Run `.venv/bin/python scripts/map/gliders.py` to validate the flight path against the new outline and regenerate the camera track, bounds and flight assets.

After changing regional geometry, discoveries or traffic, rerun the footprint export last
so its clearings and exits reflect the new data. Check the exported overview,
a close-up at Bayums and the boundary tests in `test_footprint.py`.

## Ground surfaces from the orthophoto

The published footprint and a 300 m margin determine 58 one-kilometre
DOP20 cells. The LGL WMS supplies colour images at 0.5 m and colour-infrared
(CIR) images at 1 m. Run `.venv/bin/python scripts/map/orthophotos.py` and
the same command with `--infrared` to verify or cache the respective
SHA-256-pinned editions. The locks are `data/orthophoto-sources.json` and
`data/orthophoto-cir-sources.json`. To review an updated edition, move the
affected responses out of the corresponding cache directory, download the
replacement cells, inspect them and record their digests with `--record`
for colour or `--infrared --record` for CIR. Imagery stays in the source cache.

Run `.venv/bin/python scripts/map/hardstanding.py` to update
`data/hardstanding.json.gz`. It prepares both sets of orthophotos and
123 survey archives, then uses the committed OSM extract and ALKIS supplement.
The ordinary scenery bakes read the committed courtyard geometry directly.

After changing regional survey archives, the building supplement, roads,
hardstanding or garden borders, run `.venv/bin/python scripts/map/gate_approaches.py`
before the scenery bakes. This rebuilds [gate approaches](../data/gate-approaches.json)
from the pinned archives. See [entrances and signs](facades.md#entrances-and-signs)
for the site checks.

After updating either OSM extract, the orthophoto or regional survey locks,
countryside, hardstanding or forecourts, run
`.venv/bin/python scripts/map/track_survey.py` before baking scenery.
The [field track register](field-tracks.md) records the verified grassy
sections. Review [side streets](side-streets.md) against the current
road junctions and the [Zaisenhofen yards](ground-checks.md) against
the current paved areas, including the full width of the service ways.
The [freight](zaisenhofen-yards.md), yard covers and [low farm basins](farm-basins.md)
use the shared survey visitor. Rebuild the regional raster, inspection
tiles and vector geometry together when those models change.
Check the [survey boundaries on roofs](roof-trees.md) after changing
the LoD2 or canopy archives.

Within 48 m of a surveyed roof, 1 m colour and nDOM1 samples vote on neutral,
low ground. Strong near-infrared reflectance identifies planted ground and
leafy canopy, including vegetation in shadow. Mapped cemeteries, gardens,
parks, pitches, woods, water and agricultural land exclude inferred yards.
Road edges and roof interiors separate adjacent driveways. Large farmyards,
parking areas and work yards use the same local pavement and vegetation
measurements as smaller driveways, including in areas mapped as residential.
Mapped streets, car parks and footpaths remain separate layers.
A yard must connect to a building or street in the observed surroundings.
The extractor drops contours below 48 m² and fits a rectangle when the outline
supports four corners. More complex courts retain their principal bends and
planted islands. Vertices can extend just under a neighbouring wall or kerb.
Final polygons are clipped against protected land uses and surveyed plantings.
The two muted tones represent hardstanding including gravel and driveways.
Shade, canopy and survey dates limit exact edge and material identification.

The reviewed Rathausplatz and fire-station details in `data/forecourts.json`
use local east/north metres relative to (566000, 5293000). A separate 20 cm
DOP20 check locates the planted island around the small structures in the
Bayums farmyard. `data/yard-planting.json` records its outline, EPSG:25832
image bounds and JPEG checksum. The surrounding yard reveals the existing
land cover inside this outline. Regional and town painters draw hardstanding
beneath roads, water and survey geometry. For a material-only change, pass
`--scenery-only` to `build.py` and `region.py` to retain existing animations.
Rebuild all three detail tiers and the regional geometry packs with the
commands above.

The [garden and landscape survey](landscape-detail.md) adds low planting,
woodland edges, approaches, court markings, [field patterns](countryside.md#mowing-patterns-and-taller-vegetation)
and small ponds. Regenerate the garden cover after the hardstanding,
garden borders and countryside survey. The [roof fields](roof-observations.md) also depend on
the current building edition.

The [street detail survey](street-details.md) places furniture, crossings,
roundabout markings and static vehicles in the same painters. Regenerate
its node selection after changing the OSM extract, household placements,
vehicle reservations or retained buildings.

## Reconciling building editions

The renderer assigns illustrated colours to individual surveyed roof planes
from LGL DOP20. To regenerate `data/roof-materials.json.gz`, run
`.venv/bin/python scripts/map/roof_materials.py` before baking scenery.
The extractor verifies the orthophoto cells and samples each roof interior
away from eaves and holes. Opposing slopes that share a surveyed ridge provide
a regional and per-kilometre estimate of the orthophoto's directional light in
each RGB channel. Connected hips and slopes receive a common illustrated
material when their observed difference agrees with this estimate. A face with
independently different colour or brightness retains its own observation.
A narrow unsampled hip can inherit a material from agreeing ridge neighbours.
Flat borders and short eave offsets up to 3.5 m wide can inherit an agreeing
adjacent covering, or the single known building tone if the measured roof
area is at least four times the border's area. A strong conflicting colour
visible along the edge vetoes the inference. Where only grey or slate-grey
coverings are known, remaining gaps use the nearest observed neutral shade,
including on wider annexes. A warm insert must have supporting RGB samples
half a metre inside its boundary. A narrow joint between two grey shades can
also follow them on a building with a separately measured clay wing.
Remaining ambiguous faces keep the earlier illustrative palette. The atlas
renderer lights the resulting materials in its own isometric camera.
Where a traced photovoltaic field obscures almost all of the covering at
0.5 m, a site-level DOP20 check can record the visible underlay in the
optional `roofTones` of `data/roof-arrays.json`. Its face indices match the
array geometry. The roof dataset pins that file as well as the LoD2,
supplementary footprints and orthophotos to prevent stale assignments.
Cool, dark rectangles fully inside a contrasting roof plane may be retained
as painted details. Their function and the materials of façades are unverified.
The packed observations are a contributor input. All scenery formats receive
the same colours through the shared survey renderer.

Six reviewed buildings, including Feneberg, have individually fitted array fields in
`data/roof-arrays.json`. Each entry records its LoD2 seed, the EPSG:25832 crop
bounds and the SHA-256 of the LGL DOP20 image. To reproduce a crop, request the
same WMS layer and JPEG format as `orthophotos.py` with five pixels per metre.
Each field stores three consecutive parallelogram corners in local east/north metres
and the zero-based roof face. The roof edges align the two source editions.
`roof_arrays.py` builds the glass and divider meshes for all scenery tiers.
The grid is an illustration of the visible spacing. Module counts and electrical
specifications have not been independently verified.

The [smaller roof fittings](roof-observations.md#small-roof-fittings) use
the same projection and survey datum. Ground shadows, sprite bounds, depth
masks, town images and regional geometry share the raised models. Regenerate
both the scenery and the moving-object masks after changing a fitting.
Run `.venv/bin/python scripts/map/footprint.py` last to refresh the mist
and camera contour from the published geometry.
The [gable artwork](facades.md#pitched-ends) stays on the LoD2 triangles.

The LoD2 survey supplies detailed roof and wall geometry. The October 2026
ALKIS Hausumringe edition also covers newer construction. Run
`.venv/bin/python scripts/map/cadastre.py` before rebuilding the two maps
when either source changes. The importer downloads the pinned statewide ZIP
(about 492 MiB) into the ignored source cache and needs about 2.4 GiB more
to read its shapefile. The small reviewed extract in
`data/building-supplement.json` is sufficient for ordinary map builds.

Compare the cadastral object IDs against the external references in all
41 survey tiles. Then compare geometries across tile boundaries. Skip known
IDs, invalid polygons, areas below 12 m² and footprints within 1.5 m of a
surveyed building. This deliberately leaves attached extensions for review.
The supplementary models follow the real footprints, including courtyard
holes. Their flat roofs and heights (3 m for garages and footprints under 30 m², 6 m otherwise) are
illustrative. Existing surveyed buildings remain authoritative, including
where a newer outline differs. Demolitions require separate evidence.

For an address report, locate the point in the official ALKIS
Hauskoordinaten edition, test containment in both sources, then check the
exported tiles at that location. The public dataset contains geometry and
cadastral IDs. Address lookups used for QA stay outside the repository.
The [LGL open-data catalogue](https://opengeodata.lgl-bw.de/) lists new editions.
Run `.venv/bin/python scripts/map/cadastre.py --check-upstream` to check for a new cadastral edition. An unchanged provider timestamp normally requires no archive download. A change to the pinned LoD2 buildings also requires regenerating the supplement before rendering.

## Updating places

The source of place details is `data/places.json`. Use the public Kißlegg App
directory for venue names, categories, addresses and links. Match coordinates
independently to a business, address or surveyed building and record the source.
Coordinates are longitude followed by latitude. Each restaurant belongs to a
settlement. For historical details, link the municipality, the operator or the
regional tourism office. Rebuild the atlas to update projected positions and
thumbnails.

The sidebar lists scenes. Landmarks and stories remain accessible by direct
link and have no map pins. The overview
shows clickable village names below zoom 0.75. Smaller settlement names
appear from zoom −1.75, subject to spacing, and disappear at zoom 4.

For scene thumbnails, add each listed activity’s ID, actor selector and crop width
to `scripts/scene-shots.mjs`. The complete guide needs previews for ambient
activities too. Activities marked `minor` appear in neither guide and need
no preview. For the
default guide, the browser suite uses the same selector to check
the public scene link. Build the atlas, then run `node scripts/scene-previews.mjs`
with Playwright Chromium installed (or set `PLAYWRIGHT_CHROME_CHANNEL=chrome`).
It photographs each paused activity from the local export and writes three
WebP sizes into `public/map/guide`. Set `captureTime` on a shot if the actor
leaves the crop at the default ten-second mark. Rebuild to include the new images.

To include a village already covered by the regional survey, adjust the
clockwise spline controls in `scripts/map/footprint.py` and regenerate the
[illustrated footprint](#illustrated-footprint). If the village lies beyond
the survey, first extend `BOUNDS` in `scripts/map/region_sources.py`, use
its `--record` option to pin the additional survey tiles, refresh the regional
source extracts and rebuild the region. Check the village pin, venues, native
detail and cloud edge in the exported atlas.

## Geometry and traffic

1. **Coordinates.** Subtract the origin (566000 east, 5293000 north, 640 m
   elevation) from EPSG:25832 coordinates. The camera has a fixed azimuth
   and elevation. The town camera spans 4096 × 3072 logical pixels at 3.8 pixels per horizontal
   metre along the screen's horizontal axis.
2. **Landscape.** Build the ground from mapped polygons and ways, sample the
   1 m terrain, and rasterize LoD2 roof and wall polygons. Place the same
   reconciled tree crowns in the town and regional survey. The
   [church](parish-church.md), [inns](inn-details.md) and
   [workplaces](industry-details.md) share their fitted details across the
   depth raster, inspection tiles and regional mesh. Register additions in
   `landscape.ADDITIONS` and complete replacements in `landscape.CIVIC`.
   Include projections in the bounds and shadow surfaces in the model.
3. **Visibility.** For each triangle sample, interpolate world height. At a
   fixed screen pixel, greater height lies closer along the orthographic
   viewing ray. Keep the highest sample as well as its colour. Project cars
   with the same camera at their local road elevation and discard occluded
   pixels. The sprite book deduplicates matching colour and alpha patterns.
4. **Delivery.** The regional pyramid spans zoom −5 to 1. Each village gets
   additional zoom 2 and 3 detail from the LoD2 meshes and canopy heights.
   Hamlets and farmsteads get detail tiles around their mapped centres.
   Every regional block composites roof, wall and crown samples by their world
   heights before downsampling. Terrain shading uses a 10 m regional grid. At zooms 2 and 3 outside a
   village, the client enlarges the corresponding area of its regional tile.
   The central atlas supplies its own depth-rendered detail with a 64-pixel
   transition into the countryside. The unified road routes continue across this transition. Tile indices are
   signed. Through zoom 3, each 256 px map tile carries 512 image samples per side. The town
   samples geometry at 3× linear resolution before reducing it to 2×. The
   regional pyramid is generated from lossless intermediate levels. A small
   overview stays behind the tile layer during camera changes. The atlas queues the
   visible land tiles first, then fills a half-tile margin. Panning shifts part of
   that margin towards the direction of travel while retaining tiles for a reversal.
   Each six-byte little-endian pose contains signed screen x and y followed by an unsigned sprite index. Scene pose files ending in `.bin` store byte-wise differences from the previous six-byte pose, compressed with gzip. `pose_stream.py` and `sprite-poses.ts` restore the original records before interpreting coordinates. Frame-to-model index files retain their two-byte entries.
   Scheduled road packages store poses at intervals of at most 0.8 m. The renderer interpolates between adjacent entries and uses the nearer visibility mask.
5. **Motion.** Cars follow the centre of the right-hand lane on two-way streets.
   The offline planner rounds lane transitions and schedules the through fleet on connected trips between the cloud banks.
   Swept vehicle footprints reserve their shared lanes. Authored trips, occupied bays and timed rail crossings participate in the same 720-second schedule. Cars on the K 8043 stream bridge (OSM way 215456212) follow the same bank-to-bank grade as the carriageway. The foreground mask includes the parapet. Visible road traffic updates on display frames. Other street scenes target 24 updates per second. Hidden tabs and offscreen scenes skip painting. All schedules use the device's UTC phase. Pan and zoom remain available when paused.

## Trees

The shared [tree survey](../scripts/map/tree_scene.py) combines HeiGIT 2024
non-forest crown predictions with LGL nDOM1 from the 2025 flights. The
HeiGIT polygons are estimated crown bounding boxes. Their centres and
widths guide crown placement and footprint. Verified positions and
planting measurements take precedence. Building footprints, water and
reviewed false detections constrain placement. The traced metal roof of
the primary-school walkway also excludes crown candidates. The LGL 20 cm
RGBI scenes add a vegetation check at 1 m in 58 footprint cells.
A bright lawn alone cannot confirm a predicted tall tree. Tall predictions
with little height in the newer data are discarded. Supported height
peaks add more recent crowns, including low crowns where RGBI supports
vegetation and the peak rises above its surroundings. Regional and town
tree roots sample the same DGM1 pixel centres. The regional visitor
reconciles close inferred crowns across survey tile edges.

The trunk and crown templates retain the same silhouettes and number of
triangles. Two faces within a crown facet can take different tints. The
woodland floor and its lighter margins are static projected surfaces.

Trees in mapped woodland interiors use a wider peak window and simplified
models. Individual crowns and verified locations still appear along edges.
The [tree geometry](../scripts/map/tree_mesh.py) provides reusable crowns
with two horizontal radii and height. Both raster painters and the regional
geometry pack use these models. Colours, silhouettes and trunk positions
under canopy centres are illustrated. Named genera require individual
evidence. Crown detection and foliage change with survey date, canopy
overlap and image quality.

Three large crowns overhang a stream. The blue strip follows an ATKIS
centreline and width class. LGL DOP20 colour and infrared imagery and
the 2025 nDOM1 heights show foliage above the channel. The foliage hides
the actual roots. For these three trees, [BANK_ROOTS](../scripts/map/tree_scene.py)
places the trunk on rising ground within the crown footprint. DGM1 and
the finer DGM025 both show a bank there. The positions are illustrative.
Other narrow detections over water can be overhanging branches with no
clear grounding point inside the estimated crown.

| Map centre | Crown evidence | Illustrated foot in local metres (east, north) | DGM1 / DGM025 height above 640 m | Projected foot width at zoom 3 / 6 |
| --- | --- | --- | --- | --- |
| `2328,1500` | HeiGIT 15766356 | 73.13, −17.20 | 2.51 / 2.60 m | 3.6 / 28.6 px |
| `1033,1533` | HeiGIT 15692637 | −247.00, 111.60 | 2.34 / 2.42 m | 7.2 / 57.8 px |
| `1091,1581` | nDOM1 peak | −240.23, 85.26 | 2.31 / 2.36 m | 2.7 / 21.3 px |

These widths span the four projected bottom corners before the bank
hides them. The trunks keep the atlas's exaggerated thickness for
legibility. A 1.8 m upright walker spans 5.4 / 43.1 px at the same zooms.
The three canopies retain their original height and spread. Only the
bottom corners move, extending 0.5 m below the DGM1 height at the trunk
centre to meet the slope. The regional geometry packs store these trees
as individual faces so the other trees can share their usual templates.
[Tree tests](../scripts/map/test_tree_scene.py) check the published faces
against the original crowns and local bank slopes, then sample trunk and
water separately in the base and close views.

The committed `data/tree-inventory.json.gz` and
`data/tree-vegetation.json.gz` are sufficient to rebuild the tree survey
with the atlas's normal LGL archives. Both tree refresh commands reuse files
already in the source cache. By default they discard each newly downloaded
archive after processing it. For repeated offline rebuilds, pass
`--keep-downloads` to the refresh command to retain verified downloads.

To refresh the data:

1. Run `.venv/bin/python scripts/map/tree_inventory.py` to verify the
   pinned HeiGIT archive and clip it to the 41 survey tiles. The original
   GeoPackage is about 4.93 GB.
2. Run `.venv/bin/python scripts/map/tree_vegetation.py` to verify the LGL
   RGBI tile archives and recreate the footprint's vegetation mask. Use
   `--record` after inspecting an updated edition. Review
   `data/tree-anchors.json` against current evidence when individual
   plantings, removals or false detections change.
3. Run the full town and regional builds and all three close-zoom
   generators, then publish the regional geometry packs. Rebuild
   `concrete_yard.py`, `shopping.py` and `venue_life.py` for their
   foreground geometry, followed by the scene previews if needed.
   The town and regional builds also refresh road, railway and walking
   occlusion data.

See [source credits](../ATTRIBUTION.md) and [geodata research](geodata-research.md).

## Bridges

The town tiles, regional raster and regional geometry packs use the same metre-based
deck geometry from `scripts/map/bridges.py`. OSM ways locate the spans. Their
approach elevations come from the terrain used by each painter. The deck carries
the road surface, tagged sidewalks and classified-road markings across the gap.
Open railings, abutments and the shadow on the ground describe the span at close
zoom. Boardwalks retain their bends and have transverse planks. The railway deck
follows the same vertex elevations as the exterior trains.

An overlapping LoD2 slab with function `53001_1800` still excludes tree crowns
from its footprint. The hardstanding extractor excludes the mapped deck and slab
from ground observations so the aerial image cannot introduce a second strip of
pavement below the bridge. The illustrated deck supplies the visible surface and vehicle
occlusion. Rebuild the town traffic, regional traffic, rail masks and network
tracks alongside the scenery when changing deck height or outline. The shared
views `?view=2106,1530,6` (K 8043), `?view=2922,1504,6` (Espanweg) and
`?view=-6329,1547,5` (L 330 over the railway) cover the main transitions.

## Close zoom

The map opens at zoom 3.5 near the Neues Schloss. Pinch, wheel, buttons,
keyboard controls and shared `?view=x,y,8` links reach zoom 8. One native
town pixel spans eight CSS pixels at zoom 6 and 32 at zoom 8. Above zoom 6,
Leaflet enlarges the last terrain grid and keeps the track overlay on its
zoom-5 grid. Actors retain their map scale and use the best available art
when the display exceeds its resolution. No extra tile levels are needed.
The exported home page preloads the single tile under the camera centre before
the stylesheet arrives. Once layout is known, the static HTML paints the visible
patch in its usual order. Leaflet reuses the same versioned WebPs. The export
gives the scripts needed for interaction high priority while leaving scene
imports on demand. It reorders only matching async Next.js script tags in
the head. Chunks up to 16 KiB go first, smallest first, so the centre tile
and stylesheet initially share bandwidth with short transfers. The remaining
chunks are requested largest first to overlap transfers on connection-limited clients.
Keep the bootstrap preload, styles and inline configuration in their slots.

A scene gives the sheet for its first pose and its base decor high priority,
including when they come from a pack. Once a figure is visible, intermediate
resolution upgrades have low priority. The final density selected by a close
view has normal priority. A shared download keeps the priority of its first
consumer.

Shared links skip both the centre tile preload and the opening patch. From
zoom 3, the half-tile drag margin starts on map contact or keyboard interaction.
Regional overviews warm their margin once visible tiles have loaded.

On touch WebKit, keep the scene pane out of Leaflet's CSS zoom transition.
It can disappear for the duration of the transition on iPhone. Pinch releases,
zoom buttons and double taps use live pinch transforms for up to 140 ms.
A new touch finishes the correction before Leaflet reads the next anchor.
Reduced motion and exact snaps settle immediately. Always send the final
zoom and move events, including `zoomend` at a zoom limit. The follow camera
resumes on `zoomend` and street life paints the settled view on `moveend`.

| View | Scenery | Display and storage |
| --- | --- | --- |
| Regional and town overview through zoom 3 | Pre-rendered WebP pyramid with an illustrated overview behind it | 512 samples across a 256 CSS px tile. The countryside uses the closest available regional parent. |
| Town at zoom 4 or 5 | Survey meshes, land cover and ways from the close-zoom generator | 512 × 512 WebP for each visible 128 or 64 native px square. |
| Town at zoom 6 | Roofs, façades, tree crowns and ground artwork with DGM025 relief | The baker samples triangles at 20×, paints ground at 64 samples/metre and filters to 16×. A 1024 × 1024 WebP covers a 64 native px square (512 CSS px). Flat cells with low colour variation can reuse their zoom-5 tile. |
| Railway, cycling school, bike park and town boundary at zooms 4–6 | Patches painted from the regional roads, terrain and original building and tree surfaces | Each zoom loads its own WebPs. The border interpolates regional and town survey samples over 64 native px, matching the motion masks. |
| Rest of the illustrated region at zooms 4–6 | Camera-projected survey geometry and land-cover paths | Each 512 native px cell is an independent gzip pack, reused across zooms. The browser paints a visible 256 CSS px tile at up to two samples per CSS pixel. |

[The town close-zoom generator](../scripts/map/detail_zoom.py) builds levels 4
and 5. Let it finish before [rebuilding the final town level](../scripts/map/inspection_tiles.py).
The inspection baker reads the finished zoom-5 WebPs. Surface colour, DEM lighting and shadows have
separate sampling rates so pavement and water boundaries stay crisp. Run this
before [the regional inspection bake](../scripts/map/inspection_region.py),
which reads its unblended town-border cache and the activity geometry. Baked
tiles keep the busiest animated views usable on a browser with WebGL disabled.
Tile coordinates are signed. Always derive parent coordinates with floor
division. Register coverage in native atlas pixels.

On ground with no model faces, the baker reuses the parent if the range in
each colour channel is under 12 levels at native scale. For a meadow with
up to 34 levels of variation, it compares the filtered 16× reference with
the bilinearly enlarged parent. At most one pixel in 2,000 may differ by
more than eight levels in any channel, and none by more than eighteen.
To keep faint DGM025 banks, the absolute brightness change averaged
over each native pixel must also stay within 3.5 levels.
The entire vertical pair of parent WebPs, including its 16-byte header,
must fit in the transfer size of the single inspection tile. This also
saves three MiB of decoded RGBA per reused tile at maximum zoom.

At fractional zoom the browser can leave a hairline of sky between
neighbouring images. For interior raster tiles above level 1,
`AtlasTiles` repeats the final row and column under the next tile. The
image keeps its original size and its centre fetch priority. Regional
canvases extend the same edges by two backing pixels. The survey and
its WebGL scratch buffer retain the original sampling density. Scale
pixel probes by the ratio of backing width to CSS width and use the
tile wrapper for bounds. Columns then rows determine the overlap order
even when panning back. Perimeter
clipping and the regional overview keep their own rules. Test a join by
changing the colour of the underlying layer in
`tests/browser/terrain-seams.spec.ts`.

The town inspection baker adds relief from the 25 cm DGM025 raster.
It registers the four GeoTIFFs by their pixel centres and compares
short slopes with the existing broad hillshade. A small deadband
suppresses weak variation. The painted water and road colours mask
the relief.
The existing DGM1 surface supplies projection, depth and actor
placement. Relief tapers out before the town-to-region blend. The
regional inspection tiles, geometry packs and ordinary town zooms
use DGM1.

All town scales use [the same ground projection](../scripts/map/town_ground.py).
Four height estimates normally locate each ray on DGM1. At the Kirchweg
they can alternate between the upper terrace and the foot of the slope.
On the opposite grade they can converge too slowly. If projecting the
result back to the screen misses by more than an eighth of a native
pixel, refine that ray by bisection. Blend in the correction up to a
quarter pixel of error.

A bank steeper than the camera ray can hide a road even when the four
estimates agree on the road's elevation. Mark the projected bounds of
those DGM1 cells and always select the nearest crossing there. A ray can
cut the same bilinear patch twice, so test its interior peak as well as
the edges. The painter uses that intersection for both the paving and the
depth that clips the steps and passing actors.

Run `.venv/bin/python scripts/map/inspection_tiles.py` to rebuild the
town imagery. It checks the LGL archive against
`data/dgm025-sources.json` and mosaics its heights in the ignored source
cache. Run `.venv/bin/python scripts/map/inspection_region.py` afterward
when rebuilding the region or changing the town border artwork. The
static export serves the same WebP tile format and needs only the baked
assets.
[Measured terrain profiles](geodata-research.md#dgm025-in-the-atlas)

[The regional packer](../scripts/map/vector_region.py) crops OSM land-cover,
roads and shadows to each cell, stores roof and wall meshes with their material
parameters, and records the local height and illumination grids. Tree
instances share a small library of woodland and individual crown models.
An instance stores screen position, elevation, height, both horizontal
radii and a model index. The packer reads the
same survey visitor as the raster generator. Rebuild the packs whenever the
terrain, survey or regional artwork changes. For a footprint-only change,
`.venv/bin/python scripts/map/vector_region.py --publish` selects the visible
cells from the complete survey cache in `.cache/regional-geometry/relative/`. Both
commands add the [authored ground marks](scene-dressing.md#marks-on-the-regional-ground).
After that pass, [cell compression](region-compression.md) selects the
smaller gzip representation of the same serialized artwork.

The seventh field of a [compact cell](../scripts/map/regional_pack.py)
gives the number of path units per native pixel (100). Round points before
subtracting. Start every ring at its own absolute SVG move, then use integer
relative lines. The canvas transform restores the scale without a JavaScript
loop over the points. Ground strokes store native widths. Both 33 × 33
grids use differences from the previous byte modulo 256, continuing across
row boundaries. Older six-field cells use ordinary pixel coordinates and
absolute grids. The bakers can read them during the first regeneration.
Rebuild the complete cache once after a format change.

[The regional painter](../src/lib/regional-geometry.ts) draws ground with
Canvas 2D and depth-tests buildings and trees in one reusable WebGL context.
It copies each result into a flat tile once. Animated vehicles and camera
movement reuse the painted tiles. At most six decoded cells are retained.
The painter keeps the decoded illumination grid and [skips black passes](mobile-performance.md#regional-lighting)
when the entire source window, including its filter margin, is neutral.
Leaving a cell before it loads cancels the last outstanding request for it.
Unloading a tile clears its canvas backing store. If the browser evicts the
scratch WebGL context, the next mesh tile recreates it using the retained
survey cells. Recovery is limited to one replacement per ten seconds. Already
painted tiles continue to display their 2D copy. Leaving the regional detail
view releases the buffers and scratch context. An unavailable GPU or failed
pack resolves to the existing signed regional raster parent.

While the first survey cell downloads, the painter draws one triangle per
vertex layout to a one-pixel WebGL canvas and copies that pixel to a
scratch texture. This prepares the shader and antialiasing even when
the map opens on grass.
The first visible mesh replaces the scratch texture and clears the resized
canvas. The small vertex buffer is the first evicted when the cache fills.
Draw and copy must happen in the same turn because WebGL can discard the
scratch buffer between frames.

On WebGL 2 the painter polls a GPU fence once per frame with zero timeout.
Ground-only tiles can finish immediately. A tile with a mesh can paint
its ground, then wait for the fence before copying the mesh into that same
tile. An unloaded tile releases its canvas even during this wait. The wait
ends after 600 ms at the latest, on a failed fence or when the painter
closes. WebGL 1 skips the fence. Recovery uses the same preparation.

Regional tiles take turns painting, including a cold start on open grass.
The browser can process input between copies even when one pack supplies
the entire view and the GPU has no mesh to draw. The next timer starts
before the copy. A cancelled tile skips its turn. Background tabs skip
the delay to avoid throttled timers. Downloads and shared decoding stay
in parallel.

Every ground path carries four inclusive indices in a 16-bit integer.
Read left, top, right and bottom from the low nibble upwards, in 32-pixel
steps. Include a pixel of clearance beyond half the stroke width.
The painter constructs a `Path2D` on first use in an overlapping tile.
Packs without indices still paint the entire layer. No per-frame path
checks or extra requests are needed.

Small cells share one vertex array. At 64 KiB of expanded geometry,
divide the 512-pixel cell into 4 × 4 blocks of 128 native pixels. This is
the largest mesh tile, so every view from level 4 up uses a single block
per tile. Keep a face in every block touched by its projected bounds plus
one pixel. Project a box containing the whole measured crown, including
the height above the trunk. The shared templates stay inside ±1 on the
two horizontal axes and 0 to 1 in height. Preserve the survey order
throughout. Expand each block only on first use, then release its source
lists. A full traversal can duplicate geometry at block boundaries. Most
close views use a fraction of a cell. Four reusable WebGL buffers cover
the common case where tiles arrive in alternating order at a junction.
Keep the ground texture across block changes within a cell. Rebind the
vertex attributes whenever the buffer changes.

Each populated block has a single vertex array. Faces come first,
with seven floats for position, surface coordinate and material, then
three RGB bytes and a padding byte (32 bytes total). Trees need only
three position floats and the same colour word (16 bytes total). Both
layouts read the bytes directly without normalisation. On tree draws the
disabled material attribute supplies the default zero surface code.

Index the two ranges separately at the finest tile size of 32 native
pixels. Each index takes eight bytes per tile, or 128 bytes per 128-pixel
block and 2 KiB for a whole unpartitioned cell. Include
every tile touched by a triangle's projected bounding box plus one native
pixel of clearance. Coarser tiles take the union within each range. Draw
faces before trees, preserving source order for equal-depth triangles.
Tree offsets count 16-byte vertices from the start of the shared buffer.
Empty tiles skip the mesh pass and copy. Check boundaries and long faces
in `tests/regional-mesh.test.ts` and the woodland upload budget in
`tests/browser/regional-houses.spec.ts`.

The cloud texture uses a separate grid. `footprint.py` dilates the
decoded cloud alpha by two texels on each side to allow for filtering,
then records every fully clear horizontal interval in each 128-pixel
band. Each pair in `clearSky.rows` gives the left and right edges in
native coordinates. A rectangle can skip its cloud tiles only when its
full width fits in one clear interval in every band it crosses. Keep
separate gaps even when only a thin wisp splits them. The generator test
checks each interval against the shipped WebP, including the margin.

For new models, prefer reusable geometry and per-instance position and scale.
Add stationary geographic surfaces to the survey visitor or ground layers,
then regenerate the affected scenery formats. Use a baked patch when a busy
location combines complex scenery with animated actors. Keep source archives
and intermediate buffers in `.cache/`. Ship only spatially addressable public
assets. The [coverage test](../tests/map-geometry.test.ts) checks footprint
edges. [Browser checks](../tests/browser/cartography.spec.ts) exercise physical
sample density, cold transfer size and raster fallback. The
[edge regression](../scripts/map/test_inspection_tiles.py) compares independent
32× survey reference samples with the actual zoom-6 WebPs and an enlarged
zoom-5 parent. To update the references after an intentional survey or material
change, run `PYTHONPATH=scripts/map .venv/bin/python scripts/benchmark/inspection_reference.py`
and inspect the differences before accepting the fixture.

## Carriageways, sidewalks and pedestrians

Kißlegg’s through-road follows the L 265 along Schloßstraße, Herrenstraße and
Wangener Straße. Use the road reference when building the driving graph. In
particular, several ways named Herrenstraße have a different road class. The
state resurfacing report also documents sidewalks on Wangener Straße. [Regional
road authority](https://rpt.baden-wuerttemberg.de/presse-und-soziale-medien/pressemitteilungen/artikel/l-265-fahrbahndeckenerneuerung-der-ortsdurchfahrt-kisslegg/)
· [Municipal noise action plan](https://www.kisslegg.de/buerger/gemeindeinfo-wirtschaft/gemeindeentwicklung/ortsplanung)

The dashed white centre line identifies a two-way main road in this atlas. Both
renderers and the traffic baker use the same local extract of the ministry’s
classified network. `scripts/map/classified_roads.py` verifies the 1 January 2026
archive, clips its sections to the survey coverage and simplifies them to a 1 m
tolerance in local EPSG:25832 metres. Rerun this script before the OSM
importers when updating the state edition. The regional extract contains 49
sections on 19 Landesstraßen and Kreisstraßen. Projected at measured terrain
height, 18 roads enter the full survey rectangle. The K 7995 falls at least 466
native pixels beyond that rectangle’s southern edge. The current illustrated
outline covers a smaller area within the rectangle. [Interactive state map](https://mobidata-bw.de/karten/strassennetz_netzknoten/) · [Dataset and licence](https://mobidata-bw.de/dataset/strassennetz-netzknoten-baden-wuerttemberg) · [Dated state download](https://mobidata-bw.de/vm/Strassennetz_Netzknoten_BW/Netzdaten_260101.zip)

For eligible OSM carriageways, require at least 80% of the in-bounds way
length within 15 m of a state centreline. Use the OSM reference to resolve a
tie, and use the state reference when a unique spatial match disagrees.
Schloßstraße follows the L 265 across eight mapped sections, Emmelhofer Straße
the K 7902 across nine, and Fürst-Maximilian-Straße the K 8043. Same-named
service and residential branches, one-way approaches, roundabouts and
single-lane sections stay clear. The 3 m dashes and their continuity through
two-way sections with missing or negative OSM paint tags are illustrative.
The state catalogue records road classifications. The 2024 traffic census supplies vehicle counts. Individual paint details are illustrative.

The renderer builds joined road polygons in metres. A sided sidewalk tag adds a light strip on the indicated
side of the oriented way. Separate footways follow their mapped geometry.
The illustrated offset and width are estimates. Unknown sides remain unspecified.
Herrenstraße has sections with sidewalks on both sides. Schloßstraße includes
one-sided and separately mapped sections. Parts of Schützengasse and Jägerstraße
explicitly lack sidewalks. Both streets also have other sections with sidewalks.
The available sources give us road class and access, but no observed counts of
walkers or cars on these residential ways.
[Herrenstraße](https://www.openstreetmap.org/way/9702165) ·
[Schloßstraße](https://www.openstreetmap.org/way/220038933) ·
[Schützengasse](https://www.openstreetmap.org/way/43119104) ·
[Jägerstraße](https://www.openstreetmap.org/way/202515078) ·
[OSM sidewalk tagging](https://wiki.openstreetmap.org/wiki/Key:sidewalk)

The fifteen walks in `data/walks.json` each use a single mapped footway or the
centre of a sided sidewalk as painted by the road generator. The importer keeps
walking access and barrier/crossing tags. The baker cuts the path at roads, railways and mapped stops and excludes the surveyed and supplementary building footprints with 0.4 m of shoulder clearance, then trims the ends. An optional `sectionMetres` range follows the walk's direction along the resulting footpath. The palace and eastern Schlosspark walks use shorter visible stretches beside the updated crown silhouettes. Each walker takes a short break
before retracing the same ground with a separately drawn return heading.
The Kirchplatz walk has a phase advance recorded in `data/walks.json` to give the resident shopper's shared footpath clearance. Clothing, stride, speed and the number of people are illustrative.

`scripts/map/walkers.py` uses the full town depth buffer during `build.py`.
The output includes `walkers.webp`, six-byte poses in `walkers.bin` and
`src/data/walks.json`. The signed x/y fields store the foot anchor in quarter
pixels. Subtract the sheet anchor divided by its sample density when drawing.
The manifest identifies the two traversals of each walk. Cars and pedestrians
share the device-time phase and depth order, and culled actors skip canvas updates.
Both follow the map's motion switch and browser visibility. The research guide
covers the art and geometry needed for [future local scenes](town-life.md).

The town build runs `scripts/map/ducks.py` to export `public/map/ducks.webp`, `public/map/ducks.bin` and `src/data/ducks.json`. The [mallard guide](mallards.md) describes the artwork and the two swim paths.

## Bike park and cemetery

The dirt circuits at the Bikepark Kißlegg were traced from the open LGL
DOP20 orthophoto, in EPSG:25832. The extraction window was 565975, 5292000
to 566145, 5292170. Source vertices live in `data/bikepark.json`. Both the
baked track and the illustrated riders use the same rounded, terrain-projected
lines. Rider speeds, clothes, positions and the three dirt jumps are illustrative. Each jump is anchored by distance along its circuit. Each lap takes 38 seconds. The orange rider backflips at the larger jump on the outer circuit. The map paints the ramps once and reuses the rider artwork between pose changes at 16 updates per second. The animation
sleeps outside the park view and respects the motion switch and reduced-motion
preference. [Municipal bike park](https://www.kisslegg.de/buerger/freizeit-kultur/ausflugsziele/bikepark)
· [LGL orthophotos](https://www.lgl-bw.de/Produkte/Geodatendienste/Luftbildprodukte/)

The Friedhof St. Anna guide entry is anchored inside the mapped cemetery
boundary. The [chapel and grounds](parish-church.md#st-anna) share the
survey layers, including the masonry wall and ornamental planting. The main visible paths are traced from DOP20 (EPSG:25832, 565435, 5293310 to 565635, 5293520), with no individual grave locations recorded. [Cemetery boundary](https://www.openstreetmap.org/way/41708539)
· [Municipal cemetery information](https://www.kisslegg.de/buerger/leben-wohnen/friedhof)

## Cycling school

The `#fahrradschule` view fits the entire Jugendverkehrsschule. The vector survey in `data/cycling-school.json` traces the variable pavement widths, islands, mini-roundabout, crossing, arrows, stop lines and school apron from the LGL DOP20. The OSM network guides the alignments under the southern tree canopy. Eight children keep right through the full training street network, including the mini-roundabout and both southern bends. The parking apron is scenery. Each signal head shares its approach geometry with the painted stop bar. Riders brake, wait with their front wheel behind the bar, and start when their direction turns green. The two axes alternate with a short all-red clearance interval. The lesson takes 360 seconds and repeats twice per atlas cycle. Whole 12-second signal-cycle offsets keep the eight riders synchronised and clear of one another. The generator aligns every leg with its next green window. The signal timings illustrate a lesson with the police instructor. [School reference gallery](https://www.verkehrswacht-allgaeu.de/angebote-tatigkeiten/radfahrausbildung/)

The region build projects the original vector artwork through the terrain and clips pavement and bicycles against the same town and regional foreground surfaces across the western map edge. With the verified central survey archives and town height/depth caches present, `.venv/bin/python scripts/map/cycling_school.py` rebuilds this scene independently. The shared clock handles pausing, visibility and reduced motion.

## Browser geolocation

The regional build also exports a small geographic calibration grid and a
lossless grayscale terrain WebP. The client interpolates unraised camera coordinates and
local ground elevation, then checks the projected point against the illustrated
footprint. It loads the terrain on the first relevant location request. Browser
tests compare the blue dot with independently surveyed buildings and exercise
out-of-bounds readings and permission denial.

## Checking a change

The [renderer comparison](renderer-benchmark.md) measures the original raster, supersampled raster and live WebGL2 against identical survey geometry.

Run `.venv/bin/python -m unittest discover -s scripts/map` for projection,
slope and occlusion checks. Run `pnpm test` for traffic and train simulation
and `pnpm test:e2e` against a fresh static export for the scene guide, painted
close-ups and raster fallback. Playwright saves a screenshot on failure.

A source or camera change can move a witness pose. Review both the scene and the
source geometry when updating those samples. A camera rotation needs a fresh
tile pyramid and fresh masks for every pose.


## Regional vehicles and the park party

The committed road packs and the development server keep the baker's
six-byte poses. During export, `scripts/road-packs.mjs` groups the same
byte of every pose into a column and stores the changes modulo 256 within
that column. The patch header stays intact. The columns are followed by a
little-endian uint32 original patch size and the mask table's run lengths.
Read all bits from low to high within each byte, including heading numbers
and padding. A count of 255 continues the current run. Shorter counts
alternate between zeros and ones, starting with zeros. The reader writes
the poses and masks directly into one buffer. The exporter gzips each patch,
decodes it through the runtime reader and compares the entire result byte
for byte with the original. Only the exported index declares
`packedMasks: true`. The immutable `road-life`
URL fingerprints the bytes actually served, including that index.

The same export keeps one copy of each identical road speed curve.
Vehicle phases, lap counts and route identifiers stay separate. The
development timetable stores 24-byte Float64 triples. The web timetable
uses 14-byte rows in little-endian columns. Elapsed time and rate use
six bytes each in units of 10⁻¹⁰. The pose index uses two bytes. Time
and pose store increments, restarting at zero for each curve. For times
that need more precision after a stop, the header preserves their exact
values by row. These replace the decoded values without changing the
running integer sums. The [reader](../src/lib/road-schedules.ts) handles
both layouts. The build compares every decoded sample and departure
with the source before publishing. As with the road patches, the file
name identifies the baker's source and the outer URL versions the export.

The regional build projects right-hand lanes onto the same terrain used to paint each street. In the town it reads the depth and height caches produced by the town build (about 447 MiB under `.cache/sources`). Outside it samples a small neighbourhood of the regional scene's roof, crown and terrain heights. It stores clean headings once for a compact car, an estate car and a three-axle concrete mixer. Each partially occluded pose adds a bit mask over the vehicle’s painted pixels. This also handles a visible sliver of cab beside a foreground roof. Files in `public/map/road-life` are self-contained gzip-compressed patches with a small JSON header, eighth-pixel lane samples and a deduplicated visibility table. Only patches intersecting the camera are decoded. Panning away releases their canvases and buffers.

Through vehicles enter and leave behind the cloud boundary on right-hand lanes of the classified network. A route can change road at an actual junction, including the L 265 roundabout. Its endpoints are outside the visible map, so its next trip can start on the shared world clock without a visible jump. Named resident, shopping, venue and concrete-works trips use their own timetables and parking or work destinations. Household trips use local streets between the main road and a paved frontage beside a surveyed home. A car pulls off the road, parks for at least a minute, then departs for a main road. The household and timing are illustrative.

The offline planner fits directional passages to annual average daily motor-vehicle traffic (DTV) from the 2024 Baden-Württemberg census. The committed extract includes stations on matching SIB road sections, even when the station lies outside the visible map. Where several stations share a section, each link uses the nearest station on that section. For the additional counter constraint, the nearest matching link gets a weight of 2 within 45 m and the estimate weight of 0.25 farther away. This allows for intervening turns on roads such as L 330. Uncounted sections use averages from adjoining counted sections on the same road, then the road average if needed. A classified road with no station uses an illustrative 800 vehicles per day. Counts cover both directions and all hours. The illustration assumes an even directional split and targets 2.5 times the all-day average rate for a busier twelve-minute scene. Each vehicle makes one journey and waits offstage for its next turn. It fits feasible boundary-to-boundary trips by weighted nonnegative least squares, apportions the heavy-vehicle share, rounds to whole vehicles and reserves departure times in proportion to each route’s demand. Crossing closures and shared junctions can reduce the final volume. This represents relative volumes. Individual turns, local destinations and time-of-day profiles are illustrative. [Census and network credits](../ATTRIBUTION.md)

Run `.venv/bin/python scripts/map/traffic_counts.py` to recreate the local count extract from the pinned state files. Verified downloads are retained in the source cache. Ordinary road bakes use the committed extract.

Rebuild the four authored reservations described below, then run `.venv/bin/python scripts/map/regional_traffic.py` against the pinned road and rail survey. The main regional generator builds rail geometry before the road fleet. The installed road index records the 720-second period, the input reservation digest, the schedule object's content-based filename and the pose packages. Verify the digest and package transitions with `PYTHONPATH=scripts/map .venv/bin/python -m unittest test_regional_traffic`.

The Schlosspark party shares the walker compositor. Its 50 guests use one 6× preview sheet and one six-byte pose per gesture frame. Small 12× and 24× sheets each contain up to four nearby guests. A 3× phone at zoom 6 needs 24 samples per native map pixel. Each group upgrades from the original geometry when it intersects the visible screen and the preview has insufficient resolution. Zooming out or leaving the group drops the high-resolution canvases and sheet references. The base book supplies the poses at every resolution, including while a detail image loads or fails. The stage and garland have matching tiers. To reproduce the three tiers from the verified town depth and height caches, run `.venv/bin/python scripts/map/party.py`. The [town-life guide](town-life.md) describes the cast and the [benchmark](renderer-benchmark.md) records the animation measurements.

For a new compact crowd, keep the geometry, ground anchor, positions and phase fixed across densities. Group spatial neighbours and bound the downloaded and decoded size of each group. Every detail page uses consecutive frames in the order of its routes and poses. Its frame rectangle records the consistent crop in the original cell. The [looping scene renderer](../src/lib/looping-scene.ts) applies these rules and restricts detail requests to the actual viewport. Bikepark riders and ramps render their existing vector paths directly at the display density (up to 24 samples per native pixel).

## Primary school

The schoolyard at Franz-Speth-Straße 1 opens at `#grundschule`. Its footprint,
fall surface and panel rows are registered to the DOP20 orthophoto (EPSG:25832,
566325/5293085 to 566415/5293175). The tower, planting and classroom details
use the school's reopening photos linked in [the credits](../ATTRIBUTION.md).
The red glazing in the reopening photos faces east into the yard and is
hidden from the atlas camera. The west wing also hides most of the annex roof,
while the longer canopy remains in view. DOP20 and nDOM1 separate the short enclosed
extension from a roughly 3.6 m high, open-sided covered walk towards the hall.
In the original LoD2 west wing, the upper floors project over the low roof.
At zoom 2 and above the school scene sets them back to the observed return,
replaces their cached depth samples and draws the roofs, supports and the
small exposed lawn. The distant overview uses the original survey silhouette.
Window divisions, post spacing and roof finishes are illustrative.
[Municipal nursery listing](https://www.kisslegg.de/buerger/leben-wohnen/kinderbetreuung/kommunale-kinderkrippe-kindernest).

The four climbers share the tower's metre coordinates and each pose is clipped
against the cables, courtyard objects and town depth buffer. The ground players
and standing teachers are original figures. The atlas motion switch pauses play.

The town build exports the scene. To rebuild just this location with an existing
town height/depth cache, run `.venv/bin/python scripts/map/schoolyard.py`.

## Football pitches in the overview

The regional raster and close-up geometry use the same fields, lines and
goals from `ground_marks.PITCHES`. The raster bake includes every 512-pixel
block touched by the grounds or goal frames in `region.detail.rows`.
Each signed row lists the covered column runs, inclusive on the left and
exclusive on the right, with a span of 512 native pixels. The inspection
layers use the same [row index](../scripts/map/tile_manifest.py) at their
respective spans. Use floor division on both axes to address a tile west
or north of town.

This keeps the Rötenbacher Straße field at one resolution across the western
edge of the town detail grid. The [regional bake](../scripts/map/region.py)
also completes projected building silhouettes where a village, farm or
workshop meets a coarser tile. If the new block intersects another building,
follow the row to its last gable. Only buildings within the terrain apron
can extend the detail area. Trees keep their usual tier to avoid following a
woodland across the region. Rebuild with `vector_region.py --publish` followed
by `region.py --scenery-only` as below.

At zoom 3 the 105 × 68 m Rötenbacher Straße pitch has 7.32 × 2.44 m goals
with the bar 7.3 native pixels above the goal line. The 44.6 × 23.4 m
Sonnenbühl pitch has 3 × 2 m goals with the bar 6.0 pixels above the line.
Both heights double at zoom 4. The chalk keeps its 12 cm width.

## Town and club buildings

The [survey, scale comparisons and regeneration notes](civic-buildings.md)
cover the Rathaus, Bürgerhaus Löwen, Turn- und Festhalle, Musikverein
clubhouse, SG Kißlegg Sportheim and Tennisclub. They share the original
LoD2 seeds across the town images, road masks and regional geometry.
Each activity has a camera, a guide image and an independent six-second
loop on the shared clock.

## Fire station and Kinderhaus Regenbogen

[Visual references and licence](../ATTRIBUTION.md#local-scene-additions-december-2026).
The two DOP20 checks used the RGB JPEG layer in `orthophotos.py` at five
samples per metre on 2026-12-27. Coordinates are EPSG:25832.

| Site and LoD2 seed | Image bounds | Pixels | SHA-256 |
| --- | --- | --- | --- |
| Parkstraße 6 · 2479130554 | 566180,5293212,566310,5293322 | 650 × 550 | `fb1b3d2c03b6c5bd4cecf49849428c0902774662b80b8b9a38c9918a8208fe9a` |
| Eugen-Bolz-Straße 7 · 2591214481 | 566255,5293320,566395,5293440 | 700 × 600 | `819818787c4315680e0859760db38131f7f33938c36eb9d4fbb5d007deb792eb` |

[The station](../scripts/map/fire_station.py) has a tall southern hall with
four folding doors, a lower extension with three sectional doors and a radio
room overlooking the apron. DOP20 and nDOM1 put the change in ridge height
near that room, farther north than the LoD2 split. The low roof on the
east still extends south of the tower to the survey split, with an eave
about 3.1 m above the yard. The high ridge is at 19.48 m above the atlas
datum. The southern gable windows, aerial, trim and interior divisions
could not be established from the brigade's west views.
The two door heights of 3.54 and 3.96 m span 10.6 and 11.9 native pixels.
Compare `?view=2489,667,3` and `?view=2489,667,5.25`.

[The Kinderhaus](../scripts/map/kinderhaus.py) uses a local grid rotated
3.2 degrees from east. The four classroom roofs each have a light well.
The photovoltaic array wraps four more on the retained wing. Each 16.9 m
group façade spans about 60 native pixels along its projected ground edge.
The entrance faces away from the viewer. The southeast roof projects
1.3 m in the survey. Its supporting wall is unclear in the photographs,
so the model keeps the timber wall straight under the lip. The two paper
rainbows in the south windows are invented. The [garden](../scripts/map/kinderhaus_garden.py)
follows the paved circuit and sandpit in the orthophoto. The photos show a
blue nest swing and a chute under the sails. Equipment positions under trees,
terrace steps, window and module divisions, heights and colours are estimates.
The A frame is 3.5 m wide, the seat 1.6 m across and the little tippers
0.82 m long. Compare `?view=2560,383,3` and `?view=2560,383,4.5`.

The [water drill](../scripts/map/fire_drill.py) and [garden games](../scripts/map/rainbow_games.py)
share the atlas clock. Each story has 48 poses. At 1.5 s the jet launches
the duck and at 3 s it lands on a helmet. The LF 20 has its own 16-pose
light cycle on the same six-second clock. The selection includes the
vehicle and crew. The hose follows a wider ground layer. One four-second
parachute throw turns the fox upside down. In six seconds the racing snail
from Wuhrmühle completes a lap and beats a carrot-shaped pedal kart over
the chalk line. The driver's bunny ears flutter on the bends. The old
`#minifeuerwehr` link opens `#karottenflitzer`.
The oval is 6.21 × 3.76 m at the outer chalk line. The front wheels
follow the inner lane with at least 3 cm clearance to the divider.
The camera keeps the players clear of the caption and zoom controls
on short screens. Rotating the device refits a selected story until the
viewer pans or zooms manually.

| Painted reference | Native pixels at base / close density | Scale and interpretation |
| --- | --- | --- |
| Road car side-on | 16.5 / 16.6 | 4.4 m, excluding shadow |
| [LF 20](../scripts/map/fire_engine.py) | 29.0 / 29.1 wide | Approx. 7.5 × 2.5 × 3.4 m including reels and ladder, at an angle to the reference car. Exact vehicle dimensions were unavailable. |
| Carrot kart | 5.5 / 5.67 wide | 1.27 m from rear to nose, 1.51 m with the leafy tail. The 0.38 m costume ears are oversized for legibility. |
| Adult and child | 6.5 / 6.25 and 4.5 / 4.08 high | Shared miniature proportions against a projected 1.80 m upright of 5.39 pixels. Helmets add about half a pixel. |
| Play parachute | 11.6 across the rim | About 3 m in diameter. The group including the chair spans 16.5 / 16.0 pixels. |

The 1.25 m paddling pool, 0.6 m cones and 0.55 m wheelchair wheel use
the same projection. The duck is a large pool toy about 0.65 m from bill
to tail. The fox has a 0.57 m wide head. The 0.36 m snail shell, fox ears,
water drops and hose width are exaggerated to read at town zoom.
[Published art tests](../scripts/map/test_fire_drill.py) check the apertures,
vehicle size, hose and helmet contacts, toy flight and finish order.

Regenerate the town and regional scenery in the order at the top of this
guide. Both sites lie inside the town inspection grid. For the illustrated
changes the road masks were checked separately with `regional_traffic.py`.
After the geometry run `footprint.py`, then rebuild the three scenes and
their guide images.

```sh
.venv/bin/python scripts/map/encounters.py feuerwehr regenbogen karottenflitzer
pnpm build
pnpm review:run node scripts/scene-previews.mjs feuerwehr regenbogen karottenflitzer
pnpm build
```

## Albert-Schweitzer-Schule

[Credits](../ATTRIBUTION.md). The RGB DOP20 reference uses the same WMS
parameters as the Realschule with EPSG:25832 bounds
566830,5292820,567070,5293020 at 1200 × 1000 pixels. SHA-256 on 2026-12-17
was `29a7ffe8931b9304e931c02cbfc4723b009afd2965e1e15fe28921ec70e57b9a`.

The survey represents the connected wings as one roof at 21.4 m above
the atlas datum. [The school model](../scripts/map/albert_schweitzer.py)
follows its perimeter and the roof divisions in DOP20. The planted west
roof has five lights. Its 24.6 m south edge spans about 90 native pixels.
A 1.14 m light spans 4.3 pixels across, compared with a 5.4 pixel standing
adult. Compare `?view=5335,745,3` and `?view=5335,745,4.25`.
The falls, central lantern height, entrance bay, window spacing and garden
surfaces are illustrative. This is static scenery, rebuilt with the same
two regional commands as the pitches above.

## Realschule and school sports ground

[School sources and credits](../ATTRIBUTION.md). For the aerial reference
use the RGB WMS parameters in `orthophotos.py` with EPSG:25832 bounds
566600,5292860,566950,5293080 and 1750 × 1100 pixels. SHA-256 of the JPEG
on 2026-12-17 was `8b83e282e1d8fa8c0246df262ef245d53aa87eb2d01c417dc24cdba7a5a7b4b8`.
The four corners of the painted football field fit about 105 × 66 m inside
the larger OSM polygon. The grass runners keep their circuit inside it.
The six sprint lanes run along its north edge. The eastern runway ends in
sand. The red all-weather court and beach field are south of the pitch.

`school_grounds.py` fits array fields to seven areas of the surveyed roofs.
The [school's view from the sports field](https://rs-kisslegg.de/wp-content/uploads/2025/12/Drohne-scaled.webp)
shows timber cladding, a glazed deck frontage and an external stair at
the west end of the south wing. The glazing spans about 11.6 m of the 29 m
wall. The 3.42 m rise is 10.2 native pixels, compared with 5.4 for a
standing adult. Compare `?view=4903,716,4` and `?view=4903,716,7`.
Stair dimensions, classroom bands, arcade details and module divisions
are illustrative. The court lines on the smaller fields,
net and equipment could not be established from DOP20 or the school photos.
The regional geometry and the raster pyramid share the school paths and
faces from `ground_marks.py`. The raster bake samples the painted lines at
four times the tile density before lighting and shadows, then depth-tests
the goals, net and school details against the surveyed buildings and trees.
This keeps the same fields and roofs at zooms 3 and 4 and during fallback.

Rebuild the geometry before the stories so their foreground tests see the
new details. With the regional geometry cache and town survey in place:

```sh
.venv/bin/python scripts/map/vector_region.py --publish
.venv/bin/python scripts/map/region.py --scenery-only
.venv/bin/python scripts/map/runners.py
.venv/bin/python scripts/map/encounters.py realschule pausenaufsicht beinschuss sandkoepfe
pnpm build
pnpm review:run node scripts/scene-previews.mjs realschule pausenaufsicht beinschuss sandkoepfe
pnpm build
```

The runner command rebuilds all four routes. In this survey edition it also
changes older foreground masks at `parklauf` and `lauf-zellersee`. Review
those separately. Only the `sportplatzrunde` sheet, pose stream and model
index depend on the school goals. This unlisted route has no guide preview.

All four stories have 48 poses. At 2.75 seconds the paper plane rests on
the teacher's hair. At 2.67 seconds the supervisor makes the third and
highest jump. At 1 and 3 seconds the football passes between the teacher's
feet and then above his head. At 0.75 and 2.25 seconds the volleyball lands
on the middle pupil's hair. The bench and cheering pupils share
their respective clocks. See `test_realschule.py` for the published contacts.

Measured from the foot anchor to the opaque hair at 2× and 12× density,
the teacher is 6.00 and 6.08 native pixels and the middle volleyball player
4.50 and 4.83, beside the 5.8 px street walker. The other pupils use 0.79
to 0.84 of the adult. The bench is 2.2 m long. The rope spans 2.8 m.
The parked bicycles use the 1.7 m market model. The 7.32 × 2.44 m goals
use the keeper model and the beach net stands 2.28 m high. The football
and volleyball span about 1.08 and 1.25 native pixels and the folded plane
about 2 px (0.53 m). The balls and paper wings are enlarged for
legibility. Compare `?view=4660,804,3.55` with the four direct links.

## Kißlegg station

The scene list has one entry per train. Open `#ice`, `#arverio` or `#bodo` to follow that formation. The legacy `#bahnhof` link opens the ICE. The guide waits for both ends of a selected formation to clear the painted edge and its clouds before following. Selecting a formation preserves the world time. The signed OSM way lists in
`scripts/map/station.py` join at shared endpoints. The centre of each formation
stops at its mapped stop position. The blue Arverio FLIRT has paired white doors and a swept white side marking.
The other regional formation couples two white and yellow Regio-Shuttle cars
with raked cab windows, yellow doors and diagonal window braces. Art references
are the [Arverio FLIRT press photograph](https://www.arverio-by.de/unternehmen/presse)
and the [DB photograph at Kißlegg station, page 9](https://bauprojekte.deutschebahn.com/media/projects/13759/docs/PR_abs48_deutschlandtakt_kisslegg_bf_20240911.pdf#page=9).

The [rolling stock references](../ATTRIBUTION.md#train-dimensions) give
lengths over couplers. The ICE TD spans 106.70 m (27.45 + 25.90 + 25.90 +
27.45), the FLIRT 74.70 m (21.25 + 16.10 + 16.10 + 21.25) and the two
Regio-Shuttles 51.00 m (2 × 25.50). Each painted body leaves 0.15 m at
each end. The FLIRT module split is an estimate based on published lengths.
The ICE TD is a historical reference. Its stop and the compressed timetable
are fictional.

Use `train_models.LENGTHS` to change a formation. The station baker exports
the length and centre offset of each car, the common mask cell and viewport
padding. The exterior painter and mask baker align each coach to the chord
between its two couplers. Adjacent cars therefore share a track point on
a bend. The follow camera, turnbacks and crossing windows use the complete
length, including both cab cars.

ICE calls at seconds 0, 180 and 360 and Arverio at 0, 360 and 540.
They dwell for 14 and 16 seconds respectively. While one train takes the
six-minute return trip towards Wangen via Wallmusried, the other makes
two three-minute trips towards Leutkirch. They swap branches at 360 seconds.
The bodo leaves its own platform after an 18-second stop starting at second
5 of each three-minute trip towards Reute. Each formation brakes, changes
cabs for eight seconds and retraces the same track with its coaches in order.
The eastern and Reute turns are visible. Only the southern run reaches
the camera's cloud margin, for less than 40 seconds per world loop.

The signed ways at the switches are explicit in `scripts/map/railway.py`.
Outside the yard the baker follows connected ways in the regional OSM
extract. The turnaround locations, service frequencies and speeds illustrate
the atlas. The railway generator exports these points and the timetable in
`src/data/railway-turnbacks.json`. Run `.venv/bin/python scripts/map/railway.py`
and then `.venv/bin/python scripts/map/rail_masks.py` to rebuild from the survey.
Use `railway.py --turnbacks-only` for timing changes that reuse the same track
geometry. Update the residents' reactions with `world_events.py` and
`atlas_resident_art.py`.

Scale check for the revised timetables at 3.8 native pixels per metre:
at 2× and 16× sampling, saloons and estates span 17 and 16.75 native pixels
(4.4 m). With coupler allowances the ICE spans 404.56 and 405.81 pixels
(106.7 m), Arverio 284.56 and 284.06 (74.7 m), and bodo 194.28 and 194.03
(51 m). All models retain their original scale.

The camera waits for both ends of a followed train to clear the cloud bank.
At each surveyed crossing, reserve another 8 m beyond each cab and 3 seconds
on either side, wrapping around the 720-second clock. For a formation change
run the station, railway and rail mask generators in that order. Then run
`.venv/bin/python scripts/map/rail_crossings.py --witness`, format the
fixture with `pnpm exec biome format --write tests/fixtures/rail-crossing-windows.json`
and regenerate `regional_traffic.py` and `footprint.py`. Check the Python
reservation tests and TypeScript playback against every crossing window.
Refresh the train and crossing guide images after the first build with
`pnpm review:run node scripts/scene-previews.mjs ice arverio bodo bahnuebergang` and rebuild.

The regional build bakes the station. To rebuild it separately after the town
depth cache is available, run `.venv/bin/python scripts/map/station.py`.
Run `.venv/bin/python scripts/map/network_tracks.py` after changing the footprint,
station coverage or track artwork. The regional build also runs this baker.
It follows every mapped rail way outside the station artwork, including sidings.
Both bakers use the same metre-based ballast, sleeper and rail geometry in
`track_art.py`. Exterior tracks interpolate the heights of the OSM vertices
used by the trains. Buildings, crowns and mapped road bridges cover the track.
A sparse lossless tile pyramid serves zoom 0 through 6 independently of the
train animation. At smaller scales the regional base map carries the alignment.

The baker draws two rails 1.435 m apart, sleepers and both mapped platform
outlines. Cars in a consist follow the track at fixed distances. The timetable uses metres and seconds. Quarter-metre poses use the
street sprite compositor and regional traffic’s packed visibility masks.
Each formation has its own stacking context, ordered at the common platform
cross section. A geometry test checks road-traffic clearance along all three routes. Recheck separation when changing
the yard or traffic lanes. Foreground roofs and trees clip individual coaches
inside each formation. Only views intersecting the station at zoom 0 and above load its artwork and pose pack. The pack delta-codes six-byte poses and groups visibility masks by carriage heading. Within a group it stores each mask byte across all variants consecutively, so the painter can read one column directly from the decompressed bytes. Below zoom 0, the regional renderer draws the same carriages at map scale everywhere and skips the foreground mask downloads. Lightweight camera anchors every 16 metres allow the
guide to locate a train before loading its sprites.

At close range, the station keeps small coach previews and middle-resolution
track strips in the outer buffer. Full detail starts 32 CSS pixels before
the screen edge. Test the coach footprint and shadow in its current heading,
including room for the roof, since the transparent cell can be much wider.
During a pinch out, keep the original detail until the camera settles.

The train renderers and follow camera sample the same phase of the 720-second UTC clock. Panning, zooming and tab visibility control painting. The motion switch freezes the local view and rejoins the current phase when resumed.

### Exterior train visibility

After rebuilding the through tracks with `.venv/bin/python scripts/map/railway.py`, run `.venv/bin/python scripts/map/rail_masks.py` against the same survey. The region generator can reuse its loaded terrain and object index. Each exterior cab and carriage is compared with the height of surveyed roofs and crowns at quarter-metre intervals along the projected track. From zoom 0, the compositor uses the original station poses within the platform section.

A 128 m page holds three arrays of visibility indices followed by cropped, bit-packed cutouts. Clear and fully hidden poses take an index only. Completely clear pages need no file. The signed page number uses the station route's first pose as the distance origin. Each renderer calls `railMasks(signal, refresh).at(kind, part, distance)` on its visible coaches and repaints on a changed mask. Apply the returned function after drawing the centred coach, passing the context and both dimensions in native map pixels. The loader reuses one scratch canvas and up to eight recent pages. Call its `hide()` when leaving the scene. The source depth samples roofs and crowns at two samples per native pixel, so close-ups have finer vehicle edges than the underlying occlusion boundary. [Train mask generator](../scripts/map/rail_masks.py) · [Client lookup](../src/lib/rail-masks.ts)

Keep every surveyed page in `public/map/rail-masks`. The static export uses
[the timetable and coach offsets](../scripts/rail-mask-delivery.mjs) to omit
pages beyond both turnbacks, leaving a quarter-metre sample of slack at each
end. Unknown services keep their pages. Only published pages contribute to
the release URL. After changing how trains move, run
`pnpm exec vitest run tests/rail-mask-delivery.test.ts` to replay the coach
positions through the actual mask loader, including the loop boundary.

## Close-up vehicle and figure artwork

Keep the authored train, car and concrete-mixer geometry in metres in
`scripts/map/train_models.py`, `traffic.py` and `lorry.py`. The baker renders
the same geometry into a small overview sheet and 16-sample close-up headings.
Windows, roof grilles, handles and lights can use the finer sampling. Each
lossless WebP in `vehicle-art/` has a symmetric crop about the model’s ground
anchor. Divide its dimensions by 16 to place it at native map scale.

The renderer requests a heading when a visible actor first needs more samples
than the overview supplies. Moving between poses that use the same heading only
changes position or its foreground mask. A shared cache retains up to 16 MiB of
decoded reusable artwork. Visible actors keep their current heading until the next heading decodes. A shared-cache eviction must not trigger a new decode for a heading that the actor is still drawing.
Actor canvases allocate the cropped backing dimensions at the requested display
density and release the close-up backing when culled. During motion the original foreground samples remove blocked pixels. Their
classification extends just outside the original silhouette so the renderer
preserves the high-resolution exterior on the clear side of a roof. During
station calls, affected coaches use separate 16-sample crops depth-tested
against the LoD2 buildings and crowns at that same density.

For figures with a short repeated movement, bake a cropped strip of phases
using `save_model_strip`. Walkers share one sheet per outfit and direction.
Mallards share eight headings per sheet. Young cyclists share pedalling poses
per helmet colour and direction. The optional signed little-endian 16-bit
frame index maps existing base frames onto these models. Zero means invisible,
the magnitude minus one is the strip and column index, and a negative value
applies the terrain mask. Register a `models` entry in a looping scene's
manifest with the folder, column count and artwork density. A `frames.bin`
index and numbered lossless WebP pages in that folder are sufficient.

Save new transparent artwork with `save_lossless_webp` to preserve the original
RGB and alpha samples, including RGB under transparent pixels. Use the
`.rgba.webp` suffix for sprite textures or scenery with translucent edges and
load them through `loadMapTexture`. A one-pixel comparison selects straight-alpha
decoding on browsers that round native WebP shadows differently from PNG shadows.

The [Burgermoos ground layer](moor-scenes.md#burgermoos-clearing) uses plain
WebP strips with lossy colour and full alpha for continuous landscape washes.
Its translucent strips replace the preview together after decoding.

The school courtyard and cycle-training course also have static high-detail
scenery. Split transparent artwork into native-pixel blocks with
`scene_tiles.save_tile` and return their path and native bounds in
`decorTiles`. The browser retains the baseline image until every close-up tile
in the current viewport is ready. Rerun the affected scene's generator after
changing a model or building. Include the attribution for new sources and cover
a clear or partially occluded pose at the highest zoom in a browser test.


## One sun for the ground and the actors

`scripts/map/sun.py` holds the sun of the whole atlas. A point one metre above
the ground darkens the ground 0.55 m east and 0.35 m north of its foot. On
screen that is 0.445 native pixels to the right and 0.43 up the ground for
every native pixel of height. The terrain baker reads the vector and the two
ground tones (67/255 under roofs, 56/255 under crowns) from there. Actor
shadows are black at 60/255, between the two, with an edge a quarter of a
native pixel soft, stored in three alpha levels to keep lossless sheets small.

Flat painters (`Paint`, the peat `Clearing` and the trail `Patch`) record with
each painted sample where it meets the ground, in a third channel next to
colour and height:

- `p.ground(y)` before upright parts: they stand on native row `y`. A sample
  painted above that row is that far above the ground. `person` does this
  itself and adds its `airborne` lift, so a jump leaves the shadow on the
  ground.
- `p.ground(y, rise=h)` before level parts such as a table top, a goal
  crossbar or a hovering disc: every sample lies `h` native pixels above the
  ground beneath it.
- `p.ground()` before flat ground cover (a rug, a toy track, soil, petals,
  ripples): it casts nothing and darkens like the bare ground when another
  part shades it.
- `p.afloat()` at the top of a scene on open water or a roof keeps the whole
  picture out of the sun pass. Those scenes carry their own painted shade.

The setting stays in force until the next call and is shared by `scaled`
groups. Fills with less than half opacity never cast. The bakers call
`sun.ground_shadow` for the silhouette and `sun.shaded` to lay the artwork
over it: `neighbourhood.baked_frames` for households and encounters, where
the surveyed foreground also hides the shadow, and `Paint.lit` for residents,
the peat workings and the trail fixtures. A shadow that reaches the edge of the
work area is an error. Move the prop or enlarge the area instead of clipping
it. Published `bounds`, anchors and scale measurements describe the artwork
without its shadow. Do not paint a second shadow by hand on dry ground.

The same two bake points grade the flat painters with `sun.graded`. Poster
colours stay in the painters. The grade lifts dark ink to the darkest tones
of the baked town (`#413c39` becomes `#554f4a`), takes 12% off the saturation
and warms white to cream. Upright parts at least three tenths of a native
pixel thick get a 12% darker edge on the side away from the sun, a tenth of
a native pixel wide. Hairline cues and flat ground cover keep one tone.
Ground decor that continues the baked terrain (the peat clearing and the
trail fixtures) passes `grade=False`. Tests and browser checks that look for
a painter's colour in a published sheet translate it with `sun.tones`, which
returns the sunlit and the shaded tone.

Ellipsoid figures (`figures.figure`: walkers, hikers, party guests, pupils,
young cyclists and the concrete crew) test a ray from every ground sample
towards the sun against each oval they draw. A raised foot, a bicycle frame
or a jumping child therefore leaves its own shadow on the ground. Pass
`shadow=False` for a figure on water or on a climbing net. The palette's
second entry holds the shared shadow tone. Venue miniatures
(`venue_models.artwork`: runners, shoppers, playground and beach) cast every
opaque sample by its own height. Cover below 8 cm, such as sand and towels,
darkens with the ground instead of casting. Their cars (`VEHICLES`) and the
concrete mixers are baked without a shadow. The browser casts it, as for
[road traffic](#vehicle-and-train-shadows).

Repaint these actors without baking terrain: `walkers.py`, `party.py`,
`schoolyard.py`, `cycling_school.py`, `hikers.py`, `venue_life.py`,
`shopping.py` and `runners.py` run on the cached town survey, and
`concrete_yard.py --actors-only` keeps the published plant scenery.

`test_sun.py` measures direction, length per metre and the detached shadow of
a raised part on painted pixels for all three painters.

## The 12-minute world loop

The atlas repeats every 720 seconds, aligned to UTC. Read the shared time
passed to the renderer from [map-clock.ts](../src/lib/map-clock.ts). A
scene opened halfway through a trip must show the same instant as a second
tab. Keep that phase when panning, changing detail or loading late artwork.
Pausing freezes the local view. Resuming rejoins the current UTC phase.

- Use `fitWorldPeriod` for independent short gestures. `loopTrack` already
  does this for sprite routes. For example, a preferred 38-second lap fits
  19 times at 720 / 19 seconds each. Keep fractional seconds.
- For coordinated motion, use `WORLD_LOOP_SECONDS` in the browser and
  [world_time.py](../scripts/map/world_time.py) in generators. Plan whole
  repetitions together, including stops, handovers, signals, the follow
  camera and reserved space. Adjust dwell time if a trip must keep its speed.
  Avoid per-scene start times and frame counters.
- Check the last pose against the first at normal speed and sample both
  sides of the wrap. Movement should advance by an ordinary step, with
  contacts, direction and camera intact. Check a full cycle for conflicts.
  Extend [the clock tests](../tests/world-loop.test.ts) or the relevant
  scene test. The [browser check](../tests/browser/world-loop.spec.ts)
  covers two tabs, reload, pause and resume across the boundary.
- A phone that keeps missing frames repaints display-rate scenes on every
  second frame ([frame-pace.ts](../src/lib/frame-pace.ts)). The pace only
  chooses which frames paint. Each painted pose still reads the shared time,
  so never derive a position from the number of paints.

## Checking model scale

1. Pick a plausible dimension in metres for each subject and its props.
   Compare with a surveyed feature or a calibrated peer (a walker, a door,
   a vehicle or the animal's adult counterpart). Check contact points too,
   such as a hand on a handle or paws on the ground.
2. Use `raster.project` for both endpoints. At the current camera angle a
   metre parallel to screen x spans 3.8 native pixels, a metre into the
   scene spans 3.8 × sin(38°) ≈ 2.34 and a metre straight up spans
   3.8 × cos(38°) ≈ 2.99. A 1.80 m upright reference is 5.39 native
   pixels or 43 CSS pixels at zoom 6. Allow for pose, hair and foreshortening
   along the ground. Measure the painted body without padding, shadow,
   wake, raised props or travel over the cycle. Divide sheet samples by
   density. Zoom and device pixel ratio must never change relative size.
3. Correct the source geometry before clipping. For flat illustrations
   use `Paint.scaled` around a support point, including attached parts,
   strokes and height. Keep the map anchor fixed. For tiny story details
   first try contrast and a tighter guide crop. Document any residual
   exaggeration beside the painter or in its scene notes.
4. Regenerate affected tiers, bounds and previews. Check the same pose on
   the base and close views against the surroundings in the fresh export.
   Report the measured size and reference, and add a painted-size regression
   for new model families or scale fixes. Run the existing contact tests
   and `.venv/bin/python -m unittest discover -s scripts/map -p test_model_scale.py`.

The flat adult miniature reaches about 6.1 native pixels from ground to
hair, compared with about 5.8 for a standing street walker. Their illustrated
heads add a little height. Use the same child-to-adult ratio across painters.
The [scale tests](../scripts/map/test_model_scale.py) measure the actual
art and compare each encounter's centre and spread across all three sheets.
Other tests cover the mallards, residents, gliders and dinosaur meshes.
The [animal references](../ATTRIBUTION.md#outdoor-encounters) distinguish
wildlife from enlarged storybook characters. Small moving cues such as the
table-tennis ball and mouse ears need a few visible pixels even at close zoom.

Side-on checks at 16 samples per native pixel give 4.41 m for the passenger
car, 3.88 m for the delivery car and 6.99 m for the mixer. See the
[train dimensions](#kißlegg-station) for coupled vehicles.

## How far out a scene stays visible

Size on the screen decides what a wide view shows, not a zoom level chosen for
each scene. [scene-visibility.ts](../src/lib/scene-visibility.ts) holds the
limits. They count CSS pixels on the longer side.

| What | Limit | Where it applies |
| --- | --- | --- |
| A place with scenery | 24 px, zoom 2.5 at the latest | `placeZoom(bounds)` as the layer's `minZoom` in `map-activities.ts` |
| A story without scenery around it | 4 px, zoom 2 at the latest | `objectZoom` of its box |
| A vehicle or climbing frame without scenery around it | 4 px, about zoom 1 | `vehicleZoom` |
| One person, animal, stall or car inside a place | 4 px, zoom 2 at the latest | Measured from the sprite sheet by `streetSprite` when its route is passed as `poses` |

Below its limit an object fades out over half a zoom level. Give a new place
`placeZoom` with the bounds of its scenery. Its moving parts need no entry.
Household, wildlife and walking layers spread over the whole map and keep a
fixed limit, so that a wide view does not download artwork it cannot show.

Set `handsOver` on a layer when another layer draws the same actors below its
limit, as the railway does for the station's trains. Such a layer switches
without a fade, so no actor appears twice. A follow camera lets go as soon as
the figure it follows is too small to show, even while its place remains.
A tapped actor brings its own limit. A linked camera whose place outlasts its
figures sets `followMinZoom`.

A wide view shows the same world time as a close one. Never replace a moving
scene with a still image: a dinosaur strays up to 80 native pixels from any
fixed pose, 47 CSS pixels at zoom 2.25. The woodland renderer repaints less
often instead. `poseHold` allows half a CSS pixel of lag at that animal's
fastest walk, and zooming in returns to the current pose at once.

The camera marks live zooms in the shared street view. After the first wheel
step, each wheel event extends the preview by 200 ms. Interrupting a WebKit
correction starts the same timer. This covers
the 160 ms wheel interval and two frames at 60 Hz. The map restores full
detail after the last step even when paused. Ordinary pinches settle on
`moveend`. The timer only controls rendering quality. Each pose still reads
the shared map clock.

The woodland renderer keeps the same models while zooming. It draws moving
animals at up to six samples per native pixel and restores up to twelve at
rest. A paused animal can keep its existing sharp canvas. Meshes finishing
together share a repaint. Before drawing each animal, copy adjacent
depth rows only when they sample the same row of the two-sample canopy mask.
The mesh then writes its own depth into each row independently. Clip each
row to the triangle's three edges at pixel centres. Projected shadows have
constant depth and colour, so overlapping faces can reuse a shadow pixel.
Keep the same depth comparisons for the body, shadows and trees.

On release into a close view, sharpen one existing preview immediately and
the rest after one paint opportunity at the same world time. Never defer
the first paint of a newly visible animal. A new scene tick or camera
update supersedes pending work. The shared 24 Hz scene timer counts paint
time toward its interval and leaves at least half the interval for other
work. The map clock remains the sole source of animation time.
Run `pnpm review:run node scripts/benchmark/mobile-pinch.mjs webkit dinosaurs`
to measure the zoom from level 6 to 4, including the hold and release.

Moving coaches use up to eight samples during zoom without changing track
selection. Bike ramps keep their canvases and the park scales its existing
artwork until the gesture settles. The Burgermoos trail retains visible
segments within each of its two resolution tiers. Groups of detailed sprites
such as the schoolyard share a repaint when their sheets finish together.
Their previews stay attached until the new sprites have been painted.

## Adding models and scenes

1. Keep metre-based geometry, survey archives and baking tools on the contributor side. Ship a small camera target and bounds for discovery. A scene may have a second, cheaper representation for the regional overview.
2. Build the ordinary-zoom representation first. Reuse headings or animation phases across actors, keep poses separate from artwork, and include deterministic depth witnesses where actors pass behind scenery. Use a cropped rectangle and a stable ground anchor so changing detail never moves an actor.
3. At close zoom select detail from the physical size on screen (camera scale × device pixel ratio). Partition large scenery by position and model art by the heading, gait or group a visitor can see. Keep a working base image during loading. Bound decoded pixels as well as downloaded bytes, and release offscreen detail.
4. Register the scene, its error message and bounds in `src/lib/map-activities.ts`. Use the shared map clock and motion setting. Keep high-detail art and pose data in the lazy renderer. Pass asset paths relative to `public/map` through `mapAsset`. Put related files in one top-level directory when their format or contents change together.
5. The static export fingerprints the names and bytes in each group and rewrites its public path. See [static delivery](#static-delivery) for tile and model exceptions. Unrelated groups keep their URLs across releases. Release HTML and assets from the same build. Configure a new host to revalidate HTML and cache successful `/_atlas/` and `/_next/static/` responses as immutable for a year. Return missing assets with HTTP 404 and `Cache-Control: no-store`. A plain static file host is sufficient.
6. In a browser test, visit an unrelated area first and verify zero requests for the new asset. At maximum zoom check a recognizable painted feature, retained detail and transfer size. Exercise pan-away, return, pause and slow/failing loads where applicable. Use the iPhone WebKit scenario to inspect the actual captured image and the existing Chromium performance cases for frame timing.

## Sightseeing flight and lake life

The pilot and the camera both call `sightseeingPoint` on the 720 s map
clock. A periodic cubic B-spline passes through the landscape. Sixteen
chords per span approximate distance on the ground, giving a 15.4 km
circuit at about 21.4 m/s. Heading follows the tangent. The signed
curvature sets the bank. Project the aircraft at a nominal 72 m above
the ground, then cast its separate silhouette along the atlas sun. This
is a fictional ride over the illustration.

The upper and lower wings span 9.8 and 9.2 m, compared with 16 m for the
ASK 13 below. The fuselage and spinner span 7.4 m nose to tail. The
propeller sweeps a 2.2 m disc. Its two light arcs suggest rotation without a
strobe. The tyres are 0.70 m across and the cabin rim is 0.82 m wide.
The seated pilot has 0.48 m shoulders, a 0.30 m helmet and a 1.14 m scarf.
The 0.09 m tall goggle lenses and 5–7 cm wing struts are drawn boldly for
legibility. The aircraft and sailplanes share a projection and a face
sorter. Only a change of heading, bank or density repaints the model.
Both canvases shrink to a pixel when out of view. Control-point hulls
cover the aircraft and its shadow. While a visible route is empty, the
map checks for an approaching plane or flock four times a second.

The eight fish at each of the three lake locations share a 24 × 16 native
pixel canvas. The school swims a 24, 30 or 36 s circuit and rises once
every 6 s. At 3.8 pixels per metre a 2.81 pixel body and tail, scaled from
0.71 to 1.1, gives a length of 0.53–0.81 m. The gold fish is the largest.
The broad tail, bright flanks and high-contrast eye make it readable next
to the existing catch at the boat. A surface ring is an interaction cue.
Its radius adapts to zoom to remain visible under a fingertip. A single
tap waits for the map's 220 ms double-tap window, then samples 17 pixels
from the tiles in memory. Up to three splashes can coexist. Each lasts
two seconds. The frozen timestamp includes the date so a wave cannot
reappear a lap later.

For a scale check, freeze the world at second 0. The aircraft at
`?view=1065,2016.49,8` was 37.19 native pixels wide and kept five pixels
of clearance inside its 48 pixel cell. At zoom 4 it measured 37.17.
The gold fish at `?view=1399,2357.92,8` measured 3.04 native pixels,
compared with 3.00 at zoom 4. Both measurements use the painted alpha
mask on the iPhone 13 WebKit and Pixel 7 Chromium profiles. At zoom 6,
the plane spans about 298 CSS pixels and the gold fish about 24, against
43 for a standing adult. After a build, refresh the six WebPs with
`pnpm review:run node scripts/scene-previews.mjs rundflug silberschwarm`
and build again.

Long trips leave the view of many independent scenes. Looping actors,
market scenery, woodland models and hiking parties retain their decoded
artwork for 24 seconds after leaving the view. A quick reversal cancels
expiry. After a longer absence the scene aborts its own outstanding work,
releases its DOM children and reloads on demand. The road and rail
renderers manage their own cross-scene handoffs.

### Balloon and basket cameras

`#ballonfahrt` and `#gans-schoen-verliebt` share one lazy layer, one
balloon and one clock. The camera follows the fabric or the basket's
right side. Both sample the same 24-span spline as the renderer. The
illustrated 11.5 km circuit takes 720 s, faster than a leisurely real
ride. Varying the control spacing slows the ride over town. The three
coordinates give the ground projection in native pixels and the basket
height in metres. Cast a diffuse ground shadow from 15 m above the
basket. The shadow is an approximation on the map plane, including
where it crosses a roof. The travel and shadow hulls reserve both
projections. Check the clock join at `719.99 → 0.01` above Neues Schloss.

The envelope is 17 m across. Its crown rises 23.16 m above the floor
of a 1.90 × 1.50 × 1.12 m basket. At phase zero on the iPhone 13
WebKit profile the fabric measured 64.40 native pixels at zoom 3.5
and 64.17 at zoom 6. The 9.5 pixel basket includes its diagonal and
rim. At zoom 6 this gives a 76 CSS pixel basket against a 43 pixel
standing adult. Hats and hands are oversized like those of the park
guests. The stork band, rigging and basket weave use thicker lines
for legibility. The envelope paints only when its backing resolution
changes. Two smaller canvases animate the passengers and the birds at
6 poses/s below half scale, 15 at the opening zoom and 30 from twice
native scale. The shared street clock moves the entire group at display rate.
When off screen each backing store shrinks to one pixel.

The 45 s courtship repeats 16 times. Undo the vertical foreshortening
of the flight tangent before projecting the goose's wings, head, bill
and feet. The balloon's altitude change does not turn the bird. Use
the projected bill tip at 18.55 and 25 s as the endpoints of the
falling flower. At 32 and 39.7 s the stem passes between the bill and
the duck's crown. In profile the tethered duck measures about 7 native
pixels (1.84 m) and the goose about 5.85 from bill to feet (1.54 m).
The 8.4 pixel extended wingspan represents 2.21 m before projection.
The goose, 0.42 m flower and 0.46 m heart symbols are deliberately
large beside the basket so the exchange reads at zoom 6. The string
is tied to the rim beside the passenger. Follow the [turn and handoff tests](../tests/balloon.test.ts)
and [camera checks](../tests/browser/balloon.spec.ts) after changing a pose.

### Connected reactions

- At 680.45–685.45 s the pilot tips the wings. Around 681.7 s the
  shadow sweeps through the primary school yard. The teacher points,
  children wave and one jumps. A 0.79-scale pupil normally measures
  4.7 native pixels to the hair beside the 5.96 pixel teacher. An arm
  starts from 0.32 m and 0.36 m segments at adult scale. At the peak
  of the jump the feet lift 0.58 native pixels (0.20 m) while the shadow
  stays on the ground. At 695.25–699.125 s the plane crosses the image
  of the castle nest. The adult stork tracks it, then a chick echoes
  the movement. Its spread wings measure 7.58 native pixels (2 m) at
  zoom 3.5 and 6. Both scenes use optional close strips. Prefetch up
  to four seconds ahead and leave the normal pose in place until the
  new texture is ready. Keep the low-resolution background unchanged.
- At `#zugweide` the real-time trigger is the leading cab of the
  illustrated bodo shuttle passing metre 1720 on the Reute branch.
  Stagger the three reactions by 0, 0.32 and 0.58 s. The calf uses
  0.67 of the adult scale. At 62.6 s the raised cow measures 8.83 and
  9.00 native pixels across at zoom 3.5 and 6, the calf 5.83 and 5.92.
  The animals are 14–19 m from the line. They reuse the three
  Oberriedgarten poses and sheets through `rail-pasture.json`.
- Only a school within 18 ground pixels (4.74 m) of the contact at
  that instant reacts. The crest travels from the splash towards the
  fish for 0.9 s. The near fish turn first and the group reforms.
  Freeze at 10.66 s by the dive, 12.93 s by the hook and 5.95 s by
  the paper boat. The angler's wake spans about 10 pixels at zoom
  3.5 and 6, just under the width of the school. A tap takes priority.

With the survey cache present, regenerate the two illustrated close
sequences with `.venv/bin/python scripts/map/schoolyard.py` and
`.venv/bin/python scripts/map/encounters.py schlossstoerche`.
The latter also derives the small herd manifest from the published
pasture. After a build, refresh the nine new guide WebPs with
`pnpm review:run node scripts/scene-previews.mjs ballonfahrt gans-schoen-verliebt zugweide`
and rebuild.

## Wallmusried gliders

At `#segelflug`, the ASK 13, DG 300 and Twin Astir II Acro share one 240-second circuit, launching 80 seconds apart. Each flight and ground retrieval follows the original route and pace. Time at the launch point completes the circuit, and the same three aircraft run it three times per atlas cycle. The generator checks separation throughout the sampled taxi, takeoff, flight and landing tracks. The club's sketch and the DOP20 locate the NW launch and the approach from beyond the railway to runway 25. The northern excursion and the return to the start on the grass are authored for the atlas.

The mesh envelopes measure 8.18 × 16 × 1.45 m for the ASK 13, 6.8 × 15 × 1.39 m for the DG 300 and 8.18 × 17.5 × 1.55 m for the Twin Astir II Acro (length, wingspan, height). The main wheel touches the ground at the same local datum in all three illustrations. The DG 300's narrower cabin follows the flight manual's 0.63 × 0.81 m fuselage cross-section. [Aircraft reference dimensions](../ATTRIBUTION.md#wallmusried-sailplanes)

Run `.venv/bin/python scripts/map/gliders.py` with the regional terrain archives available to rebuild the scene bounds, mown grass and flight pack. The generator samples position, ground projection, heading, pitch and bank every half-second. The camera track is available before artwork loads. The lazy renderer uses the same samples and interpolates attitude from the flight pack on the common map clock. Only visible aircraft allocate full-size canvases, and translation reuses painted artwork until the attitude or display density changes. The same vector model supplies the base and close views. After building, `node scripts/scene-previews.mjs` refreshes the flight thumbnails from the export. Each aircraft has a shareable follow view (`#segelflug-ask-13`, `#segelflug-dg-300` and `#segelflug-twin-astir-ii-acro`). The train and glider cameras sample the map clock on display frames. Closing the follow control preserves the current view.

## Rinninger concrete works

Run `.venv/bin/python scripts/map/concrete_yard.py` with the central regional survey tile in the source cache. The generator reconstructs the yard around the surveyed mixing tower. A transparent difference image replaces its simplified roof envelope with steelwork and open loading positions. Base and tiled close views share the same ground anchors. Each mixer backs under the outlet, waits for loading, then returns to Stolzenseeweg by the eastern gate. Occlusion samples include the illustrated stock, tower, neighbouring survey buildings and crowns. The scene link is `#betonwerk`. After building the export, run `node scripts/scene-previews.mjs betonwerk` and rebuild to publish its three thumbnail sizes.

The two mixers share a continuous 180-second route with a 90-second offset. The extra time fits inside the loading stop, so the inbound and outbound sections retain their speed. The generator checks the join and the distance between the mixers across the world cycle.

## Gartenstraße, Blumenstraße and the solar park

[Courtyard geometry](../scripts/map/gartenstrasse.py) uses the survey IDs of
the two halves and rear return under one ridge. The adjoining garage uses
the same local axes. Across the asphalt, the long planted roof covers two
entrances and terraces. Both the raster and regional generators use these
faces and ground polygons. At zoom 6 a 2.5 m garage opening spans about
60 CSS pixels (7.5 native pixels) against 43 for a 1.8 m walker. Zoom 3
retains the two garages and asphalt apron. The small door slats appear
at street zoom. The hedge polygon excludes people in both household surveys.

Run `.venv/bin/python scripts/map/solar_field.py` after rebuilding the
regional geometry. [The solar park](../scripts/map/solar_field.py) shares
the terrain, shadow, foreground and cropped tile renderer with the Spitalmauer.
At `?view=7606,1230,8` a horizontal cut across the southern bank measures
19 native pixels between rows in the base and detail artwork. This oblique
cut across the 4.4 m pitch spans 152 CSS pixels at zoom 6, compared with
134 for a side-on 4.41 m car. Tables are 3.2 m wide in plan with 0.8–1.8 m
edges. Buildings and panels use physical scale.

After the town depth and regional geometry builds, run the following scripts
from `scripts/map/` in order using the project Python. Run `neighbourhood.py`,
`atlas_residents.py` and `encounters.py schafweide rasenmaeher`.
[Three ewes and a lamb](../scripts/map/sheep_scenes.py) graze at (−131, 426).
At (1356, −553) another sheep steals a mower’s flower. Each 48-frame
sequence takes eight seconds, repeating 90 times per world loop. Measured
at 12 samples per native pixel, the ewe spans 1.27 m from tail to ear and
stands 1.03 m high. The lamb measures 0.83 by 0.67 m. At zoom 6 the animals
stand about 24 and 16 CSS pixels high. The mower spans 0.75 m. The flower
and floating question mark are enlarged for legibility.

## Skatepark and Zaisenhofen vehicle rows

After the regional survey bake, run these from the checkout.

```sh
.venv/bin/python scripts/map/skatepark.py
.venv/bin/python scripts/map/encounters.py skatepark
.venv/bin/python scripts/map/vehicle_yard.py
```

The ramps and vehicle rows use the solar park’s viewport loading and
2× base images. The solar park, Spitalmauer and vehicle rows also have
0.5× overviews, with a second 0.25× overview for the larger solar park.
Run `.venv/bin/python scripts/map/scene_tiles.py` to refresh these four
WebPs from the committed bases without rebuilding terrain or detail.
The images retain the same native bounds, rounding sample counts up on
each axis. Five bits per channel keep the thin translucent shadows.

On entry the [loader](../src/lib/static-scenery.ts) picks the smallest
image covering the display density, including the device pixel ratio.
At 1× DPR, zoom 1 uses the first row below and zoom 2 the second. The
figures sum one cold visit to each of the three sites. RGBA storage
counts four bytes per decoded pixel and excludes browser overhead.

| Required samples per native pixel | WebP bytes | RGBA bytes |
| --- | ---: | ---: |
| Up to 0.25 | 39,068 | 978,984 |
| Above 0.25 through 0.5 | 82,488 | 1,744,984 |
| Above 0.5 through 2, formerly all three ranges | 347,052 | 27,892,480 |

Zooming in replaces the active image only after decoding the sharper
one. Zooming out keeps that image until the scene expires offscreen.
A site entering the view during a zoom out uses the destination density.
A failed upgrade leaves the current picture in place and gets one retry
after 30 seconds or when the connection returns, even on a paused map.
At close zoom the browser replaces it with 8× tiles.
These sites and the Spitalmauer use the cropped tile bounds for loading,
including the normal pan margin. The full bounds still frame the camera.
During zoom-out, retain the sharp tiles and clip the base image to fill
only newly exposed areas. Request any missing
detail at the settled density. Never paint a translucent tile over its base.
Check the quarter pipe at `?view=4958,904,8` and the red car beside
Wangener Straße at `?view=7307.64,4618.31,8`. Rebuild the guide pictures
with `pnpm review:run node scripts/scene-previews.mjs skatepark` between
the first and second exports.

The bright riding surface at atlas y = 905 measures 13.5 native pixels
in the base image and 14 in detail. The 4.2 m lip spans 15.15 native
pixels, or 121 CSS pixels at zoom 6. The grey estate at (7093.68, 4616.97)
spans 17 native pixels in both tiers, or 136 CSS pixels at the same zoom.
Its 4.4 m body and 1.3 m bumper project to 17.08 native pixels at 28°.
The 146 vehicles leave gaps at entrances. The western hall carries eight
additional groups of photovoltaic modules.

The terrier rides a 0.88 m board along a 2.39 m rail, 0.44 m above
the pad, and flips the deck on the return. The 48 frames repeat every
six seconds, 120 times per world loop. Paws to helmet measure 0.83 m,
about 20 CSS pixels at zoom 6 against a 43-pixel adult. The helmet,
wheels and sparks are enlarged for readability.

## Supermarket forecourts

After building the town height and depth caches, prepare the regional survey
archives and run `.venv/bin/python scripts/map/shopping.py`. The generator fits
rows and entrances in local metres for Feneberg, Netto, EDEKA Hammer and ALDI
SÜD. EDEKA now occupies the north end of the shared lot at Erlenweg 1.
Netto stands to the east. At the south end, the 30 × 26 m Rossmann
faces the EDEKA drinks market across two rows of eight parking spaces.
Four parked cars from the west rows now occupy this aisle. A 23.7 m
noise barrier closes the Buchenweg end. The front including its plinth
measures 10.25 native pixels in detail and about 10 in the base image
at x = 5168.48 (3.42 m, about 82 CSS pixels at zoom 6).
The former shop across
Erlenweg stays in the survey without a shopping scene. Survey depth
clips the cars, shoppers and fittings against buildings and tree crowns.
Each forecourt customer drives from a reserved waiting bay to its own shopping
bay and returns along the lot aisle. The driver shares the car's timetable and
walks to the shop during the stop. ALDI repeats every 144 seconds and
the other lots every 120 seconds. Each of the 76 parked cars has a stable ID
and one pose. Their shadows remain part of the forecourt image. At Feneberg
two parked cars use other marked bays to clear the named shopping tour's
turn into the west row. The generator checks all vehicle footprints over the
720-second timetable. The shopping tour tests also check clearance between
each car and the other driver when that person is on foot. Each extra shopper
uses the same world clock. The tests sweep the visible pedestrian pairs and
the shopper's clearance from both cars between successive pose changes.

[Shop elevations](../scripts/map/shop_buildings.py) use each lot’s local
axes and absolute survey heights relative to 640 m. Only the visible sides
receive artwork. Feneberg’s and Rossmann’s north entrances face away.
The [store photographs](venue-research.md#entrances-and-lettering)
place EDEKA’s south doors about 9.8 m from the southwest corner.
The two local customers and both visiting drivers meet that threshold.
The drinks market opens towards the same lot under the west gable.
The ALDI door is 14.45 m east of the lot origin. Both local walks
and the visiting driver use the same final approach. The visiting driver
walks at 1.35 m/s and spends 20 seconds inside, independent of walk length.
The local driver covers the approach at about 1.38 m/s to keep the reserved
parking time. The other pedestrian walks at 1.45 m/s. If the approach changes,
rebuild the [venue and shopping tours](#venue-activities-and-driving-tours)
and the road timetable, then check the full-cycle shopping clearances.

The ALDI and Netto shopfronts end at their paved thresholds, above the LoD2
foundations. The Netto roof and gable share the same ridge and eave vertices.
Repeated ribs, shutter slats and roof seams use whole detail pixels for their
projected width and spacing to avoid alternating thin and thick strokes.

In the 8× detail tiles, both 2.90 m glazed entrance frames measure 70 pixels,
or 8.75 native pixels (expected 2.90 × 2.994 = 8.68). A 1.80 m walker projects
to 5.39 native pixels. At zoom 6 these span about 70 and 43 CSS pixels. Feneberg’s
six panel courses span 108 / 8 = 13.5 native pixels (4.5 m). The first photovoltaic modules
on EDEKA and Rossmann measure 51 × 36 and 50 × 36 detail pixels. The
projected 1.02 × 1.69 m panel should cover 6.46 × 4.61 native pixels. No intentional scale enlargement. See the
[photo references](../ATTRIBUTION.md#supermarket-forecourts).

The ordinary forecourt image stays visible while close-zoom detail tiles load.
Rebuild the export, run
`pnpm review:run node scripts/scene-previews.mjs einkauf-feneberg einkauf-netto einkauf-edeka einkauf-aldi besorgung-aldi besorgung-edeka besorgung-netto einkaufsfahrt`
and build again to include the guide thumbnails.

## Venue activities and driving tours

To refresh the follow tracks alone, run
`.venv/bin/python scripts/map/driver_journeys.py`. Each triple in
`driver-journeys.json` stores changes in frame number and the two map
coordinates in thousandths of a native pixel, starting from zero.
Accumulate all three as integers before converting by the route's frame
rate and position scale. The browser expands a track on first use and
shares it between the guide and the actors.

On the four trips with just a car and driver, the browser checks this
same track before fetching their artwork. It checks on camera updates,
when seeking and four times per second while playing. The 256 native
pixel margin includes a parked car up to 88 pixels from its driver,
four seconds of travel at 34 pixels per second and a full 32 pixel cell
for body and shadow. [Journey tests](../tests/journey.test.ts) check the
margin against both actors throughout the loop. Scenes with extra shoppers,
the pizza recipient or static props keep their own loading bounds.
For example, at second zero the trip through Erlenweg is still outside
a 390 × 728 view at `?view=1871.71,1100.26,3.5`. This defers 52,545 bytes
of artwork and poses, including a 272 × 4,536 sprite sheet.

Run `.venv/bin/python scripts/map/venue_life.py` from the checkout. The generator uses the committed projected survey cells for ground height and building/tree depth, and the OSM street extract for directed driving routes. Ground anchors are fitted to the visible atlas edition. Each of the five driving tours shares a 720-second timetable between car and driver. The follow camera comes from the same baked poses as the actors. It follows the driver from each parked bay to the door and back.

The pizza round starts at Da Salvatore in Zaisenhofen. The Punto covers
4.55 km at a cruising speed of 7.1 m/s, including a delivery on Herrenstraße
and another on Löhleweg in Kißlegg. The driver hands over the cartons at
about 5 min 32 s and 6 min 19 s, returns to the kitchen at 11 min 46 s
and starts the next round at the clock seam. The stops are fictional.

At the first handover the painted courier measures 6.0 native pixels at
base density and 6.13 in detail, including hair and foot depth, against
5.39 for a 1.80 m vertical reference. The 43 cm cartons span 1.5 and 2.0
pixels across the foreshortened stack. The nearly side-on Punto spans
15 pixels at both densities, compared with 14.7 for 3.88 m parallel to
the screen. The scene uses the existing models without enlargement.

The hotel trip to Feneberg and the local trip to EDEKA repeat every four minutes.
The longer ALDI tour and the two-stop tour to Netto and EDEKA use the full
world loop. Each driver shares a clock with the car and follow camera. Their times leave clearance for each store's forecourt customer. The 43 venue cars retain their existing IDs and one pose each. The generator checks their footprints against other parked cars in each scene, nearby through roads and the scheduled resident and venue drives.

[Traffic and resident rendering](traffic-performance.md) records how the
renderer skips distant vehicles, hides offstage coaches and defers resident
detail during a pinch, including the comparison procedure.

The ordinary road generator reads the committed world-time reservations in
`data/road-reservations`. Each pack contains local survey coordinates,
headings and footprint radii, with one sample per eighth of a second for a
full 720-second cycle. Run these commands to regenerate the packs alone.

```sh
.venv/bin/python scripts/map/resident_drives.py --reservations-only
.venv/bin/python scripts/map/venue_life.py --reservations-only
.venv/bin/python scripts/map/shopping.py --reservations-only
.venv/bin/python scripts/map/concrete_yard.py --reservations-only
```

After changing a trajectory, run its generator without the flag to update
the public poses and manifests too, then rebuild the ordinary road timetable.

Each activity ships its own cropped base sprite book, delta-coded poses and small close-view model strips. In `map-activities.ts`, set `ambient` to `false` for a listed venue or `true` for a hidden one. Add `minor: true` to a hidden everyday scene, such as a single animal, a passer-by or passing traffic, to keep it out of the expanded guide. The loader requests the venue’s `forecourt.rgba.webp` only when its manifest declares `decor`. After exporting, run `node scripts/scene-previews.mjs hotel-yoga klaeranlage strandbad schlosspark-spielplatz pizza-express`, then build again to publish the guide images.

## Gartenstraße and Blumenstraße

The neighbourhood has 35 surveyed residential buildings with a ground-footprint centroid within 24 m of either street. Twenty-four have an illustrated household activity. Eleven individual scenes, including the garden party, have selectable artwork and shareable German hash links. The other households read, sweep or tend their flowers. These activities are marked ambient in the registry so visitors discover them on the map.

After building the town height and depth caches, use `.venv/bin/python scripts/map/neighbourhood.py` to reproduce the household inventory, activity views, animation manifests and WebP sheets. To add a discovery, define its miniature in [neighbourhood_art.py](../scripts/map/neighbourhood_art.py) and associate its ID and period with a surveyed house in [neighbourhood.py](../scripts/map/neighbourhood.py). The site selector checks foreground visibility and surface evidence at the foot anchor. Flowers need planted ground, quiet activities need a side or back garden, and sweeping needs a front or side court with a clear patch of paving. Inspect the exported scene at zoom 6 and watch a complete cycle. A fixed household stores its ground anchor once. All artwork densities share that anchor and the same animation phase.

The four neighbourhood drives start in the same district. A selected car keeps its identity on the road, in its parking space and on returning home. The Feierabendrunde and Gartenfest repeat every 180 seconds, the Sonntagsrunde and Herrenstraße shopping trip every 360 seconds. The camera follows the local timetable through parking intervals. The caption shows the scene title throughout. Use `.venv/bin/python scripts/map/resident_drives.py` to rebuild from the local survey cells and road extract. A new trip needs a connected outward and return route, a bay at each stop and a walking route for an errand or visit. The generator checks each pair across the 720-second world loop. It checks clearance continuously between consecutive baked poses, including the heading change halfway through each segment and the rounding of their ground anchors. It also checks that the car stays in its parking bay throughout every advertised stop. The browser suite exercises stop, resume, drive selection and a full cycle.

Compare the touched district and an unrelated view before adding more streets. The [mobile measurements and reproduction commands](neighbourhood-performance.md) cover cold and repeat visits, touch panning, a moving follow camera, and extra on-screen garden artwork.

## Residents and wildlife across the illustrated map

Run `.venv/bin/python scripts/map/atlas_resident_art.py` to regenerate the shared sprite sheets and `.venv/bin/python scripts/map/atlas_residents.py` to regenerate household positions, landscape encounters and their discovery links. The latter uses the pinned regional building and terrain archives, regional geometry packs, town depth and height caches, and the original neighbourhood inventory. All generated browser assets are committed. The static site does not need the survey tools at runtime.

The household generator counts residential, mixed residential and agricultural residential buildings inside the painted outline. It pairs activities with observed planted ground or a paved court and measures the orientation of a candidate to a mapped street. It rejects competing footprints, public grounds and uncertain surfaces before allocating the approximate 70% target. To rebuild the facility supplement from the pinned Geofabrik PBF, run `.venv/bin/python scripts/map/household_facilities.py`. The generator reserves the authored sites along Gartenstraße and Blumenstraße. For an individually staged venue, match the operator’s address to the survey footprint, select usable outdoor ground in the orthophoto, and register it in `venue_context.py`. Record the sources in the [place research](place-context.md). A separate siting pass places wildlife in mapped meadows, woodland and water, checks for roads and foreground obstructions, and spreads the encounters across the landscape. Settlement labels serve as geographic descriptions. They do not define administrative boundaries or individual property lines.

To add a gesture, draw its phases in the household, public venue or countryside art generator, keep all poses inside the surveyed sprite rectangle, and give the style a period and a German title. Reuse an existing style's textures across many locations. A signed map cell key identifies a 256 × 256 native-pixel area. Each row stores the x and y ground anchor, style and animation phase. A repeated household gesture also has a fifth value giving its spacing in native pixels. A few sites in every inhabited area and the wildlife sites also have stable hidden discovery links. The sidebar draws only non-ambient activities.

The rows of every resident ship in one file, `public/map/atlas-residents/cells.json`, grouped by cell. The small manifest lists inhabited columns per row on a finer 32-pixel grid. It allows a phone to open at the palace without fetching the household file for residents outside the frame. Check this index with the same eight-pixel margin as the actors before requesting the shared file. The resident renderer fetches it once, attaches only the cells that intersect the camera and reuses the same detail strip for every visible instance of a style. At wider zoom the base sheet supplies small stationary figures. A bake-time spacing pass compares identical gestures across cell boundaries and both household layers. Each repeated figure stores its distance to a higher-priority instance. Zooming out hides close repeats without moving actors when the camera pans. When the camera leaves an area the renderer drops its canvases and cancels outstanding requests for that area. The existing motion control pauses all household and wildlife gestures. The [mobile measurements](neighbourhood-performance.md) cover town and village cameras as well as the original neighbourhood.

### Residents that notice a pass

Run `.venv/bin/python scripts/map/world_events.py`, then
`.venv/bin/python scripts/map/atlas_resident_art.py`, after a change to a
timetable, a route, the resident rows or a reaction. The first samples
trains, gliders, the biplane, runners, walkers and hikers on the 720 s
loop. It uses Node.js 26 to sample the same biplane spline as the browser
at 0.25 s intervals. Project the aircraft directly down to the ground
before checking the 18 m radius. The sun casts the shadow to one side.
The closest observer in a cluster gets the greeting, with 1.5 s between
neighbours. The flight adds 17 cues to the existing schedule.

`public/map/atlas-residents/cues.json` holds triples of start, duration and
code per observer. The code is twice the index of the gesture (wave,
look up or startle) plus one for arrivals from the right. The art script
paints one reaction sheet per style and density
(`art/<style>r-<density>.rgba.webp`), one row per code that the style
meets. The browser asks for a nearby observer's sheet up to four seconds
before a reaction.

- A window starts on the resting pose of the resident's own gesture and lasts a whole number of gestures. The first and last pose of a reaction row repeat that resting pose, so the renderer changes strip without a jump. `tests/world-loop.test.ts` checks this for every published window.
- To let another event be noticed, add an `Event` (radius, rank, passes per loop) and its passers in `world_events.py`. To let another style react, add it to `REACTIONS` in `resident_reactions.py` and accept `cue` in its painter. Pose the same figure through `noticing()` so that hat, clothes and props stay the same.
- A resident reacts at most six times per loop, with 70 seconds between reactions. Distant residents notice only some passes, so a row of gardens does not rise as one.
- Reactions play from the detail strips only. The town view keeps its base figures and requests neither cues nor reaction sheets. A missing cue file or sheet leaves the usual gesture.
- Scale: the startled fox stays between 0.85 m and 1.4 m long and the upright hare below 0.80 m (`test_resident_art.py`). People keep their base geometry; only arms, lean and gaze change.

### Ground contact and resident animation

The court must contain the broom's entire sweep. Garden beds, the laundry
line, feeder and flowers must clear mapped paving. The generator projects
these parts of the artwork back onto the ground plane, allowing for anchor
rounding. When a prop crosses the edge it tries nearby positions in 20 cm
steps, repeating the house, street, ground and visibility checks. Update
`WORK_AREAS` in `atlas_residents.py` when changing those footprints.
The illustrated plants, furniture and people are fictional.

The atlas-wide resident base sheet carries eight phases. At 6× and 12×
the same cycle uses sixteen phases. Each style shares one crop across its
poses at each density. Rebuild `src/data/resident-art.json` and the WebP
strips together with `atlas_resident_art.py`. The client restores the offset
inside the original 12 × 12 native pixel canvas so a detail upgrade keeps
the same ground contact and picking bounds.

### Outdoor encounters

Run `.venv/bin/python scripts/map/encounters.py` with the surveyed town height
and depth caches and regional geometry available. Each entry supplies a site
in local metres and a painter for a 48-frame cycle. A third coordinate gives
the surveyed support elevation relative to 640 m for the palace ridge. The
same elevation drives both projection and foreground masking. Keep all painted
parts and their [sun shadows](#one-sun-for-the-ground-and-the-actors) inside
the 40-pixel work area and at least 99% visible in every pose.
The [source record](../ATTRIBUTION.md#outdoor-encounters) identifies each site.
Use a shared 255-colour palette per animation for the base and middle
sheets. This limits the number of near-identical colours introduced by
downsampling while keeping a stable palette across frames. The close sheet
retains the original RGBA samples.

Fixed sheets share a crop over the whole cycle. When enough scenery stays
still, `pack_motion` puts a single static image above a grid of animated
patches. The optional `frame.motion` tuple records patch x, y, width and height
within that crop, in sheet pixels. The sprite canvas draws the static region
once and replaces the whole moving region at each pose, including transparent
pixels. Base and detail sheets can make this choice independently.

A fixed encounter or companion can repeat a pose. After palette and crop
selection, store byte-identical samples once if this saves at least 64 KiB
of decoded RGBA and does not increase the WebP size. The optional
`frame.order` maps each clock sample to a slot in that tier's sheet. The
route length and period still describe the entire animation. Use the
logical sample directly on sheets without this table.

A story can be [dressed](scene-dressing.md) with a painted ground layer and
companion cells around its cell: a crop circle and a staring herd, stalls
and shoppers, a fence. Name scenes on the command line to rebake only
those: `.venv/bin/python scripts/map/encounters.py ufo-landung`.

After building, run `pnpm review:run node scripts/scene-previews.mjs schlossstoerche apfel-im-hut platsch-am-obersee baerenexpress strohhutdieb knapp-am-haken-vorbei notenflug`
and build again to include updated guide previews. All encounters also work
with direct links and the surprise picker. Use the encounter tests to check
the detail density, response sizes, fallback and individual gestures.

## Reed beds and the two castles

The [source observations](geodata-research.md#reed-beds-and-castle-silhouettes)
and [old castle study](old-castle.md) describe the survey checks. Ordinary
builds use the committed ATKIS extract and the existing 1 m DOP20 RGBI
vegetation mask. To check for a new WFS edition, run
`.venv/bin/python scripts/map/reed_survey.py`. Use `--record` only after
reviewing a source change. The fingerprint covers feature IDs and
unsimplified polygon coordinates, excluding request timestamps and GML IDs.

`wetlands.py` clips reed outlines to locally supported vegetation, filters
fragments below 30 m² and simplifies the resulting cover. Open-water tints
follow distances of 3, 10 and 27 m from shore or reeds. Stream lines stop
at lake boundaries. Ground painters draw paths above the vegetation.
The town baker adds sparse stems and glints in world coordinates. Regional
packs contain the larger polygons only. No raw image, per-stem geometry
or live WFS request is needed on the client.

`landscape.py` uses the LoD2 identifier to dispatch the two castle models.
The new palace retains its surveyed envelope. The old castle supplies its
own roof faces for shadows. Both use the normal foreground depth test and
spatial bounds. After changing them, run the full scenery sequence at the
top of this guide, including the town and regional traffic bakes. Rebuild
`atlas_residents.py` and `encounters.py` against the new foreground. Check
the grebe links and the frog's landing site against open water. Refresh
affected scene thumbnails from a fresh export and build again.

Review cameras include `?view=1950,1032,5`, `?view=2220,1734,5`,
`?view=1390,2200,2.1`, `?view=-573,-1290,1.7`, `#schlossstoerche`,
`#haubentaucher-0-0`, `#haubentaucher-0-2` and `#frosch-mit-vorsprung`.

## Countryside survey and delivery

The [nursery register and scale checks](nurseries.md) cover three plots
south-east of town. Taller trees and surveyed inventory take priority over
nursery observations. The silver tree variants extend the shared template
table. Check the tunnel end on the 65° axis and the narrow shadows under
the bare hoops in the regional bake and in a close view.

The [farm register and scale checks](farm-bays.md) cover open storage
lanes and a riding arena. Inspect these sites before changing the building
survey. A few generic LoD2 storage blocks represent low or open ground.
Only the regional renderer replaces the reviewed blocks. The measured
lanes, bale rows and loading areas exclude spurious canopy detections.
This leaves trees outside their edges intact.

The [countryside review](countryside.md) covers the field, water, house,
garden and roof evidence. Normal scenery bakes read the committed extracts.
With the existing orthophoto and terrain archives available, run
`.venv/bin/python scripts/map/countryside_survey.py --refresh` to check the
two WFS layers. The extractor rejects incomplete pages and changed geometry,
attributes, source manifests or editions. Review changes before using
`--record --refresh`. Dropping both flags reuses cached XML. The source
fingerprints exclude transient request timestamps. Follow the individual
[garden](garden-borders.md) and [roof](roof-observations.md) review steps
before changing their accepted features.

After updating a layer, run the scenery sequence above, then
`.venv/bin/python scripts/map/atlas_residents.py` and
`.venv/bin/python scripts/map/encounters.py`. Check the inspection reference
and refresh scene previews from the fresh export using
`pnpm review:run node scripts/scene-previews.mjs`. Build again to include
the thumbnails. Use the [browser witnesses](../tests/browser/encounters.spec.ts)
to check painting, picking, motion preferences and close-up bytes.

### Static delivery

The export runs the browser's [tile selector](../src/lib/map-tile-source.ts)
at every grid position within the terrain outline, from the minimum zoom to
the last native tile level. It keeps the opening raster level, regional
geometry and its raster fallbacks, and every track tile listed in the track
manifest. A missing required file fails the build. Only unused build copies
move outside the published directory. The footprint manifest records transparent
spans in the decoded mist alpha with a two-texel safety margin. At zooms 4
and 5 the town tiles share WebP quality 80 and method 6 with both inspection
layers. Regional overview tiles use quality 87. Regional geometry packs keep
complete triangles for each face intersecting the cell's padded viewport.
The exported map omits the former restaurant directory's individual image
crops, addresses and descriptions. Old venue hashes still use the published
positions. Revisit `retiredCrops` and `NEXT_PUBLIC_MAP_CATALOG` in the
exporter before adding a guide that displays them.

The [offline selection](../scripts/legacy-map-assets.mjs) keeps the old
junction survey and thumbnails of unlisted scenes and places in the checkout.
The published guide uses the union of scene themes and trail previews. Place
dialogs use their own larger WebP files. Both the junction and the surrounding
lanes use the road-life fleet. The release fingerprint covers only published
headings, including when a folder also shares or omits railway models.
Each venue's signed `models/frames.bin` gives the highest addressable
close-up sheet. The build leaves surplus sheets from earlier, longer
bakes in the checkout and excludes them from both the export and its
cache key. Clipped poses count towards the last required sheet.

Where the opaque town backdrop covers the viewport and a full viewport of
margin, the outer painting waits for a pointer, camera movement, resize or
failed foreground image. The regional geometry loader shares one capability
probe. It starts the tree library alongside the first wooded cell. Treeless
cells can paint independently. If a cell transfer fails, keep its raster
visible during a retry and on reconnect. A browser without WebGL keeps
the native raster for the whole visit to that area.

The [export packer](../scripts/map-bundles.mjs) combines small vertical
tile pairs, sparse 2 × 2 patches of level-5 railway
track, and pairs of consecutive model strips at the cycling school and
concrete works. A four-entry little-endian uint32 table gives the end offsets
of the original WebP streams, starting at byte 16. Empty slots repeat the
previous offset. The export verifies each stream byte for byte. It keeps
the individual files in the checkout for development and offline bakers.
The opening level needs direct URLs and cannot be bundled.

At town level 5 a pair needs two reachable neighbours of at most
14.5 KiB each. This bounds the extra image bytes at the top and bottom
of a view while keeping smaller pairs together to limit the file count.
For level 3 in the countryside and level 5 in the regional inspection
layer, use 10 KiB per member. At inspection level 6 a single
image already covers four cells. Use 6 KiB per member in both town and
region there. The compiled manifest groups 64-row bands by level. A
32-bit mask for each signed column records the paired rows within its
band. Use floor division on both sides of zero.

The [browser loader](../src/lib/map-bundle-loader.ts) shares pending requests
and decodes only the requested members. Magnified subtiles share one image
URL until the last consumer leaves. Single level-5 town images use the
same abortable request lifecycle. Only the completed blob URL reaches
the image and its CSS edge extension, so a quick reversal can release
the transfer before the server replies. The same straight-alpha decoder still
handles transparent artwork. A cold request can transfer adjacent bytes.
Keep the groups small and compare phone loads before extending them.

Town level-5 pairs and individual tiles share a four-column cache group.
Crossing the size limit changes the version of that strip alone.
Town inspection tiles and regional geometry also use four-column groups.
The countryside and regional inspection rasters
use eight-column groups per level. Levels through 1 share one overview
version. Fingerprint just the published streams in each group.
The common tree library has its own version. Keep geometry cells individually
addressable. At high zoom a single cell can fill the screen and neighbouring
cells would compete with the visible mesh. Each track level has its own
version based on the reachable tiles at that zoom. Offline-only track
tiles and the unused level-zero town raster stay outside those digests.
Each model family has a separate version from its base artwork.
The Zellersee and Wiesengänger hikes share their close-up strips with
Burgermoos. Both halves of the bodo share cab art. The exporter checks
every WebP byte before combining a family. A missing or changed counterpart
keeps that family's original files and URLs. The detail cache shares the
download and texture, while poses, clipping and frame tables stay local.
Each story directory under `encounters/` and `scene-dressing/` has its own
content version. Changing a companion cell leaves both the main story and
neighbouring stories cached. Keep each scene's assets under its ID.

Traffic still streams by patch. At export time a 384-native-pixel grid bounds
the actual consecutive vehicle samples, including sprite padding. Those
smaller bounds govern whether the simulator needs to start. The offline
timetable begins with a little-endian uint32 JSON header length and ordered
course metadata with row counts, followed by 24 columns of bytes from
Float64 elapsed time, pose and rate triples. All timetable packs use gzip.

The [exporter](../scripts/road-packs.mjs) groups complete courses crossing
the opening patch into one timetable. It separates the remaining courses
by purpose and wide-view eligibility. The patch index points to all the
required tables so that poses and curves can load in parallel. Each table
stores identical curves once, with 14 byte columns and a precision table
for elapsed times. Departures remain independent. Check the decoded curves
against the source and verify each patch against its actual lane headers.

## Running scenes

Run `.venv/bin/python scripts/map/runners.py` with the committed regional
geometry and OSM extracts. After exporting, run
`pnpm review:run node scripts/scene-previews.mjs parklauf lauf-zellersee lauf-ach sportplatzrunde`
and build again. [Source notes](../ATTRIBUTION.md#running-scenes)

The park, lake approach and Ach routes use sections of OSM ways 1218931120,
42378358 and 41731412. Each section fits a timed out-and-back with 1.2 s
acceleration and braking ramps and a 0.75 s planted turn. Cruise speeds
are 104%, 100% and 94% of the Strava median speed. The Zellersee section
ends at metre 98.43, before the walkers at metre 114. At the sports ground
two runners follow the same 307.74 m circuit inside the grass pitch one
second apart. The northern sprint strip is separate. All four cameras
are simplified from the projected foot anchors at 16 samples per second.

A supporting stance (outfit 0, heading 30, phase 2) measures 5.50 native
pixels at base density and 5.38 at close density, excluding shadow. The
1.80 m vertical reference is 5.39 native pixels. The corresponding painted
street walker in a standing pose spans 6.33 and 6.25 including hair and
projected foot depth. At zoom 6 the runner spans about 43 CSS pixels.
No deliberate enlargement. Verify the four links at phase zero and compare
zoom 4 with zoom 8 using the same camera points in `src/data/runs.json`.

## Weather, cast shadows and ambient life

These layers tie the moving actors to the baked ground. All of them read the
[world loop](#the-12-minute-world-loop) and stop with **Leben auf der Karte**.

### Cloud shadows

`.venv/bin/python scripts/map/cloud_shadows.py` paints one tileable 256 × 256
coverage texture (`public/map/weather/cloud-shadow.webp`, 7.5 kB, no survey
data needed). [cloud-field.ts](../src/lib/cloud-field.ts) stretches a tile
over 8192 native pixels and moves it one period east per loop, a westerly of
about 3 m/s. [cloud-shadows.ts](../src/lib/cloud-shadows.ts) draws the visible
part once into a canvas of at most 400 000 samples in the `weather` pane
(z 470, above the actors, below the cloud fringe) and hands the drift to the
compositor as one transform animation. Script repaints only after a pan, a
zoom or when the drift leaves the padded canvas. Shade is 20 % at most.
The canvas keeps at least 257 × 256 samples so that Chromium uploads it as
a texture instead of rasterising it again at screen size.

### Vehicle and train shadows

The bakes cast every shadow 0.55 m east and 0.35 m north per metre of height.
[cast-shadow.ts](../src/lib/cast-shadow.ts) uses the same sun for moving
vehicles: the outline is the convex hull of the footprint and of its roof
corners moved along the sun. The solids follow `traffic.py` and `lorry.py`:
a 4.4 m car with a 1.45 m roof, an estate, a 6.9 m mixer and coaches of their
own length, 3.9 m tall. Coupled coach ends cast nothing along the train.
The delivery hatchback is the car at 0.88 of its length under a 1.53 m roof.
The soft rim is 0.8 native pixels drawn as stacked outlines.

- Close-up sprites paint art, tint, shadow and then the existing occlusion
  cut. `blockSprite` spreads its nearest-sample map over the padded canvas
  (`spreadNearest`), so the shadow hides with the part of the body it
  belongs to.
- Clipped base frames of road traffic come from
  [shadowed-sprites.ts](../src/lib/shadowed-sprites.ts). It caches the tinted
  body with its shadow per frame and glaze (96 entries at most) and draws
  it with one `putImageData`. Reading pixels back every frame costs ten times
  the main-thread budget on a throttled phone.
- Up to four samples per native pixel, `paintShadow` copies one raster per
  solid and heading, shared by every actor (1 MiB of samples at most). A
  turning car repaints with one blit. Closer views fill the outlines directly.
  When a vehicle crosses a second foreground mask at the same heading,
  [the model painter](../src/lib/model-art.ts) saves one full-size copy of
  the body, tint and shadow before cutting. Each subsequent pose applies
  its own mask to a fresh copy. The painter drops the saved canvas when
  the artwork, column, shadow or density changes, clipping ends or the
  vehicle leaves the view.
- Outside the yard, trains cut the shadow and body separately. When both
  model and canvas use 16 samples per native pixel, a second partially
  masked paint at the same heading and size saves the uncut shadow at 1:1.
  All coaches share a limit of 4,194,304 RGBA pixels (16 MiB). A coach
  releases its copy on a change of heading, size or density, a clear or
  fully hidden pose, context loss or leaving the view. At full resolution
  both passes share the unpacked mask only for this paint. Each uploads it
  to the scratch canvas before applying its own offsets.
- Story vehicles in looping scenes (shopping trips, the pizza delivery,
  resident drives, parked cars and the concrete mixers) use the same solids.
  `cast_frames.arrange` puts the whole frame of each vehicle in front of its
  clipped frames and lists the runs under `casts` in the scene manifest:
  per solid, triples of first frame, frame count and heading out of 32. No
  request is added. A whole frame gets its shadow from the model painter. A
  clipped frame is composed like clipped road traffic: `keptBits` compares it
  with the whole frame once and the result serves as its mask. A parked car
  is painted once per view.
- The clipped base frames of station trains have no runtime shadow. The
  supermarket forecourts keep the shadow patches painted into their ground
  beneath the bays. Their slow customer car casts none: its 18-pixel cell
  has no room beside the body.

A 4.4 m car spans 16.7 native pixels and its shadow reaches 0.8 m east.
[Unit](../tests/cast-shadow.test.ts) and
[browser](../tests/browser/cast-shadows.spec.ts) tests compare the sun with
`landscape.py`, measure the lit rim on the L 265 and on each story vehicle,
compare the headings with the driven course and check a half-hidden pose of
every journey against its sheet.

### Level crossings

`.venv/bin/python scripts/map/level_crossings.py` reads the committed
[crossing extract](../data/osm/rail-crossings.json) and the regional OSM
extract and writes road bearing, carriageway width and track distances to
`src/data/level-crossings.json`. Crossings up to 12 m apart on one road share
a pair of barriers. [level-crossing-state.ts](../src/lib/level-crossing-state.ts)
derives the closures from the train timetable exactly like
`rail_crossings.py`: 8 samples a second, half the train length plus 8 m and
3 s either side. The road bake reserves the same windows, so no scheduled
car is between the booms. The lamp flashes amber at 1 Hz from 2.5 s before a
closure, when a car may still clear the crossing, and red from its start. The
boom takes 3 s each way and stays down when the next train is
due within 10 s. The road planner reserves all tracks behind the same
barriers for that entire interval, including across the clock seam. Six crossings inside the atlas have barriers. Each gate
stands back along the road until the boom clears every rail axis by 3.2 m.
A gate beyond the track sorts 24 native pixels behind its post and a gate
in front 24 ahead, because a train is one long sprite sorted by its centre.

Scale: the L 265 boom is 4.05 m (15.4 native pixels), the drive post 1.0 m
(3 pixels) and the mast with the St Andrew's cross 2.6 m (7.8 pixels), beside
a 4.4 m car at 16.7 pixels. The lamp glow has a 2.4 pixel radius. That is a
deliberate enlargement of a 0.3 m lantern so that the warning reads at
zoom 3. [level-crossings.ts](../src/lib/level-crossings.ts) repaints a gate
only when the boom step (28 steps) or the lamp changes. After a change, run
`pnpm review:run node scripts/scene-previews.mjs bahnuebergang` on a fresh
export and build again. Cars do not queue at a lowered barrier: the schedule
keeps them at least 19 m away.

### Greylag geese

[bird-flight.ts](../src/lib/bird-flight.ts) flies three skeins of seven geese
across the whole map once per loop at 15 m/s and 34 m above the ground. Each
flight starts and ends beyond the terrain under the cloud fringe. One flight
spans the seam. The skeins pass the Neues Schloss, the Schlosspark and the
Zellersee at world seconds 307, 67 and 547. [bird-flock.ts](../src/lib/bird-flock.ts)
paints three wing frames with the ground shadow (the baked sun at 34 m) into
one strip per skein when it comes within 200 native pixels of the view and
removes it afterwards. Two compositor animations fly the strip and step the
wing beat (0.6 s, 1200 beats per loop). Script corrects them only when they
drift more than 40 ms from the clock and pauses them within 250 ms after the
map stops. `#graugaense` follows the skein that has been over the map longest.

Scale: a greylag is about 0.85 m long with a 1.6 m wingspan, or 6.1 native
pixels. The geese are painted 1.6 times life size (9.7 pixels) because a
true goose is two screen pixels wide at town zoom. Spacing in the V grows
with them to 3.1 m back and 2.5 m to the side. Shadows fall on the ground
plane and ignore roofs and tree crowns. Run
`pnpm review:run node scripts/scene-previews.mjs graugaense` after changing
the artwork. [ambient-life.spec.ts](../tests/browser/ambient-life.spec.ts)
checks the barriers against a passing train and the geese against the clock,
pause, resume and the seam.

### The first minute

[home-view.ts](../src/lib/home-view.ts) frames the Neues Schloss, the park
party, the street in front of it and the weekly market on a 390 × 780 phone.
The static opening and Leaflet share that camera, so keep the centre on a
whole screen pixel at the opening zoom. A followed train inside the cloud margin
reports the seconds until the camera can pick it up again through
[arrival.ts](../src/lib/arrival.ts). A link opened up to 45 seconds before the return waits at the pick-up
point. The dice draw their first three rolls from `openingScenes` in
[surprise.ts](../src/lib/surprise.ts), subject to the usual presence checks.
[first-minute.spec.ts](../tests/browser/first-minute.spec.ts) covers all three.

## Fresh asphalt on Herrenstraße

The fictional [fibre crew](../src/lib/fibre-art.ts) works on the residential
arm from (117.7, 82.8) to (120.4, 49.5) in the town extract. Measure along
the street from the junction and across towards the timber garage. Project
the slope with `ground`. DGM1 samples at 18 m and 32 m give (2354.21,
1260.63) and (2380.51, 1289.75). The patch occupies metres 20.8 to 28.6,
away from the through traffic and the roofs at the mouth of the lane.
Recheck the garage edges and the trailer at the end of the lane after moves.

Use `#glasfaser` at 5 s for the high five, 13 s for the first cut and
14.5 s for the dropped broom. The reversible tandem roller returns over
the cut. Thirty 24-second rounds share the map clock. One 50 × 60 native
canvas draws road and actors together. It caps at 1000 × 1200 pixels
(4.58 MiB), keeps its resolution during pinch and releases offscreen.
The versioned lazy chunk contains the complete artwork at every zoom.
Regenerate the guide via `pnpm review:run node scripts/scene-previews.mjs glasfaser`.
Profile via `pnpm review:run node scripts/benchmark/mobile-pinch.mjs webkit glasfaser`.

At zoom 3 and 7 a 1.80 m walker is 5.39 and 86.2 CSS pixels tall.
The standing worker including helmet measures 1.89 m (5.67 and 90.7 px).
The broom handle spans 1.73 m (5.19 and 83 px) and the cones rise
0.63 m (1.89 and 30.2 px). The roller drums are 0.90 m high (2.7 and
43.2 px), the excavator roof 2.71 m (8.13 and 130 px) and the reel
flanges about 1.62 m across (4.86 and 77.8 px). The broom shaft, hands
and flying chips are thickened for legibility on narrow screens.

## Achweg junction and closed-roof party scene

On both sides of Fürst-Maximilian-Straße at the Achweg junction, keep the
existing OSM street network and LoD2 footprints. Two roof profiles are
refined below. The party uses the rear terrace and two south-facing windows
without removing the foreground roof or showing an interior cutaway.

The DOP20 RGB reference windows checked on 2026-12-27 are in EPSG:25832:

- Roof detail: `566003,5292930,566063,5292990` (600 × 600 JPEG served from
  the 20 cm source, SHA-256
  `6eea004cb5f46d477bb45daa7fae64e4bcd4bfa8891ed902b328bf156184840b`).
- Wider setting: `565955,5292895,566075,5293025` (900 × 975 JPEG from the
  same source, SHA-256
  `214fca2e95cc7db85ad352570c2152a6f86deec9a74ba6c75a43020c70b1ebd9`).

`python3 scripts/map/achweg_roofs.py` projects the terracotta roof,
the darker eastern wing, the rear terrace and the walls with their windows.
It separates the lower annex from the red foreground house (E1), adds two
broad dormers and places three solar banks on the northern neighbour.
Tile courses and fitting heights are illustrative.
`python3 scripts/map/achweg_context.py`
projects subtle paving colours at the mouth of Achweg, the southern and western
forecourts, the eastern court, the northern lawn and the observed hedge edges.
It interpolates the pinned DGM1 surface and clips the overlays under the surveyed
houses and existing tree envelopes. It leaves the roadway, markings, tree
positions and the overall covered-garden outline intact. Neither script ships
the source photographs.

On 2026-12-29 we cross-checked the pinned 0.5 m RGB extract
(`566-5292.jpg` in `data/orthophoto-sources.json`), nDOM1 tile 566/5292
(`canopy` archive pinned in `scripts/map/sources.py`) and the LoD2 faces.
At easting 566027.5 and northing 5292961.5 the
surface is 11.6 m above ground. One metre east it drops to 7.1 m.
The inset runs south towards the E5 projection at 651.25 m, above the
649.58 m connector of E1. At northing 5292948.5 the red house drops
from 10.6 m at easting 566031.5 to 4.8 m one metre east. The renderer
ends the high roof there and paints the lower annex separately.

Google Maps satellite imagery and May 2022 Street View were visual checks
of the roof breaks, railing, white street gable, red neighbour and broad
dormers. The terrace outline (about 2.9 × 8.9 m), window spacing and
finishes are estimates. All dimensions use the state data and the atlas
projection. The party and its furnishings are fictional.

The 5.3 native pixel guests compare with 5.39 for a 1.8 m walker. They stand
about 11 CSS pixels at zoom 4 and 170 at zoom 8. The guide shows them at
about 71 pixels on desktop (6.75) and 50 on a 390 px phone (6.25). A 1 m guard
stands 3 native pixels high and the 0.91 m table spans 3.48 pixels with
a 0.72 m top height. The bulbs, glasses and bottles are enlarged for clarity.
The standing pair toast every six seconds. The 12-second scene repeats
60 times per world loop and the two window guests wave in turn.

The setting generator subtracts the buildings, tree envelopes and roads
before export. Both SVGs stay fully opaque down to the junction's
`placeZoom` limit (−0.5) and fade out by zoom −1. This keeps the roof
and façade colours consistent in the town overview. From zoom 3.5
the party uses one viewport-culled canvas, up to 36 × 43 × 24² pixels.
The 24 cap limits the buffer to 3.4 MiB. At zoom 8 on a 3× display the
browser scales the artwork up fourfold. While visible above the cutoff,
the buffer stays fixed through a pinch. See `tests/browser/hausparty.spec.ts`
for the size and release checks. Measure frame gaps with
`pnpm review:run node scripts/benchmark/mobile-pinch.mjs webkit achweg`.
Its image-copy counters exclude vector drawing on the party canvas.
Build, run `pnpm review:run node scripts/scene-previews.mjs hausparty-am-achweg`
and rebuild to ship the three guide sizes.
