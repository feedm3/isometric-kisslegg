# Neighbourhood performance

The benchmark compares the same locations on the pre-feature 0.7.6 export and the neighbourhood export. It keeps existing road traffic, terrain, other activities, the guide and the map camera enabled. Residents in the measurements are visible **scene canvases**. A garden party can paint several people and props in one canvas.

## Contextual households in 0.10.0

The dense Kißlegg camera at (1190, 354), zoom 4, was measured on the production export `25fdf490` after the placement and spacing changes. Three cold Pixel 7 emulation runs with 4× CPU slowdown and four touch drags measured display p95 of 16.7, 16.8 and 16.7 ms. Median main-thread work was 453 ms in the six-second sample. Each opening transferred 1,687,309 bytes cold and 600 estimated header bytes on repeat. These are emulated desktop Chrome measurements. The spatial queries, assignment of activities and comparison of repeat distances happen when generating the atlas.

## Atlas-wide households and wildlife in 0.9.0

The complete atlas has residents at **1,223 of 1,747 eligible houses (70.0%)**, including the original neighbourhood. It adds 80 wildlife encounters. The export stores **30,005 bytes** of placement data in 512 occupied cells and **134,980 bytes** of shared artwork in 33 files. Since the cells were bundled, a visitor downloads the placement rows once (39,018 bytes, 13,727 with Brotli) and artwork for the styles seen there. The complete base sprite sheet is 23,656 bytes.

The table compares the same cameras on production exports 0.8.0 (`ec6fc299`) and 0.9.0 (`cd940868`). Each Chrome row uses three cold Pixel 7 emulation runs with 4× CPU throttling. “Actors” counts visible canvases from the new layer. Main-thread work is the median across six-second samples. The town and village runs include four native touch drags. Their start points are occupied residential blocks at native (1190, 354) and (7693, 3134), both at zoom 4.

| Phone view | Visible new actors | Cold transfer, 0.8.0 → 0.9.0 | Cold requests | Display p95 | Main-thread time / 6 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal atlas opening | 4 | 1,772,959 → 1,847,414 B | 60 → 67 | 16.8 → 16.7 ms | 979 → 1,234 ms |
| Dense Kißlegg block | 13 | 1,560,996 → 1,671,210 B | 38 → 54 | 16.7 → 16.7 ms | 606 → 629 ms |
| Zaisenhofen village block | 3 | 1,132,745 → 1,205,281 B | 34 → 42 | 16.8 → 16.7 ms | 507 → 604 ms |

At 1,000 all-cold visits, the incremental local transfer for these three entry points would be **74.5 MB**, **110.2 MB** and **72.5 MB**, respectively. All three repeat visits transferred 600 estimated header bytes. At the end of the village drags, total DOM canvas backing was **22.64 MB**, versus **22.57 MB** before the new layer. The existing village view accounted for over 99% of this memory proxy. The dense town view went from **1.57 MB to 1.84 MB**.

With **6× CPU slowdown, a 64 MB GPU budget flag and a 375 kB/s network**, one cold dense-town trial transferred 1,710,034 B including the two early touch drags. Its last cold resource arrived at **5.40 s**. Cold display p95 was **16.8 ms**, p99 **83.3 ms**, and the longest interval **116.6 ms**. Four intervals exceeded 50 ms. The matched 0.8.0 trial also had four such intervals, with a 166.7 ms maximum and last response at 5.47 s. These single-run extremes vary. One additional village trial on iPhone 13 WebKit emulation measured **17 ms p95 on both versions**. Device inventory still showed an unavailable paired iPhone and no connected Android handset. These results establish neither physical older-phone frame rates nor battery use.

Seven browser tests visit surveyed anchors in Kißlegg, Zaisenhofen, Schönenberg, Rempertshofen and Schattenhof. They check painted people and changing poses, a garden and a pair of lake birds opened by tapping and reloading their share links, camera-history traversal, failed-cell recovery while paused, low-detail artwork during a high-detail outage, and canvas and cell limits in a wide view. The complete regional overview requested no assets from the new layer.

