import { expect, type Page } from "@playwright/test";
import atlas from "../../src/data/atlas.json";
import footprint from "../../src/data/footprint.json";

// Measure the artwork under the center of the actual map pane, independently of the URL.
export async function renderedView(page: Page) {
  return page
    .locator('.leaflet-overview-pane img[src$="overview.webp"]')
    .first()
    .evaluate(
      (image, { region, town }) => {
        const [west, north, east] = image.getAttribute("src")?.endsWith("/map/overview.webp")
          ? town
          : region;
        const art = image.getBoundingClientRect();
        const pane = image.closest(".map-canvas")?.getBoundingClientRect();
        if (!pane) throw Error("Map pane missing");
        const scale = art.width / (east - west);
        return {
          x: west + (pane.x + pane.width / 2 - art.x) / scale,
          y: north + (pane.y + pane.height / 2 - art.y) / scale,
          scale,
        };
      },
      { region: footprint.bounds, town: [0, 0, atlas.width] },
    );
}

export async function expectSameView(
  page: Page,
  expected: Awaited<ReturnType<typeof renderedView>>,
) {
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect
    .poll(async () => {
      const view = await renderedView(page);
      if (Math.abs(view.scale - expected.scale) > 0.001) return Infinity;
      return Math.hypot(view.x - expected.x, view.y - expected.y) * expected.scale;
    })
    .toBeLessThan(2);
}
