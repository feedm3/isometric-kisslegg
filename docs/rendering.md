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
```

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

## Illustrated footprint

The survey covers a wider area than the published atlas. The convex outline in
`scripts/map/footprint.py` follows the marked area around Kißlegg in native
town-camera pixels. It includes the farm cluster at Reute, the farms
south of Wallmusried and the small eastern loop near Schattenhof. The browser uses that outline for land tiles, destinations and
geolocation. The four village pins lie inside it.

Run `.venv/bin/python scripts/map/footprint.py` to rebuild the cropped overview,
the footprint manifest and the original cloud artwork from the committed regional
tiles. The full regional build also runs this step. The cloud image uses a fixed
noise seed and shares the land's projection, so the banks stay in place during
pan and zoom.

## Reconciling building editions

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

The source of the guide is `data/places.json`. Use the public Kißlegg App
directory for venue names, categories, addresses and links. Match coordinates
independently to a business, address or surveyed building and record the source.
Coordinates are longitude followed by latitude. Each restaurant belongs to a
settlement. For historical details, link the municipality, the operator or the
regional tourism office. Rebuild the atlas to update projected positions and
thumbnails.

To include a village already covered by the regional survey, extend the
clockwise convex `OUTLINE` in `scripts/map/footprint.py` and regenerate the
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
2. **Landscape.** Build a ground texture from mapped polygons and ways, sample
   the 1 m terrain, rasterize real LoD2 roof and wall polygons and place tree
   crowns at peaks of the normalized surface model. The steeple cap and
   façade patterns are illustrated. Canopy inference can merge adjacent
   crowns or include other elevated objects.
3. **Visibility.** For each triangle sample, interpolate world height. At a
   fixed screen pixel, greater height lies closer along the orthographic
   viewing ray. Keep the highest sample as well as its colour. Project cars
   with the same camera at their local road elevation and discard occluded
   pixels. The sprite book deduplicates matching colour and alpha patterns.
4. **Delivery.** The regional pyramid spans zoom −5 to 1. Each village gets
   additional zoom 2 and 3 detail from the LoD2 meshes and canopy heights.
   Hamlets and farmsteads get detail tiles around their mapped centres.
   Every regional block composites roof, wall and crown samples by their world
   heights before downsampling. Terrain shading uses a 10 m regional grid. At the finest zoom outside a
   village, the client enlarges the corresponding area of its regional tile.
   The central atlas supplies its own depth-rendered detail with a 64-pixel
   transition into the countryside. Car routes end inside that transition. Tile indices are
   signed. Through zoom 3, each 256 px map tile carries 512 image samples per side. The town
   samples geometry at 3× linear resolution before reducing it to 2×. The
   regional pyramid is generated from lossless intermediate levels. A small
   overview stays behind the tile layer during camera changes. The car sheet stores cropped 2× compact and estate-car frames in a lossless PNG. Its manifest records the crop within the centred cell and the bounds of short lane sections. Each six-byte little-endian pose
   contains signed screen x and y followed by an unsigned sprite index.
   Entries are 0.32 m apart. The manifest maps each lane to its entries.
5. **Motion.** Cars travel in right-hand lanes and share a reservation through
   the Herrenstraße crossing. Followers keep a seven-metre centre spacing.
   Twenty-eight cars use the L 265, sixteen travel in opposing lanes on the K 8043, and one uses the residential approach and waits
   off-scene for 90 seconds between local trips. These are illustrative
   frequencies. Open routes fade at the ends. The K 8043 cars disappear before the L 265 conflict area, with 13 m reserved for clearance. The small stream bridge on K 8043 (OSM way 215456212) currently follows the terrain under the deck. A future bridge pass should set the pavement and moving vehicles to the same deck surface. Visible street scenes target 24 updates per second. Hidden tabs and
   offscreen scenes skip painting. Scheduled journeys follow the page clock. Pan and zoom remain available when paused.

## Close zoom

The map opens at zoom 4 on Herrenstraße near the Ochsen. At zoom 5,
each logical town pixel occupies four CSS pixels. The tile layer loads half a
tile beyond each viewport edge and refreshes that margin during a drag.
Close detail covers the town up to its outermost 128 logical pixels, where
the native town tiles provide the transition into the countryside. The
[close-zoom generator](../scripts/map/detail_zoom.py) rerenders the surveyed
models, trees, ground and road artwork. It samples geometry at 10×, draws
ground artwork at 32 pixels per metre, then exports separate zoom-4 and zoom-5
tiles. Each WebP is 512 × 512 pixels (1 MiB decoded RGBA). The zoom-4 tiles
span 128 logical town pixels, their zoom-5 children span 64. Each integral zoom
displays its tile at 256 CSS pixels, enough for a device pixel ratio of 2. Bounded render blocks
keep peak memory independent of total coverage. The [coverage rectangle](../src/data/detail-zoom.json)
uses native town pixels and must align to the 128 px grid. Outside it, the
client uses the existing zoom-3 town or village tile, or the zoom-1 countryside
tile, including at negative tile indices.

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
The state catalogue records classification. Individual road paint and actual
traffic counts require separate observations.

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
walking access and barrier/crossing tags. The baker cuts the path at roads, railways and mapped stops and excludes the surveyed and supplementary building footprints with 0.4 m of shoulder clearance, then trims the ends. Each walker takes a short break
before retracing the same ground with a separately drawn return heading.
Clothing, stride, speed and the number of people are illustrative.

`scripts/map/walkers.py` uses the full town depth buffer during `build.py`.
The output includes `walkers.png`, six-byte poses in `walkers.bin` and
`src/data/walks.json`. The signed x/y fields store the foot anchor in quarter
pixels. Subtract the sheet anchor divided by its sample density when drawing.
The manifest identifies the two traversals of each walk. Cars and pedestrians
share a 24 Hz clock and depth order, and culled actors skip canvas updates.
Both follow the map's motion switch and browser visibility. The research guide
covers the art and geometry needed for [future local scenes](town-life.md).

The town build runs `scripts/map/ducks.py` to export `public/map/ducks.png`, `public/map/ducks.bin` and `src/data/ducks.json`. The [mallard guide](mallards.md) describes the artwork and the two swim paths.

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
boundary. The main visible paths are traced from DOP20 (EPSG:25832, 565435, 5293310 to 565635, 5293520), with no individual grave locations recorded. [Cemetery boundary](https://www.openstreetmap.org/way/41708539)
· [Municipal cemetery information](https://www.kisslegg.de/buerger/leben-wohnen/friedhof)

## Cycling school

The `#fahrradschule` view fits the entire Jugendverkehrsschule. The vector survey in `data/cycling-school.json` traces the variable pavement widths, islands, mini-roundabout, crossing, arrows, stop lines and school apron from the LGL DOP20. The OSM network guides the alignments under the southern tree canopy. Eight children keep right through the full training street network, including the mini-roundabout and both southern bends. The parking apron is scenery. Each signal head shares its approach geometry with the painted stop bar. Riders brake, wait with their front wheel behind the bar, and start when their direction turns green. The two axes alternate with a short all-red clearance interval. Whole signal-cycle offsets keep the eight riders synchronised and clear of each other throughout the loop. The signal timings illustrate a lesson with the police instructor. [School reference gallery](https://www.verkehrswacht-allgaeu.de/angebote-tatigkeiten/radfahrausbildung/)

