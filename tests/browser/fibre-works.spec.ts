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

test("the fresh asphalt breaks open and the broom falls in the phone view", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(719990));
  await page.goto("/?view=1046,-89,6");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  const works = page.locator("canvas.fibre-works");
  await expect(works).toHaveCount(0);
  await page.goto("/#glasfaser");
  await expect(works).toHaveAttribute("data-phase", "719.99");
  await expect.poll(() => painted(works)).toBe(true);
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
      let pit = 0,
        left = Infinity,
        right = 0,
        top = Infinity,
        bottom = 0;
      for (let i = 0; i < data.length; i += 4) {
        const x = rect.x + ((i / 4) % node.width) * css;
        const y = rect.y + Math.floor(i / 4 / node.width) * css;
        if (x < 0 || x >= innerWidth || y < 0 || y >= innerHeight || data[i + 3] < 250) continue;
        if (data[i] === 65 && data[i + 1] === 46 && data[i + 2] === 38) pit++;
        // Only the wooden handle uses this colour.
        if (data[i] === 129 && data[i + 1] === 84 && data[i + 2] === 46) {
          left = Math.min(left, x);
          right = Math.max(right, x);
          top = Math.min(top, y);
          bottom = Math.max(bottom, y);
        }
      }
      return { pit: pit * css * css, width: right - left, height: bottom - top };
    });
  const proud = await detail();
  expect(proud.pit).toBe(0);
  expect(proud.height).toBeGreaterThan(24);
  await page.clock.setFixedTime(new Date(734500));
  await expect(works).toHaveAttribute("data-phase", "14.50");
  const fallen = await detail();
  expect(fallen.width).toBeGreaterThan(24);
  expect(fallen.height).toBeLessThan(fallen.width / 3);
  expect(fallen.pit).toBeGreaterThan(40);
  await page.clock.setFixedTime(new Date(740000));
  await expect(works).toHaveAttribute("data-phase", "20.00");
  expect((await detail()).pit).toBeGreaterThan(40);
  await page.clock.setFixedTime(new Date(742500));
  await expect(works).toHaveAttribute("data-phase", "22.50");
  expect((await detail()).pit).toBe(0);
  await page.clock.setFixedTime(new Date(734500));
  await page.goto("/?view=2369,1272,8");
  await expect.poll(() => painted(works)).toBe(true);
  expect((await detail()).pit).toBeGreaterThan(fallen.pit * 2);
  await page.emulateMedia({ reducedMotion: "reduce" });
  // Move past the whole 60 native pixel strip at maximum zoom.
  for (let i = 0; i < 6; i++) await page.keyboard.press("Shift+ArrowUp");
  await expect(works).toHaveAttribute("width", "0");
  for (let i = 0; i < 6; i++) await page.keyboard.press("Shift+ArrowDown");
  await expect.poll(() => painted(works)).toBe(true);
});
