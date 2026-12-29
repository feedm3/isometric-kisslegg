import { expect, test } from "@playwright/test";

test.use({
  viewport: { width: 390, height: 785 },
  isMobile: true,
  deviceScaleFactor: 2,
  reducedMotion: "reduce",
});

const farm = "/?view=-4905,4740,6";
const patch = "**/map/regional-geometry/-10/9.pack";
const crowns = "**/map/regional-geometry/trees.pack";
const detail = ".leaflet-tile-loaded canvas.regional-detail";
const fallback = '.leaflet-tile-loaded img[src$="/map/region/3/-20/18.webp"]';

test("woodland can start the tree download before the first survey pack arrives", async ({
  page,
}) => {
  const held = Promise.withResolvers<void>();
  await page.route(patch, async (route) => {
    await held.promise;
    await route.continue();
  });
  const trees = page.waitForRequest(crowns);
  const started = page.waitForRequest(patch);
  try {
    await page.goto(farm, { waitUntil: "domcontentloaded" });
    await started;
    await trees;
    await expect(page.locator(detail)).toHaveCount(0);
  } finally {
    held.resolve();
  }
  await expect(page.locator(detail).first()).toBeVisible();
});

test("a treeless meadow draws independently of tree templates", async ({ page }) => {
  let trees = 0;
  await page.route(crowns, (route) => {
    trees++;
    return route.abort();
  });
  await page.goto("/?view=995,9469,6");
  await expect(page.locator(detail).first()).toBeVisible();
  await expect(page.locator(".leaflet-tile:not(.leaflet-tile-loaded)")).toHaveCount(0);
  expect(trees).toBe(0);
});

for (const online of [true, false]) {
  test(`a failed survey pack recovers over the intact raster ${online ? "on reconnect" : "after a single retry"}`, async ({
    page,
  }) => {
    const repair = Promise.withResolvers<void>();
    let reads = 0;
    await page.route(patch, async (route) => {
      if (++reads === 1) return route.fulfill({ status: 503, body: "" });
      await repair.promise;
      return route.continue();
    });
    try {
      await page.goto(farm);
      const tiles = page.locator(fallback);
      await expect(tiles.first()).toBeVisible();
      await expect(page.locator(".leaflet-tile:not(.leaflet-tile-loaded)")).toHaveCount(0);
      if (online) await page.evaluate(() => window.dispatchEvent(new Event("online")));
      await expect.poll(() => reads).toBe(2);
      await expect(tiles.first()).toBeVisible();
      await expect(page.locator(detail)).toHaveCount(0);
    } finally {
      repair.resolve();
    }
    await expect(page.locator(detail).first()).toBeVisible();
    await expect(page.locator(fallback)).toHaveCount(0);
    expect(reads).toBe(2);
  });
}
