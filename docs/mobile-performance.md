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

## Station frame gaps in 0.15.1

The station investigation in 0.15.1 measured three parts of the same gesture
separately. The moving phase covers the two-finger steps, the hold keeps both
fingers still, and the release includes the final zoom snap. Each trial starts
at the same station view just north of the town overview.

On 0.15.0 the median longest gap after release was 116.6 ms on throttled
Chromium. Hiding place pins left a 100 ms gap in every trial. A Chromium trace
linked 52.2 ms of synchronous image decoding to the 1280 × 960 town overview.
Replacing only that image with a one-pixel image in a diagnostic run reduced
the release gap to 50–67 ms. The pin and image substitutions were one-off
diagnostic runs. The version benchmarks used the original artwork and pins.
In a separate WebKit diagnostic, the first canvas draw of the town image took
13–14 ms in two release frames. Timing canvas calls did not explain the
longest WebKit gap during finger movement.

The touch fallback now draws the regional painting while the town image
decodes. If the town first comes into view after the map opens and the browser
supports a same-origin cache-only read, the canvas uses a bitmap decoded from
the cached town file. This avoids decoding the same image again on a canvas
draw. The bitmap adds up to 4.69 MiB of decoded pixels and is released when
the map closes. Starting inside town avoids that extra allocation. WebKit in
this run used the already loaded image after an asynchronous decode.

At the station, a new track strip has four samples per native map
pixel. It uses the same crop and foreground mask as the close-up artwork.
A held outward pinch keeps the close strips already on screen and uses
smaller strips for the newly visible track. When changing between the base
and close layouts, existing tracks stay on screen until the replacement
set is decoded. Newly uncovered edges can still need time to load.

To check the visible swap between intermediate and close artwork, an iPhone
WebKit diagnostic held the HTTP response for station strip 1024. Three
screenshots in each direction retained the previous rail pixels throughout
the delay (14,155 pixels on the outward change, 13,491 on the inward change).
After the timed trials, a regression test also reproduced unnecessary strip
requests when fingers hovered at a density of 2.04. A view with existing
tracks now keeps its current layout between densities 1.875 and 2.125.
The benchmark station gesture stays above that band (it ends at 2.52 on
the iPhone 13 profile).

At the final iPhone 13 view (zoom 2.75, device pixel ratio 3), ten detailed
track strips occupied an estimated 42.36 MiB of decoded RGBA pixels.
The ten intermediate strips occupy 2.65 MiB. During the held pinch, the
estimate goes from 38.50 to 14.31 MiB. These estimates use the image
dimensions in the viewport and renderer margin. Browser and GPU allocations
may differ.

The intermediate artwork adds 249,400 bytes across the 47 strips. At the final
station view the ten requested strips total 46.86 KiB, down from 109.80 KiB.
Against the close artwork at the final iPhone sampling density, the mean
absolute channel difference on painted pixels was 2.63 out of 255. The 95th
percentile was 8.

A separate WebKit trace caught a 23 ms canvas read from the regional vehicle
sheet. Loading the next road patch at the station used to read the sprite
pixels for 39 new headings just to find the boundaries of its clipping masks.
The map generator now stores the 96 mask lengths in the road manifest. A
clipped car still reads its heading when the renderer actually needs to draw
it. In a separate WebKit run at the station, the renderer made 40 vehicle
sheet reads at startup and another 39 during the hold. Repeating the same
run after adding the mask lengths measured zero in both phases.

### Measurements at the station

The table gives the median of each run's p95 or longest frame gap, in
milliseconds. The comparison used three untraced runs of 0.15.0
(`e907f2d6`) and five of 0.15.1 (`a434a427`) on the same desktop Mac.

| Mobile profile | p95 | Longest during movement | Longest during hold | Longest after release | Longest overall |
| --- | ---: | ---: | ---: | ---: | ---: |
| iPhone 13 WebKit | 29 → 26 | 52 → 30 | 29 → 27 | 32 → 30 | 52 → 31 |
| Pixel 7 Chromium, 4× CPU throttle | 16.8 → 16.8 | 33.4 → 33.4 | ≈17 → 16.8 | 116.6 → 66.7 | 116.6 → 66.7 |

