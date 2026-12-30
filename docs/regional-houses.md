# Houses outside the town tiles

The [regional packer](../scripts/map/vector_region.py) indexes individual
survey faces with the same one-pixel overlap as the tree models. A roof or
wall crossing a cell boundary retains its complete triangles and local
coordinates in both cells. A return wall outside the overlap stays in its
own cell. Flat-colour details, including illustrated roof fittings, reuse a
zero texture coordinate.

The [WebGL painter](../src/lib/regional-geometry.ts) draws the houses and
trees in a single mesh pass for each visible tile. Fitted windows, shutters,
doors and gates use the existing material fields and vertex stride. The
finished canvas is reused during animation. Devices without WebGL keep the
regional raster.

## Material fields

[The Python rasterizer](../scripts/map/raster.py) and the packer share the
horizontal coordinate of the complete wall in metres. The other coordinate
is elevation above the base. For fitted walls the phase slot holds the
surveyed width in metres. The low four bits of the material code select a
plain wall (5), home (6–7), agricultural building (8–9), garage (10–11),
silo or tank (12), canopy (13), or workshop or warehouse (14–15).
Within each pair the odd code marks an opening. The generator assigns
these codes from [physical approaches](facades.md#entrances-and-signs)
or an authored façade, independently of the projection. The upper bits count
window rows or half-metres of gate or wall height. A residential row count with bit
5 set enables shutters on wide enough bays. Bit 6 adds window boxes.
Pitched roofs use 16 times the course count plus 0 for tile or 1 for
metal. Material 18 draws seams across a shallow roof. Codes 19 and 20
carry counts of illustrated divisions across a blue-grey or pale roof
field. Code 21 clips a disc to the surveyed radius of a tank lid.
See the [scale and depth checks](landscape-detail.md).

## Parity checks

Keep the shader's `facadeTint` in sync with
[the wall painter](../scripts/map/facades.py). Run the
[cell seam test](../scripts/map/test_regional_houses.py) and regenerate
the [scenery tiers](rendering.md) before the static export. The
[phone test](../tests/browser/regional-houses.spec.ts) visits
`?view=2473,4090,6` at Straßburg. It compares five points on an upper
window and four on the gable of building 1643410975 with an independent
Python render at 16 samples per native pixel, offset (2464, 4064).
The former shader witness at `?view=-4907,4732,6`, Burgermoos-Stüble
(984863059), now has a timber gable and modelled windows. Its samples
use the same density with offset (−4928, 4704). Samples avoid triangle
edges, where rounding and multisampling can change coverage.
The comparison at `?view=7132,3442,6` checks the
divider, glass, highlight, roof seam and exposed roof of building
2153405118 at offset (7104, 3424). The
[cartography tests](../tests/browser/cartography.spec.ts)
check the nearby phone transfer budget and the WebGL fallback.
