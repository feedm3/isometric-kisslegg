# Contributing to Isometric Kißlegg

Start with [local setup](README.md#run-locally). Write German UI copy and
English code identifiers and documentation.

## Submit a change

For an outside contribution, work on a branch in your fork and open a pull
request to upstream `main`. Include the change, how you verified it and any
checks you skipped. A push to upstream `main` publishes the atlas. See
[hosting](docs/hosting.md) for branch previews and cache rules.

Bump `version` in `package.json` once per task, including pull requests.
Use a patch for fixes, performance, artwork or maintenance, minor for new
features and major for breaking changes. Fetch the latest base before
comparing versions. Substitute the original repository URL for `upstream`
if you have no remote by that name.

```sh
git fetch upstream main
pnpm check:version FETCH_HEAD
```

This local check compares your working tree with a Git ref. It never fetches.
Run it separately from `pnpm check`. The owner pushes directly to `main`
after local checks. CI compares the release with the previous tip on each
push and with the base on pull requests. A failing check reports a reused
version after the push. It does not block publication.

Automated Dependabot PRs keep the current version and can
[merge automatically](.github/workflows/dependabot-automerge.yml)
after tests and the Pages preview pass.
If the base advances, compare again before submitting. On the fresh export,
open **Über die Karte** and check the version in the footer.

## Checks

`pnpm check` runs Biome, type checking and unit tests in the same order as CI.
It leaves source files alone. `pnpm lint` applies formatting and fixes.

```sh
pnpm check
pnpm build
pnpm test:e2e
```

Use the shared Playwright installation when available. On a new machine,
install browsers once with `pnpm exec playwright install --only-shell chromium webkit`.
On Linux add `--with-deps`. Run the full browser suite after interaction or
rendering changes. CI runs both browser shards on every PR.

For the map info dialog, start with `pnpm test:e2e tests/browser/atlas.spec.ts`
after building. Check the corrected text at desktop size and at 320 × 640.
The app link, GitHub link and **Schließen** should fit without scrolling.

Browser tests start their own static preview on an available port. Set
`ATLAS_PREVIEW_PORT` to choose a specific port. The suite exercises navigation,
shared views, location privacy, scene rendering and recovery from missing assets
in the production export. Chromium runs the main flows and WebKit checks Retina
iPhone close-ups. Set `PLAYWRIGHT_CHROME_CHANNEL=chrome` to use installed Chrome.

## Geometry and generated assets

For Python generator changes, run the geometry suite from the repository
root. Keep Node.js 26 on your path so the resident tests can sample the
same flight path as the browser. The first two commands set up a new
checkout. Running the tests alone does not require downloading survey archives.

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install -r scripts/map/requirements.txt
.venv/bin/python -m unittest discover -s scripts/map
```

Follow the [renderer guide](docs/rendering.md) for the affected generation
steps. Commit assets with the generator. Update [credits](ATTRIBUTION.md)
and review the affected landmark or road at native zoom. See the
[scale check](docs/rendering.md#checking-model-scale) for models and scenes.

## Review files

Run captures, traces and comparison exports in the existing checkout.
`pnpm review:run` creates a temporary directory, sets `ATLAS_REVIEW_DIR` and
cleans it up when the foreground command finishes. Write disposable files
there and save only the evidence needed for delivery before exit. Keep Git
worktrees outside disposable directories. Remove temporary worktrees through
Git after checking their changes are preserved.

Codex worktrees use the [project setup](.codex/environments/environment.toml)
to install locked dependencies, preferring the local pnpm store.

## How it works

The offline renderer reads the state's 3D building survey, terrain and surface
heights together with local OpenStreetMap features. It draws one orthographic
view and keeps the height of the nearest surface at each pixel. It then renders
each car pose against that buffer. A roof can hide the entire car. At a tree
edge, individual car pixels disappear.

Fifteen pedestrians walk mapped pavements and footpaths around the town centre and Schlosspark. They pause at the ends of their routes and turn back. The 2024 state traffic census guides the relative volume of through traffic on the main roads. Residents can park beside a surveyed home and leave on a longer drive. The offline timetable reserves space for each vehicle at junctions, work sites and rail crossings. The browser loads nearby routes as the camera moves.
The scene uses illustrated materials, estimated tree crowns and simulated
traffic. The October 2026 ALKIS footprints fill gaps in the 3D survey. Their heights and flat roofs are illustrative. Detailed tiles cover the restaurant villages and smaller mapped settlements,
including Rempertshofen. A lighter regional layer connects them. Street activity runs in the current view and sleeps when the atlas is hidden.

The [mobile performance audit](docs/mobile-performance.md) compares zoom
gestures across three locations in iPhone WebKit and throttled Chromium.
To recreate the encounter sheets, run
`.venv/bin/python scripts/map/encounters.py` after baking the town scenery.
The shopping and venue generators refresh the connected camera paths.
Use `.venv/bin/python scripts/map/driver_journeys.py` to recreate just the
camera data from the published pose packs.

| Directory | Purpose |
| --- | --- |
| `src/app`, `src/components` | Static Next.js entry, German guide and map controls |
| `src/lib` | Leaflet map, sprite display and traffic simulation |
| `scripts/map` | Survey import, projection, depth rasterizer and atlas export |
| `data/osm`, `public/map`, `src/data` | Source extract, published assets and matching manifest |
| `tests` | Simulation invariants and production-browser tests |

[Map controls and discovery](docs/map-controls.md) · [Town life, scene ideas and building detail](docs/town-life.md) · [Renderer comparison and browser benchmarks](docs/renderer-benchmark.md) · [Rebuild the map](docs/rendering.md) · [Source credits and reuse](ATTRIBUTION.md)
