# Traffic and resident rendering

## Road traffic sampling

A road patch contains a short stretch of each passing journey. At load time
the renderer finds the timetable entries just before and after that stretch.
The [route generator](../scripts/map/road_itineraries.py) checks for forward
motion between entries. Keeping both complete boundary intervals also covers
cars parked on a boundary. Every tick uses the current lap time, so a pause,
clock jump or wrap needs no catch-up work. The follow camera still samples
the whole journey, including stretches hidden behind buildings.

### Local comparison with 0.46.1

These are mean curve evaluations per tick and median dispatch times on Node
26.12.1. The dimensions describe the available map area in 390 × 786 and
1120 × 828 browser windows. Timings exclude canvas, DOM,
GPU and image decoding and cannot predict a phone's frame rate.

| Camera (native x, y, zoom) | Viewport | Curves before → after | µs before → after |
| --- | --- | ---: | ---: |
| 1871.71, 1100.26, 3.5 | 390 × 728 | 168 → 18.70 | 21.41 → 5.74 |
| 8229, 5323, 4 | 390 × 728 | 159 → 16.39 | 20.07 → 4.90 |
| 2048, 1536, 0 | 838 × 756 | 1,151 → 109.09 | 145.11 → 43.82 |

For the counts, select the road patches intersecting each padded street
viewport and apply the existing wide-view rule. Count calls to the lane
sampler every 250 ms throughout the 720-second loop. For timing, replace
sprite drawing and hiding with empty functions and alternate revisions
after two warm-up rounds. Take the median of seven rounds. Preparing all
54 patches together took 2.22 ms, up from 1.61 ms. The opening phone view
loads one patch.

Both implementations read the same new road data, including the revised
roof mask at the Löwen. Across 471,360 patch ticks the two produced
1,470,484 identical drawing and hiding calls, including the car identities,
lanes, frame numbers and positions.

In Chromium 161 and WebKit 27.2, advancing the 0.47.0 export through the
first three seconds at 60 Hz gave 14.41 samples per tick in the first
view and 114.50 in the third. The difference from the table comes from
the shorter interval. Vehicle identities, layers and transforms still
matched 0.46.1 at 0, 719.99, 0.01, 95.25, 406.5, 120 and 0 seconds.

Run `pnpm exec vitest run tests/traffic.test.ts tests/regional-traffic.test.ts`
to check the exported fleet. The tests compare patch candidates with the
unfiltered route over the full clock and exercise stops, seams and jumps.

## Station visibility

At `?view=1046,-89,6`, set the clock to 100 seconds into the loop, when all
ten coaches have left the station. A `MutationObserver` watching their
`hidden` attributes recorded 600 redundant mutations over 60 animation
frames on Chromium 161 and WebKit 27.2 in 0.46.1. The visibility guard
reduced this to zero in both browsers on the 0.47.0 export.
Returning to the beginning of the loop restored the same coach positions,
canvas dimensions and painted pixels.

### Shared station masks

The [station baker](../scripts/map/station.py) shares a visibility matrix
only when every cut matches in the same order. After the pose stream in
`station/trains.pack`, each heading has two little-endian 16-bit fields,
the number of cuts and the index of the heading that stores them. Only
that heading carries the matrix bytes. The [renderer](../src/lib/station.ts)
checks both dimensions before sharing an earlier matrix. Each heading keeps
its own clear pose, variant IDs, artwork and shadow.

On a cold station visit such as `?view=1046,-89,5`, sharing 34 matrices
reduced the gzip file from 357,132 to 245,477 bytes and the decompressed
buffer from 6,379,721 to 4,357,297 bytes. The comparison used the same
survey on both sides. Reading each column at its original stride reproduced
all 6,202,771 bytes of the 9,476 masks. The 29,448 poses were byte-identical.

Run `pnpm exec vitest run tests/station-masks.test.ts` for the decoder
and both bodo cab directions, and `.venv/bin/python -m unittest discover -s scripts/map -p test_station.py`
for packing order, track artwork and clearances.

### Train headings in the static export

