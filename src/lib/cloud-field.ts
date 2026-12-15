import { WORLD_LOOP_SECONDS } from "./map-clock";

// One tile of the coverage texture spans this many native pixels (about
// 2.2 km along screen x). scripts/map/cloud_shadows.py paints the tile.
export const cloudPeriod = 8192;
export const cloudTexels = 256;
// The field crosses one period per world loop: a light westerly of 3 m/s.
const laps = 1;
export const cloudLapSeconds = WORLD_LOOP_SECONDS / laps;
// Chromium composites a 2D canvas of at least 257 × 256 samples as a GPU
// texture. Anything smaller is rasterized again at screen resolution.
const minimumSamples = 257 * 256;
// 1.6 MB of samples at most, on any screen and at any zoom.
const maximumSamples = 400_000;

type Bounds = { left: number; top: number; right: number; bottom: number };
export type CloudRaster = {
  // Canvas samples per texture period and native pixels per canvas sample.
  tile: number;
  step: number;
  left: number;
  top: number;
  width: number;
  height: number;
  // Texture sample under the canvas's first column and row.
  offsetX: number;
  offsetY: number;
};

// Native pixels the whole field has moved east since the start of the loop.
export function cloudDrift(seconds: number) {
  return (
    ((((seconds % cloudLapSeconds) + cloudLapSeconds) % cloudLapSeconds) / cloudLapSeconds) *
    cloudPeriod
  );
}

// Aim for one canvas sample per CSS pixel of the texture, at most its native
// resolution. Close views therefore stretch a few samples across the screen.
// Soft shade survives the enlargement and the backing store stays small.
export function cloudTile(scale: number) {
  return 2 ** Math.max(3, Math.min(8, Math.floor(Math.log2(cloudPeriod * scale))));
}

// The canvas starts one period west of the view. Sliding it east by exactly
// one period then covers the view throughout and ends on identical samples.
export function cloudRaster(view: Bounds, tile: number): CloudRaster {
  const step = cloudPeriod / tile;
  const left = Math.floor(view.left / step) * step - cloudPeriod;
  const top = Math.floor(view.top / step) * step;
  const width = Math.ceil((view.right - left) / step) + 1;
  const height = Math.ceil((view.bottom - top) / step) + 1;
  // A wide view of the whole region would need a screen-sized canvas.
  if (width * height > maximumSamples && tile > 8) return cloudRaster(view, tile / 2);
  const wrap = (value: number) => ((value % tile) + tile) % tile;
  return {
    tile,
    step,
    left,
    top,
    width,
    height: Math.max(height, Math.ceil(minimumSamples / width)),
    offsetX: wrap(left / step),
    offsetY: wrap(top / step),
  };
}

// Position within the repeating texture (0 to 1 on both axes) that shades a
// native map point. Every raster and every tab must agree on this value.
export function cloudTexturePoint(raster: CloudRaster, x: number, y: number, seconds: number) {
  const column = (x - cloudDrift(seconds) - raster.left) / raster.step + raster.offsetX;
  const row = (y - raster.top) / raster.step + raster.offsetY;
  const wrap = (value: number) => ((value % 1) + 1) % 1;
  return [wrap(column / raster.tile), wrap(row / raster.tile)];
}
