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

test("the terrace party stays painted through a pinch and sharpens on release", async ({
  page,
}) => {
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
  await page.goto("/?view=2210,1562,2");
  const junction = page.locator('[data-scene-id="hausparty-am-achweg"]');
  await expect(junction).toHaveCSS("opacity", "1");
  await expect(junction.locator('img[src$="/map/achweg/roofs.svg"]')).toBeInViewport();
  await expect(setting).toBeInViewport();
  await expect(party).toHaveAttribute("width", "0");
  await page.goto("/?view=2161,1580,3.25");
  await expect(setting).toBeInViewport({ ratio: 0.9 });
  await expect(party).toHaveAttribute("width", "0");
  await page.goto("/?view=2189,1562,4");
  await expect.poll(() => painted(party)).toBe(true);
  expect(loaded.some((url) => url.includes("/_atlas/") && url.endsWith("/setting.svg"))).toBe(true);
  const buffer = () => party.evaluate((node: HTMLCanvasElement) => node.width);
  const screenWidth = () => party.evaluate((node) => node.getBoundingClientRect().width);
  const base = await buffer();
  await touch(page, "touchstart", 30);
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

test("the guide frames the terrace and both windows, the roof stays closed and motion rejoins live time", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(719_990));
  await page.goto("/#hausparty-am-achweg");
  const party = page.locator("canvas.achweg-party");
  await expect(party).toBeInViewport({ ratio: 0.99 });
  await expect(party).toHaveAttribute("data-phase", "719.99");
  const pose = () => party.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  // Check real paint in separate parts of the canvas. An intact setting
  // with an empty terrace or a guest behind the gable must fail.
  const paint = () =>
    party.evaluate((node: HTMLCanvasElement, site) => {
      const [l, t, r] = site.partyBounds;
      const density = node.width / (r - l);
      const ctx = node.getContext("2d");
      if (!ctx) throw Error("No 2D context");
      const count = (x: number, y: number, w: number, h: number, shirt?: number[]) => {
        const pixels = ctx.getImageData(
          (x - l) * density,
          (y - t) * density,
          w * density,
          h * density,
        ).data;
        let area = 0;
        for (let i = 0; i < pixels.length; i += 4) {
          if (
            pixels[i + 3] > 200 &&
            (!shirt || shirt.every((channel, k) => Math.abs(pixels[i + k] - channel) < 4))
          )
            area++;
        }
        return area / (density * density);
      };
      return {
        roof: count(site.opaqueRoofWitness[0] - 1, site.opaqueRoofWitness[1] - 1, 2, 2),
        toast: count(2212, 1556, 5, 5, [201, 92, 64]),
        left: count(2193, 1576, 5, 5, [149, 93, 119]),
        right: count(2202, 1573, 5, 6, [105, 167, 147]),
      };
    }, site);
  const scene = await paint();
  expect(scene.roof).toBe(0);
  expect(scene.toast).toBeGreaterThan(1.7);
  expect(scene.left).toBeGreaterThan(0.6);
  expect(scene.right).toBeGreaterThan(0.6);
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

  await page.goto("/?view=2216,1558,8");
  await expect.poll(() => painted(party)).toBe(true);
  expect((await paint()).toast).toBeGreaterThan(1.7);
});
