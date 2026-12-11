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

test("the encounters have painted, tappable Retina artwork", async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(1_500));
  for (const { id, title, point } of encounters) {
    await page.goto(`/?view=${point.join(",")},6`);
    const artwork = page.locator(`canvas[data-map-activity="${id}"]`);
    await expect
      .poll(() =>
        artwork.evaluate(
          (canvas: HTMLCanvasElement) => canvas.width / canvas.getBoundingClientRect().width,
        ),
      )
      .toBeCloseTo(1.5, 1);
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
  }
});
