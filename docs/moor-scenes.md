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
yard between rows of cuts, drying stacks and overgrown flooded trenches.
The cuts extend into the forest at both ends. Sedge and low scrub follow
the banks. The washes fade between the trees and before the western trail.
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
