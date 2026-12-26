import { expect, test } from "@playwright/test";

test("the sky does not show through town tile joins at fractional zoom", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=1838,1016,3.5");
  const tile = (x: number, y: number) =>
    page.locator(`.leaflet-tile-loaded:has(img[src$="/map/4/${x}/${y}.webp"])`);
  for (const x of [13, 14]) {
    for (const y of [7, 8]) await expect(tile(x, y)).toBeVisible();
  }
  // Isolate the actual terrain. Changing the colour behind it reveals
  // translucent seams even on a road or roof with a similar colour.
  await page.addStyleTag({
    content: `
      .map-canvas > :not(.leaflet-map-pane),
      .leaflet-map-pane > :not(.leaflet-tile-pane),
      .leaflet-tile-pane > :not(:first-child) { display: none !important }
    `,
  });
  const corner = await tile(14, 8).boundingBox();
  if (!corner) throw Error("Missing town tile");
  expect(corner.width).toBeCloseTo(256 / Math.SQRT2, 1);
  const clip = {
    x: Math.round(corner.x) - 64,
    y: Math.round(corner.y) - 64,
    width: 128,
    height: 128,
  };
  const captures = [];
  for (const colour of ["black", "white"]) {
    await page.locator(".map-canvas").evaluate((map, value) => {
      (map as HTMLElement).style.backgroundColor = value;
    }, colour);
    captures.push((await page.screenshot({ clip, animations: "disabled" })).toString("base64"));
  }
  const changed = await page.evaluate(async (images) => {
    const canvas = document.createElement("canvas");
    const ctx = canvas.getContext("2d");
    if (!ctx) throw Error("Missing capture decoder");
    const pixels = [];
    for (const data of images) {
      const image = new Image();
      image.src = `data:image/png;base64,${data}`;
      await image.decode();
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      ctx.drawImage(image, 0, 0);
      pixels.push(ctx.getImageData(0, 0, canvas.width, canvas.height).data);
    }
    let count = 0;
    for (let i = 0; i < pixels[0].length; i += 4) {
      if (Math.abs(pixels[0][i] - pixels[1][i]) > 10) count++;
    }
    return count;
  }, captures);
  // A few antialiased corner pixels are harmless. A line spans 128 pixels.
  expect(changed).toBeLessThan(8);
});
