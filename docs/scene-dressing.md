# Scene dressing

A story scene fills one 40-pixel cell, about 10 m of ground. Dressing puts
it into a place: marks on the ground, the things that stand around it and
the onlookers who react to it. The story stays the readable centre.

## How a scene is dressed

[scene_dressing.py](../scripts/map/scene_dressing.py) adds two kinds of
artwork to an [outdoor encounter](rendering.md#outdoor-encounters). Both
use the flat painter, the [shared sun](rendering.md#one-sun-for-the-ground-and-the-actors)
and the surveyed foreground of the story.

- **Ground layer.** One painter draws flat marks and low props on a work
  area of its own, in native pixels about the story's ground anchor. It is
  published as `scene-dressing/<id>/ground.webp` at 4 samples per native
  pixel and `ground-close.webp` at 12. The browser draws it under every
  actor through the story's `decor` entries, as it does for the
  [Burgermoos clearing](moor-scenes.md#burgermoos-clearing). Anything a
  walker or a figure of the scene could pass behind does not belong here.
- **Companion cells.** Each has a ground anchor in metres east and north of
  the story's site and a painter for a 48-pose cycle, or one pose for a
  standing prop. A cell is baked, masked, shaded and published like an
  encounter, in `scene-dressing/<id>/<cell>/`. Its canvas sorts with all
  other actors by its anchor. Cells use the story's period and phase, so a
  reaction can be written against the story's own timeline.

Register a `Dressing` in the scene's `*_dressing.py` and add it to
`DRESSINGS` in [encounters.py](../scripts/map/encounters.py). Run
`.venv/bin/python scripts/map/encounters.py <id>` to rebake the named scenes
and leave every other published entry untouched. The story's entry in
`src/data/encounters.json` gains `dressed` and `sceneryBounds`, the union
that loads the whole dressing. `src/data/scene-dressing.json` holds the
loops of the cells.

In the browser, [scene-dressing.ts](../src/lib/scene-dressing.ts) paints
the cells into the story's pane. They are not activities: the dice, the
guide and the hidden chapters never list them, they have no link of their
own and a cell that fails to load leaves the story running. A moving cell
can be picked like any actor and shows the story's title.

## Budgets

- A ground image stays under 15 KB per tier. Its opacity is stored in five
  steps: soft stains are otherwise dominated by their alpha plane (38 KB of
  a 57 KB first attempt). Paint flat tones and let `wash` supply the few
  soft edges.
- A cell stays under the 60 KB of an ordinary encounter over all three
  tiers. `pack_motion` stores the still part once, so keep the moving parts
  of a cell close together and let the rest stand still.
- Nothing is requested until the camera reaches the story at zoom 2.5.
  [The browser check](../tests/browser/scene-dressing.spec.ts) visits an
  unrelated area first, then measures every response and the position of
  the ground layer and each cell against the story's canvas.

Shadows must stay inside a cell's work area and inside the ground layer's
own area. Keep rows of tall props at least 12 native pixels apart: a shadow
is painted with its own cell and would otherwise lie across the prop behind.

## Dressed scenes

Offsets are native pixels about the story's anchor unless stated. Sizes
follow the [scale check](rendering.md#checking-model-scale): 3.8 native
pixels per metre across, 2.34 into the scene and 2.99 upwards.

### `ufo-landung`

[cosmic_dressing.py](../scripts/map/cosmic_dressing.py). The saucer has
pressed a formation into the meadow: a disc of 3.5 m radius under the hull
with the stalks laid in a swirl, a ring from 5.05 m to 5.75 m and three
satellite discs of 0.87 m. Its two feet and the drive leave scorch marks.
The hull spans 13.2 native pixels, 3.5 m. Four cows stand around it. Three
follow the saucer up and down with their heads. The one with the bell
forgets to chew while the beam is on and drops her cud, one backs away
0.8 m from the descent and creeps back, one sniffs towards the cheese. The
fourth lies with her back to it all and chews.

The cow is the pasture scene's animal with a movable head: 2.4 m from tail
to muzzle and 1.53 m at the withers, against about 1.45 m for a grown
Fleckvieh cow. The ears and poll reach 1.7 m. The whole dressing lies in the
OSM meadow of the story, more than 20 m from the nearest lane.
