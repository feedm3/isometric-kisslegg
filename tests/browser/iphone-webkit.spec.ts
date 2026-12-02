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
test("maximum zoom paints Retina park guests, mixers and train carriages", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [view, selector, minimumWidth] of [
    ["693,-343,6", '.works-actor[data-route="fahrmischer"]', 180],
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
            const style = getComputedStyle(c);
            const contentWidth =
              ((c.offsetWidth -
                Number.parseFloat(style.paddingLeft) -
                Number.parseFloat(style.paddingRight)) *
                r.width) /
              c.offsetWidth;
            const mixerIsSharp =
              !c.matches(".works-actor") || c.width >= contentWidth * devicePixelRatio * 0.95;
            return (
              mixerIsSharp &&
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
    if (selector.includes("fahrmischer"))
      await page.screenshot({ path: test.info().outputPath("fahrmischer-retina.png") });
  }
});

test("the ASK 13 keeps its blue tips on both gold wings at maximum zoom", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=3937,10837,6");
  const plane = page.locator('.sailplane[data-model="ASK 13"]');
  // The scene creates its canvases after fetching and decoding the flight model.
  await plane.waitFor({ state: "attached" });
  await expect(plane).toBeInViewport();
  const pixels = await plane.evaluate((canvas: HTMLCanvasElement) => {
    const { width: w, height: h } = canvas;
    const rgba = canvas.getContext("2d")?.getImageData(0, 0, w, h).data;
    let gold = 0,
      farTip = 0,
      nearTip = 0;
    if (rgba)
      for (let i = 0; i < rgba.length; i += 4) {
        if (rgba[i + 3] !== 255) continue;
        const r = rgba[i],
          g = rgba[i + 1],
          b = rgba[i + 2];
        if (r > 200 && g > 125 && b < 110) gold++;
        const y = Math.floor(i / 4 / w) / h;
        if (r < 85 && g < 125 && b > 110) {
          if (y < 0.3) farTip++;
          if (y > 0.67) nearTip++;
        }
      }
    return { gold, farTip, nearTip };
  });
  expect(pixels.gold).toBeGreaterThan(5000);
  expect(Math.min(pixels.farTip, pixels.nearTip)).toBeGreaterThan(10);
  await page.screenshot({ path: info.outputPath("ask-13-retina.png") });
});

test("on iPhone an individual glider can be followed and dismissed by touch", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  await page.getByRole("button", { name: "Szenen", exact: true }).tap();
  await page
    .getByRole("list", { name: "Szenen" })
    .getByRole("button", { name: /^Twin Astir II Acro / })
    .tap();
  await expect(page.locator('.sailplane[data-model="Twin Astir II Acro"]')).toBeInViewport();
  await page.getByRole("button", { name: "Verkleinern" }).tap();
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  const follow = page.getByRole("button", { name: /^Twin Astir II Acro / });
  await page.getByRole("button", { name: "Orte", exact: true }).tap();
  await expect(page).toHaveURL(/#segelflug-twin-astir-ii-acro$/);
  await page.getByRole("button", { name: "Szenen", exact: true }).tap();
  await expect(follow).toHaveAccessibleName("Twin Astir II Acro Stopp");
  await expect(follow).toHaveAttribute("aria-pressed", "true");
  await follow.tap();
  await expect(follow).toHaveAttribute("aria-pressed", "false");
  await expect(page).toHaveURL(/\?view=[^#]+$/);
});