WebKit's longest gap occurred during movement in two of the five final
runs and after release in three. One movement still took 72 ms, compared
with a 69 ms worst sample on 0.15.0. The release time stayed about the same.
On Chromium every final run had its longest gap after release (50–66.7 ms).
The median count of gaps over 33.4 ms stayed at two. In an intermediate
build (`9d58aa1b`), waiting for the HTML image to decode before painting
was already in place. Its five release maxima ranged from 66.6 to 66.8 ms,
with the same 66.7 ms median as the final build. Its canvas draw could still
trigger a 51 ms main-thread decode. The separate benefit observed with the
cached bitmap in Chromium was moving this work off the main thread. The final
trace showed an 11.7 ms worker decode for the overview. Five smaller image decodes still
occupied 20.1 ms on the main thread in the worst release interval. Their
source URLs were unavailable in that trace.

The park and school controls start inside town. In a separate paired Chromium
experiment, using the bitmap from startup added one to two callbacks over
25 ms per pinch at the median. Both paths measured a 16.8 ms p95. Keeping
the normal image for a map that opens inside town also saves the extra bitmap.

| Control scene | WebKit p95 / longest gap, ms | Throttled Chromium p95 / longest gap, ms |
| --- | ---: | ---: |
| Schlosspark | 22 / 31 → 19 / 35 | 16.8 / 33.3 → 16.8 / 33.3 |
| Schoolyard | 30 / 57 → 31 / 44 | 16.8 / 33.4 → 16.8 / 33.4 |
| Wangener Straße | 18 / 21 → 18 / 21 | 16.7 / 16.8 → 16.7 / 16.8 |

## Running the benchmark

Run from the checkout with a fresh static export in `out/`. The benchmark uses
the shared Playwright installation, starts an isolated preview on a free port
and prints trial results and medians to stdout. Append a scene name such as
`station` to run a single view. For a Chromium timeline, set `BENCH_TRACE=1`
under the review wrapper and inspect the trace inside its foreground job.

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

These are the original measurement positions. With the revised traffic
schedule, the road trial starts at `8190,5290,6` to keep a moving vehicle
on Wangener Straße in the initial viewport at phase zero.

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
  excluded. The separate `networkRequests` and `transferKiB` fields count
  entries with a positive browser-reported transfer size and sum those bytes,
  including response headers. Traced Chromium runs include profiling overhead.
  Their output carries `traced: true` once per scene.

These are desktop browser profiles on macOS. Physical iPhone frame presentation,
thermal throttling, battery cost and GPU memory remain unmeasured.

## Reusing vehicle artwork in 0.38.1

We compared the same local export (`662e8df1`) with the vehicle copy disabled
and enabled. Both groups used Playwright script interception. The control
forced `sameHeading` in [model-art.ts](../src/lib/model-art.ts) to false.
Each pair of medians comes from six fresh contexts in the order off, on,
on, off, off, on. Profiles were Chromium 159 (Pixel 7, 4× CPU slowdown)
and WebKit 27.2 (iPhone 13) on a shared Mac.

| Station pinch at phase zero | Gaps over 33.4 ms | p95 gap, ms | Longest gap, ms |
| --- | ---: | ---: | ---: |
| Chromium | 31 → 16 | 83.3 → 66.7 | 83.3 → 83.3 |
| WebKit | 13 → 8 | 65 → 45 | 105 → 82 |

Only the incoming bodo coach regularly changed masks in this view. The ICE
and Arverio were stopped. WebKit varied from 5 to 13 long gaps without reuse
and 4 to 9 with it. These samples do not predict frame rates on a phone.
The benchmark counts attached canvases. The extra detached copy costs
four bytes per pixel, about 4.7 MiB for that detailed coach. It is released
when the heading changes or the coach leaves the close view.

