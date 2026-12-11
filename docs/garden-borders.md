# Low garden planting

The [garden survey](../scripts/map/garden_borders.py) places 65 short hedges
and rows of shrubs near buildings. Together they span approximately 623 m.
Forty-three start more than a kilometre from the atlas origin.
The illustrated heights range from 0.9 to 1.9 m. Individual species and
property boundaries cannot be established from these observations.

The extractor combines the LGL nDOM1 raster and the existing 1 m DOP20 RGBI
vegetation mask. It fits an axis to each narrow group of low, green samples,
checks the centreline and looks for lower ground on both sides. A higher
surface along an edge can indicate the shoulder of a tree or a roof.
Only strips close to surveyed buildings qualify. The footprint includes the
apparent rise of the illustrated hedge when checking clearance from roofs,
hardstanding, paths, roads, mapped water and railways.

On 11 December 2026 the 188 candidates were checked against native 20 cm
DOP20 images. Rows indistinguishable from tree shadows, walls or field edges
were left out. A separate intersection check found no contact with the
illustrated road and footway polygons or paved yards. All retained hedges
were over two metres from the nearest modelled roof. One strip follows
a stream near local (1116, −2058). The painted bank and brook take priority
where their generalised outlines overlap that planting.

Run `.venv/bin/python scripts/map/garden_borders.py` to recreate
`data/garden-borders.json.gz`. It reuses the pinned regional survey archives.
The [review](../data/garden-borders-review.json) pins the full candidate list
by SHA-256 and selects the accepted zero-based rows. Each row has local
east/north endpoints, width and height in metres. After a source change,
inspect the candidates before updating the indices and digest. The review
records image bounds and JPEG checksums using the same
[WMS settings as the roof review](roof-observations.md#rebuild).

The offline painter generates one chamfered top and one darker side as
indexed ground polygons. Check the rural row at `?view=-485,9385,5` and
the gardens at `?view=3907,1466,6` or `?view=1051,1466,6`.
See [source credits](../ATTRIBUTION.md) for reuse terms.
