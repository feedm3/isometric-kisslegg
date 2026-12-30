import { expect, test } from "@playwright/test";

// An individual stream and a member of a small survey pair have the same
// logical tile name. The latter is decoded from a temporary blob URL.
function raster(path: string) {
  return `img:is([src$="/map/${path}"],[data-tile="${path}"])`;
}

test("adjacent survey tiles share a transfer and keep their own pixels", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    if (/\/map\/inspection\/44\/(14\.bundle|2[89]\.webp)$/.test(request.url()))
      requests.push(request.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=2848,1856,6");
  // The field in the upper cell is lighter than the trees in the lower one.
  async function red(row: number) {
    const tile = page.locator(`img[data-tile="inspection/44/${row}.webp"]`).first();
    await expect(tile).toBeVisible();
    return tile.evaluate(async (image: HTMLImageElement) => {
      await image.decode();
      if (image.naturalWidth !== 1024) throw Error("Missing inspection artwork");
      const context = document.createElement("canvas").getContext("2d");
      if (!context) throw Error("Missing tile pixels");
      context.drawImage(image, 300, 850, 40, 20, 0, 0, 1, 1);
      return context.getImageData(0, 0, 1, 1).data[0];
    });
  }
  expect((await red(28)) - (await red(29))).toBeGreaterThan(30);
  expect(requests).toEqual([
    expect.stringMatching(/\/_atlas\/[a-f0-9]+\/map\/inspection\/44\/14\.bundle$/),
  ]);
});

test("an outer village retains its native raster when WebGL is unavailable", async ({ page }) => {
  await page.addInitScript(() => {
    const proto = HTMLCanvasElement.prototype;
    proto.getContext = new Proxy(proto.getContext, {
      apply(target, canvas, args) {
        if (args[0] === "webgl" || args[0] === "webgl2") {
          performance.mark("unavailable-context");
          return null;
        }
        return Reflect.apply(target, canvas, args);
      },
    });
  });
  const failures: string[] = [];
  const releaseChecks: string[] = [];
  page.on("request", (req) => {
    if (req.url().endsWith("/atlas-release.json")) releaseChecks.push(req.url());
  });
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
  const tiles = page.locator(raster("region/3/-20/18.webp"));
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
  expect(releaseChecks).toEqual([]);
  // One WebGL2 and one legacy probe cover all tiles through the zoom.
  expect(
    await page.evaluate(() => performance.getEntriesByName("unavailable-context").length),
  ).toBe(2);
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
  const bank = page.locator(`.leaflet-tile-loaded ${raster("inspection/10/16.webp")}`).first();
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
    const bank = page.locator(raster("inspection/10/16.webp")).first();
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

  test("the clubhouses retain their signature details in the phone geometry layer", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    // Sample a small patch in the rendered WebGL tiles. The native
    // raster behind the canvases has its own, lower resolution artwork.
    async function checkCentre(
      x: number,
      y: number,
      contrast: (rgb: number[]) => number,
      min: number,
    ) {
      await page.goto(`/?view=${x},${y},6`);
      const tiles = page.locator(".leaflet-tile-loaded canvas.regional-detail");
      const sample = () =>
        tiles.evaluateAll((nodes: HTMLCanvasElement[]) => {
          const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
          if (!map) return null;
          for (const tile of nodes) {
            const box = tile.getBoundingClientRect();
            const u = ((map.left + map.width / 2 - box.left) * tile.width) / box.width;
            const v = ((map.top + map.height / 2 - box.top) * tile.height) / box.height;
            if (u < 4 || u >= tile.width - 4 || v < 4 || v >= tile.height - 4) continue;
            const pixels = tile.getContext("2d")?.getImageData(u - 4, v - 4, 9, 9).data;
            if (!pixels) throw Error("Missing regional pixels");
            const rgb = [0, 0, 0];
            for (let i = 0; i < pixels.length; i += 4) {
              for (let k = 0; k < 3; k++) rgb[k] += pixels[i + k] / 81;
            }
            return rgb;
          }
          return null;
        });
      await expect
        .poll(async () => {
          const rgb = await sample();
          return rgb ? contrast(rgb) : -Infinity;
        })
        .toBeGreaterThan(min);
    }

    // Light tennis terrace roof, blue solar field over the changing rooms,
    // light plaster between the rehearsal hall windows. The entrance is
    // round the corner, on the uphill side. No sign above a garden door.
    await checkCentre(-893, 712, (rgb) => Math.min(...rgb), 180);
    await checkCentre(-1388, 402, ([r, , b]) => b - r, 20);
    await checkCentre(7741, 3269, (rgb) => Math.min(...rgb), 185);
    await checkCentre(7729, 3271, ([r, , b]) => b - r, 20);
    await checkCentre(7749, 3267, ([r, , b]) => b - r, 20);
  });
});

test("town landmarks retain their roof and window details at survey scale", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // Each pair is on the same 64-pixel cell. Sample the full-resolution
  // image actually fetched for this camera, away from labels and actors.
  async function samples(x: number, y: number, points: number[][]) {
    await page.goto(`/?view=${x},${y},6`);
    const col = Math.floor(x / 64);
    const row = Math.floor(y / 64);
    const tile = page.locator(raster(`inspection/${col}/${row}.webp`)).first();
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

  // The golden pivot and blue dial on the south face of St Gallus and Ulrich.
  const [pivot, dial] = await samples(1758, 1395, [
    [1758.65, 1395.03],
    [1758.67, 1396.08],
  ]);
  expect(pivot[0] - pivot[2]).toBeGreaterThan(60);
  expect(dial[2] - dial[0]).toBeGreaterThan(65);

  const [hip, bell] = await samples(1680, 1106, [
    [1679.6, 1106],
    [1679.6, 1100],
  ]);
  expect(hip[0] - bell[0]).toBeGreaterThan(60);
  const [opening, shutter] = await samples(2074, 1269, [
    [2074.38, 1269.08],
    [2077.42, 1267.99],
  ]);
  expect(Math.max(...opening)).toBeLessThan(110);
  expect(shutter[1] - shutter[0]).toBeGreaterThan(19);
  const [roof, skylight] = await samples(3056, 956, [
    [3056.85, 956.3],
    [3059.6, 958.65],
  ]);
  expect(skylight[2] - roof[2]).toBeGreaterThan(28);
});
