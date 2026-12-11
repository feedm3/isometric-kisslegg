import { devices, expect, test } from "@playwright/test";

test.use({ ...devices["Pixel 7"], browserName: "chromium", reducedMotion: "reduce" });

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    const draw = CanvasRenderingContext2D.prototype.drawImage;
    CanvasRenderingContext2D.prototype.drawImage = function (source, ...coordinates: number[]) {
      Reflect.apply(draw, this, [source, ...coordinates]);
      if (this.canvas.className !== "touch-backdrop") return;
      if (source instanceof HTMLImageElement && source.src.endsWith("/map/overview.webp")) {
        this.canvas.dataset.townImage = "true";
      }
      if (!(source instanceof ImageBitmap)) return;
      const town = document.querySelector<HTMLImageElement>(
        '.leaflet-overview-pane img[src$="/map/overview.webp"]',
      );
      if (!town?.naturalWidth || source.width !== town.naturalWidth) return;
      const sample = document.createElement("canvas");
      sample.width = sample.height = 8;
      const ctx = sample.getContext("2d", { willReadFrequently: true });
      if (!ctx) return;
      const pixels = (image: CanvasImageSource) => {
        ctx.clearRect(0, 0, 8, 8);
        ctx.drawImage(image, source.width / 2, source.height / 2, 8, 8, 0, 0, 8, 8);
        return ctx.getImageData(0, 0, 8, 8).data;
      };
      const actual = pixels(source);
      const expected = pixels(town);
      this.canvas.dataset.townMatches = String(actual.every((v, i) => v === expected[i]));
    };
  });
});

test("a map that opens in town paints the overview using its loaded image", async ({ page }) => {
  await page.goto("/?view=1941,1051,3");
  const canvas = page.locator(".touch-backdrop");
  await expect(canvas).toHaveAttribute("data-town-image", "true");
  const cachedReads = await page.evaluate(
    () =>
      performance
        .getEntriesByType("resource")
        .filter(
          (entry) =>
            entry.name.endsWith("/map/overview.webp") &&
            (entry as PerformanceResourceTiming).initiatorType === "fetch",
        ).length,
  );
  expect(cachedReads).toBe(0);
});

test("first reaching town after opening the map paints the original artwork from a bitmap", async ({
  page,
}) => {
  await page.goto("/?view=1046,-89,6");
  const canvas = page.locator(".touch-backdrop");
  await expect(canvas).toBeAttached();
  await expect(page.locator('.leaflet-overview-pane img[src$="/map/overview.webp"]')).toHaveCount(
    0,
  );
  const zoomOut = page.getByRole("button", { name: "Verkleinern", exact: true });
  for (let i = 0; i < 6; i++) await zoomOut.click();
  await expect(canvas).toHaveAttribute("data-town-matches", "true");
});
