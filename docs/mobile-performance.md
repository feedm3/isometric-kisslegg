# Mobile pinch performance

## What the camera was doing

A pinch out from Schlosspark exposed most of the crowd while the map still requested
the detail level from the start of the gesture. In the 0.14.0 iPhone WebKit run,
a held pinch from zoom 5.5 to 4.5 raised the number of guests painted at the
departing resolution from 4 to 41. Their 24-sample sheets were replaced again
when the fingers lifted. At the station, new coaches received the same large
canvas backings as the original close-up.

The renderer now retains the original actors' high-resolution artwork while
the camera moves. Newly visible groups in looping scenes and newly visible
models drawn by `streetSprite` or the regional road renderer use their
existing preview sheet during a zoom out. They keep
moving, with their ordinary masks, hit targets and camera anchors. When the
camera settles, the renderer selects the correct artwork for the new display
size. Returning to the original zoom during the gesture also enables detail.
A long held pinch can therefore show newly uncovered actors at preview quality
until release. The settled map uses the same detail policy as before.

## Results on 11 December 2026

Each pair shows 0.14.0 (`f2eb1229`) → 0.15.0 (`7d09d0d4`), using the
release identifiers from the exported headers. We used WebKit 27.2 with
the iPhone 13 profile and Chromium 159.0.8154.6 with the Pixel 7 profile
and 4× CPU throttling. Both builds used the same three camera moves.

| Profile and scene | Peak actor backing, MiB | Draw calls | Draw volume, MP | Map requests | Requested files, KiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| WebKit park | 12.1 → 2.5 | 550 → 459 | 16.3 → 4.6 | 43 → 28 | 897 → 347 |
| WebKit station | 24.2 → 13.1 | 46 → 42 | 3.5 → 0.6 | 43 → 40 | 785 → 764 |
| WebKit school | 5.4 → 4.8 | 199 → 191 | 6.5 → 5.6 | 69 → 66 | 643 → 630 |
| Chromium park | 12.0 → 4.0 | 624 → 467 | 18.4 → 6.4 | 47 → 32 | 870 → 408 |
| Chromium station | 24.3 → 13.2 | 81 → 73 | 3.9 → 1.0 | 55 → 50 | 961 → 937 |
| Chromium school | 5.3 → 4.0 | 211 → 201 | 6.6 → 5.8 | 76 → 74 | 809 → 789 |

The largest savings came from the park. WebKit requested 8 KiB of party,
schoolyard and vehicle detail during this pinch, down from 551 KiB. At the
station, canvas backing started at 12.7 MiB on both builds. It grew by
only 0.4 MiB on the new WebKit run, compared with 11.5 MiB previously.
Settled backing stayed the same in all six comparisons.

| Profile and scene | p95 gap, ms | Longest gap, ms | Gaps over 33.4 ms |
| --- | ---: | ---: | ---: |
| WebKit park | 21 → 18 | 31 → 37 | 0 → 1 |
| WebKit station | 28 → 26 | 33 → 33 | 0 → 0 |
| WebKit school | 36 → 23 | 51 → 34 | 5 → 1 |
| Chromium park | 50.0 → 16.7 | 99.9 → 33.4 | 6 → 0 |
| Chromium station | 33.3 → 16.8 | 83.3 → 100.0 | 2 → 1 |
| Chromium school | 16.8 → 16.8 | 33.4 → 33.3 | 0 → 0 |

The longest gap at the station increased by one display interval on throttled
Chromium. Every new station trial included a 100 ms gap despite the lower p95.
The WebKit park median maximum also increased by 6 ms, with individual maxima
of 29–102 ms before and 28–82 ms after. These short trials compare complete
exports with other changes. They cannot isolate the cause of the long gaps.

After adding main-road traffic to the pinch optimization, we repeated the
benchmark on export `fa5623d1`. On Wangener Straße the median peak canvas
backing was 0.2 MiB in both profiles. WebKit had a 19 ms p95 gap and a 22 ms
maximum. Throttled Chromium measured 16.7 ms and 16.8 ms respectively.
The 100 ms maximum gap at the station persisted in throttled Chromium.

## Reproduce

Run from the checkout with a fresh static export in `out/`. The benchmark uses
the shared Playwright installation, starts an isolated preview on a free port
and prints trial results and medians to stdout. It writes no captures.

```sh
pnpm review:run node scripts/benchmark/mobile-pinch.mjs webkit
pnpm review:run node scripts/benchmark/mobile-pinch.mjs chromium
pnpm review:run sh -c 'pnpm test:e2e pinch-detail.spec.ts traffic-pinch.spec.ts iphone-webkit.spec.ts --output="$ATLAS_REVIEW_DIR"'
```

In a checkout without the local `review:run` wrapper, run the two
stdout-only benchmarks directly.

```sh
node scripts/benchmark/mobile-pinch.mjs webkit
node scripts/benchmark/mobile-pinch.mjs chromium
```

The tests in [pinch-detail.spec.ts](../tests/browser/pinch-detail.spec.ts)
check for painted preview pixels while holding a gesture and for additional
detailed guests, coaches and cars after release. The park and road cases also check which
sheets were requested. The Wangener Straße scenario was added after the comparison
above. The traffic tests track individual cars across a pinch
and its final snap. The schoolyard test reverses a pinch and verifies the
original Retina artwork stays in place.

## Measurement method

The [benchmark](../scripts/benchmark/mobile-pinch.mjs) runs three fresh browser
contexts per scene and reports the median of each metric. Set `BENCH_REPEAT`
to change this. Each trial waits for the initial view to load, starts the
map clock at the same world phase, then sends 18 two-finger moves, holds for
300 ms and samples a further 600 ms after release. Network measurement continues
until idle. All assets come from a local server.

| Scene | Starting view | Final zoom |
| --- | --- | ---: |
| Schlosspark | `1941,1051,5.5` | 3.25 |
| Station | `1046,-89,6` | 2.75 |
| Schoolyard | `3147,879,6` | 2.75 |
| Wangener Straße | `8161,5272,6` | 2.75 |

- The frame gaps measure successive animation callbacks in milliseconds.
  The p95 is calculated separately for each run. Callbacks do not establish
  which frames the device compositor presented.
- Peak backing estimates four bytes per pixel across canvases attached to the
  traffic pane on each frame. It excludes decoded source images, detached
  canvases, terrain, other browser allocations and GPU overhead.
- Draw volume counts the full destination canvas area for each `drawImage`
  or `putImageData` call in that pane. Partial paints can make this an
  overestimate. It measures the scale of redraws in megapixels.
- Requests count Resource Timing entries for map assets after initial load.
  KiB totals sum the export file sizes for those paths, including any repeated
  cache hits. Headers, wire compression and other application resources are
  excluded.

These are desktop browser profiles on macOS. Physical iPhone frame presentation,
thermal throttling, battery cost and GPU memory remain unmeasured.
