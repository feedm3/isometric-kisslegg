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
