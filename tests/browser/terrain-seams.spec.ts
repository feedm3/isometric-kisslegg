import { expect, type Page, test } from "@playwright/test";

test("the sky does not show through town tile joins at fractional zoom", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=1838,1016,3.5");
  const tile = (x: number, y: number) =>
    page.locator(`.leaflet-tile-loaded:has(img[src$="/map/4/${x}/${y}.webp"])`);
  for (const x of [13, 14]) {
    for (const y of [7, 8]) await expect(tile(x, y)).toBeVisible();
  }
  const corner = await tile(14, 8).boundingBox();
  if (!corner) throw Error("Missing town tile");
  expect(corner.width).toBeCloseTo(256 / Math.SQRT2, 1);
  await expectOpaqueJoin(page, corner);
});

for (const deviceScaleFactor of [1, 2]) {
  test.describe(`regional grid at ${deviceScaleFactor}×`, () => {
    test.use({ deviceScaleFactor });
    test("regional canvases hide the sky where four nursery tiles meet", async ({ page }) => {
      await page.setViewportSize({ width: 390, height: 785 });
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.goto("/?view=11008,4544,5.5");
      const tiles = page.locator(".leaflet-tile-loaded canvas.regional-detail");
      await expect(tiles.first()).toBeVisible();
      await expect(page.locator(".leaflet-tile:not(.leaflet-tile-loaded)")).toHaveCount(0);
      const corner = await tiles.evaluateAll((nodes) => {
        const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
        if (!map) throw Error("Missing map canvas");
        const bounds = nodes.map((node) => {
          if (!node.parentElement) throw Error("Detached survey canvas");
          return node.parentElement.getBoundingClientRect();
        });
        const tile = bounds.find(
          ({ x, y }) =>
            Math.abs(x - map.left - map.width / 2) < 3 &&
            Math.abs(y - map.top - map.height / 2) < 3,
        );
        if (!tile) throw Error("Missing regional tile intersection");
        const joins = bounds.filter(
          ({ left, top, right, bottom }) =>
            left <= tile.x + 1 && right >= tile.x - 1 && top <= tile.y + 1 && bottom >= tile.y - 1,
        );
        return { x: tile.x, y: tile.y, width: tile.width, count: joins.length };
      });
      expect(corner.count).toBe(4);
      expect(corner.width).toBeCloseTo(256 / Math.SQRT2, 1);
      await expectOpaqueJoin(page, corner);
    });
  });
}

async function expectOpaqueJoin(page: Page, corner: { x: number; y: number }) {
  // Isolate the actual terrain. Changing the colour behind it reveals
  // translucent seams even on a road or roof with a similar colour.
  await page.addStyleTag({
    content: `
      .map-canvas > :not(.leaflet-map-pane),
      .leaflet-map-pane > :not(.leaflet-tile-pane),
      .leaflet-tile-pane > :not(:first-child) { display: none !important }
    `,
  });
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
}
