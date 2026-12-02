import { expect, test } from "@playwright/test";

test.describe("touchscreen town view", () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

  test("shows painted cars and pedestrians on Herrenstraße and keeps detail ahead of a held drag", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/?view=2300,1225,4");
    const map = page.locator(".map-canvas");
    const box = await map.boundingBox();
    if (!box) throw Error("Map missing");
    for (const kind of ["vehicle", "walker"]) {
      await expect
        .poll(() =>
          map.locator(`canvas.${kind}:not([hidden])`).evaluateAll(
            (sprites: HTMLCanvasElement[], view) =>
              sprites.some((sprite) => {
                const rect = sprite.getBoundingClientRect();
                return (
                  rect.left >= view.x &&
                  rect.right <= view.x + view.width &&
                  rect.top >= view.y &&
                  rect.bottom <= view.y + view.height &&
                  sprite
                    .getContext("2d")
                    ?.getImageData(0, 0, sprite.width, sprite.height)
                    .data.some((value, i) => i % 4 === 3 && value > 0)
                );
              }),
            box,
          ),
        )
        .toBe(true);
    }

    // Sample all four corners beyond the viewport using loaded close-detail tiles.
    const buffered = () =>
      map.locator('.leaflet-tile-loaded img[src*="/map/4/"]').evaluateAll((images, view) => {
        const tiles = images.map((image) => image.getBoundingClientRect());
        return [view.x - 100, view.x + view.width + 100].every((x) =>
          [view.y - 100, view.y + view.height + 100].every((y) =>
            tiles.some((r) => x >= r.left && x < r.right && y >= r.top && y < r.bottom),
          ),
        );
      }, box);
    await expect.poll(buffered).toBe(true);
    const overview = map.locator('img[src$="/map/overview.webp"]');
    const mapTop = () => overview.evaluate((image) => image.getBoundingClientRect().top);
    const initialTop = await mapTop();
    await page.mouse.move(box.x + 60, box.y + 90);
    await page.mouse.down();
    try {
      await page.mouse.move(box.x + 60, box.y + 610, { steps: 32 });
      await expect.poll(mapTop).toBeGreaterThan(initialTop + 480);
      await expect.poll(buffered).toBe(true);
    } finally {
      await page.mouse.up();
    }
  });
});

test("settlement names and places can be hidden independently, including after a camera change", async ({
  page,
}) => {
  await page.goto("/#region");
  const names = page.getByRole("switch", { name: "Ortsnamen" });
  const places = page.getByRole("switch", { name: "Sehenswürdigkeiten & Lokale" });
  await expect(page.locator(".village-pin")).toHaveCount(4);
  await places.click();
  await expect(page.locator(".atlas-pin")).toHaveCount(0);
  for (let i = 0; i < 2; i++)
    await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await expect(
    page.locator(".settlement-name").getByText("Unterhaid", { exact: true }),
  ).toBeInViewport();
  await names.click();
  await expect(page.locator(".village-pin,.settlement-name")).toHaveCount(0);
  await places.click();
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await expect(page.locator('.atlas-pin[title="Neues Schloss"]')).toBeInViewport();
  await expect(page.locator(".village-pin,.settlement-name")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Zur Kreuzung Herrenstraße" })).toHaveCount(0);
});

test("zoom keeps painted scenery visible while replacement tiles are delayed", async ({
  page,
}, info) => {
  await page.goto("/#palace");
  await page.waitForLoadState("networkidle");
  const map = page.locator(".map-canvas");
  const box = await map.boundingBox();
  if (!box) throw Error("Missing viewport");
  const clip = {
    x: Math.floor(box.x + 80),
    y: Math.floor(box.y + 80),
    width: Math.floor(box.width - 160),
    height: Math.floor(box.height - 185),
  };
  let release: () => void = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  let waiting = 0;
  await page.route(/\/map\/(?:region\/)?-?\d+\//, async (route) => {
    waiting++;
    await gate;
    await route.continue().catch(() => {});
  });
  try {
    for (let i = 0; i < 2; i++)
      await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
    await expect.poll(() => waiting).toBeGreaterThan(0);
    const shot = await page.screenshot({ clip, path: info.outputPath("zoom-pending.png") });
    const empty = await page.evaluate(async (data) => {
      const bitmap = await createImageBitmap(
        await (await fetch(`data:image/png;base64,${data}`)).blob(),
      );
      const canvas = document.createElement("canvas");
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw Error("No 2D context");
      ctx.drawImage(bitmap, 0, 0);
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
      const map = document.querySelector(".map-canvas");
      if (!map) throw Error("Map missing");
      ctx.fillStyle = getComputedStyle(map).backgroundColor;
      ctx.fillRect(0, 0, 1, 1);
      const [red, green, blue] = ctx.getImageData(0, 0, 1, 1).data;
      let blank = 0;
      for (let i = 0; i < pixels.length; i += 4)
        if (pixels[i] === red && pixels[i + 1] === green && pixels[i + 2] === blue) blank++;
      return blank / (canvas.width * canvas.height);
    }, shot.toString("base64"));
    console.log("Unpainted map area during zoom", empty);
    expect(empty).toBeLessThan(0.015);
  } finally {
    release();
  }
});

