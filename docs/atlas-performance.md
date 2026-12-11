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
