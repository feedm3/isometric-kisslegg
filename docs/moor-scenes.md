# Burgermoos and the western hamlets

[Kißlegg's account of the Erlebnispfad Burgermoos](https://www.kisslegg.de/gaeste/erleben-entdecken/ausflugsziele/erlebnispfad-burgermoos)
describes the peat cutters, the railway that hauled the carts and the timber
walkway along its former route. [Allgäu's trail description](https://www.allgaeu.de/touren/erlebnispfad-durchs-kisslegger-burgermoos)
dates cutting here to as recently as the 1950s. I could not verify a street
called “Bürgermoosweg” or the position of an individual historical cut in
those sources or the atlas's OpenStreetMap extract. The miniature takes the
trail's official spelling and stages an imagined moment from the past. The
cut faces, pools, rails, drying shed and characters are illustrations.

## Staging

Coordinates are east and north in metres relative to UTM 32N
(566000, 5293000). Sites were checked in the cached LGL DOP20 imagery and
against the regional foreground. The scenes use original drawn sprites.
The activities, animals and toys are fictional.

| ID | Ground anchor | Action and placement |
| --- | --- | --- |
| `torflore` | −1559.5, −65.5 | In the clearing east of the southern trail section (OSM way 1236244866). A peat brick lands on the mole's head as the cart rolls away. |
| `heuballett` | −969, −4086 | In the meadow south of the farm in Wallmusried. A tabby springs off a rolling bale just as it reverses. |
| `entenlift` | −1613, −3124 | In the yard at Bachmühle. A toy waterwheel in a zinc tub scoops up a rubber duck and drops it back in. The location does not imply a working mill or a watercourse. |
| `sockenkarussell` | −2910, −806 | On grass between buildings in Unterriedgarten. A mouse peeks from the striped sock as it turns behind the towels. |

## Burgermoos clearing

The centre of `?view=-3205.81,3246.54,3.75` lies under tree crowns.
The cart stands about 36 m away in the adjoining opening, checked against
the regional geometry and cached DOP20 cell 564-5292. The trail is visible
to the left. The position of any surviving equipment is unverified.

[The ground painter](../scripts/map/peat_workings.py) arranges the working
yard between five cuts, an old pool and the drying stacks. The cuts extend
into the forest at both ends. The yard stays mostly bare: a handful of small
sedge tufts marks the banks. The washes fade between the trees and before the western trail.
The regional tree meshes and shadow rings clip and shade the clearing.
The ground painter filters 24× artwork to four 12× strips. A 4× base image
covers the trail view even at double pixel density. The marsh is a continuous
translucent landscape, so these backgrounds use plain WebP images with
lossy colour and full alpha, unlike the palette-based moving figures.
The base stays visible until all visible strips have decoded. Switching
them together avoids darkening the ground by painting it twice. The larger
scenery bounds control loading. The smaller movement bounds keep the
highlight on the worker and cart. Both layers share one ground anchor.

The [Frankfurt museum wagon](https://www.feldbahn-ffm.de/wagen-561/)
provides a size reference for the 0.60 m gauge and approximately 3 m
overall length. The local wagon dimensions and track layout are unknown.
`track_point` offsets both rails, sleepers and wheel contacts in metres
before projecting them. Spacing follows distance along the curve.
The 38° camera projects one vertical metre to about 2.99 native pixels.
A standing worker including the hat spans about 6.2 pixels. The nearby
trees in the survey cell range from 3 m saplings to 16.5 m canopy trees.
The painted chassis spans 11.08 native pixels horizontally at either stop,
compared with 11.11 for a 2.98 m reference on the same straight. At zoom 6
this gives 89 CSS pixels for the chassis and 50 for the worker including
the hat. The illustrated head and hat account for the extra height above
a 43-pixel upright 1.80 m figure. The mole is deliberately oversized so
its paws and the peat brick on its head remain visible.
The drying shed spans about 5.6 m with 2.9 m eaves and a 4.2 m ridge.
The plank bridge is about 6.6 m long and 0.8 m wide. The exposed peat
faces rise roughly 0.5–1 m above the pools. These are illustrated sizes.

Run `.venv/bin/python scripts/map/encounters.py`, build the export, run
`pnpm review:run node scripts/scene-previews.mjs torflore` and rebuild.

## Verification

Run the painter and path tests from the project root.

```sh
pnpm review:run env PYTHONPATH=scripts/map .venv/bin/python -B -m unittest test_moor_scenes
```

For a preview of these four entries alone, use the existing terrain and
regional packs with a process-local scene list.

```sh
pnpm review:run env PYTHONPATH=scripts/map .venv/bin/python -B - <<'PY'
import os
from pathlib import Path
import encounters
import moor_scenes

encounters.SCENES = moor_scenes.SCENES
encounters.bake(Path(os.environ["ATLAS_REVIEW_DIR"]))
PY
```

Check the trail view, `#torflore` and `?view=-3217.625,3154.25,6`.
The browser tests cover the moving cart, close-up detail and the
fallback image when the detail request fails.

## The Burgermoos nature trail

The [municipal trail](https://www.kisslegg.de/gaeste/erleben-entdecken/ausflugsziele/erlebnispfad-burgermoos)
runs from the recreation area to a fork. The circuit heads south, west
across the forest, north along the former peat railway and east beside the
modern railway before turning back to the fork. The signed ways in
[hikers.py](../scripts/map/hikers.py) follow [OSM relation 18587869](https://www.openstreetmap.org/relation/18587869).
The circuit measures 2,997 m. Walking the 468 m approach twice brings the
total to 3.93 km. Five separate stretches are tagged as boardwalk.
The original regional decks supply the elevation and the near railing
masks. The weathering, 24 cm plank pitch, fastenings, cotton grass,
moss cushions and gravel are illustrations. The trail painter sets boards by the nearest
verge. Locations are approximate, especially OSM boards 3–5 marked for
position checks. Board 7 is shifted 3 m along the same verge so a
foreground tree does not hide the panel. The double board at station 6 has two mapped nodes.

Seventeen people in nine parties move on selected stretches at walking
speed. Each takes a break and retraces the path. On the boardwalk a family
walks single file with 1.6 m between foot anchors. Open **#burgermoos** to
follow them. Two more pairs walk on the [Ortsrunde](https://www.allgaeu.de/touren/trilogie-rundgang-kisslegg)
west of the Zellersee (**#zellersee-runde**, OSM 42378358) and on the
[Wiesengänger stage to Kißlegg](https://www.allgaeu.de/touren/wandertrilogie-wiesengaenger-13-eintuernen-kisslegg)
beside the Obersee (**#wiesengaenger**, OSM 30079890). Each hash follows
the first walker of a group. Selecting a person follows that individual.

At 20 samples per native pixel, a standing adult in the ochre hat at
heading 15 spans 6.45 native pixels and the child 4.40, excluding shadows.
At zoom 6 these are 52 and 35 CSS pixels. The nearby peat worker with hat
measures 6.2 native pixels and the upright 1.80 m reference 5.39. The
rounded head, hat brim and boots are enlarged slightly for legibility.
The 0.31 m backpack radius projects to about 1.86 native pixels for its
full height. An illustrated information board reaches 5.72 native pixels
(1.91 m), a signpost 6.7 (2.24 m) and the bench back 2.8 (0.94 m).
These are model dimensions, not measurements of the site.

With the cached town depth and height grids, regional packs and terrain
archives, run from the root:

```sh
.venv/bin/python scripts/map/hikers.py
.venv/bin/python scripts/map/hiking_trail.py
.venv/bin/python -m unittest discover -s scripts/map -p test_hikers.py
pnpm build
pnpm review:run node scripts/scene-previews.mjs burgermoos zellersee-runde wiesengaenger
pnpm build
```
