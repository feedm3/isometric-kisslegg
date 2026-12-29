import { devices, expect, test } from "@playwright/test";
import site from "../../src/data/achweg.json";
import { painted, toggleMotion } from "./neighbourhood-helpers";
import { touch } from "./pinch";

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

test("the rooftop DJ stays painted through a pinch and sharpens on release", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(456_000));
  const loaded: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/achweg/")) loaded.push(request.url());
  });
  await page.goto("/?view=1046,-89,6");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  expect(loaded).toEqual([]);

  const setting = page.locator('img[src$="/map/achweg/setting.svg"]');
  const party = page.locator("canvas.achweg-party");
  await page.goto("/?view=2161,1580,3.25");
  await expect(setting).toBeInViewport({ ratio: 0.9 });
  await expect.poll(() => painted(party)).toBe(true);
  expect(loaded.some((url) => url.includes("/_atlas/") && url.endsWith("/setting.svg"))).toBe(true);
  const buffer = () => party.evaluate((node: HTMLCanvasElement) => node.width);
  const screenWidth = () => party.evaluate((node) => node.getBoundingClientRect().width);
  const base = await buffer();
  await touch(page, "touchstart", 20);
  await touch(page, "touchmove", 120);
  await expect.poll(screenWidth).toBeGreaterThan(220);
  await page.clock.setFixedTime(new Date(456_250));
  await expect(party).toHaveAttribute("data-phase", "456.25");
  expect(await buffer()).toBe(base);
  expect(await painted(party)).toBe(true);
  await touch(page, "touchend", 0);
  await expect.poll(buffer).toBeGreaterThan(base);
  expect(await painted(party)).toBe(true);

  // The roof is at the right edge after the off-centre pinch. Moving
  // farther west should release just the party and keep the street.
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.keyboard.press("Shift+ArrowLeft");
  await expect(party).toHaveAttribute("width", "0");
  await expect(setting).toBeInViewport();
  await page.keyboard.press("Shift+ArrowRight");
  await expect.poll(() => painted(party)).toBe(true);
});

test("the guide frames the duck, the roof stays closed and motion rejoins live time", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(719_990));
  await page.goto("/#hausparty-am-achweg");
  const party = page.locator("canvas.achweg-party");
  await expect(party).toBeInViewport({ ratio: 0.99 });
  await expect(party).toHaveAttribute("data-phase", "719.99");
  const pose = () => party.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  // The actual yellow body should be easy to spot on the phone, even without notes.
  const yellowWidth = await party.evaluate((node: HTMLCanvasElement) => {
    const { width, height } = node;
    const pixels = node.getContext("2d")?.getImageData(0, 0, width, height).data;
    if (!pixels) throw Error("No 2D context");
    let left = width;
    let right = 0;
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i] < 240 || pixels[i + 1] < 175 || pixels[i + 2] > 100 || pixels[i + 3] < 250)
        continue;
      const x = (i / 4) % width;
      left = Math.min(left, x);
      right = Math.max(right, x);
    }
    return ((right - left) * node.getBoundingClientRect().width) / width;
  });
  expect(yellowWidth).toBeGreaterThan(90);
  const first = await pose();
  await page.clock.setFixedTime(new Date(720_010));
  await expect(party).toHaveAttribute("data-phase", "0.01");
  const second = await pose();
  expect(second).not.toEqual(first);
  await toggleMotion(page);
  await page.clock.setFixedTime(new Date(721_250));
  expect(await pose()).toEqual(second);
  await toggleMotion(page);
  await expect(party).toHaveAttribute("data-phase", "1.25");
  expect(await pose()).not.toEqual(second);

  await page.goto("/?view=2193,1536,8");
  await expect.poll(() => painted(party)).toBe(true);
  const roof = page.locator('img[src$="/map/achweg/roofs.svg"]');
  await expect(roof).toBeInViewport();
  const roofPoint = await roof.evaluate((node, site) => {
    const rect = node.getBoundingClientRect();
    const scale = rect.width / (site.bounds[2] - site.bounds[0]);
    return rect.top + (site.opaqueRoofWitness[1] - site.bounds[1]) * scale;
  }, site);
  expect(await party.evaluate((node) => node.getBoundingClientRect().bottom)).toBeLessThan(
    roofPoint,
  );
});