test("town zoom 6 resolves surveyed palace detail at two samples per CSS pixel", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#palace");
  if ((page.viewportSize()?.width ?? 1440) < 760)
    await page.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
  const centreTile = (level: number | string) =>
    page.locator(`.leaflet-tile-loaded img[src*="/map/${level}/"]`).evaluateAll((nodes) => {
      const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
      if (!view) throw Error("Map missing");
      const x = view.left + view.width / 2,
        y = view.top + view.height / 2;
      for (const n of nodes) {
        if (!(n instanceof HTMLImageElement)) continue;
        const r = n.getBoundingClientRect();
        if (x >= r.left && x < r.right && y >= r.top && y < r.bottom)
          return {
            width: n.naturalWidth,
            height: n.naturalHeight,
            samples: n.naturalWidth / r.width,
          };
      }
    });
  const overview = page.locator('img[src$="/map/overview.webp"]');
  await expect(overview).toBeVisible();
  const initial = await overview.evaluate((node) => node.getBoundingClientRect().width);
  const inward = page.getByRole("button", { name: "Vergrößern", exact: true });
  await inward.click();
  await expect.poll(() => centreTile(4)).toMatchObject({ width: 512, height: 512 });
  await expect(page.locator('img[src*="/map/5/"]')).toHaveCount(0);
  await page.waitForLoadState("networkidle");
  const decoded = await page
    .locator('.leaflet-tile-loaded img[src*="/map/4/"]')
    .evaluateAll((nodes) =>
      nodes.reduce(
        (bytes, n) =>
          bytes + (n instanceof HTMLImageElement ? n.naturalWidth * n.naturalHeight * 4 : 0),
        0,
      ),
    );
  console.log("Mid-zoom close imagery", {
    viewport: page.viewportSize(),
    decodedMiB: decoded / 2 ** 20,
  });
  for (let i = 0; i < 3; i++) await inward.click();
  await expect(inward).toBeEnabled();
  await expect
    .poll(() => overview.evaluate((n) => n.getBoundingClientRect().width))
    .toBeCloseTo(initial * 4, -1);
  await expect.poll(() => centreTile(5)).toMatchObject({ width: 512, height: 512, samples: 2 });
  await inward.click();
  await inward.click();
  await expect(inward).toBeDisabled();
  await expect
    .poll(() => centreTile("inspection"))
    .toMatchObject({ width: 1024, height: 1024, samples: 2 });
  await expect
    .poll(() => overview.evaluate((n) => n.getBoundingClientRect().width))
    .toBeCloseTo(initial * 8, -1);
  await expect.poll(() => new URL(page.url()).searchParams.get("view")).toMatch(/,6$/);
});

