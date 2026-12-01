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
test("maximum zoom paints Retina park guests and detailed train carriages", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [view, selector, name, minimumWidth] of [
    ["1936,1007,6", ".party-guest", "park", 200],
    ["1046,-89,6", '.train-car[data-route="ice"]', "station", 600],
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
    await page.waitForLoadState("networkidle");
    await page.locator(".map-canvas").screenshot({ path: info.outputPath(`iphone-${name}.png`) });
  }
});

test("the blue regional train resolves its livery in a station-wide mobile view", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=846,-75,4.5");
  const cars = page.locator('.train-car[data-route="arverio"]:visible');
  await expect(cars.first()).toBeInViewport();
  await expect
    .poll(() =>
      cars.evaluateAll((nodes) =>
        nodes.some((node) => {
          const c = node as HTMLCanvasElement;
          const rgba = c.getContext("2d")?.getImageData(0, 0, c.width, c.height).data;
          if (!rgba || c.width < 150) return false;
          let blue = 0;
          for (let i = 0; i < rgba.length; i += 4) {
            if (rgba[i + 3] > 200 && rgba[i + 2] > rgba[i] + 45 && rgba[i + 1] > rgba[i] + 25)
              blue++;
          }
          return blue > 80;
        }),
      ),
    )
    .toBe(true);
  await page.waitForLoadState("networkidle");
  await page.locator(".map-canvas").screenshot({ path: info.outputPath("iphone-arverio.png") });
});
