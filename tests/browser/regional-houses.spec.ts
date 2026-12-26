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

test("the stop outside town shows its green H, yellow disc, pole and timetable", async ({
  page,
}) => {
  // Boarding platform 389498448. These narrow details must survive the
  // journey from survey height through the mesh pack to a mobile tile.
  const stop = await sampleTile(page, 6996, 2954, {
    letter: [6995.4688, 2949.9062],
    disc: [6995.8438, 2949.4688],
    post: [6995.8438, 2950.9062],
    timetable: [6995.4688, 2952.2812],
  });
  await stop.toEqual({
    letter: rgb(38, 102, 76),
    disc: rgb(247, 217, 90),
    post: rgb(91, 97, 91),
    timetable: rgb(230, 220, 192),
  });
});

test("light and dark field rows at Straßburg remain distinct on a phone", async ({ page }) => {
  // Cross two runs and the surrounding green on the way towards the road.
  const field = await sampleTile(page, 2680, 4390, {
    above: [2685, 4386.625],
    hollow: [2685, 4395.5],
    between: [2685, 4402.875],
    ridge: [2685, 4408.625],
    below: [2685, 4414.625],
  });
  await field.toEqual({
    above: rgb(149, 178, 97),
    hollow: rgb(136, 168, 89),
    between: rgb(150, 179, 98),
    ridge: rgb(165, 190, 115),
    below: rgb(150, 179, 98),
  });
});

// Allow minor rounding of the packed colour and framebuffer conversion.
function rgb(...values: number[]) {
  return values.map((value) => expect.closeTo(value, -1));
}
