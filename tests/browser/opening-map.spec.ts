import { devices, expect, test } from "@playwright/test";

test.use({ ...devices["Pixel 7"], reducedMotion: "reduce" });

test("the opening paints the visible town tiles before hydration and reuses them in place", async ({
  page,
}) => {
  const waiting = Promise.withResolvers<void>();
  const styles = Promise.withResolvers<void>();
  await page.route("**/_next/static/chunks/*.css", async (route) => {
    await styles.promise;
    await route.continue();
  });
  await page.route("**/_next/static/chunks/*.js", async (route) => {
    await waiting.promise;
    await route.continue();
  });
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const opening = page.locator(".opening-map img");
  let tiles: { src: string; x: number; y: number }[];
  try {
    const early: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes("/map/4/")) early.push(request.url());
    });
    await page.goto("/", { waitUntil: "commit" });
    // The centre can download before layout. The rest depends on the screen size.
    await expect.poll(() => early.length).toBe(1);
    const [center] = early;
    styles.resolve();
    await expect(opening.first()).toBeVisible();
    const host = await page.locator(".opening-map").boundingBox();
    const tile = await page
      .locator(`.opening-map img[src="${new URL(center).pathname}"]`)
      .boundingBox();
    if (!host || !tile) throw Error("Missing opening map");
    expect(host.x + host.width / 2).toBeGreaterThanOrEqual(tile.x);
    expect(host.x + host.width / 2).toBeLessThan(tile.x + tile.width);
    expect(host.y + host.height / 2).toBeGreaterThanOrEqual(tile.y);
    expect(host.y + host.height / 2).toBeLessThan(tile.y + tile.height);
    tiles = await opening.evaluateAll(async (nodes) =>
      Promise.all(
        (nodes as HTMLImageElement[]).map(async (image) => {
          await image.decode();
          const { x, y } = image.getBoundingClientRect();
          return { src: image.src, x, y };
        }),
      ),
    );
    await expect(page.locator(".leaflet-container")).toHaveCount(0);
  } finally {
    styles.resolve();
    waiting.resolve();
  }
  // Playwright routing disables the HTTP cache. Restore it for Leaflet's tile reuse.
  await page.unrouteAll({ behavior: "wait" });
  for (const tile of tiles) {
    const image = page.locator(`.leaflet-tile-loaded img[src="${new URL(tile.src).pathname}"]`);
    await expect(image).toBeInViewport();
    const box = await image.boundingBox();
    if (!box) throw Error("Missing interactive tile");
    expect(Math.abs(tile.x - box.x)).toBeLessThan(2);
    expect(Math.abs(tile.y - box.y)).toBeLessThan(2);
  }
  await expect(opening).toHaveCount(0);
  await page.waitForLoadState("networkidle");
  const terrain = page.locator('.leaflet-tile-loaded img[src*="/map/4/"]');
  expect(await terrain.count()).toBe(tiles.length);
  const responses = await page.evaluate(
    () =>
      performance
        .getEntriesByType("resource")
        .filter(
          (e) => e.name.includes("/map/4/") && (e as PerformanceResourceTiming).transferSize > 0,
        ).length,
  );
  expect(responses).toBe(tiles.length);
  await page.locator(".map-canvas").dispatchEvent("pointerdown");
  await expect.poll(() => terrain.count()).toBeGreaterThan(tiles.length);
  expect(errors).toEqual([]);
});

test("shared cameras skip the opening town tiles", async ({ page }) => {
  const homeTiles: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/map/4/")) homeTiles.push(req.url());
  });
  for (const url of ["/#region", "/?view=3500,3500,-1"]) {
    await page.goto(url);
    await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
    expect(homeTiles).toEqual([]);
  }
});
