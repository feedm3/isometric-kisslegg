import { expect, test } from "@playwright/test";

test("an outer village retains its native raster when WebGL is unavailable", async ({ page }) => {
  await page.addInitScript(() => {
    const proto = HTMLCanvasElement.prototype;
    proto.getContext = new Proxy(proto.getContext, {
      apply(target, canvas, args) {
        if (args[0] === "webgl" || args[0] === "webgl2") return null;
        return Reflect.apply(target, canvas, args);
      },
    });
  });
  const failures: string[] = [];
  page.on("response", (response) => {
    if (response.status() >= 400 && response.url().includes("/map/")) failures.push(response.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#burgermoos-stueble");
  await expect(page.getByRole("list", { name: "Szenen" })).toBeVisible();
  const inward = page.getByRole("button", { name: "Vergrößern", exact: true });
  for (let i = 0; i < 10; i++) await inward.click();
  await expect(inward).toBeDisabled();
  // The mapped venue occupies zoom-3 cell (−20, 18).
  const tiles = page.locator('img[src$="/map/region/3/-20/18.webp"]');
  await expect
    .poll(() =>
      tiles.evaluateAll((images) => {
        const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
        return images.some((node) => {
          const tile = node.parentElement?.getBoundingClientRect();
          return (
            node instanceof HTMLImageElement &&
            node.naturalWidth === 512 &&
            view &&
            tile &&
            tile.left < view.right &&
            tile.right > view.left &&
            tile.top < view.bottom &&
            tile.bottom > view.top
          );
        });
      }),
    )
    .toBe(true);
  expect(failures).toEqual([]);
});

test("the closest view magnifies the town grid and keeps regional tracks on reload", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const missing: string[] = [];
  page.on("response", (response) => {
    if (response.status() >= 400 && response.url().includes("/map/")) missing.push(response.url());
  });
  const zoomIn = page.getByRole("button", { name: "Vergrößern", exact: true });
  await page.goto("/?view=662,1035,6");
  const bank = page.locator('.leaflet-tile-loaded img[src$="/map/inspection/10/16.webp"]').first();
  await expect(bank).toBeInViewport();
  const width = () => bank.evaluate((image) => image.getBoundingClientRect().width);
  const initial = await width();
  for (const factor of [2, 4]) {
    await zoomIn.click();
    await zoomIn.click();
    await expect.poll(width).toBeCloseTo(initial * factor);
    await expect(bank).toBeInViewport();
  }
  await expect(zoomIn).toBeDisabled();
  await page.goto("/?view=1044,4448,7.5");
  await zoomIn.click();
  await expect(page).toHaveURL((url) => {
    const [x, y, zoom] = (url.searchParams.get("view") ?? "").split(",").map(Number);
    return zoom === 8 && Math.hypot(x - 1044, y - 4448) * 32 < 1;
  });
  await page.reload();
  await expect(zoomIn).toBeDisabled();
  const tracks = page.locator('img.leaflet-tile-loaded[data-tile="network-tracks/5/16/69.webp"]');
  await expect(tracks).toBeInViewport();
  await expect.poll(() => tracks.evaluate((tile) => tile.getBoundingClientRect().width)).toBe(2048);
  expect(missing).toEqual([]);
});

test.describe("retina map detail", () => {
  test.use({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 3,
    isMobile: true,
    hasTouch: true,
  });
  test("a shared town close-up stays within a phone inspection transfer budget", async ({
    page,
  }) => {
    await page.goto("/?view=662,1035,6");
    const bank = page.locator('img[src$="/map/inspection/10/16.webp"]').first();
    await expect
      .poll(() => bank.evaluate((image: HTMLImageElement) => image.naturalWidth))
      .toBe(1024);
    await page.waitForLoadState("networkidle");
    const bytes = await page.evaluate(() =>
      performance
        .getEntriesByType("resource")
        .filter(
          (entry): entry is PerformanceResourceTiming =>
            entry instanceof PerformanceResourceTiming && entry.name.includes("/map/inspection/"),
        )
        .reduce((sum, entry) => sum + entry.encodedBodySize, 0),
    );
    expect(bytes).toBeGreaterThan(0);
    // The DGM1 export transferred 72,378 bytes at this stream bank.
    expect(bytes).toBeLessThan(78_000);
  });

  test("the farm clearing avoids allocating transparent cloud tiles", async ({ page }) => {
    // The farm is in a gap between two banks, west of the widest clearing.
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/?view=-445,11066,6");
    await expect(page.locator(".leaflet-tile-loaded canvas.regional-detail").first()).toBeVisible();
    await page.waitForLoadState("networkidle");
    const pane = page.locator(".leaflet-clouds-pane");
    await expect(pane.locator("canvas")).toHaveCount(0);

    // Once even the preload margin is inland, release the backdrop too.
    // Zoom back across the boundary without reloading the shared link.
    await page.locator(".map-canvas").focus();
    const zoomTo = async (key: string, levels: number[]) => {
      for (const zoom of levels) {
        await page.keyboard.press(key);
        await expect(page).toHaveURL(
          (url) => Number(url.searchParams.get("view")?.split(",")[2]) === zoom,
        );
      }
    };
    await zoomTo("=", [6.5, 7]);
    await expect(pane.locator("img")).toHaveCount(0);
    await zoomTo("-", [6.5, 6, 5.5, 5, 4.5, 4]);
    await expect(pane.locator("img")).toBeVisible();
    await expect(pane.locator("canvas.leaflet-tile-loaded").first()).toBeVisible();
  });

  test("a shared rural close-up paints local geometry within a phone transfer budget", async ({
    page,
  }) => {
    const packs = new Set<string>();
    page.on("request", (req) => {
      if (req.url().includes("/regional-geometry/")) packs.add(req.url());
    });
    await page.goto("/?view=-4905,4740,6");
    const tiles = page.locator(".leaflet-tile-loaded canvas.regional-detail");
    await expect.poll(() => tiles.count()).toBeGreaterThan(0);
    await page.waitForLoadState("networkidle");
    const metrics = await page.evaluate(() => {
      const tiles = Array.from(
        document.querySelectorAll<HTMLCanvasElement>(".leaflet-tile-loaded canvas.regional-detail"),
      );
      const resources = performance
        .getEntriesByType("resource")
        .filter(
          (e): e is PerformanceResourceTiming =>
            e instanceof PerformanceResourceTiming && e.name.includes("/regional-geometry/"),
        );
      const colors = new Set<number>();
      for (const tile of tiles) {
        const pixels = tile.getContext("2d")?.getImageData(0, 0, tile.width, tile.height).data;
        if (!pixels) throw Error("Missing regional pixels");
        for (let i = 0; i < pixels.length; i += 256)
          colors.add(pixels[i] * 65536 + pixels[i + 1] * 256 + pixels[i + 2]);
      }
      return {
        minDensity: Math.min(...tiles.map((t) => t.width / t.getBoundingClientRect().width)),
        colors: colors.size,
        bytes: resources.reduce((n, r) => n + r.encodedBodySize, 0),
        tiles: tiles.length,
      };
    });
    expect(metrics.minDensity).toBe(2);
    expect(metrics.colors).toBeGreaterThan(40);
    expect(metrics.bytes).toBeGreaterThan(0);
    expect(metrics.bytes).toBeLessThan(160_000);
    expect(packs.size).toBeLessThanOrEqual(5);
  });
});

test("the two castle close-ups show the stair window and turret at survey scale", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // Both pairs are on the same 64-pixel cell. Sample the full-resolution
  // image actually fetched for this camera, away from labels and actors.
  async function samples(x: number, y: number, points: number[][]) {
    await page.goto(`/?view=${x},${y},6`);
    const col = Math.floor(x / 64);
    const row = Math.floor(y / 64);
    const tile = page.locator(`img[src$="/map/inspection/${col}/${row}.webp"]`).first();
    await expect(tile).toBeVisible();
    return tile.evaluate(async (node: HTMLImageElement, points) => {
      await node.decode();
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = node.naturalWidth;
      const paint = canvas.getContext("2d");
      if (!paint || node.naturalWidth !== 1024) throw Error("Missing inspection artwork");
      paint.drawImage(node, 0, 0);
      return points.map(([u, v]) => {
        const [r, g, b] = paint.getImageData((u % 64) * 16, (v % 64) * 16, 1, 1).data;
        return [r, g, b];
      });
    }, points);
  }

  // West elevation, third bay from the left. The arched pane is shorter
  // than the ordinary window above it, with a white wall between floors.
  const [glass, wall] = await samples(1864, 1070, [
    [1864, 1071],
    [1864, 1063],
  ]);
  expect(Math.max(...glass)).toBeLessThan(140);
  expect(Math.min(...wall)).toBeGreaterThan(200);
  // Southeast tower cap and adjacent stepped gable of Altes Schloss.
  const [tile, plaster] = await samples(2251, 1717, [
    [2277.43, 1724.7],
    [2245, 1711],
  ]);
  expect(tile[0] - tile[2]).toBeGreaterThan(70);
  expect(Math.min(...plaster)).toBeGreaterThan(175);
});
