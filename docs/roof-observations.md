# Roof fields in Kißlegg and the surrounding farms

The first survey located 98 blue-grey fields and 58 pale inserts on 112 buildings.
The [26 December review](landscape-detail.md) adds 527 coplanar fields
on 213 other buildings and records a checksum for each native crop.
The images support the position and broad appearance of each field. Module
seams, glazing, framing and lift above the roof are artwork. The data do not
establish installed capacity, operational status or the function of each insert.

The [extractor](../scripts/map/roof_observations.py) uses the 58 pinned LGL
DOP20 colour cells at 0.5 m per sample. It measures each LoD2 face in axes
aligned with its slope or longest flat edge. It filters by local colour,
contrast with neighbouring tiles, size, rectangularity and support along
the edges. It keeps clear of roof holes, existing contrast patches, manually
registered arrays, the church and both castles.

On 11 December 2026 the 278 candidate rectangles on 202 buildings were checked
against native 20 cm DOP20 crops. Tree shadows, roof steps, parked vehicles
and ambiguous contrasts were rejected. The 156 retained rectangles cover 120
faces, with 59 rectangles more than a kilometre from the survey origin.
The nearest trim lies 19 cm inside its modelled roof boundary. This is a
clearance within the illustration, independent of the survey accuracy.

## Rebuild

Run `.venv/bin/python scripts/map/roof_observations.py` with the regional
building archives present. The command verifies the RGB cells and LoD2
archives, checks the candidate digest against the [review](../data/roof-observations-review.json)
and reproduces `data/roof-observations.json.gz`. The usual scenery generators
read the committed extract. Only the baked tiles and normal regional mesh
packs reach the browser.

For a new survey, inspect the output of `list(roof_observations.survey())`.
Each entry contains a building seed, zero-based roof face and its candidate
fields. Each field stores the contrast and three successive local XY corners.
The review selects fields by seed, contrast, face and first corner. Inspect
changed candidates before replacing their review records and digest.
Recreate a crop with the [LGL colour WMS](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities)
using WMS 1.1.1 GetMap, EPSG:25832, the recorded bounds, five pixels per
metre, empty styles and JPEG. The review records each accepted crop's SHA-256.

Useful camera checks include `?view=3919,1283,6` for a house,
`?view=-2888,-3188,5` for a rural roof and `?view=442,-444,5` for larger
fields. See [source credits](../ATTRIBUTION.md) for reuse terms.

## Small roof fittings

The [fitting register](../data/roof-fixtures.json) records 354 roof faces
on 325 additional buildings. The review used the native LGL colour service
on 26 December 2026. Recreate its 31 accepted JPEG crops with the WMS
settings above. Each crop key records its exact bounding box in EPSG:25832
and response SHA-256. A changed image calls for a fresh review. The
acquisition date of each photograph is unknown.

Each check contains the building seed, zero-based roof face, crop key and
a list of observations. Coordinates are local east and north metres
relative to `sources.ORIGIN`, rounded to centimetres. The survey digest
guards the face indices. The register is a reviewed artwork input. The
images stay outside the repository and the published site.

| Mark | Stored geometry | Interpretation |
| --- | --- | --- |
| `cap` | Centre, width, vertical rise | 208 bright tops with an adjacent narrow shadow. A flue and a vent can look alike. |
| `shed` | Three corners starting along the high edge | 12 projecting roof sections drawn as shed dormers. |
| `pale` | Three consecutive corners | 179 light rectangles with a dark rim. |
| `blue` | Three consecutive corners | 35 cooler, darker fields with illustrated divisions. |

Review a candidate on the plane of the LoD2 slope. Follow the eave and
downhill axes, account for the local illumination in the photograph and
reject shadows from nearby trees and roof steps. Skip previously detailed
buildings, contrast patches, uncertain overlaps and fragments at the ridge.
The narrowest measured margin to an outline is 22 cm including the base
flashing. Separate footprints on a slope leave at least 59 cm between them.
Check the source again before identifying the use of an individual fitting.

The [models](../scripts/map/roof_fixtures.py) use the atlas sun. Project
each lid along its rays onto the supporting slope, clip to the interior
including holes and offset the ink in depth along the camera ray. This
keeps the outline stationary on steep roofs. Skip the ink and flashing
where the roof normal has a dot product below 0.05 with the unit view
direction. Packed coordinates can reverse their order on these nearly
edge-on faces. Keep the raised structure. Project the base and top
together for the ground shadow. The [coplanar inserts](../scripts/map/roof_inlays.py)
use the existing divider material. No new runtime layer is required.

### Scale checks

At zoom 3 a 1.80 m adult projects to 5.39 px vertically. At zoom 6 the same
height measures 43.1 px. The shaft widths are illustrated in three classes
of 54, 65 and 76 cm according to the observed shadow width. The vertical
rises of 0.95, 1.25 and 1.55 m approximate the relief suggested by the shadow
length and pitch. The rises measure 2.85–4.64 px at zoom 3 or 22.8–37.1 px
at zoom 6. The 13 cm lip and 9 cm collar are emphasised for readability.

At `?view=1125,9435,6` each square 67 cm lid on building 1371860166
projects to 3.56 × 2.19 px at zoom 3 and 28.5 × 17.5 px at zoom 6.
At `?view=2418,4183,6` the dormer on building 94363359 spans 2.80 × 2.99 m
in plan. Its upper face projects to 14.72 × 10.38 px and 117.8 × 83.0 px
respectively. The simplified vertical front rises with local pitch to a
maximum of 1.70 m. The 7.2 cm standing seams, glazing and surrounds are
artwork. Check the same cameras at zoom 3 for the base silhouettes.
