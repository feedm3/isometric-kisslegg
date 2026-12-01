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
      map.locator('.leaflet-tile-loaded img[src^="/map/4/"]').evaluateAll((images, view) => {
        const tiles = images.map((image) => image.getBoundingClientRect());
        return [view.x - 100, view.x + view.width + 100].every((x) =>
          [view.y - 100, view.y + view.height + 100].every((y) =>
            tiles.some((r) => x >= r.left && x < r.right && y >= r.top && y < r.bottom),
          ),
        );
      }, box);
    await expect.poll(buffered).toBe(true);
    const overview = map.locator('img[src="/map/overview.webp"]');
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

test("the closest town view doubles the old maximum and retains two image samples per CSS pixel", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#palace");
  if ((page.viewportSize()?.width ?? 1440) < 760)
    await page.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
  const centreTile = (level: number) =>
    page.locator(`.leaflet-tile-loaded img[src^="/map/${level}/"]`).evaluateAll((nodes) => {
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
  const overview = page.locator('img[src="/map/overview.webp"]');
  await expect(overview).toBeVisible();
  const initial = await overview.evaluate((node) => node.getBoundingClientRect().width);
  const inward = page.getByRole("button", { name: "Vergrößern", exact: true });
  await inward.click();
  await expect.poll(() => centreTile(4)).toMatchObject({ width: 512, height: 512 });
  await expect(page.locator('img[src^="/map/5/"]')).toHaveCount(0);
  await page.waitForLoadState("networkidle");
  const decoded = await page
    .locator('.leaflet-tile-loaded img[src^="/map/4/"]')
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
  await expect(inward).toBeDisabled();
  await expect
    .poll(() => overview.evaluate((n) => n.getBoundingClientRect().width))
    .toBeCloseTo(initial * 4, -1);
  await expect.poll(() => centreTile(5)).toMatchObject({ width: 512, height: 512, samples: 2 });
});

test("an outer village reuses its native regional detail at the closest zoom", async ({ page }) => {
  const failures: string[] = [];
  page.on("response", (response) => {
    if (response.status() >= 400 && response.url().includes("/map/")) failures.push(response.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#burgermoos-stueble");
  const inward = page.getByRole("button", { name: "Vergrößern", exact: true });
  for (let i = 0; i < 4; i++) await inward.click();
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

  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(page.locator('.village-pin[title="Kißlegg"]')).toBeInViewport();
  await expect(page.locator(".leaflet-tile-loaded img").first()).toBeVisible();
});
