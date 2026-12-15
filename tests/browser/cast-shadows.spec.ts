import { expect, test } from "@playwright/test";
import { readRoadAssets, witness } from "../road-assets";

const roads = readRoadAssets();

// Two clear straights with different headings, in close and in town views.
for (const [street, x, y, select, zoom] of [
  ["town L 265", 3292, 1104, "L 265", 6],
  ["Wangener Straße", 8228, 5323, "Wangener Straße", 6],
  ["town L 265", 3292, 1104, "L 265", 4],
] as const) {
  test(`a car on ${street} stands on a shadow cast up and to the right at zoom ${zoom}`, async ({
    page,
  }) => {
    const actor = witness(
      roads,
      (section) => section.ref === select || section.name === select,
      x,
      y,
    );
    await page.emulateMedia({ reducedMotion: "no-preference" });
    const instant = Date.UTC(2026, 0, 1) + actor.phase * 1000;
    await page.clock.install({ time: new Date(instant - 1000) });
    await page.clock.pauseAt(new Date(instant));
    await page.goto(`/?view=${actor.x},${actor.y},${zoom}`);
    const car = page.locator(`[data-vehicle="${actor.id}"]:visible`);
    await expect(car).toBeInViewport();
    const measure = () =>
      car.evaluate((canvas: HTMLCanvasElement) => {
        const { width, height } = canvas;
        const pixels = canvas.getContext("2d")?.getImageData(0, 0, width, height).data;
        if (!pixels) throw Error("Canvas unavailable");
        const body = { left: width, right: -1, columns: 0, grounded: 0 };
        const shade = { left: width, right: -1, count: 0 };
        const kind = (column: number, row: number) => {
          const i = (row * width + column) * 4;
          if (pixels[i + 3] > 200) return "body";
          return pixels[i + 3] > 3 && pixels[i] + pixels[i + 1] + pixels[i + 2] < 24
            ? "shade"
            : "clear";
        };
        for (let column = 0; column < width; column++) {
          let lowest = -1;
          for (let row = 0; row < height; row++) {
            const found = kind(column, row);
            if (found === "body") lowest = row;
            if (found !== "shade") continue;
            shade.count++;
            shade.left = Math.min(shade.left, column);
            shade.right = Math.max(shade.right, column);
          }
          if (lowest < 0) continue;
          body.columns++;
          body.left = Math.min(body.left, column);
          body.right = Math.max(body.right, column);
          // The shadow continues beneath the lowest painted part of the body.
          for (let row = lowest + 1; row < Math.min(height, lowest + 4); row++)
            if (kind(column, row) === "shade") {
              body.grounded++;
              break;
            }
        }
        // Canvas samples per CSS pixel of the unscaled map.
        const density =
          width / (canvas.clientWidth - 2 * parseFloat(canvas.style.paddingLeft || "0"));
        return {
          width,
          shade: shade.count,
          grounded: body.grounded / body.columns,
          lit: (body.left - shade.left) / density,
          far: (shade.right - body.right) / density,
        };
      });
    // The detailed model replaces the base sprite a moment after a close view opens.
    if (zoom > 5)
      await expect
        .poll(() => car.evaluate((canvas: HTMLCanvasElement) => canvas.style.padding))
        .not.toBe("");
    const shadow = await measure();
    expect(shadow.shade).toBeGreaterThan(40);
    // A footprint turned to the wrong heading leaves the ends of the body without ground.
    expect(shadow.grounded).toBeGreaterThan(0.9);
    // The lit side keeps only the soft rim, on a grid of half pixels in town
    // views. The far side adds the cast shadow.
    expect(shadow.lit).toBeGreaterThan(0.2);
    expect(shadow.lit).toBeLessThan(1.8);
    expect(shadow.far).toBeGreaterThan(shadow.lit + 0.3);
  });
}
