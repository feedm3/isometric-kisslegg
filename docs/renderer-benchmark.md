# Choosing a renderer for Kißlegg

Keep the fixed-camera scenery in pre-rendered 2× tiles and animate traffic with depth-tested sprites. At the atlas’s closest zoom, 2× tiles cut measured roof and canopy edge error by 52% relative to the original 1× imagery. Live WebGL2 drew the cleanest edges. Its advantage would matter more for free rotation, adjustable pitch or lighting, where a single pre-rendered view cannot supply the additional views.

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

## Reproduce

Install the repository’s JS and [map generator dependencies](rendering.md). The fixture uses the three pinned town survey archives. Chrome users can run the following from the repository root.

```sh
PYTHONPATH=scripts/map .venv/bin/python scripts/benchmark/scene.py
PLAYWRIGHT_CHROME_CHANNEL=chrome node scripts/benchmark/render.mjs
BENCH_SOFTWARE=1 PLAYWRIGHT_CHROME_CHANNEL=chrome node scripts/benchmark/render.mjs
.venv/bin/python scripts/benchmark/compare.py
```

The raw JSON timings, browser version, graphics backend and images are written to `.cache/renderer-benchmark/`. To exercise the production atlas, run `pnpm build` and `PLAYWRIGHT_CHROME_CHANNEL=chrome pnpm test:e2e`.