The region build projects the original vector artwork through the terrain and clips pavement and bicycles against the same town and regional foreground surfaces across the western map edge. With the verified central survey archives and town height/depth caches present, `.venv/bin/python scripts/map/cycling_school.py` rebuilds this scene independently. The shared clock handles pausing, visibility and reduced motion.

## Browser geolocation

The regional build also exports a small geographic calibration grid and a
grayscale terrain PNG. The client interpolates unraised camera coordinates and
local ground elevation, then checks the projected point against the illustrated
footprint. It loads the terrain on the first relevant location request. Browser
tests compare the blue dot with independently surveyed buildings and exercise
out-of-bounds readings and permission denial.

## Checking a change

The [renderer comparison](renderer-benchmark.md) measures the original raster, supersampled raster and live WebGL2 against identical survey geometry.

Run `.venv/bin/python -m unittest discover -s scripts/map` for analytical projection, slope and occlusion checks. Run the browser suite after building the static site. It checks realistic
stop-line contention and three surveyed-road poses: total building occlusion,
partial building occlusion and partial tree occlusion. Inspect the screenshots
in the ignored `test-results/` directory. The CPU profile prints its sample
duration, observed sprite updates, frame interval and main-thread time. Chromium
CPU throttling measures a test browser on its host hardware. Physical GPU,
memory and thermal limits vary.

