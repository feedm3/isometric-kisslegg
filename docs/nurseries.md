# Growing beds south-east of Kißlegg

Three plots in the [nursery register](../data/osm/nurseries.json) show
distinct rows on the survey. A fourth mapped plot, way 454040908, has
a taller, mostly continuous canopy. It retains its original trees.

## Evidence and reproduction

Use the `landuse=plant_nursery` outlines from the
[November OSM extract](../data/osm/source.sha256). Coordinates in
`boundary` and `centre` are metres relative to the atlas origin.
The local x axis turns counterclockwise from east by `angle` degrees.
The y axis points to its left. Beds and wheel tracks use those local
axes. Clip to the inset of the real boundary before projecting them
onto the terrain. The bed centrelines, widths and bends in access tracks
are approximate readings of the orthophoto. Soil, leafy centres and tip
colours are illustrated.

The three `image` entries give absolute EPSG:25832 rectangles and the
SHA-256 of each 20 cm RGB crop. We inspected them on 26 December 2026.
The [DOP20 request settings](farm-bays.md#evidence) also apply here.
The review date does not establish a flight date. The light foliage and
regular spacing are visible. Species, stock numbers and current planting
are uncertain.

Keep the reference photos outside the published assets. With those
files in a local directory as `b<way>.jpg` and the pinned regional
survey in cache, run the following check from the repository root.

```sh
.venv/bin/python scripts/map/nursery_survey.py .cache/nursery-crops
```

The check compares new observations to the recorded tips. It does not
write unless passed `--write`. A changed image requires a new visual
review before updating its digest. The register pins the canopy, terrain
and building archive digests for tile 567-5290. The offline check verifies
the canopy file itself. Regular builds use only the register and the
exported artwork.

Each `plots` row holds a centre, width, length, planting direction,
colour threshold and cross-row tolerance. Two plots restrict the search
to listed bed positions and a margin. The sampler aligns the RGB crop
with nDOM1 on a 20 cm grid. It looks for separate blue-green highlights
at elevated positions. A tip must have a neighbour 1.37–2.9 m away along
the observed direction. Both ground clearance and row alignment matter.
A tall background tree, a single blue object or a patch of ground alone
cannot establish a row. The `stock` triples hold local x, y and the
nearby nDOM1 peak rounded to half a metre. Store the triples in coordinate
order so an equal-strength match can move in the detection sequence
without changing the register.

| OSM way | Tips meeting the image criteria | Planted after canopy checks | Low inferred crowns replaced |
| --- | ---: | ---: | ---: |
| 438131740 | 752 | 706 | 92 |
| 454040906 | 16 | 11 | 0 |
| 454040910 | 87 | 82 | 22 |

The previous canopy sampler often treated several adjacent young trees
as one broad crown. Keep all inventory, anchored and woodland trees,
plus inferred trees whose rounded height is 8 m or more. Only tips
inside a lower crown's ellipse count toward replacing it. The sum of
their modelled crown areas must reach a quarter of the ellipse area.
This keeps a broad tree from disappearing for one sapling at its edge.
When an old crown stays, exclude its nearby tips and recheck adjacent
crowns until the set is stable.

The nearest new centres are 1.4 m apart. Crowns may touch in a dense
bed. Two shared templates each cost 24 triangles, including the trunk
and three tiers of branches. Within cells containing the new stock,
interleave it with existing trees in projected row order so the renderer
can skip distant rows when drawing a close view.

## Scale and camera checks

At the same zoom the colour, height and shadow views share one camera.
One metre along screen right projects to 3.8 native pixels. Along the
ground away from the viewer it projects to 2.34 pixels. A vertical
metre rises 2.99 pixels. The following sizes are in CSS pixels at the
native zoom 3 and at zoom 6. The 63.4 m tunnel looks short in plan
because the camera looks along its length.

| Reference | Metres | Zoom 3 | Zoom 6 |
| --- | ---: | ---: | ---: |
| Covered tunnel width | 5.6 | 21.3 | 170.2 |
| Tunnel length on level ground | 63.4 | 148.3 | 1186.6 |
| Ridge rise | 2.55 | 7.6 | 61.1 |
| Narrower open frame width | 3.1 | 11.8 | 94.2 |
| Rise of a 5 m tree | 5 | 15.0 | 119.8 |
| Illustrated crown diameter | 1.5–2 | 5.7–7.6 | 45.6–60.8 |

A 5 m tree should rise just under twice as far as the covered tunnel.
The crown diameters reflect the roughly 2 m pitch along the planted
rows. The covered span and four open runs follow the imagery. The
curved section and the paired door are illustrations. Hoops are widened
to 13 cm and raised 4.5 cm over the skin for readability. At zoom 6
their width along the tunnel is about 2.4 CSS pixels. The shadow follows
the arch profile along the slope. Narrow curved shadows mark the open
space below the bare hoops.

Inspect the same centres at zoom 3 and at close range. Check
`?view=11997,3706,4` for the main rows, `?view=11498,4220,5` for gaps
in the smaller stand and `?view=11267,4643,6` for the exposed doorway.
The tree template table, regional cells, overview and scene masks share
the same geometry. Rebuild them together using the
[renderer guide](rendering.md).
