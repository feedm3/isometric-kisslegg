# Illustrated houses and farm buildings

The [wall painter](../scripts/map/facades.py) reads the CityGML
`bldg:function` of the pinned LGL LoD2 building. The
[LGL Baden-Württemberg object catalogue, pp. 151–153](https://www.lgl-bw.de/export/sites/lgl/Produkte/Galerien/Dokumente/ALKIS_OK_6_0_BW.pdf#page=151)
defines the `31001` building functions. The
[SIG3D mapping for special structures](https://www.sig3d.org/files/media/downloads/SIG3D/AG-Fortfuehrung/Stadtmodell_ALKIS_V2_1_1.pdf#page=16)
identifies silos, tanks and canopies. The [LGL credit](../ATTRIBUTION.md)
applies to the modified survey data.

## What the survey tells us

Across the 41 survey archives, 12,427 unique LoD2 building IDs have a use.
To count the illustrated area, take the centroid of the union of each
building's ground polygons including holes, project it at ground-surface
elevation, and check containment in `footprint.OUTLINE`. There are 4,605
such objects. Of those, 4,463 use the styles below. The others include
[Altes Schloss](old-castle.md), which has a residential code and its own
illustration. This is a count by location, independent of how much of a
wall is visible behind trees, roofs or clouds.

| Class | LoD2 codes | Inside the outline |
| --- | --- | ---: |
| Homes and mixed-use housing | 31001 with 1010, 1020, 1022, 1121–1123, 1131, 1222 or 1312 | 1,746 |
| Garages | 31001_2463 | 1,416 |
| Barns, stables and agricultural service buildings | 31001 with 2721, 2724, 2726 or 2729 | 385 |
| Sheds and garden houses | 31001_2723, 31001_1313 | 306 |
| Canopies | 51009_1610 | 285 |
| Factories, workshops, operations and storage buildings | 31001 with 2111, 2112, 2120 or 2140 | 196 |
| Silos and tanks | 51003_1201, 51003_1205 | 90 |
| Transformer buildings | 31001_2523 | 39 |

The survey provides wall coordinates, roof edges and a use classification.
The survey does not place entrances. A mixed-use code does not identify a
tenant or the use of each floor. Window positions, shutters, floor heights,
colours, joinery and cladding are illustrations. Supplementary ALKIS
footprints have no retained use and keep their original treatment.

## Entrances and signs

Start from the real approach in east/north metres. Match a photograph to
the footprint using the road, roof breaks and neighbouring buildings.
An address or a business marker identifies a site. It cannot locate a
door or establish a wall sign. Keep an unconfirmed opening or sign off the
model. A photographed entrance may be behind the roof in this view.
See the site records for [food and drink](inn-details.md),
[businesses](industry-details.md), [shops](venue-research.md#entrances-and-lettering)
and [public buildings](civic-buildings.md).

The shared wall painter leaves residential, mixed-use, shed and industrial
walls without automatic doors. Authored additions own all the openings in
their buildings. In particular a generic door cannot appear below a shop
window, beside a custom entrance or on an unrelated return.

For garages and agricultural service buildings, a gate is an inference from
vehicle access. Test every eligible wall in survey space. The outside lies
to the right of the directed floor edge in an outward-wound LoD2 wall.
A single [hardstanding polygon](rendering.md#ground-surfaces-from-the-orthophoto)
must cover a 2.4 m wide approach centred on that wall, extending from 1 to
4.5 m outside it. The first metre allows for the roof edge in the ground
mask. Continue the full lane straight ahead until it reaches a road or
drive, allowing up to 2 m for a footway. Require a clear run from the
threshold to a full-width crossing into the road within 18 m. A remote
corner of a shared yard cannot establish access. Check competing approaches
anywhere along every other wall, including the ends. They need only 85%
coverage by the union of paved ground, parking and road surfaces. Sample
at most 20 cm apart, counting the half-step uncertainty as paved. This
prevents a kerb, a seam or a lawn in the middle of a long wall from
hiding a second likely approach.
Count even narrow competing approaches before fitting a gate to a wall at
least 3.1 m wide. If zero or several walls qualify, omit the gate.

The [survey](../scripts/map/gate_approaches.py) checks for obstructing
walls and hedges up to the threshold. It also checks that a car fits
4.5 m inside the building. At the threshold, 1 m and 4.5 m out, compare
the centre and both sides of the lane with the building base in both DGM1
and the coarser rendered terrain. Allow 20 cm at the threshold plus 10 cm
per metre of run and at most 25 cm of crossfall across the lane.
Record both endpoints of the chosen edge in local metres. The camera has no
part in the choice. The precise gate position and design remain illustrative.

## How the illustration works

Use the full span of the wall at its base. Leave short returns, upper gable
fragments, holes and uncertain shapes plain. Fit as many complete window
rows as the lowest roof junction permits. Space the bays evenly and keep the
reveal inside the corners. Some low houses have green shutters when there
is room. A fitted barn gate has braces and a garage door has slats.
Taller workshops have a high band of glazing. Under a canopy
the dark recess is painted between posts, preserving the original depth.

An explicitly placed house door, as in the
[Gartenstraße courtyard](rendering.md#gartenstraße-blumenstraße-and-the-solar-park),
includes a glazed panel, transom and handle. A selection of
homes have window boxes. Workshops can have a band of upper windows, and
barns have ventilation slots where the gap under the eave permits them.
Tile courses fit the rise of each pitched roof. Metal roofs use folded
seams. See the [scale checks](landscape-detail.md) for the illustration.

All wall detail uses the original triangles. The [regional shader](regional-houses.md)
and offline rasterizer share the wall coordinates, material code and width.

## Pitched ends

The survey often separates a triangular end from the wall below. Match both
ends of its base to the same complete upper edge in three dimensions. Allow
5 cm of difference in eave height and 15 cm of lateral ridge offset. Use
only fitted house or farm walls 4–28 m wide with a rise of 1.8 to under 8 m.
Leave unsplit walls and partial matches alone.

Within the camera outline, 555 matching triangles have their projected
centre inside the map. Of these, 279 face the viewer. Requiring a dot
product of at least 0.18 between the unit normal and the camera direction
leaves 253 clear viewing angles on 248 buildings, before testing trees
or other obstructions. These comprise 101 single windows, 49 pairs,
39 round openings and 64 timber vents. The openings are illustrations.

In the regional mesh, material roles 3 and 4 above code 21 carry the
rise in 5 cm units. The lower eave is the height origin. This reuses the
existing triangle, with no extra vertices, textures or requests.
The 0.98 × 1.14 m frame is 3.41 px high at zoom 3 and 27.3 px at zoom 6,
compared with 5.39 and 43.1 px for an adult. The round opening has a 44 cm
diameter. The 13 cm strip under the roof edge and 8 cm mullions are
emphasised to remain legible. Inspect `?view=-4907,4719,6` for the
plastered end and `?view=1030,6255,6` for a timber vent.

After changing the painter, update both renderers and
[regenerate the scenery tiers](rendering.md). Numba caches imported
functions inside compiled callers. Use a fresh `NUMBA_CACHE_DIR` for the
rebuild so an older `raster.triangle` cannot silently paint plain gables.
Run the painter checks in a disposable cache.

```sh
pnpm review:run sh -c 'NUMBA_CACHE_DIR="$ATLAS_REVIEW_DIR" .venv/bin/python -m unittest discover -s scripts/map -p test_facades.py'
```
