import type { Locator } from "@playwright/test";

// Measure opaque artwork instead of the transparent room reserved for a turn.
export function paintedSize(patch: Locator) {
  return patch.evaluate((canvas: HTMLCanvasElement) => {
    const { width, height } = canvas;
    const pixels = canvas.getContext("2d")?.getImageData(0, 0, width, height).data;
    if (!pixels) throw Error("No 2D context");
    let left = width,
      right = 0,
      top = height,
      bottom = 0;
    let nose = 0,
      tail = width;
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i + 3] < 118) continue;
      const x = (i / 4) % width;
      const y = Math.floor(i / 4 / width);
      left = Math.min(left, x);
      right = Math.max(right, x);
      top = Math.min(top, y);
      bottom = Math.max(bottom, y);
      if (pixels[i] > 170 && pixels[i + 2] < 135 && pixels[i + 1] > 60) {
        nose = Math.max(nose, x);
        tail = Math.min(tail, x);
      }
    }
    const density = width / Number.parseFloat(canvas.style.width);
    return {
      width: (right - left + 1) / density,
      margin: Math.min(left, top, width - right - 1, height - bottom - 1) / density,
      gold: (nose - tail + 1) / density,
      density,
    };
  });
}
