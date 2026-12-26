# The countryside around Kißlegg

## What the sources establish

The [LGL LoD2](https://www.lgl-bw.de/Produkte/3D-Produkte/3D-Gebaeudemodelle/LoD2/)
supplies wall and roof geometry and a use classification. Of 4,605 LoD2
objects whose ground centroid projects inside the atlas, 4,463 have a
[use-specific treatment](facades.md). This includes 1,746 homes, 1,416
garages and 385 agricultural buildings. A garage gets a gate even if it is
on a remote farm. The catalogues cannot locate the actual door or establish
shutter colours. The same wall coordinates feed the [regional shader](regional-houses.md)
and offline rasterizer.

DOP20 supports [156 raised roof features](roof-observations.md) on 112
buildings and 527 [coplanar fields](landscape-detail.md) on 213 more.
Their shape and contrast are visible, their purpose is uncertain.
The [65 garden borders](garden-borders.md) follow about 623 m of low vegetation.
They are independent of property boundaries.

The [FIONA layer](https://metadaten.geoportal-bw.de/geonetwork/srv/api/records/7c1ae842-c92a-45d3-8fee-6bf6c7d58485)
supplies 1,269 field outlines in the query window. The application year is
2022. The 2025 LGL imagery helps screen out later development. After clipping
to the footprint with a 160 m buffer, 773 pieces of at least 450 m² have a
green median colour and at least 65% vegetation away from edges. Relative
brightness and warmth determine eight illustrated tones. Within 247 pieces,
521 patches follow broad differences of colour in the green interior.
The smallest patches and dark tree shadows are left out. In 64 pieces a
dominant gradient in the colour image supports painting faint parallel
swaths. Their spacing is chosen for readability. Neither today's crops nor
legal parcel limits can be inferred.

## Watercourse review

The [ATKIS Basis-DLM](https://www.lgl-bw.de/Produkte/Landschaftsmodelle/Basis-DLM/index.html)
query covers EPSG:25832 562300,5287900 to 569000,5296300. Of 1,068 returned
features, the buffered area intersects 516 surface axes, 245 below-grade
sections and 30 virtual connections. Only the surface axes are painted.
The underground endpoints keep the banks open at culverts. An isolated
head tapers into the grass. The OSM shoreline cuts each bank separately.
The terrain cannot establish whether a ditch is wet year round.

For 425 unnamed channels in the narrowest width class the generator compares
DGM1 cross-sections about every seven metres. It removes the overall slope,
allows at most two metres of lateral adjustment, keeps the surveyed endpoints
and varies the green trough width with local relief. Broader channels and
named streams have a water core. All tiers use the same metre-space geometry.

At `?view=904,5805,3.15` the old renderer showed 17 OSM ditch ways within
60 m of Lautersee as equally wide blue strokes. Four ATKIS axes intersect
the lake here. All four reach the OSM bank. The open-water pool lies
inside a belt of floating plants, so a connection at the bank can be hidden
by foliage. The 20 cm [LGL WMS](https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C?SERVICE=WMS&REQUEST=GetCapabilities)
shows a narrow open strip along the west and a smaller wet margin than the
generalised scrub outline. The [hand-traced limit](../data/lautersee-bank.json)
records bounds, dimensions and JPEG checksum for WMS 1.1.1, layer
`IMAGES_DOP_20_RGB`, EPSG:25832, empty styles. The former bright spokes are
checked in four raster windows. Geometry tests check every water polygon for
crossings beyond the simplification tolerance.

## Tall tales

The [five six-second loops](../scripts/map/tall_tales.py) use local survey
metres relative to 566000,5293000. The water scene has more than 15 m of
clearance from the illustrated plant belt. The grass sites lie within OSM
meadow or grass polygons. Each has a fully vegetated 17 × 17 m DOP20 RGBI
sample window and clearance from roads and foreground obstructions.

| Link | Anchor | Action |
| --- | --- | --- |
| #seegespenst | −1050, −1538 | A paper boat rises on a friendly creature's head in Lautersee. |
| #flugschwein | −47, −3159 | A winged pig takes off beside a windsock at Waffenried. |
| #zwergenstart | 86, −1638 | A hose sends a garden gnome skyward at Unterhaid. |
| #zauberhase | −351, −506 | The rabbit in Galgenbühl conjures its own carrot. |
| #dackelflug | −198, −1263 | A dachshund keeps running in mid-air at Straßburg. |

See the [Burgermoos and western hamlets](moor-scenes.md), [northern clearings](forest-scenes.md)
and [eastern meadows](cosmic-scenes.md) for the other twelve scenes. The
[renderer guide](rendering.md#outdoor-encounters) covers baking and review.
All 17 are fictional. The [source licences](../ATTRIBUTION.md) apply.
