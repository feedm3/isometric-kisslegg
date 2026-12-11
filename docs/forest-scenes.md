# Four small surprises north of Kißlegg

The [figures and their props](../scripts/map/forest_scenes.py) are original
fiction. Each six-second scene has 48 poses.

- **Hatschi, Herr Langhals!** A daisy tickles the little stegosaur's nose.
  Its red cap sails onto a much taller friend, who flicks it back with a nod.
- **Krone auf Zungenspitze.** A frog spots a crown on the next lily pad.
  Its tongue retrieves the crown. After a brief reign the crown flies off.
- **Seiltanz auf dem Frühstücksei.** A hen rides a speckled egg across a low
  tightrope. Three chicks hop for a better look.
- **Liebesbrief per Maulwurfspost.** A heart-sealed envelope travels under the
  meadow to a mole with a monocle. The return trip is by air.

## Placement

Coordinates are east and north metres from (566000, 5293000) in EPSG:25832.
The edge distance measures from the anchor to the boundary of the named
land cover in the [OpenStreetMap extract](../data/osm/region.json.gz).
Place names refer to nearby settlements.

| Scene | Nearby place | Anchor | Land cover | Edge distance | DOP20 RGB cell | Preview |
| --- | --- | --- | --- | ---: | --- | ---: |
| `#wald-dinos` | [Burg](https://www.openstreetmap.org/node/6125184300) | −1246, 1726 | Forest | 60.3 m | 564-5294 | 3000 ms |
| `#froschkoenig` | [Rempertshofen](https://www.openstreetmap.org/node/283585266) | −550, 2202 | Water | 5.9 m | 565-5295 | 3500 ms |
| `#huehnerzirkus` | [Stolzensee](https://www.openstreetmap.org/node/3801390967) | 268, 2146 | Meadow | 19.2 m | 566-5295 | 2250 ms |
| `#maulwurfspost` | [Reute](https://www.openstreetmap.org/node/992946562) | −2275, 858 | Meadow | 16.7 m | 563-5293 | 4875 ms |

The four LGL DOP20 colour cells at 0.5 m per pixel matched the [pinned
checksums](../data/orthophoto-sources.json). The woodland scene occupies
a small gap between tree crowns. LGL nDOM1 heights in the central 6 m square
were below 1.5 m. The pond outline follows the water polygon. Vegetation
and shadow obscure the exact shoreline in the aerial view. The reeds and
water lilies are illustrative. See the [map credits](../ATTRIBUTION.md) for
LGL and OpenStreetMap source and licence details.

The [tests](../scripts/map/test_forest_scenes.py) check each five-metre
radius against its land cover and the modelled road and path edges. They
also check prop contacts and return poses using painted pixels. The
[encounter baker](../scripts/map/encounters.py) reported full visibility
at all four anchors. Follow the [outdoor encounter workflow](rendering.md#outdoor-encounters)
to regenerate sprite sheets and previews.
