import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  const start = new Date("2026-01-01T12:00:00Z");
  await page.clock.install({ time: start });
  await page.clock.pauseAt(new Date(+start + 1000));
});

test("reversing wheel zoom keeps painted town tiles under the pointer", async ({ page }) => {
  await page.goto("/?view=1838,1016,4");
  const map = page.locator(".map-canvas");
  const view = await map.boundingBox();
  if (!view) throw Error("Missing map viewport");
  const centerTile = page.locator('.leaflet-tile-loaded:has(img[src$="/map/4/14/7.webp"])');
  await expect(centerTile).toBeVisible();
  const original = await centerTile.elementHandle();
  if (!original) throw Error("Missing town tile");
  const center = { x: view.x + view.width / 2, y: view.y + view.height / 2 };
  const wheel = async (deltaY: number) => {
    await map.dispatchEvent("wheel", { clientX: center.x, clientY: center.y, deltaY });
    await page.clock.runFor(450);
  };
  const fineImage = page.locator('.leaflet-tile img[data-tile="5/28/15.webp"]');

  // Hold the finer artwork so an overview flash cannot hide behind a fast local response.
  let resume = () => {};
  const paused = new Promise<void>((resolve) => {
    resume = resolve;
  });
  await page.route("**/map/5/**/*.bundle", async (route) => {
    await paused;
    await route.continue();
  });
  try {
    for (const [delta, zoom] of [
      [-22, 4.25],
      [-22, 4.5],
    ]) {
      await wheel(delta);
      await expect
        .poll(() => Number(new URL(page.url()).searchParams.get("view")?.split(",")[2]))
        .toBe(zoom);
      expect(
        await original.evaluate((tile, point) => {
          const rect = tile.getBoundingClientRect();
          return (
            tile.checkVisibility() &&
            rect.left <= point.x &&
            rect.right > point.x &&
            rect.top <= point.y &&
            rect.bottom > point.y
          );
        }, center),
      ).toBe(true);
    }
    const pending = await fineImage.elementHandle();
    if (!pending) throw Error("Missing pending fine image");
    await wheel(44);
    await expect(fineImage).toHaveCount(0);
    await wheel(-88);
    await expect(fineImage).toHaveCount(1);
    // A queued completion for the evicted element must not mark the new
    // image at the same coordinates ready while its request is still held.
    await pending.evaluate((image) => image.dispatchEvent(new Event("load")));
    expect(
      await fineImage.evaluate((image) =>
        image.parentElement?.classList.contains("leaflet-tile-loaded"),
      ),
    ).toBe(false);
    await expect(centerTile).toBeVisible();
  } finally {
    resume();
  }
  await page.unrouteAll({ behavior: "wait" });
  // Once the gesture settles at another tier, the old grid is freed.
  const fine = page.locator('.leaflet-tile-loaded:has(img[data-tile="5/28/15.webp"])');
  await expect(fine).toBeVisible();
  await expect(centerTile).toHaveCount(0);
});

test("zooming out aborts a pending single town tile and a return can reload it", async ({
  page,
}) => {
  const path = "/map/5/30/22.webp";
  let attempts = 0;
  let cancelled = 0;
  let releaseChecks = 0;
  page.on("requestfailed", (request) => {
    if (request.url().endsWith(path)) cancelled++;
  });
  page.on("request", (request) => {
    if (request.url().endsWith("/atlas-release.json")) releaseChecks++;
  });
  await page.route(`**${path}`, async (route) => {
    // Leave the first request pending until the old grid is evicted.
    if (++attempts > 1) await route.continue();
  });
  await page.goto("/?view=1952,1440,4");
  const map = page.locator(".map-canvas");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  const rect = await map.boundingBox();
  if (!rect) throw Error("Missing map viewport");
  const wheel = async (deltaY: number) => {
    await map.dispatchEvent("wheel", {
      clientX: rect.x + rect.width / 2,
      clientY: rect.y + rect.height / 2,
      deltaY,
    });
    await page.clock.runFor(450);
  };
  await wheel(-88);
  await expect.poll(() => attempts).toBe(1);
  await wheel(88);
  await expect.poll(() => cancelled).toBe(1);
  await wheel(-88);
  const tile = page.locator('.leaflet-tile-loaded img[data-tile="5/30/22.webp"]');
  await expect(tile).toBeInViewport();
  expect(attempts).toBe(2);
  expect(releaseChecks).toBe(0);
});

test("a fast reversal restores the same fine tile after the camera settles", async ({ page }) => {
  await page.goto("/?view=1838,1016,5");
  const map = page.locator(".map-canvas");
  const fine = page.locator('.leaflet-tile-loaded:has(img[data-tile="5/28/15.webp"])');
  await expect(fine).toBeVisible();
  const original = await fine.elementHandle();
  if (!original) throw Error("Missing fine tile");
  const view = await map.boundingBox();
  if (!view) throw Error("Missing map viewport");
  const point = { clientX: view.x + view.width / 2, clientY: view.y + view.height / 2 };
  const coarse = page.locator('.leaflet-tile-loaded:has(img[src$="/map/4/14/7.webp"])');

  await map.dispatchEvent("wheel", { ...point, deltaY: 88 });
  await page.clock.runFor(128);
  await expect(coarse).toBeVisible();
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.split(",")[2] === "4");
  await map.dispatchEvent("wheel", { ...point, deltaY: -88 });
  await page.clock.runFor(500);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.split(",")[2] === "5");
  await expect(coarse).toHaveCount(0);
  expect(await fine.evaluate((tile, previous) => tile === previous, original)).toBe(true);
});

test("translucent clouds release the old level as soon as the replacement paints", async ({
  page,
}) => {
  await page.goto("/?view=2581,-5312,2.25");
  const clouds = page.locator(".leaflet-clouds-pane canvas.leaflet-tile-loaded");
  await expect(clouds.first()).toBeVisible();
  const oldLevel = await clouds.first().evaluateHandle((tile) => tile.parentElement);
  const map = page.locator(".map-canvas");
  const view = await map.boundingBox();
  if (!view) throw Error("Missing map viewport");
  await map.dispatchEvent("wheel", {
    clientX: view.x + view.width / 2,
    clientY: view.y + view.height / 2,
    deltaY: -22,
  });
  await page.clock.runFor(128);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.split(",")[2] === "2.5");
  await expect
    .poll(() =>
      clouds.evaluateAll(
        (tiles, previous) =>
          previous?.childElementCount === 0 &&
          tiles.some((tile) => tile.parentElement !== previous),
        oldLevel,
      ),
    )
    .toBe(true);
});
