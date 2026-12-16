import atlas from "../data/atlas.json";

// A place stays on the map for as long as a visitor can make it out. Sizes
// are CSS pixels on the longer side.
const placePixels = 24;
const objectPixels = 4;
const zoomStep = 0.25;
// Below its limit an object fades over two zoom steps instead of vanishing.
const fade = 2 * zoomStep;

// The widest view that shows `extent` native pixels at `pixels` CSS pixels.
function widestZoom(extent: number, pixels: number) {
  return Math.ceil((atlas.nativeZoom + Math.log2(pixels / extent)) / zoomStep) * zoomStep;
}

// Tiny stories and single people end here, whatever their size allows.
export const storyZoom = 2.5;
export const figureZoom = 2;
// A car or a climbing frame, about 16 native pixels long.
export const vehicleZoom = widestZoom(16, objectPixels);

// The limit of a whole place, from the box around its scenery.
export function placeZoom([left, top, right, bottom]: number[]) {
  return Math.min(storyZoom, widestZoom(Math.max(right - left, bottom - top), placePixels));
}

// The limit of one person, vehicle or stall inside a place.
export function objectZoom(extent: number) {
  return Math.min(figureZoom, widestZoom(extent, objectPixels));
}

export function visibility(zoom: number, limit: number) {
  return Math.max(0, Math.min(1, 1 - (limit - zoom) / fade));
}

// How long a slow walker may keep its pose before it lags half a CSS pixel.
// Dinosaurs cover at most 12.6 native pixels a second.
export function poseHold(scale: number) {
  return scale >= 0.7 ? 0 : Math.min(0.5, 0.04 / scale);
}
