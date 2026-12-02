import { devices, expect, test } from "@playwright/test";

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
test("maximum zoom paints Retina park guests and detailed train carriages", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [view, selector, minimumWidth] of [
    ["1936,1007,6", ".party-guest", 200],
    ["1046,-89,6", '.train-car[data-route="ice"]', 600],
  ] as const) {
    await page.goto(`/?view=${view}`);
    await expect(page.getByRole("button", { name: "Vergrößern" })).toBeDisabled();
    await expect
      .poll(async () =>
        page.locator(selector).evaluateAll((nodes, minWidth) => {
          return nodes.some((n) => {
            const c = n as HTMLCanvasElement;
            const r = c.getBoundingClientRect();
            return (
              !c.hidden &&
              c.width >= minWidth &&
              r.right > 0 &&
              r.left < innerWidth &&
              r.bottom > 0 &&
              r.top < innerHeight &&
              c
                .getContext("2d")
                ?.getImageData(0, 0, c.width, c.height)
                .data.some((v, i) => i % 4 === 3 && v === 255)
            );
          });
        }, minimumWidth),
      )
      .toBe(true);
  }
});