For the road checks we advanced the clock by 50 ms on each of 50 animation
frames after network idle. Chromium's main-thread task time includes all
page work and the counters for shadow fills and foreground cuts.

| Camera and start time | Shadow fills | Mask cuts | Task time, ms |
| --- | ---: | ---: | ---: |
| Car, `1950,1156,6`, 370.7 s | 216 → 16 | 27 → 27 | 219 → 160 |
| Truck, `-7280,2305,6`, 310.7 s | 312 → 16 | 39 → 39 | 511 → 370 |

Both roads already ran at display rate. These straight, partly hidden
sections favour reuse. A turn, a different model column or an uninterrupted
view of the vehicle gives no such saving. Walkers, cyclists and ducks have
no separately painted vehicle shadow and skip this cache.

Across both engines we compared canvas pixel hashes, dimensions and positions
with 0.38.0 at 14 station times at zooms 3.5 and 6, including 719.99 and
0.01 seconds, and nine times each for a car, truck, pizza delivery and
concrete mixer at zoom 6. All 128 comparisons matched within each engine.

## Cropped actors and scenery in 0.43.0

The moving actors on plain sprite sheets keep the transparent margins in
CSS padding. Their canvas now holds only the rectangle from the sheet
manifest. Hit testing removes the padding before reading the pixels. Train
coaches also drop the unused rows below the shadow, leaving at least one
native pixel of clearance. The ground projection and the CSS size of the
full cell stay fixed. In a separate check, 41 coach states at 16 clock
instants retained their painted positions, margins and sample counts.

We compared local exports of 0.42.11 (`50adc04f`) and 0.43.0 using the
gesture above. Values are medians. Seven alternating trials per build on
WebKit 27.2 used the iPhone 13 profile. Five trials per build on Chromium
161.0.8219.4 used the Pixel 7 profile at 4× CPU throttling. The Chromium
measurements preceded the regional triangle range optimization.

| Browser and view | Peak traffic canvases, MiB | Draw area, MP | Frame gap p95, ms | Longest gap, ms |
| --- | ---: | ---: | ---: | ---: |
| WebKit park | 1.8 → 1.2 | 3.1 → 2.1 | 22 → 23 | 34 → 39 |
| WebKit station | 21.8 → 18.2 | 18.9 → 15.9 | 33 → 34 | 51 → 47 |
| WebKit school | 3.9 → 1.9 | 3.3 → 1.2 | 33 → 32 | 50 → 53 |
| Chromium park | 4.0 → 2.5 | 6.7 → 4.7 | 16.8 → 16.8 | 33.4 → 33.4 |
| Chromium station | 21.8 → 18.2 | 21.0 → 17.2 | 49.9 → 33.4 | 66.7 → 50.0 |
| Chromium school | 3.2 → 1.3 | 3.7 → 1.1 | 16.8 → 16.8 | 33.4 → 33.4 |

These are browser profiles on one machine. Timing varied between runs.
In particular, a separate non-interleaved WebKit run had longer gaps at
the station and school. Removing the tile edge treatment during gestures
did not consistently improve the paired results. The canvas figures
exclude texture caches and browser-managed GPU pools. One Chromium cold
start comparison showed a larger pool even though active tile storage
stayed similar. The backing reductions do not establish total RAM use.

At regional zooms 4–6 we compared 1,163 rendered tiles per browser before
and after indexing the mesh. The RGBA comparisons matched across all
304,873,472 sampled pixels in each browser. During two zoom 6 flight
segments (110–130 and 396–416 seconds), 503 tiles needed 382 mesh copies
instead of 503. Submitted vertices fell from 7,651,302 to 1,688,127.
The first shader setup still took about 156 ms on a cold run.

## First tree after an open field

