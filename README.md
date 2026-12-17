# Isometric Kißlegg

Explore Kißlegg im Allgäu and the surrounding fields, woods and lakes. The
illustrated atlas reaches from Rempertshofen to Wallmusried, with morning mist
following the outlying farms and fields. Cars, estate cars and concrete mixers travel the main roads, while residents use neighbourhood streets to reach homes and local destinations, passing behind surveyed trees and buildings. The whole site can run on a static host.

![Kißlegg town centre and lake in the interactive atlas](docs/atlas.webp)

[Explore the live atlas](https://isometric-kisslegg.dietenberger.me/)

Try the [woodland dinosaurs](https://isometric-kisslegg.dietenberger.me/#wald-dinos),
[historic peat cart](https://isometric-kisslegg.dietenberger.me/#torflore) or
[visitor from space](https://isometric-kisslegg.dietenberger.me/#ufo-landung).
The [countryside notes](docs/countryside.md) explain how the small farms,
gardens, meadows and waterways were surveyed and illustrated.

## Run locally

Use Node.js 26 and pnpm 12.25.1. With mise installed, `mise install` sets up both.

```sh
pnpm install --frozen-lockfile
pnpm dev
```

Codex worktrees use the setup in [.codex/environments/environment.toml](.codex/environments/environment.toml).
It installs the locked dependencies into the new checkout and prefers packages
already in the pnpm store. Browser binaries are only needed for browser tests.

Open the URL printed by Next.js. The committed map is ready to explore on a
fresh checkout. All tiles, fonts and traffic assets are served locally. A
normal build needs neither geographic services nor API keys.

```sh
pnpm build
pnpm preview
```

The second command previews the production build at
[localhost:4186](http://localhost:4186). Deploy the contents of `out/` together
at the root of a static site. [Host the atlas](#host-the-atlas) explains the
Cloudflare Pages build and cache rules.

Publish the export atomically. Hosts with multi-release storage can retain old
asset directories so an already-open atlas can continue fetching its own version
after a release. The atlas offers to reload the current view if a request fails
and it confirms a newer release.

## Explore the map

The map opens on the Neues Schloss, the street in front of it and the weekly market. Drag, pinch, scroll or use the keyboard and zoom controls. After panning or zooming, copy the address to share the view. The `view=x,y,zoom` query stores the center in native atlas pixels and the zoom level, so another screen opens on the same spot.

Open **Entdecken** to browse scenes. Existing place links such as `#palace` still open their details.
Choose **Tiersafari starten** or open the [animal quiz](https://isometric-kisslegg.dietenberger.me/#tiersafari)
for five observation questions. Take as long as you like, even with motion paused.
Each stop shares its regular scene link. Your score stays in the current round.
Choose **Optionen → Vollbild** to explore without controls. Tap empty ground or press Escape to bring the controls back.
Open **Optionen** beside the zoom controls to change the map display. **Ortsnamen** controls
clickable villages in the overview and smaller settlement labels down to
hamlets and farmsteads. At zoom 4 and above the map hides all place names.
**Leben auf der Karte** pauses or resumes walkers, drivers, mallards, park guests and bike-park riders. Open **Zum Parkfest** in the Neues Schloss or Schlosspark guide to see the 50-person gathering. Reduced-motion preferences start the map paused.

Choose **Überrasch mich** (the dice in the header) to visit a listed or hidden
activity. The first three rolls go to crowd-pullers from the scene list, such
as the park party, the Bärenexpress or a train that is on the map at that moment.
After that the picker varies the activity before repeating a garden routine at
another address. Look for a dog catching a disc in Burg, a football
game at Am Sonnenbühl and a lakeside picnic by the Zellersee.

<details>
<summary>Complete guide (spoiler)</summary>

Choose **Versteckte Szenen anzeigen** at the end of the public scene list to
reveal the hidden chapters and search. **Wieder verstecken** above the first
chapter restores the shorter list. Neither action moves the map. Use
**Zu den Geheimtipps** to jump to the first of four chapters. Activities marked
`minor`, including the park ducks and the lido, stay out of both lists.
They remain on the map, in shared links and in the dice.
Search by title, place or words from a scene link to open matching groups. The [editorial order](src/lib/scene-guide.ts)
is independent of the map layers and dice. The browser remembers the choice
in `localStorage` under `isometric-kisslegg.all-scenes`. With storage blocked,
the choice lasts until the page closes or reloads.

</details>

Visit the storks on the palace roof (`#schlossstoerche`), the Saturday market
(`#apfel-im-hut`) and the diving platform (`#platsch-am-obersee`) from the
scene list. Three more stories are tucked away on the St. Anna play lawn
(`#handstand`), in a pasture at Oberriedgarten (`#hatschi`) and at a wedding
in Bärenweiler (`#hochzeitsfoto`). The [site notes](ATTRIBUTION.md#six-local-stories)
distinguish the real settings from the imagined encounters.

Four more stops in the scene list lead to a toy railway at the children's
flea market (`#baerenexpress`), a horse with a stolen hat (`#strohhutdieb`),
an angler on the Zellersee (`#knapp-am-haken-vorbei`) and a runaway sheet
of music (`#notenflug`). Eight more [local stories](ATTRIBUTION.md#twelve-more-local-stories)
can be found with the dice or by exploring the map.

| Around town | In the countryside |
| --- | --- |
| Station reunion · `#endlich-da` | Hide-and-seek in wellies · `#gummistiefel` |
| Goalkeeper practice · `#glanzparade` | A beekeeper's moustache · `#bienenbart` |
| Strawberry ice cream · `#eisnase` | Heron and frog · `#frosch-mit-vorsprung` |
| Wedding guests · `#bluetenregen` | Beavers sharing a branch · `#zwei-biber-ein-ast` |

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

Select **ICE**, **Arverio** or **bodo-Regionalzug** under **Szenen** to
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
[the scene guide](docs/rendering.md#adding-models-and-scenes) and set
`ambient` to the inverse of `showInSidebar`. For a hidden request, also set
`excludeFromSurprise: true` so the dice cannot reveal it. Existing unlisted
activities remain eligible unless explicitly excluded. Removing the query parameter
returns to the public guide. Editing never publishes scenes.

## How it works

The [mobile performance audit](docs/mobile-performance.md) compares zoom
gestures across three locations in iPhone WebKit and throttled Chromium.
To recreate the encounter sheets, run
`.venv/bin/python scripts/map/encounters.py` after baking the town scenery.
The shopping and venue generators refresh the connected camera paths.
Use `.venv/bin/python scripts/map/driver_journeys.py` to recreate just the
camera data from the published pose packs.

The offline renderer reads the state's 3D building survey, terrain and surface
heights together with local OpenStreetMap features. It draws one orthographic
view and keeps the height of the nearest surface at each pixel. It then renders
each car pose against that buffer. A roof can hide the entire car. At a tree
edge, individual car pixels disappear.

Fifteen pedestrians walk mapped pavements and footpaths around the town centre and Schlosspark. They pause at the ends of their routes and turn back. The 2024 state traffic census guides the relative volume of through traffic on the main roads. Residents can park beside a surveyed home and leave on a longer drive. The offline timetable reserves space for each vehicle at junctions, work sites and rail crossings. The browser loads nearby routes as the camera moves.
The scene uses illustrated materials, estimated tree crowns and simulated
traffic. The October 2026 ALKIS footprints fill gaps in the 3D survey. Their heights and flat roofs are illustrative. Detailed tiles cover the restaurant villages and smaller mapped settlements,
including Rempertshofen. A lighter regional layer connects them. Street activity runs in the current view and sleeps when the atlas is hidden.

| Directory | Purpose |
| --- | --- |
| `src/app`, `src/components` | Static Next.js entry, German guide and map controls |
| `src/lib` | Leaflet map, sprite display and traffic simulation |
| `scripts/map` | Survey import, projection, depth rasterizer and atlas export |
| `data/osm`, `public/map`, `src/data` | Source extract, published assets and matching manifest |
| `tests` | Simulation invariants and production-browser tests |

[Map controls and discovery](docs/map-controls.md) · [Town life, scene ideas and building detail](docs/town-life.md) · [Renderer comparison and browser benchmarks](docs/renderer-benchmark.md) · [Rebuild the map](docs/rendering.md) · [Source credits and reuse](ATTRIBUTION.md)

## Host the atlas

Cloudflare Pages builds the atlas directly from [GitHub](https://github.com/feedm3/isometric-kisslegg).
Pushes to `main` publish [the atlas](https://isometric-kisslegg.dietenberger.me/).
Other branches in this repository get [preview deployments](https://developers.cloudflare.com/pages/configuration/git-integration/github-integration/).
GitHub Actions runs the checks. No deployment credentials belong in the repository.

Use the repository root, no framework preset, `pnpm build` and output directory
`out`. Pages reads Node.js from `.node-version`. Set `PNPM_VERSION` to the version
in `package.json` for production and previews. The canonical URL, sitemap and
link previews use the public address even on a preview build.

Add the [custom domain](https://developers.cloudflare.com/pages/configuration/custom-domains/)
to Pages before pointing the `isometric-kisslegg` CNAME at the assigned
`pages.dev` hostname. Keep the existing nameservers. The project is entirely
static, with no Pages Functions or visitor analytics script. The build stops at
19,500 files or 24 MiB per file, below the [free plan limits](https://developers.cloudflare.com/pages/platform/limits/).

`scripts/hosting.mjs` generates `out/_headers`. The local preview reads it too.

| Address | Rule |
| --- | --- |
| `/`, `index.html`, `404.html`, `atlas-release.json` | Revalidate on every visit |
| `/_atlas/<version>/…`, `/_next/static/…` | Cache for one year, immutable |
| `/favicon.ico`, `/robots.txt`, `/sitemap.xml` | Cache for one day |
| A missing file under the two versioned prefixes | 404 with `no-store` |
| Every response | `X-Content-Type-Options`, `Referrer-Policy` and a `Permissions-Policy` that keeps location to the atlas itself |

The build writes a Content-Security-Policy into each HTML file with the hashes
of that build's inline scripts, so it applies on any host. It allows scripts
from the atlas and those hashes only. The top-level `404.html` prevents
missing files from being served as the application. Check the live release
marker, a versioned tile and a removed tile after changing the hosting rules.

After changing the emblem or town centre artwork, run `pnpm build`,
`pnpm review:run node scripts/brand.mjs` and `pnpm build` again. The script redraws
the icons and captures the town centre without the atlas controls for link previews.

## Contribute

Keep reader-facing copy in German and source identifiers in English. Use
`pnpm lint` to apply formatting, then run the checks below. A change to the
renderer should include its regenerated assets and a review of the affected
landmark or road at native zoom.

```sh
pnpm test:lint
pnpm test:types
pnpm test
pnpm build
pnpm exec playwright install --only-shell chromium webkit
pnpm test:e2e
```

Browser tests start their own static preview on an available port. Set
`ATLAS_PREVIEW_PORT` to choose a specific port. The suite exercises navigation,
shared views, location privacy, scene rendering and recovery from missing assets
in the production export. Chromium runs the main flows and WebKit checks Retina
iPhone close-ups. Set `PLAYWRIGHT_CHROME_CHANNEL=chrome` to use installed Chrome.
On Linux, use `pnpm exec playwright install --with-deps --only-shell chromium webkit`.

Code is [MIT licensed](LICENSE). Map data and artwork have their own
[attribution and reuse terms](ATTRIBUTION.md).
