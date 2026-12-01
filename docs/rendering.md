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
before committing. For the regional land cover and ways, the committed
`data/osm/region.json.gz` comes from the dated Geofabrik Regierungsbezirk
Tübingen extract. To regenerate it, run `.venv/bin/python scripts/map/region_osm.py`.
The importer checks the PBF against `data/osm/source.sha256`. Keep a local
copy of the dated PBF if the upstream archive rotates. See [the data licences](../ATTRIBUTION.md).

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
   and elevation. The native town image is 4096 × 3072 at 3.8 pixels per horizontal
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
   Every regional block composites roof, wall and crown samples by their world
   heights before downsampling. Terrain shading uses a 10 m regional grid. At the finest zoom outside a
   village, the client enlarges the corresponding area of its regional tile.
   The central atlas supplies its own depth-rendered detail with a 64-pixel
   transition into the countryside. Car routes end inside that transition. Tile indices are
   signed and all layers use 256 px WebP tiles. The car sheet is a
   lossless PNG for exact alpha edges. Each six-byte little-endian pose
   contains signed screen x and y followed by an unsigned sprite index.
   Entries are 0.32 m apart. The manifest maps each lane to its entries.
5. **Motion.** Cars travel in right-hand lanes and share a reservation through
   the Herrenstraße crossing. Followers keep a seven-metre centre spacing.
   Open routes fade at the ends. Motion targets 24 updates per second and
   stops in background tabs and away from the town centre. Pan and zoom remain available when paused.

## Browser geolocation

The regional build also exports a small geographic calibration grid and a
grayscale terrain PNG. The client interpolates unraised camera coordinates and
local ground elevation, then checks the projected point against the illustrated
rectangle. It loads the terrain on the first relevant location request. Browser
tests compare the blue dot with independently surveyed buildings and exercise
out-of-bounds readings and permission denial.

## Checking a change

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
