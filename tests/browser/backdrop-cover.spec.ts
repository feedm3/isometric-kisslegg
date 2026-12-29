import { devices, expect, type Page, test } from "@playwright/test";

test.use({ ...devices["Pixel 7"], browserName: "chromium", reducedMotion: "reduce" });

async function openTown(page: Page, rejectTown = false) {
  await page.addInitScript((reject) => {
    const decode = HTMLImageElement.prototype.decode;
    HTMLImageElement.prototype.decode = async function () {
      await decode.call(this);
      if (this.src.endsWith("/map/region-overview.webp")) this.dataset.decoded = "true";
      if (reject && this.src.endsWith("/map/overview.webp"))
        throw new DOMException("Decoder unavailable", "EncodingError");
    };
  }, rejectTown);
  // Just inside the northern edge. The region must already be prepared for
  // a zoom out, even while the opaque town covers the entire phone screen.
  await page.goto("/?view=1941,490,3");
  const region = page.locator('.leaflet-overview-pane img[src$="/map/region-overview.webp"]');
  await expect(region).toHaveAttribute("data-decoded", "true");
}

// Inspect one complete repaint, even when the map has already stopped moving.
function repaint(page: Page) {
  return page.locator(".touch-backdrop").evaluate((canvas: HTMLCanvasElement) => {
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Missing touch backdrop");
    const layers: string[] = [];
    const { fillRect, drawImage } = ctx;
    ctx.fillRect = (...args) => {
      layers.push("sky");
      fillRect.apply(ctx, args);
    };
    ctx.drawImage = (source, ...args: number[]) => {
      layers.push(
        source instanceof HTMLImageElement ? (source.src.split("/").pop() ?? "") : "bitmap",
      );
      Reflect.apply(drawImage, ctx, [source, ...args]);
    };
    try {
      canvas.dispatchEvent(new Event("contextrestored"));
      return layers;
    } finally {
      ctx.fillRect = fillRect;
      ctx.drawImage = drawImage;
    }
  });
}

const townOnly = ["overview.webp"];
const withRegion = ["sky", "region-overview.webp", "overview.webp"];

test("the opaque town saves two full-screen draws until its edge comes into view", async ({
  page,
}) => {
  await openTown(page);
  await expect.poll(() => repaint(page)).toEqual(townOnly);
  const town = page.locator('.leaflet-overview-pane img[src$="/map/overview.webp"]');
  const opaque = await town.evaluate((image: HTMLImageElement) => {
    const canvas = document.createElement("canvas");
    canvas.width = image.naturalWidth;
    canvas.height = image.naturalHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Missing canvas");
    ctx.drawImage(image, 0, 0);
    const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
    for (let i = 3; i < pixels.length; i += 4) if (pixels[i] !== 255) return false;
    return true;
  });
  expect(opaque).toBe(true);

  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect.poll(() => repaint(page)).toEqual(withRegion);
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await expect.poll(() => repaint(page)).toEqual(townOnly);
});

test("a drawable town with a failed decode retains both fallback layers", async ({ page }) => {
  await openTown(page, true);
  await expect.poll(() => repaint(page)).toEqual(withRegion);
});
