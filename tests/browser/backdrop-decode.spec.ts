import { devices, expect, test } from "@playwright/test";

test.use({ ...devices["iPhone 13"], browserName: "webkit", channel: "", reducedMotion: "reduce" });

test("the touch fallback keeps painting the region while the town image decodes", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "createImageBitmap", { value: undefined });
    const ready = new Promise<void>((resolve) =>
      window.addEventListener("town-decoded", () => resolve(), { once: true }),
    );
    const decode = HTMLImageElement.prototype.decode;
    HTMLImageElement.prototype.decode = async function () {
      await decode.call(this);
      if (this.src.endsWith("/map/overview.webp")) {
        this.dataset.attempts = String(Number(this.dataset.attempts ?? 0) + 1);
        await ready;
        throw new DOMException("Decoder unavailable", "EncodingError");
      }
    };
    const draw = CanvasRenderingContext2D.prototype.drawImage;
    CanvasRenderingContext2D.prototype.drawImage = function (image, ...coordinates: number[]) {
      if (this.canvas.className === "touch-backdrop" && image instanceof HTMLImageElement) {
        if (image.src.endsWith("/map/overview.webp")) this.canvas.dataset.townPainted = "true";
        if (image.src.endsWith("/map/region-overview.webp")) {
          this.canvas.dataset.regionPaints = String(
            Number(this.canvas.dataset.regionPaints ?? 0) + 1,
          );
        }
      }
      Reflect.apply(draw, this, [image, ...coordinates]);
    };
  });

  await page.goto("/?view=1046,-89,6");
  const fallback = page.locator(".touch-backdrop");
  await expect(fallback).toHaveAttribute("data-region-paints", /[1-9]/);
  const zoomOut = page.getByRole("button", { name: "Verkleinern", exact: true });
  for (let i = 0; i < 6; i++) await zoomOut.click();
  const town = page.locator('.leaflet-overview-pane img[src$="/map/overview.webp"]');
  await expect
    .poll(() => town.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0))
    .toBe(true);
  const paints = await fallback.getAttribute("data-region-paints");
  await zoomOut.click();
  await expect(fallback).not.toHaveAttribute("data-region-paints", paints ?? "");
  await expect(fallback).not.toHaveAttribute("data-town-painted", "true");
  await page.evaluate(() => window.dispatchEvent(new Event("town-decoded")));
  await expect(fallback).toHaveAttribute("data-town-painted", "true");
  await zoomOut.click();
  await expect(town).toHaveAttribute("data-attempts", "1");
});
