# Four small surprises north of Kißlegg

The [dinosaurs](../scripts/map/dinosaurs.py) and the [other three
encounters](../scripts/map/forest_scenes.py) are fictional. Each dinosaur
has its own itinerary over the atlas's 720-second clock. The other scenes
use a shared six-second cycle per encounter.

- **Saurier im Wald.** Two sauropods cross the northern clearings.
  Two stegosaurs walk in the west. A Tyrannosaurus and two Triceratops
  roam the southern edge. Three smaller raptors weave through the trees.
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
| `#wald-dinos` | [Burg](https://www.openstreetmap.org/node/6125184300) | −1246, 1726 | Forest | 60.3 m | 564-5294 | 1500 ms |
| `#froschkoenig` | [Rempertshofen](https://www.openstreetmap.org/node/283585266) | −550, 2202 | Water | 5.9 m | 565-5295 | 3500 ms |
| `#huehnerzirkus` | [Stolzensee](https://www.openstreetmap.org/node/3801390967) | 268, 2146 | Meadow | 19.2 m | 566-5295 | 2250 ms |
| `#maulwurfspost` | [Reute](https://www.openstreetmap.org/node/992946562) | −2275, 858 | Meadow | 16.7 m | 563-5293 | 4875 ms |

The four LGL DOP20 colour cells at 0.5 m per pixel matched the [pinned
checksums](../data/orthophoto-sources.json). The woodland scene extends across several
gaps around the original anchor. LGL nDOM1 heights in the central 6 m square
were below 1.5 m. The pond outline follows the water polygon. Vegetation
and shadow obscure the exact shoreline in the aerial view. The reeds and
water lilies are illustrative. See the [map credits](../ATTRIBUTION.md) for
LGL and OpenStreetMap source and licence details.

## Woodland rendering

The baker samples each closed spline at equal distances and stores elevation,
heading and gait poses alongside the base meshes. The [renderer](../src/lib/woodland.ts)
advances the legs by distance travelled and turns each body along its path.
It casts shadows on the ground and compares each pixel against the local
canopy. A passing animal can disappear behind a tree. The ferns, grass and
fallen branch share a masked ground layer. Only animals in view need the
higher resolution meshes. The guide thumbnail focuses on the taller sauropod.

The [motion sampler](../src/lib/woodland-motion.ts) integrates acceleration
and braking between stops. The final leg leads into the first stop. Fixed
offsets keep all ten animals in phase across reloads and the end of the
twelve-minute loop. The animals spend 46–57% of that time standing.
Their feet settle on the ground while the head and tail move independently.
The sauropods reach five surveyed crowns at different heights, close their
jaws on a spray of leaves and draw back. At 35 seconds the taller one feeds
at the edge of a 19 m crown. At 81 seconds it bends down to the 10.5 m tree.
The stegosaurs and Triceratops graze on fern banks. The theropods look around.

The taller sauropod averages 22.6 m from snout to tail and 13.4 m to the
crown of the head, based on the [Berlin Giraffatitan](https://www.museumfuernaturkunde.berlin/forschung/projekte/forschung-und-verantwortung/).
The lower neck pose reaches about 10 m. The Tyrannosaurus measures 12.3 m
along the body, based on [SUE](https://www.fieldmuseum.org/blog/how-well-do-you-know-sue).
All use the tree projection without a size multiplier for visibility.
At zoom 3 the taller animal's vertical rise is about 40 px beside a
10.5 m tree (31 px). At zoom 6 those rises are 320 and 252 px.
In the 1500 ms view the opaque silhouette spans about 72 × 55 px and
580 × 439 px respectively. This includes ground depth between head and
feet and excludes shadows and transparent padding.

The other species use illustrative adult sizes. These measurements compare
the standing meshes with the visible body in the same 1500 ms frame. The
projection includes foreshortening and occlusion by trees.

| Model | Length × height (m) | Zoom 3 (px) | Zoom 6 (px) |
| --- | --- | --- | --- |
| Tyrannosaurus | 12.3 × 4.4 | 47 × 17 | 381 × 132 |
| Stegosaurus 1 | 8.9 × 4.0 | 13 × 27 | 103 × 214 |
| Triceratops 1 | 8.2 × 3.2 | 20 × 15 | 154 × 126 |
| Raptor 2 | 4.0 × 1.4 | 9 × 8 | 71 × 60 |

The [motion tests](../tests/woodland-motion.test.ts) sample all twelve minutes
at 24 Hz, including the last step back to the start.
The [geometry tests](../scripts/map/test_forest_scenes.py) check the ten routes against
the mapped forest, trunks, paths and one another. They check model size,
ground contact, the other three sites,
prop contacts and return poses. Follow the [outdoor encounter workflow](rendering.md#outdoor-encounters)
to regenerate the meshes and sheets. After the first build run
`pnpm review:run node scripts/scene-previews.mjs wald-dinos` and rebuild.
