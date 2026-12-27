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
