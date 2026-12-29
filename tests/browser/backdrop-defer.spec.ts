import { devices, expect, type Page, test } from "@playwright/test";

test.use({ ...devices["Pixel 7"], browserName: "chromium" });

const paintings = '.leaflet-overview-pane img[src$="overview.webp"]';

// The road timetable is the last artwork of the opening view. Holding it keeps
// the first scenes loading for as long as a test needs.
async function holdStreetLife(page: Page) {
  const held = Promise.withResolvers<void>();
  await page.route("**/map/road-life/schedules-*.pack", async (route) => {
    await held.promise;
    await route.continue();
  });
  const requested: string[] = [];
  page.on("request", (request) => {
    const name = /\/map\/((?:region-)?overview\.webp)$/.exec(request.url())?.[1];
    if (name) requested.push(name);
  });
  return { release: held.resolve, requested };
}

test("the town painting waits for actors and the outer painting for the first movement", async ({
  page,
}) => {
  const life = await holdStreetLife(page);
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect(page.locator(".leaflet-traffic-pane canvas.walker:visible").first()).toBeVisible();
  // The timetable is still on its way: nothing below the tiles was requested.
  expect(life.requested).toEqual([]);
  await expect(page.locator(paintings)).toHaveCount(0);

  life.release();
  await expect(page.locator(paintings)).toHaveCount(1);
  await expect.poll(() => life.requested).toEqual(["overview.webp"]);
  for (const image of await page.locator(paintings).all()) {
    await expect
      .poll(() => image.evaluate((node: HTMLImageElement) => node.complete && node.naturalWidth))
      .toBeGreaterThan(0);
    // Loaded below the tile grid, but not painted there.
    await expect(image).toBeHidden();
  }
  const largest = await page.evaluate(
    () =>
      new Promise<string>((resolve) => {
        new PerformanceObserver((list) => {
          const entries = list.getEntries() as (PerformanceEntry & { url: string })[];
          resolve(entries[entries.length - 1].url);
        }).observe({ type: "largest-contentful-paint", buffered: true });
      }),
  );
  expect(new URL(largest).pathname).toMatch(/\/map\/4\/\d+\/\d+\.webp$/);

  // The first camera change puts both paintings back under the tiles.
  await page.locator(".map-canvas").focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.locator(paintings)).toHaveCount(2);
  await expect(page.locator(paintings).first()).toHaveAttribute("src", /\/region-overview.webp$/);
  for (const image of await page.locator(paintings).all()) await expect(image).toBeVisible();
});

test("a broken town painting still brings the region underneath a shared close view", async ({
  page,
}) => {
  await page.route("**/map/overview.webp", (route) => route.abort());
  await page.goto("/?view=1822,1452,6");
  const region = page.locator('.leaflet-overview-pane img[src$="/map/region-overview.webp"]');
  await expect(region).toBeVisible();
  await expect
    .poll(() => region.evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBeGreaterThan(0);
});

test("the sightseeing flight warms the outer painting without a gesture", async ({ page }) => {
  const first = Date.UTC(2026, 0, 1, 10);
  await page.clock.setFixedTime(new Date(first));
  await page.goto("/#rundflug");
  await expect(page.locator('.leaflet-overview-pane img[src$="/map/overview.webp"]')).toBeVisible();
  // Follow pans can move Leaflet's own pane without a movestart event.
  await page.clock.setFixedTime(new Date(first + 1_000));
  const region = page.locator('.leaflet-overview-pane img[src$="/map/region-overview.webp"]');
  await expect(region).toBeVisible();
  await expect
    .poll(() => region.evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBeGreaterThan(0);
});

test("a failed outer painting recovers after the first offline zoom", async ({ page }) => {
  let attempts = 0;
  await page.route("**/map/region-overview.webp", (route) => {
    if (++attempts === 1) return route.abort();
    return route.continue();
  });
  await page.goto("/", { waitUntil: "networkidle" });
  expect(attempts).toBe(0);
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  const region = page.locator('.leaflet-overview-pane img[src$="/map/region-overview.webp"]');
  await expect(region).toHaveJSProperty("complete", true);
  await expect(region).toHaveJSProperty("naturalWidth", 0);
  await page.evaluate(() => window.dispatchEvent(new Event("online")));
  await expect
    .poll(() => region.evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBeGreaterThan(0);
  expect(attempts).toBe(2);
});

test("zooming out at once fetches and shows the paintings without waiting", async ({ page }) => {
  const life = await holdStreetLife(page);
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  expect(life.requested).toEqual([]);
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(page.locator(paintings)).toHaveCount(2);
  for (const image of await page.locator(paintings).all()) await expect(image).toBeVisible();
  life.release();
});

test("a missing opening tile brings the paintings back without a camera change", async ({
  page,
}) => {
  const life = await holdStreetLife(page);
  let broken = 0;
  await page.route(/\/map\/4\/\d+\/\d+\.webp$/, async (route) => {
    broken++;
    await route.abort();
  });
  await page.goto("/");
  await expect(page.locator(paintings)).toHaveCount(2);
  for (const image of await page.locator(paintings).all()) await expect(image).toBeVisible();
  expect(broken).toBeGreaterThan(0);
  life.release();
});

test.describe("beyond the opening patch", () => {
  test.use({
    viewport: { width: 2400, height: 1300 },
    deviceScaleFactor: 1,
    isMobile: false,
    hasTouch: false,
  });

  test("a display wider than the opening patch keeps its fallback from the start", async ({
    page,
  }) => {
    const life = await holdStreetLife(page);
    await page.goto("/");
    const region = page.locator('.leaflet-overview-pane img[src$="/map/region-overview.webp"]');
    await expect(region).toBeVisible();
    await expect(
      page.locator('.leaflet-overview-pane img[src$="/map/overview.webp"]'),
    ).toBeVisible();
    life.release();
  });
});

test("reconnecting repairs a failed tile without reloading its neighbours", async ({ page }) => {
  const tile = "/map/4/14/8.webp";
  let offline = true;
  let neighbours = 0;
  await page.route(/\/map\/4\/\d+\/\d+\.webp$/, (route) => {
    if (!route.request().url().endsWith(tile)) neighbours++;
    else if (offline) return route.fulfill({ status: 503, body: "" });
    return route.continue();
  });
  await page.goto("/", { waitUntil: "networkidle" });
  const image = page.locator(`.leaflet-tile img[src$="${tile}"]`);
  await expect(image).toHaveJSProperty("naturalWidth", 0);
  const loaded = neighbours;
  expect(loaded).toBeGreaterThan(0);
  offline = false;
  await page.evaluate(() => window.dispatchEvent(new Event("online")));
  await expect
    .poll(() => image.evaluate((img: HTMLImageElement) => img.naturalWidth))
    .toBeGreaterThan(0);
  expect(neighbours).toBe(loaded);
});
