import { devices, expect, test } from "@playwright/test";

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({ viewport, deviceScaleFactor, isMobile, hasTouch, userAgent });

function groundSample(node: HTMLCanvasElement, [x, y]: number[]) {
  const css = getComputedStyle(node),
    pose = new DOMMatrix(css.transform);
  const left = parseFloat(css.paddingLeft),
    top = parseFloat(css.paddingTop);
  const width = parseFloat(css.width) - 2 * left,
    height = parseFloat(css.height) - 2 * top;
  const col = Math.floor(((x - pose.e - left) * node.width) / width);
  const row = Math.floor(((y - pose.f - top) * node.height) / height);
  const alpha = node.getContext("2d")?.getImageData(col, row, 1, 1).data[3];
  return { alpha, density: node.width / width };
}

test("close station loads visible models and resolves new roof detail behind the station roof", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const assets = new Set<string>();
  page.on("request", (r) => {
    const path = new URL(r.url()).pathname;
    if (/\/map\/(vehicle-art\/(ice|bodo|arverio)-|station\/(track-detail-|platform-))/.test(path))
      assets.add(path);
  });
  await page.goto("/#region");
  await page.waitForLoadState("networkidle");
  expect(assets.size).toBe(0);
  await page.goto("/?view=1046,-89,6");
  const coach = page.locator('.train-car[data-route="ice"]').nth(2);
  await expect(coach).toBeInViewport();
  await expect
    .poll(() => coach.evaluate((node: HTMLCanvasElement) => node.width))
    .toBeGreaterThan(600);
  const witness = await coach.evaluate(groundSample, [1046.5, -89.25]);
  expect(witness.alpha).toBe(0);
  expect(witness.density).toBeGreaterThanOrEqual(15.9);
  await page.waitForLoadState("networkidle");
  expect([...assets].filter((p) => p.includes("vehicle-art")).length).toBeLessThan(12);
  expect([...assets].filter((p) => p.includes("track-detail")).length).toBeLessThan(8);
  const bytes = await page.evaluate(() =>
    performance
      .getEntriesByType("resource")
      .filter((r) =>
        /\/map\/(vehicle-art\/(ice|bodo|arverio)-|station\/(track-detail-|platform-))/.test(r.name),
      )
      .reduce((n, r) => n + (r as PerformanceResourceTiming).encodedBodySize, 0),
  );
  expect(bytes).toBeGreaterThan(0);
  expect(bytes).toBeLessThan(180 * 1024);
  console.log("Close station on iPhone viewport", { files: assets.size, bytes, ...witness });
  // The station canopy hides the grilles on the previous coach. The preceding
  // coach exposes the grilles in the same paused platform call.
  await page.goto("/?view=974,-72,6");
  const clearCoach = page.locator('.train-car[data-route="ice"]').nth(1);
  await expect(clearCoach).toBeInViewport();
  await expect
    .poll(() =>
      clearCoach.evaluate((node: HTMLCanvasElement) => {
        const rgba = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
        if (!rgba) throw Error("No train canvas");
        let vents = 0;
        for (let i = 0; i < rgba.length; i += 4)
          if (rgba[i] === 100 && rgba[i + 1] === 115 && rgba[i + 2] === 116 && rgba[i + 3] === 255)
            vents++;
        return vents;
      }),
    )
    .toBeGreaterThan(20);
  // At this roof-edge sample the 2x silhouette covers only 19% of the
  // pixel. The surveyed foreground is clear and the 16x surface is opaque.
  expect((await clearCoach.evaluate(groundSample, [962.66564, -76.74271])).alpha).toBe(255);
  await page.locator(".map-canvas").screenshot({ path: info.outputPath("station-close.png") });
});

test("the moving bodo train keeps its fine yellow roof edge while passing behind a roof", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // The regional train opens on its approach, still 55 m short of its platform call.
  await page.goto("/?view=1273,-159,6");
  const coach = page.locator('.train-car[data-route="bodo"]').first();
  await expect(coach).toBeInViewport();
  await expect
    .poll(() => coach.evaluate((c) => (c as HTMLCanvasElement).width))
    .toBeGreaterThan(600);
  // Previously the coarse silhouette reduced this clear yellow edge to 12% alpha.
  expect((await coach.evaluate(groundSample, [1292.92861, -170.21875])).alpha).toBe(255);
  expect((await coach.evaluate(groundSample, [1252.89736, -150.75])).alpha).toBe(0);
});

test("close town streets fetch the visible walker's gait and car headings", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // A paused car and a mapped walker share this Schloßstraße view.
  await page.goto("/?view=1833,1105,6");
  const cars = page.locator("canvas.vehicle:visible");
  const walker = page.locator('canvas.walker[data-route="schlossstrasse-centre"]');
  await expect
    .poll(() =>
      cars.evaluateAll((nodes) => Math.max(...nodes.map((n) => (n as HTMLCanvasElement).width))),
    )
    .toBeGreaterThan(36);
  await expect.poll(() => walker.evaluate((c: HTMLCanvasElement) => c.height)).toBeGreaterThan(23);
});

test("mobile close-ups load local school scenery, cyclist poses and mallard headings", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [view, folder, actor, baseCell] of [
    ["3147,896,6", "schoolyard-close", '.schoolyard-person[data-route="climb-1"]', 66],
    ["112,354,6", "cycling-close", '.cycling-lesson[data-route="child-1"]', 64],
    ["1620,784,6", "duck-art", '.pond-duck[data-route="mallard-1"]', 64],
  ] as const) {
    await page.goto(`/?view=${view}`);
    const canvas = page.locator(actor);
    await expect(canvas).toBeInViewport();
    await expect
      .poll(() => canvas.evaluate((node: HTMLCanvasElement) => node.height))
      .toBeGreaterThan(baseCell);
    if (folder === "duck-art") continue;
    const decor = page.locator(`img.scene-decor-tile[src*="/${folder}/"]`);
    await expect.poll(() => decor.count()).toBeGreaterThan(0);
    expect(await decor.count()).toBeLessThan(12);
    await expect
      .poll(() =>
        decor.evaluateAll((nodes) =>
          nodes.every((node) => (node as HTMLImageElement).naturalWidth > 0),
        ),
      )
      .toBe(true);
  }
});