A source or camera change can move a witness pose. Review both the scene and the
source geometry when updating those samples. A camera rotation needs a fresh
tile pyramid and fresh masks for every pose.


## Regional vehicles and the park party

The regional build projects right-hand lanes onto the same terrain used to paint each street. In the town it reads the depth and height caches produced by the town build (about 447 MiB under `.cache/sources`). Outside it samples a small neighbourhood of the regional scene's roof, crown and terrain heights. It stores clean headings once for a compact car, an estate car and a three-axle concrete mixer. Each partially occluded pose adds a bit mask over the vehicle’s painted pixels. This also handles a visible sliver of cab beside a foreground roof. Files in `public/map/road-life` are self-contained gzip-compressed patches with a small JSON header, quarter-pixel lane samples and a deduplicated visibility table. Only patches intersecting the camera are decoded. Panning away releases their canvases and buffers.

The dense central junction uses its own queue. The regional generator excludes its occupied corridors, merges compatible public ways and fades vehicles at the ends of those drives. A classified corridor continues through street-name changes. Each storage section carries its local OSM name and shares the corridor’s vehicle spacing, speed and phase. A vehicle reaches the first pose of the next section at full opacity. At crossing roads the lower-priority approach ends before the conflicting lane. These ambient trips illustrate road activity. Their source is the [state road network](https://mobidata-bw.de/dataset/strassennetz-netzknoten-baden-wuerttemberg) and OSM access/direction tags. No real traffic counts, schedules or company deliveries are implied. Bridges, tunnels and restricted roads without a verified route/height are skipped. The OSM geometry and SIB edition, sources and credits are recorded in [the attribution file](../ATTRIBUTION.md).

The Schlosspark party reuses the walker compositor at six artwork samples per native map pixel. Each of its 50 guests has a role, a ground anchor, a gesture period and a phase. The generator checks the lawn and clips gestures against the measured scene. The illustrated stage, speakers and garland share a static image. Band members are projected from the top of the deck while the audience is projected from the lawn. The guide and `#parkfest` fit the crowd in the available viewport. See [the town-life guide](town-life.md) for adding later scenes and [the benchmark](renderer-benchmark.md) for measurements.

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

## Kißlegg station

Open `#bahnhof` for the ICE. Repeated selections of the station scene frame the current ICE, Arverio and bodo positions in turn. The signed OSM way lists in
`scripts/map/station.py` join at shared endpoints. The centre of each formation
stops at its mapped stop position. The blue Arverio FLIRT has paired white doors and a swept white side marking.
The other regional formation couples two white and yellow Regio-Shuttle cars
with raked cab windows, yellow doors and diagonal window braces. Art references
are the [Arverio FLIRT press photograph](https://www.arverio-by.de/unternehmen/presse)
and the [DB photograph at Kißlegg station, page 9](https://bauprojekte.deutschebahn.com/media/projects/13759/docs/PR_abs48_deutschlandtakt_kisslegg_bf_20240911.pdf#page=9).
The three trains shuttle between the ends of separate OSM running sections, brake
at both ends, wait eight seconds to reverse and call at the platform in both
directions. Section endpoints, timing and shortened train lengths are illustrative.

The regional build bakes the station. To rebuild it separately after the town
depth cache is available, run `.venv/bin/python scripts/map/station.py`.
The baker draws two rails 1.435 m apart, sleepers and both mapped platform
outlines. Cars in a consist follow the track at fixed distances. The timetable uses metres and seconds. Quarter-metre poses use the
street sprite compositor and regional traffic’s packed visibility masks.
Each formation has its own stacking context, ordered at the common platform
cross section. A geometry test checks road-traffic clearance along all three routes. Recheck separation when changing
the yard or traffic lanes. Foreground roofs and trees clip individual coaches
inside each formation. Only a view intersecting the railway at detail zoom loads
its artwork and pose pack. Lightweight camera anchors every 16 metres allow the
guide to locate a train before loading its sprites.

The map keeps one in-memory clock for the lifetime of the page. A scene reads
its scheduled pose from elapsed playing time when it becomes visible. Panning,
zooming and tab visibility control painting. The motion switch freezes time
for the whole map, including offscreen trains. The stateful junction retains its
crossing reservation and queue between visits.
