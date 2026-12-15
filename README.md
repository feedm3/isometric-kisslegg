# Isometric Kißlegg

Explore Kißlegg im Allgäu and the surrounding fields, woods and lakes. The
illustrated atlas reaches from Rempertshofen to Wallmusried, with morning mist
following the outlying farms and fields. Cars, estate cars and concrete mixers travel the main roads, while residents use neighbourhood streets to reach homes and local destinations, passing behind surveyed trees and buildings. The whole site can run on a static host.

![Kißlegg town centre and lake in the interactive atlas](docs/atlas.webp)

[Explore the live atlas](https://isometric-kisslegg.vercel.app/)

Try the [woodland dinosaurs](https://isometric-kisslegg.vercel.app/#wald-dinos),
[historic peat cart](https://isometric-kisslegg.vercel.app/#torflore) or
[visitor from space](https://isometric-kisslegg.vercel.app/#ufo-landung).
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
cache rules, the free hosting budget and a second host.

Publish the export atomically. Hosts with multi-release storage can retain old
asset directories so an already-open atlas can continue fetching its own version
after a release. The atlas offers to reload the current view if a request fails
and it confirms a newer release. Vercel builds enable Web Analytics with
`VERCEL=1`. Set that variable for a local build intended for a prebuilt Vercel
deployment.

## Explore the map

The map opens on the Neues Schloss, the street in front of it and the weekly market. Drag, pinch, scroll or use the keyboard and zoom controls. After panning or zooming, copy the address to share the view. The `view=x,y,zoom` query stores the center in native atlas pixels and the zoom level, so another screen opens on the same spot.

Open **Entdecken** and expand **Orte** to visit a place and read its details.
The fragment in the address bar links directly to that place. Open **Ebenen**
beside the zoom controls to change the map display. **Ortsnamen** controls
clickable villages in the overview and smaller settlement labels down to
hamlets and farmsteads. At zoom 4 and above the map hides all place names.
**Leben auf der Karte** pauses or resumes walkers, drivers, mallards, park guests and bike-park riders. Open **Zum Parkfest** in the Neues Schloss or Schlosspark guide to see the 50-person gathering. Reduced-motion preferences start the map paused.

Choose **Überrasch mich** (the dice in the header) to visit a listed or hidden
activity. The first three rolls go to crowd-pullers from the scene list, such
as the park party, the lido or a train that is on the map at that moment.
After that the picker varies the activity before repeating a garden routine at
another address. Look for a dog catching a disc in Burg, a football
game at Am Sonnenbühl and a lakeside picnic by the Zellersee.

<details>
<summary>Complete guide (spoiler)</summary>

Activate the Kißlegg logo four times within three seconds to reveal the
dinosaurs and the other hidden stories. The public list stays first. Use
**Zu den Geheimtipps** to jump to the first of four chapters. Everyday
passers-by, small animals and traffic (`minor` in the activity registry)
stay out of the guide. They remain on the map, in shared links and in the dice.
Search by title, place or words from a scene link to open matching groups. The [editorial order](src/lib/scene-guide.ts)
is independent of the map layers and dice. The browser remembers the unlock
in `localStorage` under `isometric-kisslegg.all-scenes`. With storage blocked,
the complete guide stays available until the page closes or reloads. Visitors
who prefer reduced motion get the confirmation without confetti.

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
With the map focused, press Enter to browse visible actors, use the arrow keys
to move between them, then press Enter to select one or Escape to return to the map.
The camera follows the selected route, including stops and stretches hidden by
buildings. Drag the map or close the caption to stop following. Zooming out past an actor’s visibility limit also releases the camera.
Ordinary road trips end at the edge of the atlas. Named links reopen the scene, while
unnamed selections share the map view where you picked them.

Select **ICE**, **Arverio** or **bodo-Regionalzug** under **Szenen** to follow that train. The links `#ice`, `#arverio` and `#bodo` open the same views; `#bahnhof` also opens the ICE. ICE and Arverio enter from Wangen via Wallmusried, stop on separate tracks and continue towards Leutkirch four minutes apart. The bodo arrives from Reute, changes ends in Kißlegg and returns towards Aulendorf. The regional overview shows each formation at map scale. Drag the map to release the camera. While a train is beyond the edge of the map, the caption counts down to its return (**Kommt in 1:20**). A train due within 45 seconds is awaited where it comes out of the mist. Otherwise the view waits at the station and moves to the train when it arrives.

Cloud shadows drift east across the whole map, and moving cars and trains
cast shadows in the direction of the painted ones. Half barriers close with
blinking lamps before a train reaches one of six level crossings
(`#bahnuebergang` opens the one on Schloßstraße). Three skeins of greylag
geese cross the map in every twelve-minute loop (`#graugaense` follows one).

Open **Szenen → Große Pause** or `#grundschule` for the climbing children in the primary school courtyard. **Leben auf der Karte** pauses their play.

**Mein Standort** asks the browser for a single position and marks it on the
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

The atlas is a folder of static files. It needs no server code, database or
paid product. Production runs on the free Vercel Hobby plan from a
Git-connected build, because the export exceeds the source-file limit of a CLI
upload. [Vercel deployment limits](https://vercel.com/docs/limits#files).

`scripts/hosting.mjs` holds the delivery rules once. `vercel.json` and the
generated `out/_headers` both come from it, and a unit test fails when they
drift apart.

| Address | Rule |
| --- | --- |
| `/`, `index.html`, `404.html`, `atlas-release.json` | Revalidate on every visit |
| `/_atlas/<version>/…`, `/_next/static/…` | Cache for one year, immutable |
| `/favicon.ico`, `/robots.txt`, `/sitemap.xml` | Cache for one day |
| A missing file under the two versioned prefixes | 404 with `no-store` |
| Every response | `X-Content-Type-Options`, `Referrer-Policy` and a `Permissions-Policy` that keeps location to the atlas itself |

The build writes a Content-Security-Policy into each HTML file with the hashes
of that build's inline scripts, so it applies on any host. It allows scripts
from the atlas and those hashes only. A Vercel preview build
(`VERCEL_ENV=preview`) also admits the
[sources of the Vercel toolbar](https://vercel.com/docs/vercel-toolbar/managing-toolbar#using-a-content-security-policy).
Production and every other host keep the strict policy.

### What a month on the free plan covers

The Hobby plan includes 1,000,000 CDN requests and 100 GB of transfer a month
([plan page](https://vercel.com/docs/plans/hobby), checked 2026-12-15). After
that the project waits up to 30 days. Requests run out about seven times
sooner than bytes, because a visit loads many small tiles and sprite sheets.
Measured with an emulated Pixel 7 and an empty cache:

| Visit | Requests | Transfer | Visits per month within the request budget |
| --- | ---: | ---: | ---: |
| Opens the map and leaves | 70 | 1.5 MB | about 14,000 |
| Pans across the town | 300 | 3.8 MB | about 3,300 |
| Tours town, close-ups, region and five scenes | 970 | 13.5 MB | about 1,000 |

A returning visitor repeats only the document until the next release changes
an asset group. Expect room for a few thousand visits a
month. Watch the request count on the Vercel usage page after a post in a
local group or newspaper.

### Move to Cloudflare if the budget runs out

Cloudflare serves static assets of a Worker without a request or transfer
charge ([billing](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/)).
Its free plan accepts 20,000 files of up to 25 MiB each per version
([limits](https://developers.cloudflare.com/workers/platform/limits/#static-assets)).
`pnpm build` fails above 19,500 files or 24 MiB, well before a deploy would.
The export holds about 18,100 files, so plan to merge small files before
adding many more.

1. Create a Cloudflare account and run `pnpm dlx wrangler login`.
2. Run `ATLAS_SITE_URL=https://<your-address> pnpm build`. The address goes
   into the canonical link, link previews, `robots.txt` and `sitemap.xml`.
3. Run `pnpm dlx wrangler deploy`. [wrangler.jsonc](wrangler.jsonc) uploads
   `out/` and applies `out/_headers`.
4. Open the printed address, then compare the headers of `/`, one
   `/_atlas/…` file and `/_atlas/missing.webp` with the table above.
5. Point the domain at the Worker and remove the Vercel project, or keep it as
   the fallback.

Only requests for missing files run [the small Worker](scripts/cloudflare-miss.mjs).
It answers 404 and keeps a missing versioned asset out of caches, which the
atlas relies on to offer a reload after a release. Those requests count toward
100,000 free Worker requests a day.

Vercel Web Analytics stops outside Vercel. `ATLAS_PREVIEW_HOST=cloudflare pnpm preview`
serves the export with the generated `_headers` and the Worker, and
`ATLAS_PREVIEW_HOST=cloudflare pnpm test:e2e` runs the browser suite against
it. The preview follows Cloudflare's documented behaviour. Nobody has deployed
this configuration to Cloudflare yet, so check step 4 on the first deploy.

After changing the emblem or the opening view, run `pnpm build`,
`node scripts/brand.mjs` and `pnpm build` again. The script redraws the icons
and photographs the export for link previews.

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
