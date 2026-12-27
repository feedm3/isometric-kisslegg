import { devices, expect, test } from "@playwright/test";
import encounters from "../../src/data/encounters.json";

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({
  browserName: "webkit",
  channel: "",
  viewport,
  deviceScaleFactor,
  isMobile,
  hasTouch,
  userAgent,
});

for (const { id, title, point } of encounters) {
  test(`${id} has painted, tappable Retina artwork`, async ({ page }, info) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(new Date(1_500));
    await page.goto(`/?view=${point.join(",")},6`);
    const actors = page.locator(`canvas[data-map-activity="${id}"]`);
    const artwork = id === "wald-dinos" ? page.locator('canvas[data-route="t-rex"]') : actors;
    await expect
      .poll(() =>
        artwork.evaluate(
          (canvas: HTMLCanvasElement) => canvas.width / canvas.getBoundingClientRect().width,
        ),
      )
      .toBeCloseTo(id === "flunkyball" ? 1 : 1.5, 1);
    await page.waitForLoadState("networkidle");
    const box = await artwork.boundingBox();
    if (!box) throw Error(`Missing ${id} artwork`);
    await page.screenshot({
      path: info.outputPath(`${id}.png`),
      clip: {
        x: box.x - 36,
        y: box.y - 36,
        width: box.width + 72,
        height: box.height + 72,
      },
    });
    const tap = await artwork.evaluate((canvas: HTMLCanvasElement) => {
      const data = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
      if (!data) throw Error("Canvas unavailable");
      const alpha = data.findIndex((value, index) => index % 4 === 3 && value === 255);
      if (alpha < 0) throw Error("Transparent miniature");
      const pixel = Math.floor(alpha / 4);
      return [
        (pixel % canvas.width) / canvas.width,
        Math.floor(pixel / canvas.width) / canvas.height,
      ];
    });
    await page.touchscreen.tap(box.x + tap[0] * box.width, box.y + tap[1] * box.height);
    await expect(page.locator(".discovery-caption")).toContainText(title);
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
    if (id === "der-biber-sitzt-am-laengeren-hebel") {
      await expect(artwork).toBeInViewport({ ratio: 0.99 });
    }
    if (["regenbogen", "karottenflitzer", "feuerwehr"].includes(id)) {
      await expect(artwork).toBeInViewport({ ratio: 0.99 });
      if (id === "feuerwehr") {
        await expect(page.locator('canvas[data-route="feuerwehr-lf20"]')).toBeInViewport({
          ratio: 0.99,
        });
      }
    }
    if (id === "wald-dinos") {
      await expect(actors).toHaveCount(10);
      for (const animal of await actors.all()) await expect(animal).toBeInViewport({ ratio: 0.99 });
    }
  });
}
