# Isometric Kißlegg

Explore Kißlegg im Allgäu from Immenried in the north to Dürren in the south.
The illustrated isometric atlas connects seven settlements through their fields,
woods, lakes and roads. Most cars follow the L 265 through the centre, passing behind trees and buildings. The whole site can run on a static host.

![Kißlegg town centre and lake in the interactive atlas](docs/atlas.webp)

[Explore the live atlas](https://isometric-kisslegg.vercel.app/)

## Run locally

Use Node.js 24 and pnpm 12.7.0. With mise installed, `mise install` sets up both.

```sh
pnpm install --frozen-lockfile
pnpm dev
```

Open the URL printed by Next.js. The committed map is ready to explore on a
fresh checkout. All tiles, fonts and traffic assets are served locally. A
normal build needs neither geographic services nor API keys.

```sh
pnpm build
pnpm preview
```

The second command previews the production build at
[localhost:4186](http://localhost:4186). Deploy the contents of `out/` together
at the root of a static site.

## Explore the map

The map opens in the town centre. Drag, pinch, scroll or use the keyboard and zoom controls. The guide can be closed and reopened with **Orte entdecken**. Select a place on
the map or in the guide to open its details. The fragment in the address bar
links directly to that place. **Ortsnamen** controls settlement labels down to
hamlets and farmsteads. **Sehenswürdigkeiten & Lokale** independently controls
the guide pins. **Autos & Fahrräder** pauses or resumes the cars and bike-park riders. Reduced-motion preferences start the map paused.

**Mein Standort** asks the browser for a single position and marks it on the
surveyed ground. Visitors outside the atlas see a short hint. The atlas handles
coordinates on the device. Browser location access requires HTTPS or localhost.

**Region** fits the entire atlas on screen. Its `#region` link opens directly
to the seven settlements. Select a settlement to visit it.
**Einkehren** lists all 26 food and drink venues from the Kißlegg App. Choose
a settlement and then a venue to zoom to its building.
Hours and menus stay with the source. **Ein Fundstück ziehen** reveals a local
story, with a different discovery on each draw through the set.

## How it works

The offline renderer reads the state's 3D building survey, terrain and surface
heights together with local OpenStreetMap features. It draws one orthographic
view and keeps the height of the nearest surface at each pixel. It then renders
each car pose against that buffer. A roof can hide the entire car. At a tree
edge, individual car pixels disappear.

The browser loads the visible map tiles and advances small sprites along five
precomputed lanes. Every vehicle checks its following distance. A first-in,
first-out reservation gives one car at a time access to the shared junction.
The scene uses illustrated materials, estimated tree crowns and simulated
traffic. The October 2026 ALKIS footprints fill gaps in the 3D survey. Their heights and flat roofs are illustrative. Detailed tiles cover the restaurant villages and smaller mapped settlements,
including Rempertshofen. A lighter regional layer connects them. Traffic runs in the historic centre and sleeps when the view moves away.

| Directory | Purpose |
| --- | --- |
| `src/app`, `src/components` | Static Next.js entry, German guide and map controls |
| `src/lib` | Leaflet map, sprite display and traffic simulation |
| `scripts/map` | Survey import, projection, depth rasterizer and atlas export |
| `data/osm`, `public/map`, `src/data` | Source extract, published assets and matching manifest |
| `tests` | Simulation invariants and production-browser tests |

[Renderer comparison and browser benchmarks](docs/renderer-benchmark.md) · [Rebuild the map](docs/rendering.md) · [Source credits and reuse](ATTRIBUTION.md)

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
pnpm exec playwright install chromium
pnpm test:e2e
```

Browser tests serve the production export on port 4186. For an
installed Google Chrome, set `PLAYWRIGHT_CHROME_CHANNEL=chrome`. The rendering
tests observe vehicles behind scenery, inspect junction progress and record
a Chromium CPU-throttled profile. On a headless Linux machine, install the
browser with `pnpm exec playwright install --with-deps chromium`.

Code is [MIT licensed](LICENSE). Map data and artwork have their own
[attribution and reuse terms](ATTRIBUTION.md).
