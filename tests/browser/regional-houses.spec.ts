import { expect, type Page, test } from "@playwright/test";

test.use({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true });

// Read the centre tile's own artwork to exclude transient actors. The samples
// are in native map coordinates from independent 16× Python raster renders.
async function sampleTile(
  page: Page,
  x: number,
  y: number,
  samples: Record<string, [number, number]>,
) {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`/?view=${x},${y},6`);
  const tiles = page.locator(".leaflet-tile-loaded canvas.regional-detail");
  return expect.poll(() =>
    tiles.evaluateAll(
      (nodes, { x, y, samples }) => {
        const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
        if (!view) return null;
        const cx = view.left + view.width / 2;
        const cy = view.top + view.height / 2;
        const tile = nodes.find((node) => {
          const r = node.getBoundingClientRect();
          return r.left <= cx && cx < r.right && r.top <= cy && cy < r.bottom;
        });
        if (!(tile instanceof HTMLCanvasElement)) return null;
        const ctx = tile.getContext("2d");
        if (!ctx) throw Error("Missing regional canvas");
        const scale = tile.width / 32;
        const left = Math.floor(x / 32) * 32;
        const top = Math.floor(y / 32) * 32;
        return Object.fromEntries(
          Object.entries(samples).map(([name, [u, v]]) => [
            name,
            Array.from(
              ctx.getImageData((u - left) * scale, (v - top) * scale, 1, 1).data.slice(0, 3),
            ),
          ]),
        );
      },
      { x, y, samples },
    ),
  );
}

test("the upper window on the Burgermoos house has two panes, a mullion and a sill", async ({
  page,
}) => {
  // Upper middle window of LoD2 building 984863059.
  const window = await sampleTile(page, -4907, 4732, {
    plaster: [-4912.49, 4731.82],
    left: [-4908.5, 4731.77],
    mullion: [-4906.98, 4731.74],
    right: [-4905.46, 4731.71],
    sill: [-4908.5, 4734.14],
  });
  await window.toEqual({
    plaster: rgb(219, 218, 202),
    left: rgb(91, 111, 119),
    mullion: rgb(208, 207, 192),
    right: rgb(98, 120, 129),
    sill: rgb(247, 246, 229),
  });
});

test("roof fields in Zaisenhofen retain their dividers and exposed roof seams", async ({
  page,
}) => {
  // LoD2 building 2153405118. Three samples cross a divider and its
  // highlight. The last two lie on a strip of the uncovered flat roof.
  const hall = await sampleTile(page, 7132, 3442, {
    glass: [7105.25, 3433.125],
    divider: [7107.375, 3433.125],
    highlight: [7109.5, 3433.125],
    seam: [7105.625, 3442.125],
    roof: [7110.25, 3445.125],
  });
  await hall.toEqual({
    glass: rgb(61, 78, 100),
    divider: rgb(105, 135, 172),
    highlight: rgb(69, 89, 113),
    seam: rgb(149, 146, 133),
    roof: rgb(163, 160, 146),
  });
});

// Allow minor rounding of the packed colour and framebuffer conversion.
function rgb(...values: number[]) {
  return values.map((value) => expect.closeTo(value, -1));
}
