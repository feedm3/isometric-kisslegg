# Atlas delivery checks for 0.21.0

## Static hosting

The same camera renders coarse raster levels, a native fallback and nearby
geometry. [Google's tile coordinates](https://developers.google.com/maps/documentation/javascript/coordinates)
illustrate the parent/child grid. [Epic's level-of-detail guide](https://dev.epicgames.com/documentation/en-us/fortnite/setting-the-level-of-detail-in-unreal-editor-for-fortnite)
describes the idea of spending geometry only at visible scales. The atlas
uses its own oblique camera and signed tiles. No map SDK, third-party tile
calls, data service, background jobs or new hosting products are required.

The 0.20.0 export copied 21,498 map files (228,373,427 bytes). The new export
contains 16,966 (173,951,422 bytes), down 23.8% by size including the new
art. The export audit covered all 7,762 regional raster addresses. It
preserved 2,858 interior tiles and 266 edge tiles and omitted 4,638 outside
tiles (50,801,524 bytes). Each reachable copy matched the source length.
Asset URLs retain immutable content versions. The current HTML and release
marker revalidate. Cached browsing does not require repeated full downloads.

The 17 new encounters occupy 1,165,472 bytes across three image densities.
Their base sheets total 175,876 bytes. Each direct close-up requests its own
base and close sheets, together under 60,000 bytes. Other savings include
transparent cloud spans, regional face bounds, road preload bounds and
loading guide thumbnails about two rows ahead. The hashed schedule fell
from 231,732 to 157,489 bytes while keeping all 24,765 pace triples lossless.

The [Vercel pricing page](https://vercel.com/pricing) lists 100 GB of transfer
and 1 million requests per month on Hobby when checked. Requests can become
the limiting factor before bytes. The local measurements exclude scripts,
styles, HTML, headers and repeat navigation. They do not predict a bill.
Actual account usage, other projects and plan eligibility need separate checks.

## Reproduction

Build each revision before measuring it. Run the same
[52 cameras](../scripts/benchmark/settlements.mjs) in separate fresh contexts,
including the 40 named locations within the outline. The 12 other views
exercise the opening, overview, Lautersee, a meadow, four residential areas,
a river, the station, a farm and the palace park. For 0.20.0 the extra
residential views were measured in a supplementary pass on the same build.
Compare records by camera path. A separate close visual pass inspected
39 household anchors and the Eggen marker, where no residential anchor
was available. These are sample views, not a house-by-house photo audit.

```sh
pnpm build
pnpm review:run sh -ec '
  for profile in desktop webkit chromium; do
    node scripts/benchmark/settlements.mjs "$profile"
  done
  for engine in webkit chromium; do
    BENCH_REPEAT=3 node scripts/benchmark/mobile-pinch.mjs "$engine"
  done
'
```

Cold runs sum the content lengths of unique map URLs per camera under
reduced motion. Counts are unique files. The local runs use Chromium
at 1400 × 900 and Playwright's iPhone 13 and Pixel 7 profiles. Some optional
assets depend on the clock and timing of settling. The byte totals below
measure a fixed tour of independent loads, not a single visit.

| Profile | Before (MB) | After (MB) | Change | Files before → after | Smaller views |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium desktop | 35.316 | 25.252 | −28.5% | 2,288 → 1,654 | 49 / 52 |
| WebKit phone | 27.052 | 18.428 | −31.9% | 637 → 597 | 34 / 52 |
| Chromium phone | 28.046 | 19.531 | −30.4% | 702 → 649 | 35 / 52 |

Desktop Lautersee fell from 672,165 to 583,652 bytes. The largest desktop
increase was 3,301 bytes at Wuhrmühle. Mobile increases included the snail
race at Wuhrmühle (up to 40,212 extra bytes) and WebKit's overview (62,696
extra bytes, including railway artwork). A cold start loaded 1.386 MB on
desktop, 1.111 MB in WebKit and 1.121 MB in mobile Chromium. The corresponding
0.20.0 starts loaded 1.544, 1.213 and 1.221 MB.

## Pinch gestures

Median of three local trials per camera and engine, with the mobile Chromium
CPU throttled 4×. Frame intervals include movement, hold and release. These
are emulated profiles on the build machine, not measurements on physical
phones or guarantees of sustained frame rate.

| Scene | WebKit p95 ms | Chromium p95 ms | WebKit map KiB | Chromium map KiB |
| --- | ---: | ---: | ---: | ---: |
| Schlosspark | 20 → 21 | 16.8 → 16.8 | 382 → 385 | 444 → 447 |
| Station | 23 → 23 | 16.8 → 33.3 | 772 → 1,069 | 1,120 → 1,420 |
| School | 29 → 25 | 16.8 → 16.8 | 649 → 1,087 | 805 → 1,249 |
| Road | 18 → 18 | 16.7 → 16.8 | 120 → 119 | 181 → 176 |

The pinch harness clears resource timings immediately before the gesture.
Its KiB column sums map resource sizes during the gesture and settling,
including cache hits. Tighter road bounds defer the timetable until the road
comes into view. For example, the station close-up previously loaded 380,129
bytes of road assets in the mobile cold sweep, now zero. Zooming out to the
adjacent streets can incur the deferred request. The two tests use different
starting zooms and should not be added together.

The station remains the busiest transition. Its median longest frame changed
from 29 to 40 ms on WebKit and from 66.7 to 50 ms on throttled Chromium.
Peak traffic canvas storage stayed at about 13 MiB. On Chromium the p95
straddles a dropped 60 Hz refresh, so the three-run median is sensitive to
individual frames.
A further seven station trials for 0.21.0 alone gave a median p95 of
24 ms in WebKit and 33.2 ms in Chromium. Three Chromium trials reached
16.8 ms and the other four were between 33.2 and 33.3 ms. Smooth 60 Hz
through the transition is not guaranteed.

## Loading, pacing and hosting checks, 2026-12-15

These checks compare commit `59fd748ba` (0.25.0) with the `perf-hosting`
branch. Both exports were built from the same checkout and served by a local
HTTPS server with Brotli for text. Installed Chrome emulated a Pixel 7 with a slow 4G
profile (1.6 Mbit/s down, 150 ms round trip) and a 4× or 6× CPU slowdown.
Each figure is the median of three fresh contexts. The machine was shared with
other jobs, so differences below about 10% are noise. The measuring scripts
were disposable and are not part of the repository.

### Opening the map

| Milestone, ms after navigation | 4× before | 4× after | 6× before | 6× after |
| --- | ---: | ---: | ---: | ---: |
| First contentful paint | 776 | 772 | 800 | 804 |
| First opening tile | 1,242 | 1,225 | 1,246 | 1,256 |
| Largest contentful paint | 7,264 | 3,056 | 7,240 | 3,152 |
| First actor drawn | 3,743 | 3,648 | 3,816 | 3,738 |
| First actor in motion | 5,929 | 5,475 | 6,009 | 5,567 |
| Road timetable and patch loaded | 8,159 | 6,629 | 8,181 | 6,712 |
| Overview paintings requested | 3,035 | 6,655 | 3,093 | 6,754 |
| Main-thread task time until idle | 1,772 | 1,272 | 1,932 | 1,451 |
| Requests / transfer | 72 / 1.47 MB | 71 / 1.45 MB | 71 / 1.45 MB | 69 / 1.43 MB |

The town and region paintings sit under the tiles as a fallback. They used to
download beside the first actors, and Chrome reported the covered town
painting (321,772 px²) as the largest paint once it arrived. The map now holds
both back while the opening tiles cover the whole viewport. It releases them
when the first scene loads settle, after ten seconds, or the moment the camera
moves or the window changes size. A visitor who zooms out at once therefore
sees a painting, never bare ground. `tests/browser/backdrop-defer.spec.ts`
checks all three paths.

The largest paint is now a visible map tile. Chrome reports it at about
3.06 s although the opening tiles appear at about 1.2 s: Leaflet's first tile
measures 46,340 px², 115 px² more than the largest opening tile, so Chrome
records it again when Leaflet takes over. The pixels do not change at that
moment.

The road scene used to fetch its timetables first and the road patch under the
camera afterwards. It now requests both as soon as the patch index arrives.
Both finish about 1.5 s earlier. `tests/browser/road-loading.spec.ts` asserts
that the patch request starts before the timetable response ends. Splitting
the timetable into per-patch shards was not attempted. It needs a change to
the Python generator and its hashed format, and stays open.

### Thirty steps a second on struggling phones

Vehicles and trains repaint on every display frame. `src/lib/frame-pace.ts`
watches the gaps between frames. After three consecutive one-second windows
with a mean gap above 21 ms, display-rate scenes repaint every second frame. Positions
still come from the shared map clock, so actors keep their place and speed.
The pane returns to the display rate after ten calm seconds and waits longer
after each relapse. A phone that reports 2 GB of memory at most starts at
the lower rate and is tested for recovery after 60 s. Capable devices never
start reduced.

The core count is not a hint. Release 0.26.0 also started a device with two
reported cores at the lower rate. The two-core test runner then stepped every
tab at 30 Hz for its first minute although nothing had measured a missed
frame: a car at zoom 6 advanced 11.2 px per repaint where the display rate
gives 5.6 px. Weak phones report four to eight cores, so the count selected virtual
machines and old desktops instead of the phones the mode is for. A two-core
device that does miss frames still switches after three seconds.

The emulated phone kept 60 frames a second even at 6× CPU, so it never
switched by itself. The comparison forced the lower rate through the memory
hint. Six trials per mode on the opening view gave these main-thread task
times in ms per second:

| Mode | Trials | Median |
| --- | --- | ---: |
| Display rate | 197, 101, 202, 157, 103, 203 | 177 |
| Reduced | 105, 112, 185, 145, 213, 122 | 134 |

The spread within each mode is as large as the difference. Trials fall near
100 or near 200 depending on whether vehicles cross the view. Among trials
with vehicles in view, the display rate cost 197 to 203 and the reduced rate
145 to 213. The medians differ by 24%, which this sample cannot separate
from noise. The largest step of a vehicle between two paints grew from
2.3 to 4.4 CSS pixels. A lower canvas density for the reduced mode was not
built. Canvas raster is about 1.3 megapixels a second here, and the time goes
to layerisation and commit instead.

### Compositor layers: measured, not changed

Every actor canvas becomes its own compositor layer. The opening view holds
about 95 layers, 58 of them canvases and 27 promoted for overlap. Chrome
layerises on every frame (about 35 ms per second at 4× CPU), commits (46) and
paints (21). Variants, three trials each, main-thread ms per second:

| Variant | Median |
| --- | ---: |
| Unchanged, three separate runs | 139, 156, 133 |
| `will-change: transform` on canvases (138 layers) | 148 |
| `contain: strict` on canvases | 143 |
| Software canvases (`willReadFrequently`) | 200 |
| Depth order frozen | 179 |
| Depth order frozen and `will-change` (130 layers) | 120 (84 to 145) |

No variant reached the required 20% reduction outside the noise, and the one
that came closest needs a fixed depth order, which breaks occlusion between
moving actors. Nothing shipped. Drawing all actors of a scene into one canvas
would remove most layers, but it rewrites sprite placement, picking targets
and focus order together and did not fit this pass.

### Memory over a long session: measured, not changed

One lap pans across the town, zooms to the closest level, pans there, zooms
out to the region and opens Parkfest, Bahnhof, Grundschule, Betonwerk and the
region scene. It takes about 2.5 minutes and 790 requests. The soak repeated
the lap in one document, 10 times in Chrome (Pixel 7) and 12 times in
Playwright WebKit (iPhone 13), and sampled at the opening view after each lap.
Chrome ran a garbage collection before each sample.

| At the opening view | Start | Lap 1 | Lap 4 | Lap 7 | Lap 10 | Lap 12 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Chrome decoded images, MB | 38 | 77 | 90 | 95 | 90 | – |
| Chrome canvas pixels, MB | 13 | 47 | 85 | 81 | 85 | – |
| Chrome script heap, MB | 8.0 | 11.0 | 11.5 | 11.8 | 12.1 | – |
| Chrome DOM nodes | 852 | 997 | 1,043 | 1,049 | 1,050 | – |
| Chrome renderer process, MB | 415 | 629 | 904 | 949 | 988 | – |
| Chrome GPU process, MB | 152 | 178 | 255 | 262 | 268 | – |
| WebKit decoded images, MB | 52 | 100 | 177 | 235 | 226 | 148 |
| WebKit canvas pixels, MB | 2.1 | 4.9 | 4.8 | 5.4 | 5.4 | 5.4 |
| WebKit DOM nodes | 853 | 956 | 958 | 997 | 1,005 | 1,007 |
| WebKit processes, MB | 482 | 669 | – | 769 | 830 | 863 |

What the page itself holds levels off. Images, canvases, nodes, listeners and
script heap stay within a band from the lap in which every scene has appeared
once. Canvas pixels step up once by about 40 MB in Chrome, with about 40 more
actor canvases. The step followed the map clock, in lap 5 of one run and lap 3
of another, and did not repeat. The sprite sheets were therefore left as they
are.

Process memory still drifts upward by roughly 15 MB a lap in both engines
after that point (Chrome renderer 871 to 988 MB over laps 5 to 10, WebKit 753
to 863 MB over laps 5 to 12). The test server used a self-signed certificate,
so neither browser kept an HTTP cache and each lap downloaded and decoded
everything again. That is harsher than real use. The drift is not explained by
anything the page retains and remains an open observation. WebKit memory was
summed by process name on a shared machine, so the lap 4 sample was discarded
as polluted by another job.

### Initial script and fonts: left alone

DM Serif Text costs one 24.5 KB file and sets the town name, the unlock
message and the guide headings, so it stays. The main application chunk is
296 KB (80 KB compressed). Only one 11.8 KB data literal could move out of it
without touching `src/lib/map-activities.ts`, which other work changes at the
same time.

### Hosting, security headers and crawler files

`scripts/hosting.mjs` now generates the Vercel routes and `out/_headers` from
one list. The build injects a Content-Security-Policy with hashes of its own
inline scripts and stops when the export passes 19,500 files or a file passes
24 MiB. The export holds 18,110 files and 185,489,702 bytes, and its largest
file is 357,132 bytes. Icons, the install manifest and the link-preview image
moved under `/_atlas/<version>/` and are immutable. `/icon.svg` used to
revalidate on every address change: ten short drags cost ten conditional
requests before and none now. A warm revisit sends one conditional request
for the document instead of two. The first visit adds one request for the
manifest.

A service worker was considered and left out. Versioned assets already stay in
the HTTP cache for a year, the 185 MB export cannot be precached, and a worker
that serves a stale document would work against the release check that offers
a reload after a deploy.

### Continuous integration

On `main` the browser suite needed 7.5 minutes for 258 tests on one runner,
and the job took 9 to 11.5 minutes. The suite now runs as two shards in
parallel, caches the Playwright browsers by version and retries a failed test
twice on CI only. Expect 5.5 to 6.5 minutes of waiting and 12 to 14 billed
minutes for both shards, plus about 1.2 minutes for the geometry job. These
are estimates from step timings. The first run on GitHub will confirm them.
The hiking test that needed a survey archive now reads recorded trails from
`scripts/map/fixtures/hiker-trails.json` and compares them with the survey
whenever the archive is present.
