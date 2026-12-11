# Burgermoos and the western hamlets

[Kißlegg's account of the Erlebnispfad Burgermoos](https://www.kisslegg.de/gaeste/erleben-entdecken/ausflugsziele/erlebnispfad-burgermoos)
describes the peat cutters, the railway that hauled the carts and the timber
walkway along its former route. [Allgäu's trail description](https://www.allgaeu.de/touren/erlebnispfad-durchs-kisslegger-burgermoos)
dates cutting here to as recently as the 1950s. I could not verify a street
called “Bürgermoosweg” or the position of an individual historical cut in
those sources or the atlas's OpenStreetMap extract. The miniature takes the
trail's official spelling and stages an imagined moment from the past. The
rails, stacked peat, worker and mole exist only in the animation.

## Staging

Coordinates are east and north in metres relative to UTM 32N
(566000, 5293000). Sites were checked in the cached LGL DOP20 imagery and
against the regional foreground. The scenes use original drawn sprites.
The activities, animals and toys are fictional.

| ID | Ground anchor | Action and placement |
| --- | --- | --- |
| `torflore` | −1527, 190 | In a clearing east of the Burgermoos trail, beside OSM way 1236244869 between two boardwalk stretches. A peat brick lands on the mole's head as the cart rolls away. |
| `heuballett` | −969, −4086 | In the meadow south of the farm in Wallmusried. A tabby springs off a rolling bale just as it reverses. |
| `entenlift` | −1613, −3124 | In the yard at Bachmühle. A toy waterwheel in a zinc tub scoops up a rubber duck and drops it back in. The location does not imply a working mill or a watercourse. |
| `sockenkarussell` | −2910, −806 | On grass between buildings in Unterriedgarten. A mouse peeks from the striped sock as it turns behind the towels. |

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

The reviewed bake kept all 48 poses of each scene fully visible. The
smallest measured clearance from a rendered path was about 3.6 m at
Bachmühle, including ground shadows. The four base WebP strips totalled
34,056 bytes. All three densities together totalled 275,096 bytes. The
ordinary encounter painter handles playback and occlusion.
