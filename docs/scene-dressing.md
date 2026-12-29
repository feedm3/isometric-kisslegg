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
  encounter. The sheets of all cells of a scene share one file per tier,
  `scene-dressing/<id>/{actors,mid,close}.pack`, and the cell names its bytes
  in that file. Cells entering the same detail tier at different times share
  one request. The last cell leaving that tier releases its compressed bytes.
  If a slice fails to decode, the next visit can fetch a fresh copy even
  while another cell is visible. Each canvas sorts with all other actors by
  its anchor. Cells use the story's period and phase, so a
  reaction can be written against the story's own timeline.

Register a `Dressing` in the scene's `*_dressing.py` and add it to
`DRESSINGS` in [encounters.py](../scripts/map/encounters.py). Run
`.venv/bin/python scripts/map/encounters.py <id>` to rebake the named scenes
and leave every other published entry untouched. The story's entry in
`src/data/encounters.json` gains `dressed` and `sceneryBounds`, the union
that loads the whole dressing. `src/data/scene-dressing.json` holds the
loops of the cells.

In the browser, [scene-dressing.ts](../src/lib/scene-dressing.ts) paints
the cells into the story's pane. Only the story appears in the guide or
dice results and has its own link. Picking a moving cell shows the story's
title. The map imports the story and companion manifests in parallel.
It still needs both modules to register a dressed scene. First paint
waits for the story sheet and any ground layer. The optional companion
images load independently. A sheet that arrives early stays hidden until
the renderer places the cell at its ground anchor.
Each ready cell joins in manifest order at the
map's current time, even while the clock is paused. Several sheets decoded
in the same frame share a redraw. A normal tick or hiding the scene
cancels that redraw. A missing companion leaves the other actors visible.
If the story fails, the map cancels the entire attempt before retrying.
The [browser check](../tests/browser/scene-dressing.spec.ts) holds back
the ice-cream terrace's actor pack until the story and ground are visible.

## Budgets

- A ground image stays under 15 KB per tier. Its opacity is stored in five
  steps: soft stains are otherwise dominated by their alpha plane (38 KB of
  a 57 KB first attempt). Paint flat tones and let `wash` supply the few
  soft edges.
- A cell stays under the 60 KB of an ordinary encounter over all three
  tiers. `pack_motion` stores the still part once, so keep the moving parts
  of a cell close together and let the rest stand still.
