import { expect, test } from "@playwright/test";

test("the three approaches show station-style tracks away from the platform scene", async ({
  page,
}) => {
  const trackRequests: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/network-tracks/")) trackRequests.push(request.url());
  });
  for (const url of ["/?view=-4905,4740,6", "/?view=-4834,1308,-2"]) {
    await page.goto(url);
    await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
    await page.waitForLoadState("networkidle");
    expect(trackRequests).toEqual([]);
  }

  for (const [x, y, expectedHeads] of [
    [2835, 7040.5], // Wangen via Wallmusried
    [-4834, 1308], // Reute
    [3507, -2103.25], // Leutkirch
    [83, 140, 4], // Four rail heads across the diverging western turnout
  ]) {
    await page.goto(`/?view=${x},${y},6`);
    const col = Math.floor(x / 64);
    const row = Math.floor(y / 64);
    const tile = page.locator(
      `img.leaflet-tile-loaded[data-tile="network-tracks/5/${col}/${row}.webp"]`,
    );
    await expect(tile).toBeInViewport();
    // Read a cross section around a known train position in the exported artwork.
    const sample = await tile.evaluate(
      (el, [u, v]) => {
        const image = el as HTMLImageElement;
        const canvas = document.createElement("canvas");
        canvas.width = canvas.height = 96;
        const ctx = canvas.getContext("2d");
        if (!ctx) throw new Error("Missing pixel sampling context");
        ctx.drawImage(image, 48 - u * image.naturalWidth, 48 - v * image.naturalHeight);
        const pixels = ctx.getImageData(0, 0, 96, 96).data;
        const colors = new Set<number>();
        for (let i = 0; i < pixels.length; i += 4) {
          if (pixels[i + 3] === 255)
            colors.add((pixels[i] << 16) | (pixels[i + 1] << 8) | pixels[i + 2]);
        }
        let railHeads = 0;
        let previousHead = false;
        for (let row = 0; row < canvas.height; row++) {
          const i = (row * canvas.width + canvas.width / 2) * 4;
          const head =
            pixels[i] === 209 &&
            pixels[i + 1] === 209 &&
            pixels[i + 2] === 188 &&
            pixels[i + 3] === 255;
          if (head && !previousHead) railHeads++;
          previousHead = head;
        }
        return { materials: [...colors], railHeads };
      },
      [x / 64 - col, y / 64 - row],
    );
    if (expectedHeads !== undefined) expect(sample.railHeads).toBe(expectedHeads);
    expect(sample.materials).toEqual(expect.arrayContaining([0x726f62, 0xd1d1bc, 0xa6a18e]));
  }
});

test("painted track survives a wheel zoom while finer sleepers load", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=-4834,1308,4");
  const tile = page.locator('img.leaflet-tile-loaded[src$="/network-tracks/4/-38/10.webp"]');
  await expect(tile).toBeInViewport();
  const original = await tile.elementHandle();
  if (!original) throw Error("Missing initial track tile");
  let resume = () => {};
  const hold = new Promise<void>((resolve) => {
    resume = resolve;
  });
  await page.route("**/map/network-tracks/5/**/*.bundle", async (route) => {
    await hold;
    await route.continue();
  });
  try {
    const pending = page.waitForRequest("**/map/network-tracks/5/**/*.bundle");
    const map = page.locator(".map-canvas");
    const rect = await map.boundingBox();
    if (!rect) throw Error("Missing map viewport");
    await map.dispatchEvent("wheel", {
      clientX: rect.x + rect.width / 2,
      clientY: rect.y + rect.height / 2,
      deltaY: -88,
    });
    await pending;
    await expect(tile).toBeInViewport();
    expect(await tile.evaluate((el, prior) => el === prior, original)).toBe(true);
  } finally {
    resume();
  }
  await expect(
    page.locator('img.leaflet-tile-loaded[data-tile="network-tracks/5/-76/20.webp"]'),
  ).toBeInViewport();
  await expect(tile).toHaveCount(0);
});

test("a failed track bundle gets one automatic retry and recovers on reconnect", async ({
  page,
}) => {
  await page.clock.install();
  let offline = true;
  const attempts = new Map<string, number>();
  await page.route("**/map/network-tracks/5/**/*.bundle", (route) => {
    const url = route.request().url();
    attempts.set(url, (attempts.get(url) ?? 0) + 1);
    return offline ? route.fulfill({ status: 503, body: "" }) : route.continue();
  });
  await page.goto("/?view=-4834,1308,6", { waitUntil: "networkidle" });
  const tile = page.locator('img[data-tile="network-tracks/5/-76/20.webp"]');
  await expect(tile).toBeInViewport();
  await page.clock.fastForward(2000);
  await expect.poll(() => Math.max(...attempts.values())).toBe(2);
  await page.waitForLoadState("networkidle");
  await page.clock.fastForward(10000);
  await page.waitForLoadState("networkidle");
  expect(Math.max(...attempts.values())).toBe(2);
  offline = false;
  await page.evaluate(() => window.dispatchEvent(new Event("online")));
  await expect(tile).toHaveClass(/leaflet-tile-loaded/);
});
