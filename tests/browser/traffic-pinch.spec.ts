import { devices, expect, test } from "@playwright/test";
import { readRoadAssets, witness } from "../road-assets";

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({
  browserName: "webkit",
  channel: "",
  viewport,
  deviceScaleFactor,
  isMobile,
  hasTouch,
  userAgent,
});

const roads = readRoadAssets();
for (const [wideView, x, y, from, to, endRadius] of [
  [true, 3292, 1104, 5.5, 3.25, 30],
  [true, 3292, 1104, 3, 0, 18],
  [false, 11419, 6644, 4.5, 1.5, 18],
] as const) {
  test(`an iPhone pinch keeps the L 265 car painted while snapping to zoom ${to}`, async ({
    page,
  }) => {
    const car = witness(
      roads,
      (lane) => lane.ref === "L 265" && roads.schedules[lane.course].wideView === wideView,
      x,
      y,
    );
    // Keep the car on a clear stretch of road, independent of animation and load time.
    await page.clock.setFixedTime(new Date(Date.UTC(2026, 0, 1) + car.phase * 1000));
    await page.goto(`/?view=${car.x},${car.y},${from}`);
    const sprite = page.locator(`[data-vehicle="${car.id}"]`);
    await expect(sprite).toBeInViewport();
    const widths = await sprite.evaluate(async (canvas: HTMLCanvasElement, endRadius) => {
      const map = canvas.closest(".map-canvas");
      if (!map) throw Error("Missing viewport");
      const box = map.getBoundingClientRect();
      const cx = box.x + box.width / 2;
      const cy = box.y + box.height / 2;
      const touch = (type: string, radius: number) => {
        const touches = radius
          ? [-1, 1].map((side, identifier) => ({
              target: map,
              identifier,
              clientX: cx + side * radius,
              clientY: cy,
            }))
          : [];
        map.dispatchEvent(
          Object.assign(new Event(type, { bubbles: true, cancelable: true }), {
            touches,
            targetTouches: touches,
            changedTouches: touches,
          }),
        );
      };
      const measure = () => {
        const rect = canvas.getBoundingClientRect();
        if (
          !rect.width ||
          !canvas.checkVisibility() ||
          Math.abs(rect.x + rect.width / 2 - cx) > 3 ||
          Math.abs(rect.y + rect.height / 2 - cy) > 3
        )
          return 0;
        const pixels = canvas
          .getContext("2d")
          ?.getImageData(0, 0, canvas.width, canvas.height).data;
        return pixels?.some((v, i) => i % 4 === 3 && v > 200) ? rect.width : 0;
      };
      const samples = [measure()];
      const sample = async () => {
        await new Promise(requestAnimationFrame);
        samples.push(measure());
      };
      // The final radius overshoots by less than 0.1 levels. Hold it across multiple
      // street-life updates before lifting both fingers for Leaflet's snap.
      touch("touchstart", 150);
      for (const radius of [108, 75, 54, 38, endRadius]) {
        touch("touchmove", radius);
        await sample();
      }
      const hold = performance.now();
      while (performance.now() - hold < 120) await sample();
      touch("touchend", 0);
      // Sample the whole release, including a non-CSS camera correction.
      const release = performance.now();
      while (performance.now() - release < 300) await sample();
      return samples;
    }, endRadius);
    await expect(page).toHaveURL(
      (url) => url.searchParams.get("view")?.endsWith(`,${to}`) === true,
    );
    await expect(sprite).toBeInViewport();
    expect(widths).not.toContain(0);
    expect(widths[widths.length - 1] / widths[0]).toBeCloseTo(2 ** (to - from), 2);
  });
}
