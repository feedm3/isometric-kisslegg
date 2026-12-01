# Regenerating the atlas

The web app ships a complete generated map. Only contributors changing the
cartography need the Python toolchain. Use Python 3.13 for the pinned native
wheels. Run these commands from the repository root.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r scripts/map/requirements.txt
.venv/bin/python scripts/map/build.py
.venv/bin/python scripts/map/region.py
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
settlement. When adding another outer village, extend the bounds in
`region_sources.py`, use its `--record` option to pin new survey tiles, and
check the overview and native detail at the new edge. For historical details,
link the municipality, the operator or the regional tourism office. Rebuild the
atlas to update projected positions and thumbnails.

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
   signed. Each 256 px map tile carries 512 image samples per side. The town
   samples geometry at 3× linear resolution before reducing it to 2×. The
   regional pyramid is generated from lossless intermediate levels. A small
   overview stays behind the tile layer during camera changes. The car sheet is a
   lossless PNG for exact alpha edges. Each six-byte little-endian pose
   contains signed screen x and y followed by an unsigned sprite index.
   Entries are 0.32 m apart. The manifest maps each lane to its entries.
5. **Motion.** Cars travel in right-hand lanes and share a reservation through
   the Herrenstraße crossing. Followers keep a seven-metre centre spacing.
   Ten cars use the L 265, six travel in opposing lanes on the K 8043, and one uses the residential approach and waits
   off-scene for 90 seconds between local trips. These are illustrative
   frequencies. Open routes fade at the ends. Motion targets 24 updates per second and
   stops in background tabs and away from the town centre. Pan and zoom remain available when paused.

## Carriageways, sidewalks and future pedestrians

Kißlegg’s through-road follows the L 265 along Schloßstraße, Herrenstraße and
Wangener Straße. Use the road reference when building the driving graph. In
particular, several ways named Herrenstraße have a different road class. The
state resurfacing report also documents sidewalks on Wangener Straße. [Regional
road authority](https://rpt.baden-wuerttemberg.de/presse-und-soziale-medien/pressemitteilungen/artikel/l-265-fahrbahndeckenerneuerung-der-ortsdurchfahrt-kisslegg/)
· [Municipal noise action plan](https://www.kisslegg.de/buerger/gemeindeinfo-wirtschaft/gemeindeentwicklung/ortsplanung)

The renderer builds joined road polygons in metres. Mapped lane markings take precedence. On Fürst-Maximilian-Straße the
renderer continues the dashed centre line across two-way K 8043 segments
where the marking tag is missing. The LGL DOP20 orthophoto shows the dashes
past the bridge and into the unnamed approach (OSM way 33736242). Explicitly unmarked sections stay clear. A sided sidewalk tag adds a light strip on the indicated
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

For walking animation, first import walking access and crossing nodes by OSM
ID. Build a foot graph from mapped paths, the appropriate side of tagged
sidewalks, and confirmed shared streets. Join opposite pavements at verified
crossings. Check curb transitions, steps and access on a short town-centre
walk before baking pedestrian sprites against the existing scenery depth.
A residential road's classification alone establishes neither pedestrian-only
access nor a safe crossing. [OSM living streets](https://wiki.openstreetmap.org/wiki/Tag:highway%3Dliving_street)

## Bike park and cemetery

The dirt circuits at the Bikepark Kißlegg were traced from the open LGL
DOP20 orthophoto, in EPSG:25832. The extraction window was 565975, 5292000
to 566145, 5292170. Source vertices live in `data/bikepark.json`. Both the
baked track and the illustrated riders use the same rounded, terrain-projected
lines. Rider speeds, clothes and positions are illustrative. The animation
sleeps outside the park view and respects the motion switch and reduced-motion
preference. [Municipal bike park](https://www.kisslegg.de/buerger/freizeit-kultur/ausflugsziele/bikepark)
· [LGL orthophotos](https://www.lgl-bw.de/Produkte/Geodatendienste/Luftbildprodukte/)

The Friedhof St. Anna guide entry is anchored inside the mapped cemetery
boundary. The main visible paths are traced from DOP20 (EPSG:25832, 565435, 5293310 to 565635, 5293520), with no individual grave locations recorded. [Cemetery boundary](https://www.openstreetmap.org/way/41708539)
· [Municipal cemetery information](https://www.kisslegg.de/buerger/leben-wohnen/friedhof)

## Browser geolocation

The regional build also exports a small geographic calibration grid and a
grayscale terrain PNG. The client interpolates unraised camera coordinates and
local ground elevation, then checks the projected point against the illustrated
rectangle. It loads the terrain on the first relevant location request. Browser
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
