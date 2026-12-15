import { devices, expect, test } from "@playwright/test";
import venues from "../../src/data/venues/venue-views.json";
import { touch } from "./pinch";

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

const playground = venues["schlosspark-spielplatz"].point.join(",");

test.beforeEach(async ({ page }) => {
  await page.clock.install({ time: new Date(-1000) });
  await page.clock.pauseAt(new Date(0));
});

test("the playground eases with the map and accepts a second pinch during release", async ({
  page,
}) => {
  await page.goto(`/?view=${playground},6`);
  const decks = page.locator('[data-route="decks"]');
  await expect(decks).toBeInViewport();
  await page.waitForLoadState("networkidle");
  const width = () =>
    decks.evaluate((node: HTMLCanvasElement) => {
      const pane = node.closest(".leaflet-traffic-pane");
      const pixels = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
      if (
        !pane ||
        pane.getAnimations().length ||
        !node.checkVisibility({ visibilityProperty: true }) ||
        !pixels?.some((value, i) => i % 4 === 3 && value > 200)
      )
        return 0;
      return node.getBoundingClientRect().width;
    });
  const initial = await width();
  expect(initial).toBeGreaterThan(0);
  // Interrupt the first correction. Let the second one run to completion.
  for (const [from, to, start, target] of [
    [60, 130, 1, 2],
    [135, 65, 2, 1],
  ]) {
    await touch(page, "touchstart", from);
    await touch(page, "touchmove", to);
    await page.clock.runFor(32);
    const held = (await width()) / initial;
    expect(held).toBeCloseTo((start * to) / from, 2);
    await touch(page, "touchend", 0);
    await page.clock.runFor(32);
    const released = (await width()) / initial;
    expect(released).toBeGreaterThan(Math.min(held, target));
    expect(released).toBeLessThan(Math.max(held, target));
  }
  await page.clock.runFor(160);
  expect((await width()) / initial).toBeCloseTo(1, 2);
  await expect(decks).toBeInViewport();
});

test("two rapid zoom taps ease in order without a CSS transition", async ({ page }) => {
  await page.goto(`/?view=${playground},6`);
  const decks = page.locator('[data-route="decks"]');
  await expect(decks).toBeInViewport();
  const width = () => decks.evaluate((node) => node.getBoundingClientRect().width);
  const initial = await width();
  const zoomIn = page.getByRole("button", { name: "Vergrößern" });
  await zoomIn.tap();
  await zoomIn.tap();
  await page.clock.runFor(80);
  const ratio = (await width()) / initial;
  expect(ratio).toBeGreaterThan(1);
  expect(ratio).toBeLessThan(Math.SQRT2);
  await expect(page.locator(".leaflet-zoom-anim")).toHaveCount(0);
  await page.clock.runFor(450);
  expect((await width()) / initial).toBeCloseTo(2, 2);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",7") === true);
});

test("an exact pinch at maximum zoom updates the controls with reduced motion", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`/?view=${playground},7`);
  const zoomIn = page.getByRole("button", { name: "Vergrößern" });
  await expect(zoomIn).toBeEnabled();
  const decks = page.locator('[data-route="decks"]');
  await expect(decks).toBeInViewport();
  const width = () => decks.evaluate((node) => node.getBoundingClientRect().width);
  const initial = await width();
  await touch(page, "touchstart", 50);
  await touch(page, "touchmove", 150);
  await page.clock.runFor(32);
  await expect.poll(width).toBeCloseTo(2 * initial);
  await touch(page, "touchend", 0);
  await expect(zoomIn).toBeDisabled();
  await expect(page.locator(".leaflet-traffic-pane")).toHaveCSS("zoom", "32");
});
