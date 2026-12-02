import { devices, expect, type Locator, test } from "@playwright/test";

const { viewport, deviceScaleFactor, isMobile, hasTouch } = devices["Pixel 7"];
test.use({ viewport, deviceScaleFactor, isMobile, hasTouch });

const overviewSelector = '.leaflet-overview-pane img[src$="/map/region-overview.webp"]';

async function pinch(overview: Locator, radii: number[]) {
  return overview.evaluate(async (image: HTMLImageElement, [initial, ...radii]) => {
    const map = image.closest(".map-canvas");
    if (!map) throw Error("Missing viewport");
    const box = map.getBoundingClientRect();
    const cx = box.x + box.width / 2;
    const cy = box.y + box.height / 2;
    const frame = () => new Promise(requestAnimationFrame);
    function touch(type: string, radius: number) {
      const touches = radius
        ? [-1, 1].map((side, identifier) => ({
            target: map,
            identifier,
            clientX: cx + side * radius,
            clientY: cy,
          }))
        : [];
      map?.dispatchEvent(
        Object.assign(new Event(type, { bubbles: true, cancelable: true }), { touches }),
      );
    }
    const original = image.getBoundingClientRect().width;
    const widths = new Set([image.offsetWidth]);
    touch("touchstart", initial);
    for (const radius of radii) {
      touch("touchmove", radius);
      await frame();
      widths.add(image.offsetWidth);
    }
    const magnification = image.getBoundingClientRect().width / original;
    touch("touchend", 0);
    return { layouts: widths.size, magnification };
  }, radii);
}

test("a fast regional pinch reuses the painted map and loads the destination detail", async ({
  page,
}) => {
  await page.goto("/?view=3500,3500,-1");
  const overview = page.locator(overviewSelector);
  await overview.evaluate((image: HTMLImageElement) => image.decode());
  await page.waitForLoadState("networkidle");
  const start = await page.evaluate(() => performance.now());
  const samples = await pinch(overview, [16, 22, 32, 45, 64, 90, 128]);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",2") === true);
  await expect(
    page
      .locator(
        '.leaflet-tile-loaded img[src*="/map/2/"], .leaflet-tile-loaded img[src*="/map/region/2/"]',
      )
      .first(),
  ).toBeVisible();
  await page.waitForLoadState("networkidle");
  const tiles = await page.evaluate(
    (since) =>
      performance
        .getEntriesByType("resource")
        .filter(
          (r): r is PerformanceResourceTiming =>
            r instanceof PerformanceResourceTiming &&
            r.startTime >= since &&
            /\/map\/(?:region\/)?-?\d+\//.test(r.name),
        )
        .map((r) => ({
          level: Number(r.name.match(/\/map\/(?:region\/)?(-?\d+)\//)?.[1]),
          bytes: r.encodedBodySize,
        })),
    start,
  );
  console.log(
    "regional pinch",
    samples,
    "tiles",
    tiles.length,
    "bytes",
    tiles.reduce((sum, t) => sum + t.bytes, 0),
    "levels",
    [...new Set(tiles.map((t) => t.level))],
  );
  expect(samples.magnification).toBeCloseTo(8, 1);
  expect(samples.layouts).toBe(1);
  expect(tiles.some((tile) => tile.level === 0)).toBe(false);
});

test("zooming out keeps the painted fields until their regional tile arrives", async ({ page }) => {
  await page.goto("/?view=3200,2500,2");
  const field = page.locator('.leaflet-tile-loaded:has(img[src$="/map/2/6/4.webp"])');
  await expect(field).toBeInViewport();
  await page.waitForLoadState("networkidle");
  const waiting = Promise.withResolvers<void>();
  await page.route("**/map/region/-1/0/0.webp", async (route) => {
    await waiting.promise;
    await route.continue();
  });
  const region = page.locator('.leaflet-tile-loaded:has(img[src$="/map/region/-1/0/0.webp"])');
  try {
    await pinch(page.locator(overviewSelector), [128, 90, 64, 45, 32, 22, 16]);
    await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",-1") === true);
    await expect(
      page.locator('.leaflet-tile-loaded img[src*="/map/region/-1/"]').first(),
    ).toBeVisible();
    await expect(region).toHaveCount(0);
    await expect(field).toBeInViewport();
    await page.screenshot({ path: test.info().outputPath("regional-pending.png"), scale: "css" });
  } finally {
    waiting.resolve();
    await page.unrouteAll({ behavior: "wait" });
  }
  await expect(region).toBeInViewport();
  await expect(field).toHaveCount(0);
});

test("visible regional tiles finish before the mobile drag margin loads", async ({ page }) => {
  const waiting = Promise.withResolvers<void>();
  await page.route("**/map/region/-1/0/0.webp", async (route) => {
    await waiting.promise;
    await route.continue();
  });
  const tiles = page.locator('.leaflet-tile-pane .leaflet-tile:has(img[src*="/map/region/-1/"])');
  const outsideCount = () =>
    tiles.evaluateAll((nodes) => {
      const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
      if (!view) throw Error("Missing viewport");
      return nodes.filter((node) => {
        const r = node.getBoundingClientRect();
        return (
          r.left >= view.right ||
          r.right <= view.left ||
          r.top >= view.bottom ||
          r.bottom <= view.top
        );
      }).length;
    });
  try {
    await page.goto("/?view=3500,3500,-1", { waitUntil: "domcontentloaded" });
    await expect(tiles.filter({ has: page.locator('img[src$="/0/0.webp"]') })).toBeInViewport();
    await expect
      .poll(() =>
        tiles.evaluateAll(
          (nodes) => nodes.filter((n) => n.classList.contains("leaflet-tile-loaded")).length,
        ),
      )
      .toBeGreaterThan(1);
    expect(await outsideCount()).toBe(0);
  } finally {
    waiting.resolve();
    await page.unrouteAll({ behavior: "wait" });
  }
  await expect.poll(outsideCount).toBeGreaterThan(0);
});