A shared view of grass can paint without submitting any 3D geometry. In
0.45.5 the first tree entering that view exposed the cost of the first
WebGL draw and the first copy from its antialiased buffer during a swipe.
At `?view=-3072,7680,5.6` a Chromium trace attributed 218 ms to waiting for
the first GPU read. Subsequent copies in the same gesture took about 7 ms.

Version 0.45.6 gives visible buildings and trees the first draw. If the
first frame contains only ground, a one-pixel draw and a GPU-to-GPU copy
prepare the driver. This also covers a starting pack with no vertices at
all, for example `?view=995,9469,6`. The [browser test](../tests/browser/regional-pinch.spec.ts)
checks for a successful preparation and no transfer to a displayed canvas
until the first tree arrives. The timings below are a separate measurement.

We compared local exports in fresh Chromium phone contexts at 390 × 785
CSS pixels, DPR 2, 4× CPU throttling and a 64 MB GPU budget. Each of three
rounds alternated build order and used two opposing touch drags per view,
218 pixels horizontally and 88 vertically. The two meadows, a bus stop,
the fields at Straßburg and an industrial yard gave 30 swipes per build.

| Measurement | 0.45.5 | 0.45.6 |
| --- | ---: | ---: |
| Frame gaps longer than 50 ms during the replay | 6 | 0 |
| Longest frame gap during the replay | 233.3 ms | 33.4 ms |
| Longest main-thread task over 50 ms during the replay | 229 ms | none |
| Median time to last initial regional tile, all starts | 420 ms | 419 ms |
| Median time to last initial regional tile at the bus stop | 601 ms | 596 ms |

Cold map bytes matched at each starting view. Panning can load different
edge tiles as frame timing changes. Across the five views and a forest,
572 visible tile comparisons matched all 149,946,368 sampled pixels on
Chromium and WebKit. The test measures browser callbacks on macOS. Device
drivers, heat and battery consumption can differ on a phone.

### Moving the map as a shared view opens

On a cold view with trees or houses, the first WebGL-to-2D copy could hold
the main thread for over 200 ms. Version 0.45.8 starts the one-pixel draw
while the survey loads. [The regional painter](rendering.md) uses a WebGL 2
fence to let input and terrain painting proceed while the GPU works. No
fence is required on WebGL 1. The [browser checks](../tests/browser/regional-pinch.spec.ts)
also exercise a shader link failure, a stalled fence and context eviction.

We alternated the local exports on the Chromium profile above for three
rounds at seven positions. The `view` values were `6995,2954,6`,
`-3930,3030,4`, `995,9469,6`, `4500,-440,4.25`, `2418,4183,6`,
`1125,9435,6` and `-3072,7680,5.6`. The table gives medians across the
21 starts per build. For the input rows we made two more visits to each
location except the town edge at `4500,-440,4.25`. An external driver
sent a touch 125 ms after the first regional pack request and followed
it with 16 moves. Timing starts at dispatch and includes event delivery.

| Measurement | 0.45.7 | 0.45.8 |
| --- | ---: | ---: |
| First regional detail canvas attached | 631 ms | 538 ms |
| Last initial regional detail canvas attached | 632 ms | 612 ms |
| Longest frame gap during opening | 383 ms | 67 ms |
| Longest main-thread task during opening | 296 ms | 74 ms |
| Touch to first map translation | 437 ms | 100.5 ms |
| Touch to next frame callback after translation | 437.5 ms | 100.5 ms |

Both builds peaked at 34 regional tile buffers during these early drags.
No detached tile retained a nonzero backing store at the last sample.
The slowest start for input in 0.45.8 was the Langenacker meadow, where
no initial mesh needs copying. Its first translation still took up to
293 ms. On the WebKit iPhone SE profile the median last tile across two
rounds at the seven positions took 110 ms before and 111 ms after.
These are local browser measurements on macOS, including driver overhead
for touch input. They exclude a real phone's display scanout and mobile
network latency.