- Nothing is requested until the dressed scene covers about 17 CSS pixels.
  See [how far out a scene stays visible](rendering.md#how-far-out-a-scene-stays-visible).
  Three dressings lie in the opening view of the town. Each costs two
  requests at the base tier. The market adds 19.0 KB, the ice-cream
  terrace 5.0 KB and the flea market at the pond 21.75 KB.
  [The browser check](../tests/browser/scene-dressing.spec.ts) visits an
  unrelated area first, then measures every response and the position of
  the ground layer and each cell against the story's canvas.

- Long thin linework is expensive in the ground layer. A post-and-rail
  fence round a 12 m paddock alone took 18 KB there, most of it in the
  alpha plane. Bake such a run as a standing prop instead: one pose costs
  5 KB to 7 KB over all three tiers. A run of up to 12 m fits one cell.

Shadows must stay inside a cell's work area and inside the ground layer's
own area. Leave 2.5 native pixels between the artwork and the edge of a
cell: the base tier's resampling otherwise reaches it.

The ground layer is flat about the story's anchor. Each cell is anchored on
the terrain under its own feet, so on a slope it sits up to 1.5 native
pixels above or below the marks painted for it. Keep ground marks that must
register with a cell, such as a pad under an animal, out of sloping sites. Keep rows of tall props at least 12 native pixels apart: a shadow
is painted with its own cell and would otherwise lie across the prop behind.

## Marks on the regional ground

A field, a pitch or a track runs on past the box of a scene. Such marks
belong to the map itself: [ground_marks.py](../scripts/map/ground_marks.py)
draws them in metres in the survey's plane and clips them to the mapped
outline they belong to.

| Site | Marks |
| --- | --- |
| `beinschuss` | DOP20-fitted 105 × 66 m field, two goals, running lanes, throwing area, jump pit and adjacent courts |
| `glanzparade` | Chalk of a 105 m by 68 m field, mowing stripes, two goals with nets, worn goal mouths |
| `doppelpass` | Chalk of a 44.6 m by 23.4 m field with two youth goals of 3 m by 2 m |
| `heuballett` | A mown strip, five rows of hay and the wheel tracks to the yard |
| `hatschi` | The tracks of the water trailer |
| `strohhutdieb` | A trodden path from the gate to the farm track |

`.venv/bin/python scripts/map/vector_region.py --publish` adds them to the
published geometry packs, above the land cover and below the terrain light.
The survey cache stays free of them. Run it after a change of a mark or of
the scene site it starts from. For any of the football pitches also run
`.venv/bin/python scripts/map/region.py --scenery-only` to refresh the
overview tiles and loading backdrop. The school field follows aerial markings.
Other pitch lines and youth goals are illustrative. After publishing new
goals, run `.venv/bin/python scripts/map/runners.py` so both runners pass
behind the west goal. See the [rebuild notes](rendering.md#realschule-and-school-sports-ground) for unrelated runner mask changes.

Vehicles come from [dressing_models.py](../scripts/map/dressing_models.py):
depth-tested meshes in the map's own projection, for any heading. Use it for
anything with a front and a side. The flat painter suits people and small
props.

## Dressed scenes

Offsets are native pixels about the story's anchor unless stated. Sizes
follow the [scale check](rendering.md#checking-model-scale): 3.8 native
pixels per metre across, 2.34 into the scene and 2.99 upwards.

### `realschule`, `pausenaufsicht` and `beinschuss`

[School grounds, sources, scale and rebuild](rendering.md#realschule-and-school-sports-ground).
The paper pilot has a chalk runway, hopscotch squares, three bikes and two
spectators on a bench at (−18, 8). Three supporters at (7, −15) cheer
each time the ball passes the teacher. The jump-rope scene and beach rally have no
companion cells. The beach net belongs to the regional geometry.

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

### `apfel-im-hut`

[market_dressing.py](../scripts/map/market_dressing.py). The apple and
flower stalls of the story now stand in a Saturday market that follows the
square up to the pavement of Schlossstraße. Five cells:

| Cell | Offset | What happens |
| --- | --- | --- |
| `hutstand` | (−18, −5) | A hat seller with a stand and a table of straw hats. A shopper puts one on, looks left and right and takes it off again. |
| `baecker` | (31, −9) | Bread stall and a cheese trailer. The baker hands a paper bag over the counter and the shopper lowers it into her basket. A child points at the cheese. |
| `gemuese` | (22, −22.5) | Greengrocer, a honey table under a yellow parasol, two neighbours comparing baskets and a child whose balloon tugs at its string. |
| `wurst` | (57, −12) | Butcher and a herb stand. A terrier on a slack lead jumps twice for the sausages on the rail and stays a metre short. |
| `musik` | (49, −26) | An accordion player on a folding stool, an open case, a dancing child, a listener clapping in time and two pecking pigeons. Four bars fill the loop. |

The ground layer carries what stands still and what a market leaves behind:
wet paving round the flower buckets with a trickle to a drain, a cable ramp
from the trailer to a supply pillar, cabbage leaves and paper scraps, stacks
of empty crates, a sack truck, two parked bicycles and an A-board.

Two props come from other stories. The hats are the straw hat with the blue
ribbon that the helper at the apple stall wears. The wedge on the cheese
trailer's shelf is `cosmic_scenes.emmental`, the cheese that
[the saucer](cosmic-scenes.md) buys at Hagwies.

**Survey.** Every stall, shopper and prop stands inside the OSM
`amenity=marketplace` polygon, on the DOP20-derived paving of the
Rathausplatz. The hats hanging from the stand overhang its foot by 0.23 m.
The walkers' footpath ends 14 native pixels south of the story and the
pavement of Schlossstraße passes behind the musicians: no walker's body
overlaps a cell in any pose, and the nearest head is 2.3 native pixels in
front of a walker's feet. Rows are 12 to 14 native pixels apart, about
5.5 m, so that the shadow of one row ends before the next.

**Scale.** Shoppers and traders are the shared figure of the story's own
seller. Children are drawn at 0.70 and 0.72 of it, against 0.76 for the
story's helper.

| Subject | Painted | Reference |
| --- | --- | --- |
| Stall, post to post | 9.0 px, 2.4 m | The apple stall's awning: 10.7 px against 11.1 px here |
| Eave and valance | 2.5 m and 2.4 m | Below the apple stall's 2.8 m, a common folding stall |
| Counter board | 0.87 m | Apple stall 0.99 m, a trestle table 0.75 m to 0.9 m |
| Cheese trailer | 3.0 m long, 2.9 m to the roof | A single-axle sales trailer |
| Parasols | pole 3.1 m and 3.2 m, canopy 1.9 m and 2.1 m across | The story's flower parasol, pole 2.9 m |
| Bicycle | 1.7 m long, handlebar 1.07 m, tyres 0.66 m | A 28-inch touring bicycle |
| Sack truck | 1.2 m to the handle | A hand at 0.95 m on the shared figure |
| A-board | 0.9 m | Hip of the shared figure |
| Supply pillar | 1.1 m, 1.25 m with its cap | A market power pillar |
| Terrier, begging upright | 2.4 px, 0.8 m to the ears | 0.38 of the shared figure, against about 0.35 for a fox terrier on its haunches beside an adult |
| Pigeon | 1.5 px, 0.4 m with tail | 0.33 m in life. Kept a fifth larger so that the body covers a pixel at the base tier |

Base and close views: `apfel-im-hut-after-{town,close,phone}` in the review
set show the market at zoom 4.25 and 6.5 and in a 390 px viewport. The
dressing adds 135.1 KB: 2.0 KB and 8.4 KB of ground, and 14.1 KB to 42.5 KB
per cell over three tiers.

### `strohhutdieb`

[paddock_dressing.py](../scripts/map/paddock_dressing.py). The horse and its
groom now stand in a paddock of 12 m by 11.5 m. It bears 20 degrees north
of east, along the mown stripes of the meadow and the farm track. Six cells:

| Cell | Offset | What happens |
| --- | --- | --- |
| `zaun-nord`, `zaun-ost` | (−21, −12.2), (10.6, −12.7) | The two far runs of the fence. An old enamel bath serves as a trough at the north run and a heap of hay lies in the east corner. |
| `zaun-sued`, `zaun-west` | (9.9, 6.8), (−21.6, 7.2) | The two near runs. A galvanised gate of 3 m closes the south run. |
| `pony` | (−23, −4) | A Haflinger grazes. It raises its head when the hat goes up, nods at the thief and grazes on once the hat is back. |
| `zaungaeste` | (8.5, 10.5) | A child points and hops outside the south run. Grandfather puts both hands on his own straw hat for as long as the groom's is gone. |

The ground layer shows the lane that horses tread along a fence, bare earth
at the gate, by the bath and at the grooming place, hoofprints between
them, droppings and a muck barrow with its fork.

**Survey.** The paddock lies in the OSM meadow of the story. Every painted
pixel is more than 12 m from the farm track north of it, the nearest
mapped line. The surveyed foreground shows no tree over the paddock: all
six cells bake fully visible.

**Scale.**

| Subject | Painted | Reference |
| --- | --- | --- |
| Haflinger | 1.45 m at the withers, 0.85 of the story's horse | 1.38 m to 1.50 m for the breed. The story's horse stands 1.65 m |
| Fence | 1.25 m to the post caps, rails at 0.5 m and 1.0 m, posts 2.3 m apart | Chest of the shared figure, 1.3 m |
| Gate | 3.0 m wide, 1.17 m tall | A common field gate |
| Bath | 1.7 m long, rim at 0.6 m | A standard bath is 1.7 m |
| Muck barrow | 1.4 m from wheel to handles, fork to 1.7 m | Handles at the hand of the shared figure, 0.6 m |
| Child | 0.72 of the shared figure | The market's children, 0.70 and 0.72 |

The dressing adds 99.4 KB: 2.9 KB and 11.7 KB of ground, 5.1 KB to 7.0 KB
per fence run, 34.3 KB for the pony and 25.8 KB for the guests.

### `hatschi`

[pasture_dressing.py](../scripts/map/pasture_dressing.py). The cow and her
calf belong to a small herd at a water tank. The calf sneezes 3.4 s into
the story's 6 s. Four cells:

| Cell | Offset | What happens |
| --- | --- | --- |
| `wasserfass` | (−21, −13) | A green water tank on one axle with a drinking bowl at its rear, its drawbar pointing back along the tracks it came by. It stands still. |
| `kuh-schreck` | (22, −8.5) | A grazing cow jerks her head up a metre at the sneeze. The grass she was pulling hangs from her mouth until she lowers it again. |
| `kuh-liegt` | (−24, 10) | A lying cow stops chewing, lifts her head and pricks her ears. |
| `kalb` | (17.5, 9.5) | A second calf leaps 0.45 m into the air, lands 0.6 m further back and creeps home. Its shadow stays on the grass. |

The ground layer shows mud at the bowl, a trodden path with hoofprints
from there to the cow, cowpats and meadow flowers. The cattle are the
[shared cow](../scripts/map/dressing_props.py) of the saucer's herd. The
second calf is drawn at 0.67 like the story's.

**Survey.** Everything stands in the OSM pasture of the story, 70 m from
the nearest mapped lane. The pasture slopes: the cells sit up to 1.4
native pixels off the flat ground layer, so no pad is painted under them.

**Scale.** The tank's barrel is 2.3 m long between domed ends, 2.7 m in
all, and 1.1 m across: about 2000 litres. Its top is 1.7 m above the
grass, a little over the withers of the cow at 1.53 m. The tyre is 0.75 m
across.

The dressing adds 70.4 KB: 1.4 KB and 5.4 KB of ground and 63.6 KB for the
cells over three tiers.

### `heuballett`

[haymaking_dressing.py](../scripts/map/haymaking_dressing.py). The bale
that the tabby rides is one of a hay harvest. The rows follow the bale's
own track. Three cells:

| Cell | Offset | What happens |
| --- | --- | --- |
| `gespann` | (40.7, −3.7) | A red tractor and a green round baler have stopped half-way along the next row, astride its swath. They stand still. |
| `bauer` | (−15.5, 5) | The farmer leans on his hay fork and throws an arm up while the cat is in the air. |
| `hund` | (1.5, 8.6) | A collie sits in front of the bale and follows it to and fro like a tennis match. It stands up and barks at the leap. |

The rows, the mown strip and the wheel tracks are
[marks on the regional ground](#marks-on-the-regional-ground), so the field
reaches 77 m along its rows. The ground layer adds loose wisps and more
bales on the cleared rows. They are the
[story's own bale](../scripts/map/moor_scenes.py).

**Survey.** The farm's own plot is a hole in the OSM meadow. Its edge
passes 4.7 m north-west of the story. Every row, bale and figure lies on
the meadow side, 55 m from the nearest lane.

**Scale.**

| Subject | Painted | Reference |
| --- | --- | --- |
| Tractor | 4.0 m long, 2.7 m to the cab roof, tyres 1.58 m and 1.0 m | A compact 60 kW tractor. The atlas car is 4.41 m long |
| Round baler | 3.6 m with its drawbar, 2.4 m tall | A fixed-chamber baler for 1.5 m bales. The story's bale is 1.6 m |
| Swath | 1.3 m across | A baler's pick-up is 2 m wide |
| Wheel tracks | 1.7 m apart | The tractor's track width |
| Collie | 0.7 m to the ears when sitting, 0.72 of the prop | 0.39 of the shared figure |
| Hay fork | 1.9 m | Above the head of the shared figure, 1.8 m |

The dressing adds 39.0 KB: 1.5 KB and 8.3 KB of ground and 29.3 KB for the
cells over three tiers.

Base and close views of the three farm scenes:
`{strohhutdieb,hatschi,heuballett}-after-z{4.25,6}` in the review set, each
at the key moment of its story.

### `glanzparade`

[keeper_dressing.py](../scripts/map/keeper_dressing.py). The northern goal
of the pitch is the centre of a shooting practice. The shot leaves the foot at pose 9
and the keeper holds the ball from pose 17 to 30 of 48.

| Cell | Offset | What happens |
| --- | --- | --- |
| `bank` | (25, −18) | Two substitutes in bibs on a folding bench, a kit bag, two bottles and the coach with whistle and clipboard. At the save one substitute throws both arms up and bounces, the other claps and the coach raises a fist. |
| `reihe` | (25, 10.5) | Three team-mates wait behind the shooter. The next in line has a ball under his foot and clutches his head at the save, the second lets his shoulders drop. The youngest keeps a ball in the air five times a loop and sees none of it. |

The goal, its worn mouth and the chalk are
[marks on the regional ground](#marks-on-the-regional-ground). The ground
layer wears the grass bare at the spot the ball is struck from. It adds four marker discs for the
waiting line, three balls that missed the goal, a half-empty ball sack, a
kit bag and two tracksuit tops.

**Survey.** The keeper stands on the goal line, between the posts of a
goal of 7.32 m by 2.44 m. The orthophoto shows goals at both short ends of
the OSM pitch (`leisure=pitch` at the Rötenbacher Straße). The bench waits
behind the goal line, the line of shooters on the field.

| Subject | Painted | Reference |
| --- | --- | --- |
| Squad | 0.84 and 0.86 of the shared figure, 5.1 px | The story's shooter at 0.84 and keeper at 0.87 |
| Youngest | 0.74, 4.5 px | The child-to-adult ratio of the market's children, 0.70 to 0.76 |
| Coach | the shared adult figure, 6.1 px | A standing street walker at 5.8 px |
| Bench | 8.4 px, 2.2 m long, board 0.45 m up | A folding beer bench of 2.2 m |
| Ball | 1.0 px, 0.27 m | The story's own ball at 1.0 px. A size 5 ball is 0.22 m: kept as large as the story's so that it covers a pixel at the base tier |
| Kit bag | 2.6 px, 0.68 m long, 0.32 m tall | A sports bag of 60 to 70 cm |
| Bottle | the story's bottle, 0.9 px | Unchanged |
| Marker disc | 0.9 px, 0.24 m | A training disc of 20 cm |

The dressing adds 79.3 KB: 0.9 KB and 3.9 KB of ground and 74.5 KB for the
cells over three tiers.

### `doppelpass`

[kickabout_dressing.py](../scripts/map/kickabout_dressing.py). The ball
leaves the right foot at phase 0 and the left one at 0.5.

| Cell | Offset | What happens |
| --- | --- | --- |
| `zaungast` | (−3, −10.5) | A little sister sits on a spare ball beside a dog. Both turn their heads after every pass, and she bounces on the ball when one is struck. |
| `pause` | (−24.5, 7) | Two friends wait for their turn beside a bicycle on its stand. One sits on a kit bag and drinks, the other holds a ball under the arm, follows the passes and waves at the second one. |

The ground layer has bare patches where the two players plant their feet
and a worn strip between them, two children's bicycles dropped flat in the
grass, a kit bag, a school satchel and daisies.

**Survey.** Everything stands on the OSM pitch (`leisure=pitch`,
`surface=grass`), at least 5.3 m from its edge and west of the crowns that
cover its eastern end. The bake fails if a cell is less than 99% visible.

| Subject | Painted | Reference |
| --- | --- | --- |
| Friends | 0.82 and 0.84 of the shared figure | The story's players at 0.82 |
| Little sister | 0.68, 4.2 px | Below the story's players, like the market's children at 0.70 |
| Dog, sitting | 2.2 px, 0.73 m to the ears | 0.36 of the shared adult: a mongrel of medium size on its haunches |
| Bicycle on its stand | the market's bicycle, 1.7 m | Unchanged |
| Bicycle in the grass | 5.3 px, 1.4 m | A 20-inch child's bicycle |
| Satchel | 1.2 px, 0.4 m tall | A school satchel |

The dressing adds 44.6 KB: 1.1 KB and 4.1 KB of ground, 18.9 KB and 20.5 KB
for the cells.

### `hochzeitsfoto` and `bluetenregen`

[wedding_dressing.py](../scripts/map/wedding_dressing.py). The two stories
run at the same time on one lawn, 11 m apart, on the same six-second clock.
The site is dressed once. The photograph carries the ground layer, the
guests and the car. The petal shower gains one cell and no ground layer, so
nothing is drawn twice and no box of one dressing overlaps the other story.

| Story | Cell | Offset | What happens |
| --- | --- | --- | --- |
| `hochzeitsfoto` | `gaeste` | (−15, 11.5) | Four guests and a bar table behind the photographer. When the dog is in the air at phase 0.5 the woman in the hat covers her mouth, her neighbour lowers his phone, a third points and the boy hops twice with his arms up. |
| `hochzeitsfoto` | `auto` | (33.2, 11.5) | The atlas road car in cream, one pose: a bouquet on the bonnet, ribbons to the windscreen, hearts on the doors and three tins on strings. |
| `bluetenregen` | `petalkind` | (6, 7) | A toddler in a sun hat sets off after the petals are thrown at 0.24, hops for them twice and trots back. Three petals tumble ahead of the child. |

The ground layer scatters 46 petals in the grass before the arch and puts
the photographer's open camera bag and a spare lens behind the tripod.

**Survey.** All of it stands on the OSM meadow of the stories, in front of
the surveyed forecourt. The service lane Bärenweiler passes south of the
lawn. The car is parked parallel to it on the verge, its middle 2.8 m from
the centre line and clear of the 3.2 m paving. The toddler is 7.8 m away.

| Subject | Painted | Reference |
| --- | --- | --- |
| Guests | 0.95 to 1.0 of the shared figure | The story's photographer at 1.0 |
| Boy | 0.66, 4.0 px | The petal shower's flower child at 0.73 |
| Toddler | 0.58, 3.6 px with the hat | About 1.0 m beside an adult of 1.75 m |
| Car | 4.41 m long | It is the atlas passenger car |
| Bar table | 3.3 px, 1.1 m, top 0.76 m across | An adult's elbow at 1.1 m |
| Camera bag | 2.4 px, 0.63 m wide | A photographer's shoulder bag |

The dressing adds 47.9 KB to the photograph (0.8 KB and 2.3 KB of ground,
44.8 KB for the guests and the car) and 22.4 KB to the petal shower.

### `eisnase`

[cafe_dressing.py](../scripts/map/cafe_dressing.py) separates the Dolomiti
table at the tree from the Linde bar. The child and mother fit a small
illustrated terrace at (1877, 1152), just outside the survey's paving.
Two pigeons at (−14, 14) peck at a dropped cone. At (−17, 39) two seated
guests raise a beer and a spritz and clink glasses halfway through the loop.
The table is 4.2 px (1.1 m) wide, the beer glass 1.08 px high, about a sixth
of the 6.25 px adult. The drinks and ice cream are enlarged for legibility.
The board measures 1 m by 0.55 m and the flower tubs 0.5 m across.

### `baerenexpress`

[flea_market_dressing.py](../scripts/map/flea_market_dressing.py). The toy
train becomes one blanket of the children's flea market that the
Verkehrs- und Gewerbeverein holds in the Schlosspark. The paddle of the story
is up from phase 0.49 to 0.62. Five cells:

| Cell | Offset | What happens |
| --- | --- | --- |
| `kuscheltiere` | (0, −15) | The bear's relations on a blanket in front of a rail of children's clothes. Their seller lifts a rabbit and makes it dance while the paddle is up. A small boy hugs the bear he has just bought. |
| `kuchen` | (24, −12.5) | Cake table under a string of pennants. The father pours juice and waves at the all clear. A boy on tiptoe holds up his coin, his sister is already chewing. |
| `buecher` | (23.5, 5) | Books, comics and board games. The customer offers two, the seller shakes his head, three fingers go up and the two shake on it. |
| `spielzeug` | (−22, 13) | A tin robot marches over the blanket and arrives as the train gets its signal. The younger seller hops, the customer claps and the older brother carries it back. |
| `kinderwagen` | (2.5, 16.5) | A toddler with a balloon bounces and points at the engine. Mother rocks the pram and points as well, grandfather looks up from counting his coins. |

The ground layer holds two emptied cartons, a scooter, three marbles, price
leaflets and a few tufts. The blanket sits on the Parkfest side of the duck pond at (1770, 822).

**Survey.** All of it stands in the OSM park polygon, more than 10 m from
every mapped way and 8 native pixels clear of every walker pose, clear of the crowns. The five cells bake fully visible.

| Subject | Painted | Reference |
| --- | --- | --- |
| Children | 0.66 to 0.76 of the shared figure, toddler 0.58 | The story's children at 0.72 and 0.75, the wedding's toddler at 0.58 |
| Blankets | 17 to 19 px, about 4.5 m corner to corner | The story's blanket, 20 px |
| Pram | 1.2 m with its handle, 1.08 m tall | A pram's handle at 1.0 m to 1.1 m |
| Clothes rail | 1.8 m long, 1.3 m tall | Chest of the shared figure |
| Cake table | 2.5 m with its cloth, top at 0.8 m | A folding table of 2.2 m |
| Pennant poles | 8.6 px, 2.9 m | Above the shared figure with a raised arm, 2.4 m |
| Crates, games | 0.6 m wide | The market's crate |
| Book | 0.33 m | A large picture book |
| Robot, cuddly toys | 0.5 m and 0.3 m to 0.5 m | About twice the size in life. Kept in proportion with the story's bear, 0.9 m, to stay readable |
| Bicycle | 0.8 of the market's, 1.35 m | A 20-inch child's bicycle |

The dressing adds 176.4 KB: 0.9 KB and 3.2 KB of ground, and 22.2 KB to
47.2 KB per cell over three tiers. The base tier takes two requests, the
close tier two more. Base and close views: `baerenexpress-after-{z4,z6,phone}`
in the review set.

### `endlich-da`

[station_dressing.py](../scripts/map/station_dressing.py) keeps the family
reunion by the station. Travellers at (26, −15) wave when the child is
lifted. A dog looks up. Two walkers at (43, −24) consult a folding map.
The [Gleis Neun](inn-details.md#fitting-the-buildings) beer garden polygon
also serves as a check on the forecourt extent.
The luggage measures 1.92 by 3.42 px including wheels and handle, about
0.5 m wide and a little over half a standing figure high.

### Courtyard, Jugendhaus and Spitalmauer

The following measurements use native pixels. The projection gives 3.8 px
per horizontal metre and 2.99 px per vertical metre. The reference adult
is the same 6.25 px silhouette used for the market and station travellers.
The two 96-frame scenes use eight detail samples per native pixel at close
zoom. Each decoded RGBA sheet stays below 16 MB on phones and desktops.

- [Hofrennen](../scripts/map/courtyard.py) replaces the paper plane in
  the household survey. Run `scripts/map/neighbourhood.py`. Side-on,
  kart, bicycle and balance bike measure 4.5, 5 and 3.5 px end to end
  (1.18, 1.32 and 0.92 m). Helmeted riders reach 4, 4.33 and 3.25 px.
  The kart clears a 0.43 m lip twice per six seconds. All three vehicles
  share a 96-frame sheet with the ramp and their projected shadows.
- [Flunkyball](../scripts/map/flunkyball.py) uses six adult figures in
  two teams. Run `scripts/map/encounters.py flunkyball`. The two six-second
  turns share one twelve-second cycle. Cans measure 0.67 by 0.92 px and
  the target bottle is 1.42 px high. The oversized props make the throw
  and drink readable between the two lines.
- Run [spital_wall.py](../scripts/map/spital_wall.py) after the regional
  bake. The 1.4 m wall rises 4.19 px, about two thirds of a standing figure.
  Gate piers rise 5.21 px. A 2× overview gives way to 8× pages behind
  the same regional roof and tree masks. The east entrance is behind
  the gatehouse. See [source notes](../ATTRIBUTION.md) for estimates.
