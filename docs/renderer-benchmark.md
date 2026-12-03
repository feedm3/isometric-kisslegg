# Choosing a renderer for Kißlegg

Keep the fixed-camera scenery in pre-rendered 2× tiles and animate traffic with depth-tested sprites. In the original close-view fixture, 2× tiles cut measured roof and canopy edge error by 52% relative to the original 1× imagery. Live WebGL2 drew the cleanest edges. Its advantage would matter more for free rotation, adjustable pitch or lighting, where a single pre-rendered view cannot supply the additional views.

![The same Kißlegg roofs shown with 1× imagery, supersampled 2× imagery and live WebGL2, from left to right](renderer-edges.png)

The three crops are actual Chrome output at the same camera position. All use the same roof polygons and flat colours. Finer building features such as dormers need geometry or artwork in the source model, regardless of renderer.

## Browser comparison

The test uses 56,704 building and tree triangles from the Kißlegg survey scene. The raster modes draw a decoded WebP of the scene into a 2D canvas. The WebGL2 fixture uses the same fixed projection as the atlas, with projected positions and surface depth. It uploads an indexed mesh and draws it with a depth buffer and four-sample antialiasing. Each mode pans and zooms along the same five-second path at 960 × 640 CSS pixels and device pixel ratio 1. Each configuration runs three times with the mode order rotated. The benchmark reports median frame cadence and the median of the runs’ 95th-percentile frame intervals. The browser requests each new frame with `requestAnimationFrame`.

| Renderer | Edge error ↓ | Fixture payload | GPU fps | GPU fps, 4× CPU | Software fps | Software fps, 4× CPU | Software p95, 4× CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original 1× raster | 14.07 | 293 KiB | 60.0 | 60.0 | 60.0 | 60.0 | 16.7 ms |
| Supersampled 2× raster | 6.72 | 589 KiB | 60.0 | 60.0 | 60.0 | 59.6 | 16.8 ms |
| Live WebGL2 | 4.10 | 1,011 KiB | 60.0 | 60.0 | 40.5 | 36.1 | 33.4 ms |

Measurements from 1 December 2026 in Chrome 158.0.8127.37. [Individual trials](renderer-trials.csv)

Edge error is the average absolute RGB channel difference on 56,229 edge pixels in the closest view, relative to a lossless, offline 4× reference downsampled to the viewport. Lower is better. Payload is the compressed WebP or gzipped mesh for the entire 2048 × 1536 logical-pixel fixture. The production atlas requests visible tiles individually. The fixture isolates roof and canopy geometry. It excludes the app’s street artwork, labels, traffic, tile fetching and decoding during a pan.

The hardware run uses Chrome on an Apple M2 Pro. The fallback run forces ANGLE SwiftShader and disables accelerated 2D canvas. A separate Chrome DevTools setting slows the renderer process CPU by 4×. This measures sensitivity to software rendering on this Mac. Memory pressure, drivers and thermals on physical older PCs still need field measurements.

## Production atlas

At benchmark commit `77bfea6`, the static export had 8,002 addressable map tile URLs and about 90 MiB of map assets including traffic and thumbnails. Only the current view and nearby tiles are requested. The detailed imagery covers the town centre, the restaurant villages and smaller settlements. Open countryside uses a coarser native zoom.

In that build, a five-second Chrome run with 11 simulated cars and 4× CPU throttling recorded a 16.7 ms p95 frame interval and 111 position updates for the observed car. The main thread was busy for 267 ms of the sample. The browser suite separately checked passage through the junction, concealment behind a building and partial concealment by a tree.

With replacement tile responses delayed by 850 ms, a screenshot taken during a zoom out from Neues Schloss contained 97.8% map-background pixels in the old build and 0% in the updated build. The atlas now retains a painted overview beneath the detailed tiles while the camera changes.

## Street life at Schlossgarten Ochsen

The production export on 1 December 2026 simulates 45 cars and 15 walkers. The two PNG sheets and two pose files total 375,524 bytes on disk. At four bytes per decoded pixel the car sheet occupies 12.45 MiB and the pedestrian sheet 6.68 MiB. The previous car sheet occupied 14.00 MiB. Both sheets are loaded only when their routes enter a relevant view.

