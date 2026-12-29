import { devices, expect, test } from "@playwright/test";
import { painted, toggleMotion } from "./neighbourhood-helpers";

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

test("the Löhleweg site has a sharp excavator and a visible plan on a phone", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(719990));
  await page.goto("/?view=1046,-89,6");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  const works = page.locator("canvas.fibre-works");
  await expect(works).toHaveCount(0);
  await page.goto("/#glasfaser");
  await expect(works).toHaveAttribute("data-phase", "719.99");
  await expect.poll(() => painted(page.locator(".fibre-site"))).toBe(true);
  const picture = () => works.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  await page.clock.setFixedTime(new Date(720010));
  await expect(works).toHaveAttribute("data-phase", "0.01");
  await toggleMotion(page);
  const paused = await picture();
  await page.clock.setFixedTime(new Date(749000));
  // Let the shared 24 Hz scene timer run while the clock is frozen.
  await page.waitForTimeout(170);
  await expect(works).toHaveAttribute("data-phase", "0.01");
  expect(await picture()).toEqual(paused);
  await toggleMotion(page);
  await expect(works).toHaveAttribute("data-phase", "29.00");
  const detail = () =>
    works.evaluate((node: HTMLCanvasElement) => {
      const rect = node.getBoundingClientRect();
      const data = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
      if (!data) throw Error("No works canvas");
      const css = rect.width / node.width;
      let yellow = 0,
        plan = 0,
        top = Infinity,
        bottom = 0;
      for (let i = 0; i < data.length; i += 4) {
        const x = rect.x + ((i / 4) % node.width) * css;
        const y = rect.y + Math.floor(i / 4 / node.width) * css;
        if (x < 0 || x >= innerWidth || y < 0 || y >= innerHeight || data[i + 3] < 250) continue;
        if (data[i] === 255 && data[i + 1] === 205 && data[i + 2] === 71) yellow++;
        if (data[i] === 255 && data[i + 1] === 245 && data[i + 2] === 219) plan++;
        // High-vis shirt of the worker at the garden fence.
        if (data[i] === 250 && data[i + 1] === 103 && data[i + 2] === 30 && x > innerWidth * 0.7) {
          top = Math.min(top, y);
          bottom = Math.max(bottom, y);
        }
      }
      return {
        yellow: yellow * css * css,
        plan: plan * css * css,
        vest: bottom - top,
      };
    });
  const guide = await detail();
  expect(guide.plan).toBeGreaterThan(65);
  expect(guide.yellow).toBeGreaterThan(70);
  expect(guide.vest).toBeGreaterThan(6);
  await page.goto("/?view=3515,1418,8");
  await expect.poll(() => painted(works)).toBe(true);
  const close = await detail();
  expect(close.yellow).toBeGreaterThan(guide.yellow * 4);
  expect(close.plan).toBeGreaterThan(guide.plan * 4);
  await page.emulateMedia({ reducedMotion: "reduce" });
  // Move past the whole 65 native pixel strip at maximum zoom.
  for (let i = 0; i < 6; i++) await page.keyboard.press("Shift+ArrowUp");
  await expect(works).toHaveAttribute("width", "0");
  for (let i = 0; i < 6; i++) await page.keyboard.press("Shift+ArrowDown");
  await expect.poll(() => painted(works)).toBe(true);
});
