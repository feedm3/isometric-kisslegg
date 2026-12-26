import { expect, test } from "@playwright/test";
import { renderedView } from "./map-view";

import { paintedSize } from "./model-scale";

test("the school leaves an empty close-up, releases its canvas and swims back", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 790 });
  await page.clock.setFixedTime(6_000);
  await page.goto("/?view=1411,2353,8");
  const shoal = page.locator(".fish-shoal:visible");
  await expect(shoal).toBeInViewport();
  await page.clock.setFixedTime(18_000);
  await expect(shoal).toHaveCount(0);
  await expect(page.locator('.fish-shoal[width="1"]')).toHaveCount(3);
  await page.clock.setFixedTime(30_000);
  await expect(shoal).toBeInViewport();
  expect((await paintedSize(shoal)).width).toBeGreaterThan(4);
});

test("a tap at the end of the loop scatters the fish, pauses and fades once", async ({ page }) => {
  await page.clock.setFixedTime(719_990);
  await page.goto("/#silberschwarm");
  const fish = page.locator(".fish-shoal:visible");
  const splash = page.locator(".lake-ripple");
  await expect(fish).toBeInViewport();
  const calm = await paintedSize(fish);
  expect(calm.gold).toBeGreaterThan(2.7);
  expect(calm.gold).toBeLessThan(3.5);
  await fish.click({ force: true });
  await expect(splash).toBeInViewport();
  await page.clock.setFixedTime(720_010);
  await expect(splash).toBeVisible();
  await page.clock.setFixedTime(720_450);
  await expect.poll(async () => (await paintedSize(fish)).width).toBeGreaterThan(calm.width + 6);
  expect((await paintedSize(fish)).margin).toBeGreaterThan(0.5);
  await page.getByRole("button", { name: "Optionen" }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  const still = await fish.evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.clock.setFixedTime(727_450);
  // Give the school several 24 Hz paint cycles to respond to the time jump.
  await page.waitForTimeout(175);
  expect(await fish.evaluate((c: HTMLCanvasElement) => c.toDataURL())).toBe(still);
  // An old wave must not reappear after pausing through a whole lap.
  await page.clock.setFixedTime(1_440_450);
  await page.waitForTimeout(175);
  expect(await fish.evaluate((c: HTMLCanvasElement) => c.toDataURL())).toBe(still);
  await expect(splash).toBeVisible();
  await motion.click();
  await expect(splash).toBeHidden();
  await expect(splash).toHaveAttribute("width", "1");
  await page.clock.setFixedTime(2_160_010);
  await expect.poll(async () => (await paintedSize(fish)).width).toBeCloseTo(calm.width, 0);
  await expect(splash).toBeHidden();
});

test("repeated taps reuse the water patches, while double-clicks and dry ground stay clear", async ({
  page,
}) => {
  await page.clock.setFixedTime(38_000);
  await page.goto("/?view=1201,2418,6");
  const map = page.locator(".map-canvas");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  const splash = page.locator(".lake-ripple");
  const before = await renderedView(page);
  await map.dblclick();
  await expect.poll(async () => (await renderedView(page)).scale).toBeGreaterThan(before.scale);
  await expect(splash).toHaveCount(0);
  for (let i = 0; i < 5; i++) {
    await map.click({ position: { x: 400 + i * 25, y: 390 } });
    if (i < 3) await expect(page.locator(".lake-ripple:visible")).toHaveCount(i + 1);
    else await page.waitForTimeout(300);
  }
  await expect(splash).toHaveCount(3);
  await page.clock.setFixedTime(41_000);
  await expect(page.locator(".lake-ripple:visible")).toHaveCount(0);
  await map.click();
  await expect(page.locator(".lake-ripple:visible")).toHaveCount(1);
  await expect(splash).toHaveCount(3);
  await page.goto("/?view=1980,1750,6");
  await expect(page.locator(".fish-shoal").first()).toBeAttached();
  await map.click();
  await page.waitForTimeout(350);
  await expect(splash).toHaveCount(0);
});

test("the water probe reads the tapped survey pixel near the far edge of an Obersee tile", async ({
  page,
}) => {
  await page.clock.setFixedTime(720_000);
  await page.goto("/?view=-577,-649,6");
  await page.waitForLoadState("networkidle");
  const tap = await page.evaluate(() => {
    const tile = [...document.querySelectorAll("canvas.regional-detail")].find(
      (node) => Number(node.parentElement?.style.zIndex) === -19 * 1024 - 21,
    );
    if (!tile) throw Error("Missing Obersee terrain");
    const box = tile.getBoundingClientRect();
    const samples: number[][] = [];
    Object.assign(window, { samples });
    const proto = CanvasRenderingContext2D.prototype;
    proto.drawImage = new Proxy(proto.drawImage, {
      apply(target, ctx, args) {
        if (ctx.canvas.width === 17 && ctx.canvas.height === 1 && args[0] === tile && args[5] === 0)
          samples.push([args[1], args[2]]);
        return Reflect.apply(target, ctx, args);
      },
    });
    return { x: box.x + 248, y: box.y + 184 };
  });
  await page.mouse.click(tap.x, tap.y);
  await expect(page.locator(".lake-ripple")).toBeInViewport();
  const samples = await page.evaluate(
    () => (window as typeof window & { samples: number[][] }).samples,
  );
  expect(samples).toEqual([[248, 184]]);
});

for (const [lake, x, y] of [
  ["Obersee", -577, -649],
  ["Lautersee", 901, 5829],
] as const) {
  for (const fallback of [false, true]) {
    test(`taps reach the ${lake} shoal on ${fallback ? "fallback images" : "regional geometry"}`, async ({
      page,
    }) => {
      await page.clock.setFixedTime(720_000);
      if (fallback) await page.route("**/regional-geometry/*.pack", (route) => route.abort());
      for (const zoom of [4, 6]) {
        await page.goto(`/?view=${x},${y},${zoom}`);
        const water = page.locator(
          fallback ? '.leaflet-tile-loaded img[src*="/map/region/"]' : ".regional-detail",
        );
        await expect(water.first()).toBeVisible();
        const school = page.locator(".fish-shoal:visible");
        await expect(school).toBeInViewport();
        await page.waitForLoadState("networkidle");
        await school.click({ force: true });
        await expect(page.locator(".lake-ripple")).toBeInViewport();
      }
    });
  }
}
