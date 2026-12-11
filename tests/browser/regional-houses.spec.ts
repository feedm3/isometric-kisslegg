import { expect, test } from "@playwright/test";

test.use({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true });

test("the upper window on the Burgermoos house has two panes, a mullion and a sill", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=-4907,4732,6");
  const tiles = page.locator(".leaflet-tile-loaded canvas.regional-detail");
  // The upper middle window of LoD2 building 984863059 lies in one 32 × 32
  // native pixel tile. Read its own artwork to exclude transient actors.
  await expect
    .poll(() =>
      tiles.evaluateAll((nodes) => {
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
        const colour = (x: number, y: number) =>
          Array.from(
            ctx.getImageData((x + 4928) * scale, (y - 4704) * scale, 1, 1).data.slice(0, 3),
          );
        return {
          plaster: colour(-4912.49, 4731.82),
          left: colour(-4908.5, 4731.77),
          mullion: colour(-4906.98, 4731.74),
          right: colour(-4905.46, 4731.71),
          sill: colour(-4908.5, 4734.14),
        };
      }),
    )
    // Independent 16× Python raster samples. Allow minor rounding of
    // the packed wall colour and the hardware's framebuffer conversion.
    .toEqual({
      plaster: rgb(219, 218, 202),
      left: rgb(91, 111, 119),
      mullion: rgb(208, 207, 192),
      right: rgb(98, 120, 129),
      sill: rgb(247, 246, 229),
    });
});

function rgb(...values: number[]) {
  return values.map((value) => expect.closeTo(value, -1));
}
