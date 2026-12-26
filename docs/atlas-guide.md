# Explore the map

The atlas covers Kißlegg and the surrounding villages, from Rempertshofen
to Wallmusried. The [countryside notes](countryside.md) show how the farms,
gardens and waterways were surveyed and illustrated.

The map opens on the Neues Schloss, the street in front of it and the weekly market. Drag, pinch or scroll. Use the arrow keys to pan and `+` or `-` to zoom, even before clicking the map. After panning or zooming, copy the address to share the view. The `view=x,y,zoom` query stores the center in native atlas pixels and the zoom level, so another screen opens on the same spot.

Open **Entdecken** to browse scenes. Existing place links such as `#palace` still open their details.
Choose **Optionen → Vollbild** to explore without controls. Tap empty ground or press Escape to bring the controls back.
Open **Optionen** beside the zoom controls to change the map display. **Ortsnamen** controls
clickable villages in the overview and smaller settlement labels down to
hamlets and farmsteads. At zoom 4 and above the map hides all place names.
**Leben auf der Karte** pauses or resumes walkers, drivers, mallards, park guests and bike-park riders. Open **Zum Parkfest** in the Neues Schloss or Schlosspark guide to see the 50-person gathering. Reduced-motion preferences start the map paused.

## Find a scene

**Alle** opens with the mayor's beaver interview, a balloon ride, the park
party and the castle storks. Pick **Dorfleben**, **Natur** or **Unterwegs**
to narrow the list without moving the map. The train and sailplane groups
are together at the end of the public stories. Select **Alle** or tap the
active theme again to return.

Choose **Ballonfahrt** (`#ballonfahrt`) for a twelve-minute trip over
the three lakes, Burg, Burgermoos and Zaisenhofen. **Gans** takes you to
the basket. A goose has fallen for a yellow duck balloon. Follow the
flower for 45 seconds, then choose **Ballon** to see where you are.
**Natur → Gans schön verliebt!** (`#gans-schoen-verliebt`) opens the
close-up directly. Both views follow the same flight, even when paused.

Choose **Streifzüge** in the scene list for four short outings. Visit three
lakes, start on the castle roof, meet the animals on the farms or look for
fairy tales. Use the arrows on the card or the left and right arrow keys
when it has focus. Each stop lasts as long as you like. Drag away and use
**Zur Szene** to return. The menu remembers your place in each outing until
you finish it or reload. Sharing the address opens the individual scene.

On **Drei Seen**, look for the gold fish under the angler's boat at
`#silberschwarm`. Tap the water beside the fish and watch them scatter
and rejoin the school. Try the same near the diving platform on the
Obersee and the paper boat on the Lautersee. It works with motion on,
from zoom 3.25. Watch for ripples when the diver lands, the fish escapes
the hook or the paper boat touches down. A splash sends the fish darting
away only when they are close enough. A double tap still zooms.

Choose **Rundflug im Doppeldecker** (`#rundflug`) or tap the red plane as
it passes. The caption names the areas along the flight. Its expand
button gives the landscape the full screen. Tap empty ground or press
Escape to return to the controls. Zoom in to see the pilot and watch the
plane bank. The circuit takes twelve minutes and resumes at the current
position on the shared clock. Near the end of the trip, look for the
pilot's wing waggle. On the ground, watch the children at `#grundschule`
and the storks at `#schlossstoerche` when the plane passes.

Choose **Überrasch mich** (the dice in the header) to visit a listed or hidden
activity. The first three rolls go to crowd-pullers from the scene list, such
as the park party, the Bärenexpress or a train that is on the map at that moment.
With motion enabled, a roll can take you to the schoolyard just before
the plane passes, or to the lakes in time for a splash. After the opening
rolls the picker varies the activity before repeating a garden routine at
another address. Look for a dog catching a disc in Burg, a football
game at Am Sonnenbühl and a lakeside picnic by the Zellersee.

<details>
<summary>Complete guide (spoiler)</summary>

The short note above **Geheimtipps** at the bottom of the list offers a
choice. Find the hidden scenes on the map yourself or expand the list to
reveal them. Opening it keeps your scroll position in the guide.
In **Alle**, these follow the same three themes as the tabs. Pick a theme
to see only its tips. For example, look under **Natur** for the flock of
geese or the calf by the tracks, **Dorfleben** for the toy duck and
**Unterwegs** for the level crossing. Choose **Geheimtipps** again to
fold the list. Neither action moves the map. Activities marked
`minor`, including the park ducks and the lido, stay out of both lists.
They remain on the map, in shared links and in the dice.
The [editorial order](../src/lib/scene-guide.ts)
is independent of the map layers and dice. The browser remembers the choice
in `localStorage` under `isometric-kisslegg.all-scenes`. With storage blocked,
the choice lasts until the page closes or reloads.

</details>