test("an outer village retains its native raster when WebGL is unavailable", async ({ page }) => {
  await page.addInitScript(() => {
    const proto = HTMLCanvasElement.prototype;
    proto.getContext = new Proxy(proto.getContext, {
      apply(target, canvas, args) {
        if (args[0] === "webgl") return null;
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
  const inward = page.getByRole("button", { name: "Vergrößern", exact: true });
  for (let i = 0; i < 6; i++) await inward.click();
  await expect(inward).toBeDisabled();
  await page.waitForLoadState("networkidle");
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

test("the view over Staibshof shows clouds without loading countryside tiles", async ({ page }) => {
  const tiles: string[] = [];
  page.on("request", (request) => {
    if (/\/map\/(?:region\/)?-?\d+\//.test(request.url())) tiles.push(request.url());
  });
  // Inside the camera rectangle, beyond the illustrated northwest boundary.
  await page.goto("/?view=-6212,-4681,3");
  const clouds = page.locator('img[src$="/map/clouds.webp"]');
  await expect(clouds).toBeInViewport();
  await clouds.evaluate((image: HTMLImageElement) => image.decode());
  await page.waitForLoadState("networkidle");
  await expect(page.getByText("Staibshof", { exact: true })).toHaveCount(0);
  expect(tiles).toEqual([]);
  const detail = page.locator(".leaflet-clouds-pane canvas.leaflet-tile-loaded");
  await expect
    .poll(() =>
      detail.evaluateAll((canvases) =>
        canvases.some((canvas) => {
          if (!(canvas instanceof HTMLCanvasElement)) return false;
          const samples = canvas.getContext("2d")?.getImageData(120, 120, 16, 16).data;
          return samples?.some((value, i) => i % 4 === 3 && value > 0);
        }),
      ),
    )
    .toBe(true);

  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(page.locator('.village-pin[title="Kißlegg"]')).toBeInViewport();
  await expect(detail).toHaveCount(0);
  await expect(page.locator(".leaflet-tile-loaded img").first()).toBeVisible();
});

test("fractional zoom keeps painted clouds ready beyond the edge of a drag", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const zoom of [1.5, 1.75]) {
    await page.goto(`/?view=-6212,-4681,${zoom}`);
    const map = page.locator(".map-canvas");
    const paintedAhead = () =>
      map.evaluate((node) => {
        const view = node.getBoundingClientRect();
        // Sample the northwest cloud bank half a drag ahead of the visible map.
        const x = view.left - 60,
          y = view.top + view.height / 2;
        for (const tile of node.querySelectorAll<HTMLCanvasElement>(
          ".leaflet-clouds-pane canvas.leaflet-tile-loaded",
        )) {
          const rect = tile.getBoundingClientRect();
          if (x < rect.left || x >= rect.right || y < rect.top || y >= rect.bottom) continue;
          const tx = Math.floor(((x - rect.left) / rect.width) * tile.width);
          const ty = Math.floor(((y - rect.top) / rect.height) * tile.height);
          return (
            tile
              .getContext("2d")
              ?.getImageData(tx, ty, 8, 8)
              .data.some((v, i) => i % 4 === 3 && v > 0) ?? false
          );
        }
        return false;
      });
    await expect.poll(paintedAhead).toBe(true);
    const box = await map.boundingBox();
    if (!box) throw Error("Map missing");
    await page.mouse.move(box.x + 120, box.y + box.height * 0.6);
    await page.mouse.down();
    try {
      await page.mouse.move(box.x + 360, box.y + box.height * 0.6, { steps: 24 });
      await expect.poll(paintedAhead).toBe(true);
    } finally {
      await page.mouse.up();
    }
  }
});

test.describe("retina regional detail", () => {
  test.use({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 3,
    isMobile: true,
    hasTouch: true,
  });
  test("a shared rural close-up paints local geometry within a phone transfer budget", async ({
    page,
  }, info) => {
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
    console.log("Retina village close-up", metrics, "geometry requests", packs.size);
    await page.locator(".map-canvas").screenshot({ path: info.outputPath("regional-retina.png") });
  });
});

test("leaving a cold rural close-up cancels cell loading before crown models are requested", async ({
  page,
}) => {
  const { promise: hold, resolve: release } = Promise.withResolvers<void>();
  const { promise: waiting, resolve: started } = Promise.withResolvers<void>();
  const treeRequests: string[] = [];
  page.on("request", (req) => {
    if (req.url().endsWith("/regional-geometry/trees.pack")) treeRequests.push(req.url());
  });
  await page.route(/\/regional-geometry\/-?\d+\/-?\d+\.pack$/, async (route) => {
    started();
    await hold;
    await route.continue().catch(() => {});
  });
  try {
    await page.goto("/?view=-4905,4740,6", { waitUntil: "domcontentloaded" });
    await waiting;
    await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
    await expect(page.locator(".village-pin").first()).toBeVisible();
  } finally {
    release();
  }
  await page.waitForLoadState("networkidle");
  await expect(page.locator("canvas.regional-detail")).toHaveCount(0);
  expect(treeRequests).toEqual([]);
});

declare global {
  interface Window {
    regionalGPUProbe: { contexts: WebGLRenderingContext[]; tiles: HTMLCanvasElement[] };
  }
}

test("lost regional GPU context recovers on a pan and discarded tile canvases release their backing stores", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const probe: Window["regionalGPUProbe"] = { contexts: [], tiles: [] };
    Object.assign(window, { regionalGPUProbe: probe });
    const proto = HTMLCanvasElement.prototype;
    proto.getContext = new Proxy(proto.getContext, {
      apply(target, canvas, args) {
        const value = Reflect.apply(target, canvas, args);
        if (args[0] === "webgl" && value && !probe.contexts.includes(value))
          probe.contexts.push(value);
        return value;
      },
    });
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=-4905,4740,6");
  const map = page.locator(".map-canvas");
  await expect(map.locator("canvas.regional-detail").first()).toBeVisible();
  await page.waitForLoadState("networkidle");
  await page.evaluate(() => {
    const probe = window.regionalGPUProbe;
    probe.tiles = Array.from(
      document.querySelectorAll<HTMLCanvasElement>("canvas.regional-detail"),
    );
    for (const tile of probe.tiles) tile.dataset.firstView = "yes";
    const extension = probe.contexts[0]?.getExtension("WEBGL_lose_context");
    if (!extension) throw Error("Cannot force context loss");
    extension.loseContext();
  });
  await expect
    .poll(() => page.evaluate(() => window.regionalGPUProbe.contexts[0].isContextLost()))
    .toBe(true);
  const box = await map.boundingBox();
  if (!box) throw Error("Missing map");
  await page.mouse.move(box.x + box.width * 0.85, box.y + box.height * 0.52);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width * 0.15, box.y + box.height * 0.52, { steps: 10 });
  await page.waitForTimeout(120);
  await page.mouse.up();
  await expect
    .poll(() => map.locator("canvas.regional-detail:not([data-first-view])").count(), {
      timeout: 4000,
    })
    .toBeGreaterThan(0);
  await page.waitForLoadState("networkidle");
  await expect(map.locator('.leaflet-tile-loaded img[src*="/map/region/"]')).toHaveCount(0);
  expect(await page.evaluate(() => window.regionalGPUProbe.contexts.length)).toBe(2);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect
    .poll(() =>
      page.evaluate(() =>
        window.regionalGPUProbe.tiles.every(
          (tile) => !tile.isConnected && tile.width === 0 && tile.height === 0,
        ),
      ),
    )
    .toBe(true);
});