Playwright sampled five seconds at `#schlossgarten-ochsen` in installed Chrome with 4× CPU throttling after tiles and sprites had loaded. The count of movement updates is the number of display frames on which at least one nearby actor of that kind changed position. Display cadence and the sprite clock (24 updates per second) measure different things.

| View | Device pixel ratio | Display interval, p95 | Main-thread time | Car updates | Walker updates |
| --- | ---: | ---: | ---: | ---: | ---: |
| Desktop, 1440 × 900 | 1 | 16.8 ms | 532 ms | 120 | 110 |
| Pixel 7 emulation, 412 × 839 | 2.625 | 16.7 ms | 677 ms | 119 | 99 |

In a separate eight-second run on the same throttled phone profile, four touch drags moved the camera by up to 288 CSS pixels. The 95th-percentile display interval during the gestures was 16.7 ms across 482 frames.

A separate WebKit 27.2 check with an iPhone 14 viewport verified paused startup, manual resume and hiding the animation in the regional view. Both engines ran on the Mac. Battery use and thermal behaviour on a physical phone remain unmeasured.

## Opening town view with regional traffic

A five-second Chrome run at 1440 × 900 with 4× CPU throttling loaded 3 of the 136 road patches (29,258 bytes). The padded viewport initially contained 9 regional vehicles. Movement appeared in 120 sampled display frames. The 95th-percentile frame interval was 16.8 ms and the main thread spent 498 ms on tasks. The complete set of compressed route patches totals 1,034,749 bytes. The view also included the ordinary town cars, pedestrians and map artwork. [Opening-view profile](https://github.com/feedm3/isometric-kisslegg/blob/d8cc28c9/tests/browser/regional-traffic.spec.ts)

## Fifty people at the palace terrace concert

On 1 December 2026, Playwright opened `#parkfest` in the static export. It
verified that the palace roof was inside the viewport, all four performers
stood around the marked terrace and all 46 audience members stood on green
lawn pixels. Every guest canvas contained opaque artwork and fit inside the map
on all three profiles. The audience comprises 12 swaying guests, 12 stepping
from foot to foot, 15 clapping and seven cheering. Musicians and audience
carry 116,391 bytes of sprite, pose and stage artwork. The 792 × 1650 guest
sheet occupies 4.99 MiB as decoded RGBA. [Scene generator](../scripts/map/party.py)
· [Concert and camera checks](https://github.com/feedm3/isometric-kisslegg/blob/d8cc28c9/tests/browser/party.spec.ts)

| Browser profile | Viewport, DPR | CPU throttle | Guest height | Display median | Display p95 | Painted frames / 5 s | Main thread / 5 s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Desktop Chrome 158 | 1440 × 900, 1 | 1× | 26.0 px | 16.7 ms | 16.7 ms | 118 | 202 ms |
| Pixel 7 Chrome 158 | 412 × 839, 2.625 | 4× | 17.9 px | 16.7 ms | 16.8 ms | 120 | 356 ms |
| iPhone 13 WebKit 27.2 | 390 × 664, 3 | 1× | 15.5 px | 17.0 ms | 18.0 ms | 114 | — |

Each cell reports the median of three five-second trials after the map and
characters loaded. Guest height measures the opaque artwork in CSS pixels
for the median guest in the starting pose. Display intervals come from
successive `requestAnimationFrame` callbacks. A painted frame records at least
one guest sprite redrawn since the preceding display frame. This includes
clapping, playing and shifting weight in place. Chrome DevTools supplies main-thread task time and CPU throttling.
Both phone profiles ran on the Mac and use the actual responsive map.
Physical-device GPU, memory and thermal behaviour remain unmeasured.

At zoom 3.5 near the palace, the 42 loaded close-up tiles in the desktop
viewport corresponded to 42 MiB of decoded RGBA. The Pixel 7 loaded 15 MiB.
The original 1024 px parents occupied 168 and 60 MiB for those same tile
counts. The revised 512 px parents and four 512 px children per parent keep
two samples per CSS pixel at zooms 4 and 5. These figures describe tile pixel
storage. Browser caches, retained levels and GPU copies can add memory use.
[Tile coverage and sampling](rendering.md#close-zoom) · [Browser check](../tests/browser/cartography.spec.ts)

To reproduce those measurements, use the test suite at `d8cc28c9`. Run the two Chrome profiles with `PLAYWRIGHT_CHROME_CHANNEL=chrome pnpm exec playwright test tests/browser/party.spec.ts --grep fifty --repeat-each=3` after building the site. Each test attaches its native timing sample as JSON and writes a screenshot. For the WebKit check, run the desktop-labelled test under a Playwright project using the `iPhone 13` device preset and `browserName: "webkit"`. A separate guide interaction check verifies the pause and resume controls and the transition to the regional view.

## Reproduce

Install the repository’s JS and [map generator dependencies](rendering.md). The fixture uses the three pinned town survey archives. Chrome users can run the following from the repository root.

```sh
PYTHONPATH=scripts/map .venv/bin/python scripts/benchmark/scene.py
PLAYWRIGHT_CHROME_CHANNEL=chrome node scripts/benchmark/render.mjs
BENCH_SOFTWARE=1 PLAYWRIGHT_CHROME_CHANNEL=chrome node scripts/benchmark/render.mjs
.venv/bin/python scripts/benchmark/compare.py
```

The raw JSON timings, browser version, graphics backend and images are written to `.cache/renderer-benchmark/`. To exercise the production atlas, run `pnpm build` and `PLAYWRIGHT_CHROME_CHANNEL=chrome pnpm test:e2e`.

## Trains at Kißlegg station

Two five-second samples per configuration used the same static export at
`#bahnhof` on 1 December 2026. Chrome emulated a Pixel 7 with 4× CPU
throttling. The runs alternated in baseline, station, station, baseline order.
The baseline intercepted the station asset requests. Other map activities were
enabled in both configurations. Sampling began after network idle.

| Station assets | Display interval, p95 | Main-thread tasks per 5 s |
| --- | ---: | ---: |
| Baseline | 16.7–16.8 ms | 58–73 ms |
| Three trains and track detail | 16.7–16.8 ms | 232–256 ms |

The nine cars share the street-life clock. In a separate throttled desktop
sample the regional train changed position in 73 display frames over 3.02 s.
The initial platform-only export measured 436,139 bytes on disk, including its
334,691-byte quarter-metre pose and mask pack. The extended shuttle routes use
613,958 bytes including a 450,445-byte pack. Their 129 reusable carriage
headings and body variants share a 1920 × 1254 sprite sheet (9.2 MiB decoded RGBA).
The opening Herrenstraße view requests none of those assets. A separate Pixel 7
run at 4× CPU throttling selected the travelling ICE after 23.5 seconds. Over
five seconds it updated 121 times, with a 16.8 ms p95 frame interval and
199 ms of main-thread work. With station assets intercepted, the corresponding
sample measured 16.7 ms and 78 ms. These timings describe steady-state animation on the test Mac.
The [browser checks](https://github.com/feedm3/isometric-kisslegg/blob/d8cc28c9/tests/browser/station.spec.ts) also exercised pause,
platform registration, foreground masking, overlapping trains and failed-load recovery.


## Zoom 6 inspection detail

Three 64 × 64 native-pixel areas cover the Schlosspark concert lawn, palace
roof and Herrenstraße. For each area the original rasterizer projected the
terrain separately at each sample, drew the survey triangles at 32× and
Lanczos-filtered the result to 1024 × 1024. The comparison covers all pixels
whose 3 × 3 neighbourhood has a grayscale range greater than 9. Values are mean
absolute RGB channel differences against that reference. Lower is better.

| Zoom-5 cell (x, y) | Edge pixels | Enlarged previous WebP | Zoom-6 WebP |
| --- | ---: | ---: | ---: |
| 29, 15 | 10,199 | 9.15 | 6.40 |
| 30, 16 | 39,219 | 11.66 | 7.34 |
| 35, 19 | 52,058 | 10.54 | 6.69 |
| Combined | 101,476 | 10.83 | 6.91 |

The 36% reduction measures those three static scenery cells. The [Python
regression](../scripts/map/test_inspection_tiles.py) uses 192 evenly spaced
edge witnesses per cell. The [browser checks](../tests/browser/cartography.spec.ts)
measure the displayed sample density and how many compressed geometry bytes
a cold phone-sized rural view fetches.

Before the individual-tree data update, at `?view=-4905,4740,6` the 390 × 844 phone profile at device pixel ratio 3
painted 15 visible and overscan tiles at two samples per CSS pixel. It fetched
22,817 bytes of geometry in two requests, one local cell and the shared crown
models. The same browser suite held a cell response open, navigated to the
regional overview, and verified that the pending scene never requested crown
models. The entire clipped region uses 1,276 static geometry cells. Its files
and the shared model pack totalled 8,783,407 bytes on disk in that run.
The updated tree survey publishes 1,279 geometry cells and a shared
template pack totalling 12,667,788 bytes.

## Cold visits and repeat visits

The [HTTP cache browser tests at the time of measurement](https://github.com/feedm3/isometric-kisslegg/blob/d8cc28c9/tests/browser/cache.spec.ts) measured the static
export through the local preview. The phone test opened a fresh browser context
for each view at 390 × 844 and DPR 3, with motion paused. It counted the document,
JavaScript, fonts, map tiles, scene data and artwork after the network settles.
At zoom 6, the Schlosspark stage used 1.76 MB across 38 requests and the blue
train used 1.64 MB across 38 requests. Of those totals, 0.90 MB and 0.79 MB
were versioned map assets. The test allowed up to 3 MiB per cold visit.

On desktop, opening a second document in the same browser context transferred
zero bytes for the repeated map assets at home, Bahnhof and Parkfest. These
figures measure browser traffic against the local export. Production CDN hits,
compression and billing depend on the host.

At 484 seconds into the timetable, the ICE and Arverio share the western
approach. A two-second DPR 3 phone test at zooms 2.5 and 3 measured 13 train
image decodes at each zoom. Before visible coaches retained their own heading,
the same test measured 2,289 and 2,358 decodes respectively. The test samples
the coaches’ canvas pixels to verify that both services display artwork during
the overlap. [Two-train cache regression](../tests/browser/rural-model-cache.spec.ts)

## DGM025 at town inspection zoom

On 3 December 2026, cold Chromium runs against local static exports compared
atlas 0.7.3 with 0.7.4. Each view opened in a fresh context. The desktop
viewport was 1440 × 900 at DPR 1 and the emulated phone was 390 × 844 at
DPR 3. The 30 visits per export covered the opening, palace and rural views
and six terrain sites. Request counts matched in every paired view.

| Phone view | 0.7.3 encoded body bytes | 0.7.4 encoded body bytes |
| --- | ---: | ---: |
| Opening town view | 1,968,649 | 1,968,657 |
| Palace at zoom 6 | 1,529,651 | 1,528,559 |
| Rural detail at zoom 6 | 1,007,510 | 1,007,518 |
| Western stream bank at zoom 6 | 1,179,121 | 1,182,743 |
| Paul-Moser-Straße at zoom 6 | 1,177,995 | 1,175,403 |

The bake used the same WebP quality setting with the encoder's most
thorough compression method. The town inspection group went from
34,515,570 to 33,266,658 bytes as coverage grew from 2,191 to 2,197 cells.
The whole export went from 225,981,092 to 224,732,188 bytes. All other map
asset fingerprints matched the baseline. The six phone tiles at the stream
bank transferred 75,992 bytes, within the 78,000-byte regression limit.

In an additional three alternating trials per export, the phone profile
repeated zooms 5 and 6 at the stream bank. Chromium used 4× CPU throttling,
a 64 MB GPU memory limit, 100 ms network latency and a 375,000 B/s download
limit. The 95th-percentile frame interval was 16.7–16.8 ms in both exports.
The median from the first zoom action to decoding the selected cold tile
was 350 ms in 0.7.3 and 397 ms in 0.7.4.

[Town close-up browser budget](../tests/browser/cartography.spec.ts)
· [Measured terrain profiles](geodata-research.md#dgm025-in-the-atlas)
