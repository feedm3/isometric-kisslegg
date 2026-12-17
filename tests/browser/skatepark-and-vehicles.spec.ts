import { expect, test } from "@playwright/test";
import { painted } from "./neighbourhood-helpers";

test("the full skateboard run fits on a narrow phone even at the turnaround", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/#skatepark");
  // The canvas spans all 48 poses. At second zero the terrier is at the far left.
  const run = page.locator('canvas[data-map-activity="skatepark"]');
  await expect.poll(() => painted(run)).toBe(true);
  await expect(run).toBeInViewport({ ratio: 1 });
});

test("transparent corners of large sites need no base image or detail", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    if (/\/map\/(solar-field|vehicle-yard)\//.test(request.url())) requests.push(request.url());
  });
  for (const view of ["7300,500,8", "7560,4500,8"]) {
    await page.goto(`/?view=${view}`);
    await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
    await page.waitForLoadState("networkidle");
    expect(requests).toEqual([]);
  }
});

for (const [site, view, colour] of [
  ["skatepark", "4958,904", [56, 125, 133]], // Quarter pipe side
  ["vehicle-yard", "7307.64,4618.31", [176, 90, 73]], // Red car roof
] as const) {
  test(`${site} loads on approach and paints the close view`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const requests: string[] = [];
    page.on("request", (request) => {
      if (request.url().includes(`/map/${site}/`)) requests.push(request.url());
    });
    const base = page.locator(`img[src$="/${site}/base.webp"]`);
    const tiles = page.locator(`img.scene-decor-tile[src*="/${site}/"]`);

    await page.goto("/");
    await page.waitForLoadState("networkidle");
    expect(requests).toEqual([]);

    await page.goto(`/?view=${view},3`);
    await expect(base).toBeInViewport();
    await expect(tiles).toHaveCount(0);

    await page.goto(`/?view=${view},8`);
    await expect(tiles.first()).toBeVisible();
    await expect(base).toBeHidden();
    expect(await tiles.count()).toBeLessThanOrEqual(4);
    expect(requests.every((url) => /\/_atlas\/[a-f0-9]+\/map\//.test(url))).toBe(true);
    const painted = await tiles.evaluateAll((images, [r, g, b]) => {
      const canvas = document.createElement("canvas");
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw Error("Missing 2D context");
      ctx.imageSmoothingEnabled = false;
      for (const image of images) {
        const { x, y, width, height } = image.getBoundingClientRect();
        ctx.drawImage(image as HTMLImageElement, x, y, width, height);
      }
      const { data } = ctx.getImageData(0, 0, canvas.width, canvas.height);
      let count = 0;
      for (let i = 0; i < data.length; i += 4) {
        if (data[i] === r && data[i + 1] === g && data[i + 2] === b && data[i + 3] === 255) count++;
      }
      return count;
    }, colour);
    expect(painted).toBeGreaterThan(500);
  });
}
