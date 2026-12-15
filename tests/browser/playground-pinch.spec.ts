import { devices, expect, test } from "@playwright/test";
import venues from "../../src/data/venues/venue-views.json";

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

test("the playground settles on the first frame after each iPhone pinch", async ({ page }) => {
  await page.goto(`/?view=${venues["schlosspark-spielplatz"].point.join(",")},6`);
  const decks = page.locator('[data-route="decks"]');
  await expect(decks).toBeInViewport();
  await page.waitForLoadState("networkidle");

  // Both gestures finish between quarter levels. A second pinch must work
  // immediately, even during the first 250 ms after lifting the fingers.
  const widths = await decks.evaluate(async (node: HTMLCanvasElement) => {
    const map = node.closest(".map-canvas");
    const pane = node.closest(".leaflet-traffic-pane");
    if (!map || !pane) throw Error("Missing playground layer");
    const box = map.getBoundingClientRect();
    const touch = (type: string, radius: number) => {
      const touches = radius
        ? [-1, 1].map((side, identifier) => ({
            target: map,
            identifier,
            clientX: box.x + box.width / 2 + side * radius,
            clientY: box.y + box.height / 2,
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
    const width = () => node.getBoundingClientRect().width;
    const initial = width();
    const frames = [];
    for (const [from, to] of [
      [60, 130],
      [135, 65],
    ]) {
      touch("touchstart", from);
      touch("touchmove", to);
      await new Promise(requestAnimationFrame);
      const held = width() / initial;
      touch("touchend", 0);
      await new Promise(requestAnimationFrame);
      const pixels = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
      const painted =
        node.checkVisibility({ visibilityProperty: true }) &&
        pixels?.some((value, i) => i % 4 === 3 && value > 200);
      frames.push({
        held,
        released: width() / initial,
        painted,
        transitions: pane.getAnimations().length,
      });
    }
    return frames;
  });
  expect(widths[0].held).toBeCloseTo(130 / 60, 2);
  expect(widths[0].released).toBeCloseTo(2, 2);
  expect(widths[1].held).toBeCloseTo((2 * 65) / 135, 2);
  expect(widths[1].released).toBeCloseTo(1, 2);
  expect(widths.map((frame) => frame.transitions)).toEqual([0, 0]);
  expect(widths.every((frame) => frame.painted)).toBe(true);
  await expect(decks).toBeInViewport();
});