Visit the storks on the palace roof (`#schlossstoerche`), the Saturday market
(`#apfel-im-hut`) and the diving platform (`#platsch-am-obersee`) from the
scene list. Three more stories are tucked away on the St. Anna play lawn
(`#handstand`), in a pasture at Oberriedgarten (`#hatschi`) and at a wedding
in Bärenweiler (`#hochzeitsfoto`). The [site notes](../ATTRIBUTION.md#six-local-stories)
distinguish the real settings from the imagined encounters.

Four more stops in the scene list lead to a toy railway at the children's
flea market (`#baerenexpress`), a horse with a stolen hat (`#strohhutdieb`),
an angler on the Zellersee (`#knapp-am-haken-vorbei`) and a runaway sheet
of music (`#notenflug`). Eight more [local stories](../ATTRIBUTION.md#twelve-more-local-stories)
can be found with the dice or by exploring the map.

| Around town | In the countryside |
| --- | --- |
| Station reunion · `#endlich-da` | Hide-and-seek in wellies · `#gummistiefel` |
| Goalkeeper practice · `#glanzparade` | A beekeeper's moustache · `#bienenbart` |
| Strawberry ice cream · `#eisnase` | Heron and frog · `#frosch-mit-vorsprung` |
| Wedding guests · `#bluetenregen` | Beavers sharing a branch · `#zwei-biber-ein-ast` |

## Follow a person, animal or vehicle

Tap a person, animal or vehicle to see its German scene or activity name.
A ring marks the selected moving actor. On connected errands the camera
follows the driver to the door, waits there while they are inside, and follows
them back to the same vehicle. This includes the pizza delivery, local
supermarket customers, shopping tours and two neighbourhood visits.
Short shopping trips repeat throughout the loop. The driver who visits
Netto also stops at EDEKA on the way home.
With the map focused, press Enter to browse visible actors, use the arrow keys
to move between them, then press Enter to select one or Escape to return to the map.
The camera follows the selected route, including stops and stretches hidden by
buildings. Drag the map or close the caption to stop following. Zooming out past an actor’s visibility limit also releases the camera.
Ordinary road trips end at the edge of the atlas. Named links reopen the scene, while
unnamed selections share the map view where you picked them.

## Watch the trains

The cows by the track near Burg notice the approaching regional train.
At `#zugweide`, watch the calf and the ears of the resting cow as the
train draws level with the meadow.

Select **ICE**, **Arverio** or **bodo-Regionalzug** under **Unterwegs** to
follow that train. The links `#ice`, `#arverio` and `#bodo` open the same
views. `#bahnhof` also opens the ICE. In each twelve-minute loop, the ICE
and Arverio each make two short return trips towards Leutkirch and one
longer trip via Wallmusried. They swap branches at Kißlegg halfway through
the loop. The bodo returns from the Reute branch every three minutes.
The camera follows the train through each reversal except at the southern
edge, where it waits briefly for both cabs to clear the mist. Drag the map
to release the camera.

Cloud shadows drift east across the whole map, and moving cars and trains
cast shadows in the direction of the painted ones. Half barriers close with
blinking lamps before a train reaches one of six level crossings
(`#bahnuebergang` opens the one on Schloßstraße). Three skeins of greylag
geese cross the map in every twelve-minute loop (`#graugaense` follows one).

Open **Szenen → Große Pause** or `#grundschule` for the climbing children in the primary school courtyard. **Leben auf der Karte** pauses their play.

## Locate yourself and explore the region

**Optionen → Mein Standort** asks the browser for a single position and marks it on the
surveyed ground. Visitors outside the atlas see a short hint. Locating keeps the device fix out of the URL. After you pan away,
the address shares the new map center. Browser location access requires HTTPS or localhost.

Zoom out for the regional overview. The `#region` link opens directly
to Kißlegg, Oberriedgarten, Bärenweiler and Zaisenhofen. Select a village pin to visit it.
The guide opens directly to the scene list. Select a thumbnail to watch the activity and share its link.

## Collect scene ideas

Open [the local preview in edit mode](http://localhost:4186/?editMode=true) or add
`editMode=true` to the query on any atlas view. Click the map (or press Enter
with the map focused) to place a numbered pin. Describe the scene, leave
**In der Seitenleiste zeigen** checked for a listed scene or clear it for a
hidden one, then choose **Speichern**. A second click before saving moves the
pin. Select a saved pin or list entry to revise or delete it. On a phone,
**Ideen** opens the list.

Switch from **Ort setzen** to **Erkunden** to inspect traffic without changing
a draft. Select a moving actor to pause the map and frame its entire 12-minute
loop. Solid blue shows the past, dashed orange the future. Arrows mark direction
and labels show stops of at least two seconds (Σ sums repeated stops). Gaps
outside the atlas stay disconnected. The editor loads missing road geometry
only for the selected course. Clicking a car keeps its parking spot marked while
the driver walks. Opening a linked story follows the driver as well. **Route**
toggles the overlay.

Scrub the timeline or play at 1×, 4× or 12×. **Folgen** zooms in and follows the
actor. Dragging the map releases the camera, **Gesamte Strecke** reframes the
route. Close the timeline to restore the normal clock. Switch back to **Ort
setzen** to return to the draft view and move the pin.

Saved ideas stay in this browser on this origin. Open tabs share saved ideas.
If another tab changes or deletes the idea you are editing, you can save your
draft as a separate idea. When browser storage fails, export before reloading.

**Alle exportieren** downloads
the whole list as JSON. Hand the file to the implementing agent. Each point is
an approximate anchor in native atlas pixels and each relative link opens a
normal map view. The agent should choose a suitable nearby location, follow
[the scene guide](rendering.md#adding-models-and-scenes) and set
`ambient` to the inverse of `showInSidebar`. For a hidden request, also set
`excludeFromSurprise: true` so the dice cannot reveal it. Existing unlisted
activities remain eligible unless explicitly excluded. Removing the query parameter
returns to the public guide. Editing never publishes scenes.