Once the view had settled, neither build had a frame gap above 50 ms
in 28 drags per build. The initial map response bytes matched at all
seven replay positions, including a gable view in place of the town
edge. At eleven locations 1,032 tile comparisons across Chromium and
WebKit matched every pixel, including tiles brought back into view.

## Vertex storage in wooded areas

Version 0.45.10 packs RGB as bytes and omits the unused surface coordinate
and material from tree vertices. We decoded all 1,479 regional cells in
0.45.9 with both layouts. The 12,756,276 tree vertices and 569,130 face
vertices retain their positions, colours and relevant shader inputs.

| Vertex storage | 0.45.9 | 0.45.10 |
| --- | ---: | ---: |
| Largest individual upload, western forest | 3,363,840 B | 1,345,536 B |
| Six largest cells combined | 18,872,400 B | 7,548,960 B |
| Sum across the atlas | 533,016,240 B | 222,312,576 B |

These are decoded vertex bytes. The browser caches up to six cells and
reuses one GPU buffer. The sum describes the dataset, not resident memory.
The [woodland check](../tests/browser/regional-houses.spec.ts) samples
the trunk and foliage at `-4407,2348,6` and caps uploads at 1.5 MiB.

Indexing faces and trees separately adds a 2 KiB index to mixed cells.
Across the 378,624 finest subtiles, drawing each once would submit
481,049,067 vertices instead of 562,312,833, with 152,899 draws instead
of 142,297. Each tile still needs at most one canvas copy. We checked
the bounds and visible triangle order at all three regional detail zooms.

## Clearings at the cloud fringe

The farm at `-445,11066,6` sits between separate bands of mist. The old
index retained only the widest clearing per row. At this position the
phone loaded 20 entirely transparent 512 × 512 texture canvases.
In Chromium's trace, finalising a batch of canvas draws delayed input
even after the JavaScript callbacks had finished. The new clear intervals
remove all 20 canvases. We keep the original preload margin for the
single cloud backdrop while approaching a bank.

In eight views per browser, including the farm, the covered silos and a
solid cloud bank, Chromium allocated 57 cloud tiles instead of 123 and
WebKit allocated 31 instead of 82. The positions and RGBA bytes of all
tiles containing any visible mist matched. The cloud images did not change.

We replayed two opposing swipes in two rounds at eight positions per
build on the 4× CPU, 64 MB GPU Chromium profile. The other seven views
were `-4407,2348,6`, `1392,-3662,6`, `11046,4560,4.7`, `11726,8115,5.3`,
`-3930,3030,4`, `2304,3840,6` and `5888,1280,5.1`.

| Measurement | 0.45.9 | 0.45.10 |
| --- | ---: | ---: |
| Frame gaps above 50 ms across 32 swipes | 4 | 0 |
| Longest frame gap | 66.7 ms | 33.4 ms |
| Median time to first regional tile | 545 ms | 555 ms |
| Median time to last initial regional tile | 655 ms | 652 ms |
| Peak canvas area at the farm | 13.5 MP | 6.9 MP |
| Peak canvas area at the covered silos | 12.1 MP | 6.9 MP |

These are paired local browser runs on macOS. Initial loads vary,
especially with shader compilation and GPU scheduling. The main gains
here are lower memory use and fewer interruptions once the map is open.

The opening queue also splits up terrain-only work. In two further rounds
at seven locations we dispatched the first drag 125 ms after the first
pack request. We used the bus stop, two meadows, two woodland views,
the nursery and the farm. The median time to the first map translation
fell from 107.5 to 93.5 ms, with a slowest sample of 444 and 112 ms
respectively. Both peaked at 34 regional tile buffers and left none
detached with their backing store still allocated.

At `-3072,7680,5.6` the meadow's last canvas attaches later because
the renderer yields before painting the next tile. On the throttled
Chromium profile the median for that view rose from 398 to 628 ms.
The longest gap during opening fell from 183 to 67 ms at the median,
and both first drags moved the map within 100 ms. Across all seven
views the WebKit iPhone SE profile's median last tile changed from
113.5 to 114.5 ms.