To repeat, use the commands in [Reproducing the measurements](#reproducing-the-measurements) with `opening`, `town` and `village` on both exports. For the constrained run use `BENCH_LOW_END=1 BENCH_REPEAT=1` with `town`. For the iPhone run use `BENCH_REPEAT=1` with `village webkit`.

## District cost

| Build | Cold transfer | Cold requests | Transfer after four drags | Display p95 | Main-thread time / 6 s | Canvas backing after drags |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.7.6 baseline | 1,614,866 B | 38 | 1,833,924 B | 16.8 ms | 168 ms | 1,520,368 B |
| A · initial scenes and trips | 2,200,686 B | 93 | 2,545,118 B | 16.8 ms | 733 ms | 4,509,832 B |
| B · fixed and cropped gardens | 1,933,632 B | 83 | 2,209,250 B | 16.7 ms | 704 ms | 1,767,104 B |
| C · car proximity and revised trip art | 1,921,681 B | 80 | 2,218,874 B | 16.7 ms | 674 ms | 1,768,904 B |
| Verified export · final art and repaint | **1,921,930 B** | **80** | **2,219,232 B** | **16.7 ms** | **498 ms** | **1,768,904 B** |

The verified export (`d87ef8ee`) loaded the same 13 household canvases and three cars in all three district trials. The four gestures moved into additional artwork. The 95th-percentile display interval held near 60 Hz. Main-thread work rose from **2.8% to 8.3%** of the sample, with 475–540 ms of work per six seconds on the final export. Its longest interval was 16.8 ms in each run. Each build produced the same cold byte and request counts across its three runs.

The penultimate export (`407725e5`) changed the four car texture groups and small client details. One repeat measured 1,921,768 cold bytes, 80 requests, 16.8 ms p95 and 505 ms of main-thread work in six seconds. The final export adds immediate repaint for freshly loaded active scenes. Its cold transfer is 249 bytes above C, with the same request count and canvas backing.

The review-fix export (`ec6fc299`) passed all 72 browser tests. In three standard district runs it transferred **1,922,205 B cold** (80 requests, 275 B above `d87ef8ee`), **2,219,507 B** after the four drags and **600 B warm**. Median display p95 was **16.7 ms** and main-thread work was **473 ms / 6 s**. One party run with ten extra scenes transferred 1,376,084 B cold and measured 16.7 ms p95. One constrained district run with early touch drags transferred 2,141,194 B by the last cold response at 6.48 s. Cold p95 was 16.8 ms, p99 66.7 ms and the longest interval 116.7 ms, with four intervals over 50 ms. The full-circuit follow below was measured on `d87ef8ee`. The improved generator reproduced all 71 drive output hashes, and the intervening runtime changes addressed loading and error handling.

**At 1,000 all-cold district openings**, this local response mix would transfer about **1.92 GB**, versus **1.61 GB** on 0.7.6. The estimated increment is **307 MB**. The first implementation would have transferred about 2.20 GB. The final Chrome visits repeated after the gestures transferred 600 estimated response-header bytes, with zero map asset bytes. These figures assume the same camera and profile and use decimal units. Real CDN charges depend on the host's caching, compression and visitor mix.

## Other mobile views

| Standard Chrome workload | Cold transfer | Display p95 | Main-thread time / 6 s |
| --- | ---: | ---: | ---: |
| Normal opening, baseline | 1,744,038 B | 16.7 ms | 644 ms |
| Normal opening, C | 1,772,456 B | 16.8 ms | 639 ms |
| Party garden, baseline | 1,237,641 B | 16.8 ms | 40 ms |
| Party garden, C | 1,375,472 B | 16.7 ms | 230 ms |
| Following the long tour, A | 1,689,270 B | 16.7 ms | 681 ms |
| Following the long tour, C | 1,594,924 B | 16.8 ms | 447 ms |
| Party garden plus ten synthetic scene canvases, C | 1,386,728 B | 16.7 ms | 332 ms |

The opening viewport fetched no neighbourhood or resident-drive artwork. The 28,418-byte increase includes application code and data. C's party test included a passing car, whereas A's starting phase left the nearby road empty. The synthetic extra scenes all appeared on screen alongside the actual party, adding about **102 ms of main-thread work per six seconds**. This measures a specific additional rendering load. Distinct downloaded models, more complicated gestures, collision logic and thermal effects can change the result.

In six garden–airfield round trips within one document, the garden view returned to **11 attached canvases** each time. Their combined backing stayed between 1.58 and 1.62 MB. Cumulative transfer rose by 600 estimated bytes per return after the first visit to both areas.

On WebKit 27.2 with iPhone 13 dimensions, the party's warm p95 rose from **17 ms to 18 ms** across three runs. The exported site's WebKit interaction tests also exercise the drawn close-up, the motion toggle, tap-on-art discovery, tapping a car to follow it and ending the follow after zooming.

## Six-minute follow

On the verified export (`d87ef8ee`), Chrome followed the long tour at normal map speed for a complete **360-second circuit**. The car was present at all **361 once-per-second checks**, including 40 at home. Its canvas stayed within 0.89 CSS pixels of the camera centre and returned within 0.05 native map pixels of its starting position. The reported status changed from “Unterwegs” to “Wieder daheim” and back as the next circuit began.

Across **21,600 display intervals**, p95 was **16.7 ms**, p99 **16.8 ms** and the longest interval **33.4 ms**. Main-thread work totalled **19.23 seconds** (5.34% of elapsed time). Opening the trip transferred **1,595,157 B**. Loading streets and artwork around the complete circuit brought cumulative transfer to **3,089,421 B**. A warm return to the start transferred 600 estimated response-header bytes. This is one sustained run on the standard 4× CPU profile.

## Constrained cold start

This additional Chromium profile applies **6× CPU slowdown**, the `--force-gpu-mem-available-mb=64` launch flag, 100 ms network latency and a 375,000 B/s download limit. The frames below cover document initialization through the initial quiet network window. For district visits, the test performs two native touch drags as soon as the map is interactive, then runs the regular four-drag sample after the cold window. Other activities remain active. The synthetic stress copies are installed when the party assets have loaded.

| Workload | Trials | Last cold response | Cold display p95 | Cold display p99 | Longest cold interval | Cold intervals >50 ms per run | Settled p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| District, baseline | 2 | 5.41–5.44 s | 16.8 ms | 66.7 ms | 100–117 ms | 4–5 | 16.7 ms |
| District, C | 2 | 6.43–6.52 s | 16.7–16.8 ms | 66.7 ms | 117 ms | 4 | 16.7 ms |
| Long-tour follow, C | 1 | 5.27 s | 16.8 ms | 83.4 ms | 133 ms | 4 | 16.7 ms |
| Party with extra scenes after load, C | 1 | 4.31 s | 16.8 ms | 66.8 ms | 117 ms | 4 | 16.8 ms |

Cold frames can therefore stall for a visibly perceptible tenth of a second even while the 95th percentile looks smooth. The district's six-second settled gesture sample used **983–1,450 ms** of main-thread time on this constrained profile, versus **195–209 ms** on the baseline. Its longest settled interval was 16.8 ms in both candidate runs. The last response time includes detail artwork and comes later than the first painted map. Future scenes should be tested for cold bytes and long frames as well as steady display cadence.

## What changed between measurements

Stage A (`f241b1f7`) introduced the residents and cars with individual pose requests and square canvas backings. Stage B (`7dcb0d68`) draws stationary households from fixed ground anchors, trims their transparent canvas margins and uses a smaller encoded mid-zoom tier. At the district camera, the cold neighbourhood asset group fell from **400,126 bytes in 33 requests** to **131,410 bytes in 23 requests**. The atlas-wide DOM canvas backing estimate fell from **4.51 MB to 1.76 MB** at that location. In paused phone screenshots, all painted resident silhouettes compared across the three camera levels retained their locations within 0.25 CSS pixels.

The measured release candidate (`42817305`) also checks the current locations of cars and walkers before fetching their scene assets, smooths asset refreshes and adjusts car origins and phases for visibility. The four car groups and neighbourhood art together occupied **702,026 bytes** across 130 static files, compared with 1,193,121 bytes across 139 files in Stage A. The complete candidate export was 221,873,704 bytes. Most of it is map artwork visitors fetch by location.

## Method

The reference export was captured before the neighbourhood changes, with release ID `d93c444e-124c-4723-816a-01eea86e696c`. Both versions run through the repository's static preview, including its immutable asset cache headers. The results describe local development-machine observations. They can be used to compare builds and estimate transfer for these paths.

- Chrome 158.0.8127.108 uses the Pixel 7 device profile, touch input, DPR 2.625, an isolated browser context per cold visit and 4× main-thread CPU throttling. WebKit uses the iPhone 13 profile with DPR 3. Both run on macOS 27.2.1. Xcode's device list showed an unavailable paired iPhone. The USB inventory showed no Android phone and ADB was unavailable. These runs cannot establish battery life, thermal throttling or a floor across physical older phones.
- The district trial opens native map point (970, 895) at zoom 3.5. After the initial assets settle, Chromium dispatches four native one-finger drags in opposing directions while collecting six seconds of display callbacks. The party trial uses (717, 981) at zoom 5. The opening test visits the normal atlas URL. The standard profiles use three fresh contexts and report the median of the runs. The six-return retention check uses one context.
- The follow trial opens the long tour by its published hash and uses the ordinary follow control and moving camera. The stress trial runs the real party location with ten extra on-screen canvases, each reusing decoded resident artwork at its original size and updating at 24 Hz. It exercises extra canvas redraws and composition. Additional unique outfits, scenery sheets, routes and movement logic would have their own cost.
- Display p95 is the 95th percentile of intervals between consecutive `requestAnimationFrame` callbacks. Chromium provides the accumulated main-thread task time over the sample. Canvas backing storage is the sum of DOM canvas width × height × four bytes, including hidden canvases. Decoded source images, scratch canvases, GPU copies, browser tile caches and other memory are outside that proxy.
- Chrome transfer sizes include its estimate of response headers. A warm visit opens a fresh document for the same URL in the same context. Local preview responses use no HTTP content encoding. Production edge compression, CDN hits and billing depend on the host. WebKit transfer reporting in this setup repeats body sizes across cold and warm pages, so the transfer comparisons use Chromium.

## Reproducing the measurements

Use `pnpm review:run` for one-off comparisons. Its temporary directory holds the baseline export, JSON reports and representative screenshots until the command exits. Copy any results you need to keep before leaving the shell. Run from the checkout root on an idle machine. Each report records browser version, release ID, cold and warm bytes per asset group, frame interval percentiles and visible canvases.

```sh
pnpm review:run sh
mkdir -p "$ATLAS_REVIEW_DIR/baseline"
cp -R out "$ATLAS_REVIEW_DIR/baseline/out"
# Build the candidate in the checkout, then measure both versions.
node scripts/benchmark/neighbourhood.mjs "$ATLAS_REVIEW_DIR/baseline/out" baseline district
node scripts/benchmark/neighbourhood.mjs out feature district
node scripts/benchmark/neighbourhood.mjs out feature opening
node scripts/benchmark/neighbourhood.mjs out feature party
node scripts/benchmark/neighbourhood.mjs out feature follow
BENCH_REPEAT=1 BENCH_SAMPLE_MS=360000 node scripts/benchmark/neighbourhood.mjs out feature-soak follow
node scripts/benchmark/neighbourhood.mjs out feature stress
BENCH_REPEAT=1 node scripts/benchmark/neighbourhood.mjs out feature revisit
BENCH_LOW_END=1 BENCH_REPEAT=2 node scripts/benchmark/neighbourhood.mjs out feature-low district
BENCH_LOW_END=1 BENCH_REPEAT=1 node scripts/benchmark/neighbourhood.mjs out feature-low follow
BENCH_LOW_END=1 BENCH_REPEAT=1 node scripts/benchmark/neighbourhood.mjs out feature-low stress
node scripts/benchmark/neighbourhood.mjs out feature party webkit
# Copy the reports you need to keep, then exit the review shell.
exit
```

Install Playwright's matching WebKit build or point `PLAYWRIGHT_BROWSERS_PATH` at an existing installation. Chrome uses the installed stable channel by default. Change the sample duration or repeat count with `BENCH_SAMPLE_MS` and `BENCH_REPEAT`. The synthetic scenario also accepts `BENCH_EXTRA`. The revisit scenario alternates the airfield and garden six times in one document and records the resident-area canvas count, backing size and cumulative transfer on each return.

## How games keep a city moving

Epic's City Sample streams city blocks as the player travels. Its Mass framework chooses visual detail by distance and visibility, and can update distant agents less often. Factorio lets idle entities sleep and checks each belt item's movement against its immediate neighbour. These techniques reduce both drawing and decision-making work. [Epic City Sample](https://dev.epicgames.com/documentation/unreal-engine/city-sample-project-unreal-engine-demonstration) · [Epic Mass Gameplay](https://dev.epicgames.com/documentation/en-us/unreal-engine/overview-of-mass-gameplay-in-unreal-engine) · [Factorio developer notes](https://www.factorio.com/blog/post/fff-148)

In Kißlegg, leaving a street and returning later requires one clock lookup for a driver's current trip phase. The four resident drives follow authored routes. Their artwork loads near the camera, and scenes select sprite detail by zoom. Skipped frames need no replay. [Resident drives](../src/lib/resident-drives.ts) · [Scene renderer](../src/lib/looping-scene.ts)

A driver who can choose a detour or yield at a junction also needs a record of those decisions. Future simulations could schedule arrivals offscreen and resolve nearby conflicts when they occur. The practical limit depends on simultaneous decisions, visible artwork and the phone's frame time and memory. The benchmarks above establish costs for the tested views. A population ceiling for older phones remains unmeasured.
