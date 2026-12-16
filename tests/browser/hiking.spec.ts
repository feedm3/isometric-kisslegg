import { expect, test } from "@playwright/test";
import hikes from "../../src/data/hikes.json";
import { driveCamera } from "../../src/lib/resident-drives-camera";

test("trail detail is local and the child keeps a yellow jacket on the boardwalk", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(10000));
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/map/burgermoos/")) requests.push(r.url());
  });
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  expect(requests).toEqual([]);
  const position = driveCamera(hikes.burgermoos.camera, 10);
  await page.goto(`/?view=${position.join(",")},8`);
  const family = page.locator('canvas[data-route^="burgermoos-56699497-"]');
  await expect(family).toHaveCount(3);
  const child = family.nth(1);
  await expect(child).toBeInViewport();
  await expect
    .poll(() =>
      child.evaluate((el: HTMLCanvasElement) => {
        const data = el.getContext("2d")?.getImageData(0, 0, el.width, el.height).data;
        if (!data) return 0;
        let yellow = 0;
        for (let i = 0; i < data.length; i += 4)
          if (data[i] > 175 && data[i + 1] > 125 && data[i + 2] < 85 && data[i + 3] > 230) yellow++;
        return yellow;
      }),
    )
    .toBeGreaterThan(140);
  await expect(
    page.locator('img.scene-decor-tile[src*="/trail/56699497-"]:visible').first(),
  ).toBeInViewport();
  expect(requests.every((url) => url.includes("/_atlas/"))).toBe(true);
  expect(requests.some((url) => url.includes("/trail/56699494-"))).toBe(false);
  const bytes = await page.evaluate(() =>
    performance
      .getEntriesByType("resource")
      .filter((r) => r.name.includes("/map/burgermoos/"))
      .reduce((n, r) => n + (r as PerformanceResourceTiming).encodedBodySize, 0),
  );
  expect(bytes).toBeLessThan(350000);
});

test("family pauses, resumes live time and can return with only fallback artwork", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(1500));
  await page.route("**/burgermoos/models/*.webp", (route) => route.abort());
  await page.route(/\/trail\/56699497-\d+\.webp$/, (route) => route.abort());
  await page.goto("/#burgermoos");
  const child = page.locator('[data-route="burgermoos-56699497-1"]');
  const at = () => child.evaluate((canvas: HTMLCanvasElement) => canvas.style.transform);
  await expect(child).toBeInViewport();
  await page.getByRole("button", { name: "Optionen", exact: true }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  const still = await at();
  await page.clock.setFixedTime(new Date(11000));
  expect(await at()).toEqual(still);
  await motion.click();
  await expect.poll(at).not.toEqual(still);
  await page.evaluate(() => {
    location.hash = "segelflug";
  });
  await expect(page.locator(".hiking-trail")).toHaveCount(0);
  await page.evaluate(() => {
    location.hash = "burgermoos";
  });
  await expect(child).toBeInViewport();
  await expect(
    page.locator('img.hiking-trail[src*="/56699497-"]:visible').first(),
  ).toBeInViewport();
});

test("the walker on the northern boardwalk passes under a crown and comes back into view", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(4000));
  await page.goto("/?view=-3733,2052,7");
  const actor = page.locator('[data-route="burgermoos-1236244872-0"]');
  const paint = () =>
    actor.evaluate((el: HTMLCanvasElement) => {
      const data = el.getContext("2d")?.getImageData(0, 0, el.width, el.height).data;
      return data?.filter((v, i) => i % 4 === 3 && v > 120).length;
    });
  await expect(actor).toBeInViewport();
  await expect.poll(paint).toBeGreaterThan(100);
  await page.clock.setFixedTime(new Date(14000));
  await expect.poll(paint).toBe(0);
  await expect(actor).toBeInViewport();
  await page.clock.setFixedTime(new Date(24000));
  await expect.poll(paint).toBeGreaterThan(100);
});