The [export filter](../scripts/rail-art-delivery.mjs) measures the stretch
between the platform stop and all scheduled turnbacks, adding the farthest
coupler offset and one spare [128 m mask page](rendering.md#exterior-train-visibility)
at each end. It converts every intersecting track segment to the angle units
used by [coachPose](../src/lib/train-routes.ts). The line between couplers
is a sum of forward track segments, including partial segments at each end.
If those directions span less than half a turn, their sum stays in that
sector. A wider bend or missing route keeps all the train's artwork.

The filter keeps both cab directions, both sides of rounding ties, overview
and close-up images, and every station model and shared image target.
Camera links and train following only change which coaches are visible.
The current timetable saves 92 WebPs (564,816 bytes) in the export while
retaining the full survey in `public/map`. These images were never requested,
so the saving applies to deployment storage.

After changing tracks, formations or schedules, run
`pnpm exec vitest run tests/rail-art-delivery.test.ts tests/rail-mask-delivery.test.ts`.
The artwork test replays the [regional renderer](../src/lib/regional-trains.ts)
at 60 Hz across the 720-second clock boundary at both image densities.
With camera and cloud culling disabled, the requested paths plus the station
manifest match the published train images after resolving shared models.

## Resident detail while zooming out

Start at zoom 6 on a 390 × 786 viewport and pinch to zoom 3. The test
used the touch sequence in [mobile-pinch.mjs](../scripts/benchmark/mobile-pinch.mjs)
with an end radius of 18.75 CSS pixels and a 470 ms hold. Chromium and
WebKit both fetched temporary 12× sheets in 0.46.1 before switching to
the settled 6× strips. Neither requested those files in 0.47.0.
The RGBA column counts the pixels in those files
at four bytes per pixel. Actual browser memory usage varies.

| Camera centre | Skipped 12× files | File bytes | RGBA MiB |
| --- | ---: | ---: | ---: |
| Kinderhaus Regenbogen (2606, 409) | 11 | 39,762 | 5.64 |
| Fire station (2447, 661.5) | 8 | 28,466 | 4.14 |
| Railway station (1046, −89) | 6 | 29,366 | 4.41 |
| School (3147, 879) | 8 | 26,694 | 3.26 |
| Neighbours (125.25, 2253.75) at 315 s | 7 | 34,262 | 5.86 |

At the last location two neighbours share a gesture. The 12× gesture
is already in memory and both can use it, but only one neighbour reacts.
The large reaction alone would cost 9,930 bytes. Zooming out now fetches
just the 6× reaction, keeping all eight residents at the settled density.

Newly exposed residents use their 2× gestures while the fingers move
unless a suitable strip is already available. The settled actors, densities
and reactions matched the original in the first four views. A failed preview sheet still
allows detail to load. Reversing the gesture can restore full detail
before the fingers lift. Run `pnpm exec vitest run tests/resident-reaction-loading.test.ts`
for loading, fallback and paused reaction checks.

## Road dispatch and vehicle masks, 29 December 2026

The [road renderer](../src/lib/regional-traffic.ts) selects vehicles once
per patch and whole world second. A car qualifies if its patch interval
overlaps any part of that second, including a lap change inside the second.
Zooming past the wide-view threshold rebuilds the list even while paused.
Each selected car still samples the exact current time on every display tick.
Following a car reads the complete route independently of this list.

The comparison used revision `835d0a2f6` and the same 54 road packs on
Node 26.12.1. Each camera covered one 720-second loop at 60 Hz. The counts
include rebuilding the list. Times are medians of seven alternating rounds
after two warm-ups, with sprite painting and removal stubbed out. They
measure just the dispatch work, excluding the DOM, canvas, GPU and decoding.

| Camera and available map area | Lap-time calculations per frame | Dispatch µs per frame |
| --- | ---: | ---: |
| 1871.71, 1100.26, 3.5 · 390 × 728 | 168 → 21.72 | 5.18 → 1.81 |
| 8229, 5323, 4 · 390 × 728 | 159 → 19.25 | 4.27 → 1.43 |
| 2048, 1536, 0 · 838 × 756 | 1,151 → 129.86 | 37.88 → 15.18 |

Preparing all patches together took 2.01 ms, up from 1.69 ms. The two
phone cameras each load one patch. To check the result, record the visible
vehicle ID, lane, frame and native position after each tick. The two versions
matched in all three views. A separate replay across all 54 patches jumped
between seconds, repeated a paused pose, crossed 719.99 → 0.01 and moved
across zoom 1.5 in both directions. It matched across 316,656 patch ticks.

The [foreground cut](../src/lib/sprite-occlusion.ts) extends a clean body
sample to its neighbours in order of distance. Starting from the opaque
samples preserves ties and skips empty stretches of the sprite cell.
The packed road and station masks now supply the visibility of each sample
directly. The two reusable RGBA buffers occupy 223,808 bytes together.
Other animated figures still supply their own painted silhouettes.

For the offline comparison, read alpha from each base in
`road-life/vehicles.webp` and `station/trains.webp`, restoring the station
crop at its manifest offset. For each mask in every road patch and
`station/trains.pack`, expand its bits in body-pixel order for the reference.
Compare every output alpha of `blockSprite` with that reference, both with
the packed input and with the expanded sprite. All 34,687 road masks and
9,476 station masks matched across 675,819,888 samples per path. Holding
one image per heading in this isolated replay reduced calls to the scratch
canvas readback from 44,338 to 175. Browser cache eviction can require
additional first reads.

Run `pnpm exec vitest run tests/traffic.test.ts tests/regional-traffic.test.ts tests/sprite-occlusion.test.ts tests/cast-shadow.test.ts`
for the interval, mask, seam and shadow regressions. The installed browser
suite also covers moving cars, stopping and resuming, station masks and
the composition of partly hidden vehicles.

## Bike park

The [riders](../src/lib/bike-riders.ts) skip painting when the full turn
of the canvas, maximum jump and ground shadow are outside the padded view.
Panning between animation beats reveals the same pose, even while paused.
CSS padding keeps each 22 × 22 rotation and picking box around a 12 × 12
drawing. At 24× density the three RGBA buffers together save 2,350,080 bytes.

For comparison with `835d0a2f6`, centre the camera on (3721, 3318), use the
street viewport margin and sample the 720-second loop at 24 Hz. Count
`beginPath` calls and the backing pixels cleared by `clearRect` on rider
canvases. These are per-second averages of requested work on Node 26.12.1.
Browser rendering times depend on the device.

| Zoom | Map area and DPR | Paths/s | Megapixels cleared/s |
| ---: | --- | ---: | ---: |
| 4 | 1260 × 810 at 1× | 698 → 698 | 0.044 → 0.013 |
| 6 | 390 × 728 at 2.625× | 698 → 289 | 4.82 → 0.586 |
| 8 | 390 × 728 at 2.625× | 698 → 78 | 6.30 → 0.198 |

Visible rider poses, transforms and shadows matched throughout the loop,
including a second replay with a moving camera. For each of the 192 track
segments and four pedal poses, the stroke and ellipse coordinates matched
after adding back the padding at all 24 densities. Run
`pnpm exec vitest run tests/bike-riders.test.ts` for paused pans, backflip
edges, the loop seam and leaving and returning to the park.

## Walkers

The [footpath baker](../scripts/map/walkers.py) stores 593 base cells,
including the blank pose, followed by 2,840 opaque masks in one WebP.
For a frame at or above `firstCut`, `cuts[frame - firstCut]` identifies
the stride. The [renderer](../src/lib/walkers.ts) draws that stride and
erases the hidden pixels, including any shadow behind the foreground.
The same silhouette guides the close-up model. A cold visit still needs
just the sheet and the poses to show every walker, even if a pinch or a
pan reveals another path before the detail images arrive.

| Asset | Bytes in `835d0a2f6` | Bytes with masks |
| --- | ---: | ---: |
| walkers.webp | 78,288 | 51,950 |
| walkers.bin | 7,352 | 7,582 |
| walker-models.bin (detail only) | 6,828 | 1,186 |
| Total with detail | 92,468 | 60,718 |

The extra index adds 1,725 bytes to the separately minified and gzipped
manifest. Actual script compression varies. Cropping the common empty
columns reduces the decoded sheet from 7,312,896 to 6,041,088 RGBA bytes.
At the opening camera (1871.71, 1100.26, 3.5) with a 412 × 781 map area,
replaying only the preview at 24 Hz over 720 seconds required 5,136 extra
19 × 23 mask draws across 25,036 frame changes.

For comparison, restore every preview to its 23 × 23 cell and read the
pose coordinates and signed detail code, negating the stride's code when
masked. All 12,946 poses matched, including 6,848,434 RGBA samples.
The [browser test](../tests/browser/walkers.spec.ts) holds back the close-up
after a failed sheet decode. At 4 s on Herrenstraße, 46 opaque body pixels
and 22 translucent shadow pixels must still be visible.

## Neighbourhood drives

The [baker](../scripts/map/resident_drives.py) writes differences in frame
number and quarter-pixel coordinates for the four cars. The [shared camera
decoder](../src/lib/resident-drives-camera.ts) sums integers before applying
each route's frame rate and position scale. The discovery check and follow
camera share the result. All 596 samples, including the closing positions,
match the previous tracks exactly. Walking times and the six stops retain
their original precision.

Compared with `325252a7f`, the startup manifest `resident-drives.json`
falls from 17,390 to 9,360 bytes. Compressing the file separately with
Node 26.12.1 gives 6,374 → 4,140 bytes with gzip and 5,376 → 3,417 with
Brotli. Expanding all four tracks from uncached objects took a median
7 µs on that host across 31 batches of 140 runs, excluding JSON parsing. The
[drive test](../tests/resident-drives.test.ts) checks every retained
sample against the published car poses and measures follow error at 8 Hz
throughout the 720-second loop.
