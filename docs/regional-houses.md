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
Within each pair the odd code marks the entrance. The upper bits count
window rows or half-metres of gate or wall height. A residential row count with bit
5 set enables shutters on wide enough bays. These are illustrated details.

## Parity checks

Keep the shader's `facadeTone` in sync with
[the wall painter](../scripts/map/facades.py). Run the
[cell seam test](../scripts/map/test_regional_houses.py) and regenerate
the [scenery tiers](rendering.md) before the static export. The
[phone test](../tests/browser/regional-houses.spec.ts) visits
`?view=-4907,4732,6` near Burgermoos-Stüble. It compares five points on the
upper central window of building 984863059 with an independent Python
render at 16 samples per native pixel, offset (−4928, 4704). Samples
avoid triangle edges, where coordinate rounding and multisampling can
change coverage. The [cartography tests](../tests/browser/cartography.spec.ts)
check the nearby phone transfer budget and the WebGL fallback.
