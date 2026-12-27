import { devices, expect, test } from "@playwright/test";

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

test("iPhone map releases the backing stores of evicted cloud tiles", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=2581,-5312,2.25");
  const map = page.locator(".map-canvas");
  const tiles = page.locator(".leaflet-clouds-pane canvas.leaflet-tile-loaded");
  await map.focus();

  for (const [key, zoom] of [
    ["=", 2.75],
    ["-", 2.25],
    ["=", 2.75],
  ] as const) {
    await expect(tiles.first()).toBeVisible();
    // Hold the retired DOM nodes so success cannot depend on garbage collection.
    const previous = await tiles.evaluateAll((nodes) => nodes.length);
    const retired = await page.evaluateHandle(() =>
      Array.from(
        document.querySelectorAll<HTMLCanvasElement>(
          ".leaflet-clouds-pane canvas.leaflet-tile-loaded",
        ),
      ),
    );
    expect(previous).toBeGreaterThan(0);
    await page.keyboard.press(key);
    await expect(page).toHaveURL(
      (url) => Number(url.searchParams.get("view")?.split(",")[2]) === zoom,
    );
    await expect
      .poll(() => retired.evaluate((nodes) => nodes.filter((tile) => tile.isConnected).length))
      .toBe(0);
    await expect(tiles.first()).toBeVisible();
    const pixels = await retired.evaluate((nodes) =>
      nodes.reduce((sum, tile) => sum + tile.width * tile.height, 0),
    );
    expect(pixels, "retired cloud tiles must relinquish every pixel").toBe(0);
    await retired.dispose();
  }
});