## Regional lighting

The [regional renderer](../src/lib/regional-geometry.ts) already decodes
a 33 × 33 grid of terrain lighting per cell. It keeps those 1,089 bytes
for up to six cached cells. Before drawing a foreground tile it checks
the visible part of that grid, including two extra samples on every
side for interpolation. If there are no positive or no negative offsets,
the corresponding `lighter` or `difference` blend would paint only black
into an opaque ground layer. Skipping that operation saves canvas work.
The [mesh tests](../tests/regional-mesh.test.ts) exercise both signs,
boundary samples and actual cell data.

Two local exports used identical 0.49.4 map assets. Only the renderer
changed. The comparison covered 16 regional cameras at zooms 4–6,
including the cells at `-5750,6160,6`, `9235,4667,5`, `10027,3615,5.75`
and `-8245,2866,4.125`. It counted the blend operations and compared
the RGBA bytes of each matching terrain canvas at three device scales.

| Browser | Viewport pixels @ requested DPR | Canvases | Blends before → after |
| --- | --- | ---: | ---: |
| Chrome | 412 × 915 @ 2, 1133 × 825 @ 1, 564 × 721 @ 1.33 | 666 | 1,332 → 999 |
| WebKit | 390 × 844 @ 3, 934 × 775 @ 1, 512 × 769 @ 1.25 | 587 | 1,174 → 883 |

This removes 624 of 2,506 passes (24.9%). In WebKit all 83,069,996
pixels matched. With Chrome's default acceleration, 664 of 666 canvases
matched byte for byte. The other two differed by one channel level on
48 of 93,870,684 pixels in this run. Repeats showed small variations.
With accelerated 2D canvas disabled, all Chrome canvases matched.

Separate cold-page timings used emulated phone profiles. The median
paired change in time to the last loaded tile was +0.3 ms over 48
comparisons on Chrome (Pixel 7, 3× CPU throttling) and 0 ms over 32 on
WebKit (iPhone 13). The savings are in draw calls. These timings do not
establish a faster page load.

## Large town tiles

The [town delivery rule](rendering.md#static-delivery) now pairs two level-5
tiles only if both are at most 14.5 KiB. A view that includes both files
can need another request. A view that ends inside a pair can skip a large
unseen neighbour. The opening view is unchanged.

The comparison held all 0.49.4 WebPs constant and changed only the
pairing and loader. Each row covers cold opens of 11 views on a local
server, alternating which export opened first. Nine views were at level 5
or 5.25, including `1881,1196,5`, `1937,1175,5`, `1850,1210,5`,
`2237,1216,5`, `1838,1016,5`, `2132,1265,5`, `128,128,5`,
`1082,1953,5` and `2798,1596,5.25`. The start view and
`1850,1210,6` were controls. These deliberately include several
busy central streets. The sample does not estimate visitor traffic.

| Browser profile | Paired opens | Mean distinct map URLs | Mean map bytes | Median paired change to last tile |
| --- | ---: | ---: | ---: | ---: |
| Chrome, Pixel 7 emulation, 3× CPU throttling | 44 | 25.0 → 26.6 | 691,154 → 676,359 | +1.3 ms |
| WebKit, iPhone 13 emulation | 33 | 23.1 → 24.3 | 659,552 → 642,733 | 0 ms |
| Chrome, 1400 × 900 | 33 | 47.3 → 50.1 | 990,967 → 952,080 | +0.1 ms |

Bytes are the sum of unique map response content lengths. They exclude
HTTP overhead. The mean level-5 raster bytes alone fell by 13–16%.
Savings vary strongly by view. The isolated export added 233 files
to the 14,602-file baseline. In a separate check, holding back the
response for `5/30/22.webp` and reversing a zoom at `1952,1440,4`
closed the pending HTTP connection in both browsers. Zooming back in
displayed the original 512 px image. The [browser regression](../tests/browser/zoom-continuity.spec.ts)
checks cancellation and retry.
